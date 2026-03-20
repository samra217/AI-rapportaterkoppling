from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from src.message_models import MessageRequest, MessageResponse
from src.llm import create_provider
from src.embeddings.client import Client
from src.embeddings.embedding_service import EmbeddingService
from src.models.retrieval import RetrievalService
import json
from src.models.prompt_model import SYSTEM_PROMPTS


app = FastAPI(title="AI Rapportåterkoppling API")
# ── Initiera LLM-provider ────────────────────────────────────
llm = create_provider(
    provider="ollama",
    model_name = "mistral:7B",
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
        embeddings = await _embedding_service.embed_full_text(request.text)

        # Steg 2: Använd den första vektorn för att söka efter liknande chunks i Pinecone
        yield f"data: {json.dumps({'type': 'status', 'message': 'Söker efter relevant kursinformation...'})}\n\n"
        query_embedding = embeddings[0]
        results = _retrieval_service.retrieve_similar(query_embedding, top_k=5)

        # Steg 3: Extrahera texten ur Pinecone-resultaten och bygg upp kontextlistan.
        yield f"data: {json.dumps({'type': 'status', 'message': 'Förbereder återkoppling...'})}\n\n"
        context = [
            match["metadata"]["text"]
            for match in results["matches"]
            if "text" in match.get("metadata", {})
        ] 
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