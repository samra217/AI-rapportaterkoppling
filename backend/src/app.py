from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from message_models import MessageRequest, MessageResponse
from llm import create_provider
from embeddings.client import Client
from embeddings.embedding_service import EmbeddingService
from models.retrieval import RetrievalService
import json
import io
import pypdf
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

# Tillåter Next.js-frontenden (localhost:3000) att kommunicera med backend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials= True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Hjälpfunktioner ───────────────────────────────────────────

def extract_text_from_pdf(pdf_bytes: bytes) -> str:
    """
    Extraherar och rensar text från en PDF med pypdf.
    """

    reader = pypdf.PdfReader(io.BytesIO(pdf_bytes))
    pages = []
    for page in reader.pages: 
        text = page.extract_text()
        if text: 
            pages.append(text.strip())
    return "\n\n".join(pages)


def get_unique_context(results: list, max_chunks: int = 15) -> list[str]:
    """
    Extraherar unika textchunks från Pinecone-results och begränsar antalet
    för att undvika att LLM:en får för mycket kontext.
    """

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


# ── Routes ────────────────

@app.get("/")
async def root():
    return {"message": "API running"}


@app.post("/api/feedback")
async def generate_feedback(request : MessageRequest) -> StreamingResponse:
    """
     Tar emot en text från frontend, hämtar relevant kursmaterial från Pinecone
     via embeddingmodellen och streamar tillbaka AI-genererad återkoppling via SSE

    """

    async def event_stream():
        # Steg 1: Omvandla användarens text till en embedding-vektor
        yield f"data: {json.dumps({'type': 'status', 'message': 'Analyserar texten...'})}\n\n"
        # Välj chunkingstrategi baserat på feedback_type:
        # 'general' → recursive (enkla frågor)
        # övriga typer → semantic (komplex rapportanalys)
        strategy = "recursive" if request.feedback_type == "general" else "semantic"
        embeddings = await _embedding_service.embed_full_text(request.text, chunking_strategy=strategy)

        # Steg 2: Använd den första vektorn för att söka efter liknande chunks i Pinecone
        yield f"data: {json.dumps({'type': 'status', 'message': 'Söker efter relevant kursinformation...'})}\n\n"
        results = []
        for embedding in embeddings:
            results.append(_retrieval_service.retrieve_similar(embedding=embedding, top_k=5))
        #query_embedding = embeddings[0]
        #results = _retrieval_service.retrieve_similar(query_embedding, top_k=10)
        print(results)

        # Steg 3: Extrahera texten ur Pinecone-resultaten och bygg upp kontextlistan.
        yield f"data: {json.dumps({'type': 'status', 'message': 'Förbereder återkoppling...'})}\n\n"
        context = [
            match["metadata"]["text"]
            for res in results
            for match in res["matches"]
            if "text" in match.get("metadata", {})
        ] 
        print(context)
        yield f"data: {json.dumps({'type': 'status', 'message': 'Genererar svar...'})}\n\n"
        async for chunk in llm.stream_response(request.text, context, request.feedback_type):
            yield chunk

    # Steg 4: Skicka text + kontext till LLM och streama svaret till frontend
    return StreamingResponse(
        event_stream(),
        media_type = "text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
        }
    ) 

@app.post("/api/feedback/pdf")


async def generate_feedback_from_pdf(
    file: UploadFile = File(...),
    feedback_type: str = Form(default="general")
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
    
    MAX_CHARS = 8000
    llm_text = extracted_text[:MAX_CHARS]
    if len(extracted_text) > MAX_CHARS:
        llm_text += "\n\n[Texten har trunkerats för att passa modellens kontextfönster.]"

    async def event_stream():
        yield f"data: {json.dumps({'type': 'status', 'message': 'Läser PDF...'})}\n\n"

        yield f"data: {json.dumps({'type': 'status', 'message': 'Analyserar texten...'})}\n\n"

        # Sampla chunks jämnt över hela rapporten istället för att
        # embedda alla — undviker hundratals Pinecone-queries
        all_chunks = _embedding_service.create_chunks(extracted_text)
        MAX_EMBED_CHUNKS = 20
        step = max(1, len(all_chunks) // MAX_EMBED_CHUNKS)
        sampled_chunks = all_chunks[::step][:MAX_EMBED_CHUNKS]

        embeddings = await _embedding_service.create_embedding_batch(sampled_chunks)

        yield f"data: {json.dumps({'type': 'status', 'message': 'Söker efter relevant kursinformation...'})}\n\n"
        results = []
        for embedding in embeddings:
            results.append(_retrieval_service.retrieve_similar(embedding=embedding, top_k=3))

        yield f"data: {json.dumps({'type': 'status', 'message': 'Förbereder återkoppling...'})}\n\n"
        context = get_unique_context(results, max_chunks=15)
        print(context)

        yield f"data: {json.dumps({'type': 'status', 'message': 'Genererar svar...'})}\n\n"
        async for chunk in llm.stream_response(llm_text, context, feedback_type):
            yield chunk

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
        }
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