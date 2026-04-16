import asyncio
import io
import json
import re
import os

import pypdf
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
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
    model_name = "gemini-2.5-flash",
    system_prompts= SYSTEM_PROMPTS
)



# ── Initiera embedding- och retrievaltjänster ────────────────
_client = Client(model_name="qwen3-embedding:4b")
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
    embeddings = await _embedding_service.embed_full_text(request.text, chunking_strategy=strategy)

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


#Dektekterar manuellt vad för typ av prompt som användaren kräver för att få rätt svar
def detect_feedback_type(text: str) -> str:
    text_lower = text.lower().strip()

    question_words = ["vad", "hur", "varför", "när", "vem", "kan", "vilket", "vilken", "vilka", "är"]

    if text_lower.endswith("?") or any(text_lower.startswith(w) for w in question_words):
        return "question"
    
    if len(text.split()) < 15:
        return "question"
    

    spoken_language = ["liksom", "typ", "asså", "ich", "sånt", "nånting", "nåt", "dom ", "sån"]

    if any(text_lower.startswith(w) for w in spoken_language):
        return "talspråk"
    

    grammar_keywords = [
        "grammatik",
        "grammatiskt",
        "språkligt korrekt",
        "språkfel",
        "språkgranskning",
        "korrekt språk",
        "stavning",
        "stavfel",
        "meningsbyggnad",
        "meningar",
        "böjning",
        "tempus",
        "syftningsfel",
        "kommatering",
        "interpunktion",
        "kan du rätta",
        "kan du korrigera",
        "är det rätt skrivet",
        "språket",
        "låter det bra",
        "låter det konstigt",
        "förbättra språket",
        "göra språket bättre",
        "finputs"
        ]
    
    if any(text_lower.startswith(w) for w in grammar_keywords):
        return "grammatik"
    

    structure_keywords = [
        "struktur",
        "disposition",
        "uppbyggnad",
        "textstruktur",
        "stycke",
        "styckeindelning",
        "inledning",
        "avslutning",
        "rubriker",
        "övergångar",
        "är texten tydlig",
        "är den lätt att följa",
        "är upplägget bra",
        "kan du bedöma strukturen",
        "kan du hjälpa med strukturen",
        ]
    
    if any(text_lower.startswith(w) for w in structure_keywords):
        return "struktur"
    

    return "general"
    



# ── Routes ────────────────

@app.get("/")
async def root():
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
async def generate_feedback(request: MessageRequest) -> StreamingResponse:
    """
    Tar emot text från frontend, hämtar relevant kursmaterial från Pinecone
    via embeddingmodellen och streamar tillbaka AI-genererad återkoppling via SSE.
    """
    return StreamingResponse(
        _event_stream(request),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "Connection": "keep-alive"},
    )

async def _event_stream(request: MessageRequest):
    context = []

    feedback_type = request.feedback_type
    if feedback_type == "auto":
        yield _status_event("Analyserar typ av input...")
        feedback_type = detect_feedback_type(request.text)

    if request.use_rag:
        queue: asyncio.Queue = asyncio.Queue()
        task = asyncio.ensure_future(
            _run_rag_pipeline(request, queue)
        )
        async for status in _read_queue(queue):
            yield _status_event(status)
        context = await task

    yield _status_event("Genererar svar...")
    async for chunk in llm.stream_response(request.text, context, request.feedback_type):
        yield chunk




@app.post("/api/feedback/pdf")
async def generate_feedback_from_pdf(
    file: UploadFile = File(...),
    feedback_type: str = Form(default="general"),
    use_rag: str = Form(default="true")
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

    should_use_rag = use_rag.lower() == "true"

    async def event_stream():
        context = []

        if should_use_rag:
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
        async for chunk in llm.stream_response(llm_text, context, feedback_type):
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