import asyncio
import io
import json
import re
import os
import random
import uuid

from pathlib import Path

import pypdf
from fastapi import FastAPI, File, Form, HTTPException, UploadFile, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from message_models import MessageRequest, MessageResponse, ModelChangeRequest
from llm import create_provider
from embeddings.client import Client
from embeddings.embedding_service import EmbeddingService
from models.retrieval import RetrievalService
from models.prompt_model import SYSTEM_PROMPTS


app = FastAPI(title="AI Rapportåterkoppling API")
# ── Initiera LLM-provider ────────────────────────────────────
llm = create_provider(
    provider="gemini",
    model_name = "gemini-2.5-pro",
    system_prompts= SYSTEM_PROMPTS
)



# ── Initiera embedding- och retrievaltjänster ────────────────
_client = Client(model_name="gemini-embedding-001")
_embedding_service = EmbeddingService(client=_client, chunk_size=100, overlap=10)
_retrieval_service = RetrievalService()

# Tillåter Next.js-frontenden att kommunicera med backend.
# Sätt ALLOWED_ORIGINS i .env som kommaseparerad lista för deployment, t.ex.:
# ALLOWED_ORIGINS=https://ditt-projekt.vercel.app,https://xxxx.ngrok-free.app
_allowed_origins = os.getenv("ALLOWED_ORIGINS", "http://localhost:3000").split(",")
print(f"DEBUG CORS origins: {_allowed_origins}")
app.add_middleware(
    CORSMiddleware,
    allow_origins=_allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

def extract_text_from_pdf(pdf_bytes: bytes) -> str:
    """Extraherar och rensar text från en PDF med pypdf."""
    reader = pypdf.PdfReader(io.BytesIO(pdf_bytes))
    pages = []
    for page in reader.pages:
        text = page.extract_text()
        if text:
            pages.append(text.strip())
    return "\n\n".join(pages)


def get_unique_context(results: list, max_chunks: int = 15) -> list[str]:
    """Extraherar unika textchunks från Pinecone-results."""
    seen = set()
    context = []
    for res in results:
        for match in res["matches"]:
            text = match.get("metadata", {}).get("text")
            if text and text not in seen:
                seen.add(text)
                context.append(text)
                if len(context) >= max_chunks:
                    return context
    return context


def _status_event(message: str) -> str:
    return f"data: {json.dumps({'type': 'status', 'message': message})}\n\n"


async def _read_queue(queue: asyncio.Queue): 
    while True:
        status = await queue.get()
        if status is None:
            break
        yield status


async def _run_rag_pipeline(request: MessageRequest, queue: asyncio.Queue) -> list[str]:
    """Kör RAG-pipeline för en given text — återanvänds av både text- och PDF-flödet."""
    await queue.put("Förbereder embedding...")
    # Välj chunkingstrategi baserat på feedback_type:
    # 'general' och 'question' → recursive (enkla/direkta frågor)
    # 'talsprak', 'struktur', 'grammatik' → semantic (komplex rapportanalys)

    RECURSIVE_TYPES = {"general", "question"}
    strategy = "recursive" if request.feedback_type in RECURSIVE_TYPES else "semantic"
    embeddings = await _embedding_service.embed_full_text(request.text, chunking_strategy=strategy, task_type="RETRIEVAL_QUERY")

    await queue.put("Söker efter relevant kursinformation...")
    results = [
        _retrieval_service.retrieve_similar(embedding=embedding, top_k=5)
        for embedding in embeddings
    ]
    await queue.put("Förbereder återkoppling...")
    context = [
        match["metadata"]["text"]
        for result in results
        for match in result["matches"]
        if "text" in match.get("metadata", {})
    ]
    await queue.put(None)
    return context


_KEYWORDS = json.loads((Path(__file__).parent / "keywords.json").read_text(encoding="utf-8"))

#Dektekterar manuellt vad för typ av prompt som användaren kräver för att få rätt svar
def detect_feedback_type(text: str) -> str:
    text_lower = text.lower().strip()

    if text_lower.endswith("?") or any(text_lower.startswith(w) for w in _KEYWORDS["question_words"]):
        return "question"
    
    if len(text.split()) < 15:
        return "question"
    

    if any(text_lower.startswith(w) for w in _KEYWORDS["spoken_language"]):
        return "talspråk"
    

    if any(text_lower.startswith(w) for w in _KEYWORDS["grammar_keywords"]):
        return "grammatik"
    
    
    if any(text_lower.startswith(w) for w in _KEYWORDS["structure_keywords"]):
        return "struktur"
    
    return "general"
    



# ── Routes ────────────────

@app.get("/")
async def root(    
    request: Request,
    response: Response):
    response.headers["Cache-Control"] = "no-store"
    ## A/B-testning för RAG: slumpmässigt tilldela användare till "RAG" eller "no-RAG" variant och spara i cookie
    variant = request.cookies.get("rag_variant")
    if variant is None:
        variant = "true" if random.random() < 0.5 else "false"
        response.set_cookie(
            key="rag_variant", 
            value=variant,
            max_age=60*60*24*90, # 90 dagar
            httponly=False, 
            samesite="lax", 
            secure=True
            )  
    ## Session id för historik. Detta behövs då alla användare använder en singelton LLM.
    ## Altså, alla är på samma instans.
    session_id = request.cookies.get("session_id")
    if session_id is None:
        session_id = str(uuid.uuid4())
        response.set_cookie(
            key="session_id",
            value=session_id, #Stannar bara kvar medan sidan är uppe
            httponly=True,
            samesite="lax",
            secure=True
        )

    return {"message": "API running"}


@app.post("/api/change_model")
async def change_model(request: ModelChangeRequest) -> MessageResponse:
    """
    Endpoint för att byta LLM-modell. Tar emot namnet på den nya modellen i request.model_name och provider i request.provider_name.
    Returnerar en bekräftelse på att modellen har bytts.
    """
    global llm
    llm = create_provider(
        provider=request.provider_name,
        model_name=request.model_name,
        system_prompts=SYSTEM_PROMPTS
    )
    return MessageResponse(
        status="model_changed",
        message=f"LLM-modell ändrad till: {request.model_name}"
    )


@app.post("/api/feedback")
async def generate_feedback(body: MessageRequest, request: Request) -> StreamingResponse:
    """
    Tar emot text från frontend, hämtar relevant kursmaterial från Pinecone
    via embeddingmodellen och streamar tillbaka AI-genererad återkoppling via SSE.
    """
    
    session_id = request.cookies.get("session_id", "default")
    print(f"DEBUG session_id: {session_id}")
    variant = request.cookies.get("rag_variant", "true")  # default true om cookie saknas
    use_rag = variant == "true"

    return StreamingResponse(
        _event_stream(body, use_rag, session_id=session_id),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "Connection": "keep-alive"},
    )

async def _event_stream(body: MessageRequest, use_rag: bool, session_id: str = "default"):
    context = []
    feedback_type = body.feedback_type
    if feedback_type == "auto":
        yield _status_event("Analyserar typ av input...")
        feedback_type = detect_feedback_type(body.text)

    if use_rag:
        queue: asyncio.Queue = asyncio.Queue()
        task = asyncio.ensure_future(
            _run_rag_pipeline(body, queue)
        )
        async for status in _read_queue(queue):
            yield _status_event(status)
        context = await task

    yield _status_event("Genererar svar...")
    async for chunk in llm.stream_response(body.text, context, body.feedback_type, session_id=session_id):
        yield chunk




@app.post("/api/feedback/pdf")
async def generate_feedback_from_pdf(
    file: UploadFile = File(...),
    feedback_type: str = Form(default="general"),
    request: Request = None
) -> StreamingResponse:
    """
    Tar emot en PDF från frontend, extraherar texten med pypdf
    och skickar den vidare till samma RAG-pipeline som /api/feedback.
    """
    if file.content_type != "application/pdf":
        raise HTTPException(status_code=400, detail="Filen måste vara en PDF.")

    pdf_bytes = await file.read()
    extracted_text = extract_text_from_pdf(pdf_bytes)

    if not extracted_text.strip():
        raise HTTPException(status_code=400, detail="Kunde inte extrahera text från PDF:en.")

    # Trunkera texten till LLM för att passa kontextfönstret
    MAX_LLM_CHARS = 8000
    llm_text = extracted_text[:MAX_LLM_CHARS]
    if len(extracted_text) > MAX_LLM_CHARS:
        llm_text += "\n\n[Texten har trunkerats för att passa modellens kontextfönster.]"

    session_id = request.cookies.get("session_id", "default")
    variant = request.cookies.get("rag_variant", "true")  # default true om cookie saknas
    use_rag = variant == "true"

    async def event_stream():
        context = []

        if use_rag:
            # Skapa ett MessageRequest för att återanvända _run_rag_pipeline
            pdf_request = MessageRequest(
                text=extracted_text,
                feedback_type=feedback_type,
                use_rag=True
            )
            queue: asyncio.Queue = asyncio.Queue()
            task = asyncio.ensure_future(_run_rag_pipeline(pdf_request, queue))

            async for status in _read_queue(queue):
                yield _status_event(status)
            context = await task
        else:
            yield _status_event("Läser PDF...")

        yield _status_event("Genererar svar...")
        async for chunk in llm.stream_response(llm_text, context, feedback_type, session_id):
            yield chunk

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "Connection": "keep-alive"},
    )



@app.post("/api/message", response_model=MessageResponse)
async def recieve_message(request: MessageRequest) -> MessageResponse:
    """
    Tar emot ett textmeddelande från frontend.
    Returnerar en bekräftelse
    """
    return MessageResponse(
        status="received",
        message=f"Message recieved: {request.text}"
    )



if __name__ == "__main__":
    import uvicorn
    print("🚀 Starting system backend with streaming support...")
    print("📡 Server-Sent Events enabled for real-time feedback")
    uvicorn.run(app, host="0.0.0.0", port=8000)