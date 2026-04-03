import asyncio

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from message_models import MessageRequest, MessageResponse, ModelChangeRequest
from llm import create_provider
from embeddings.client import Client
from embeddings.embedding_service import EmbeddingService
from models.retrieval import RetrievalService
import json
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
    new_model_name = request.model_name
    provider = request.provider_name
    llm = create_provider(
        provider=provider,
        model_name=new_model_name,
        system_prompts=SYSTEM_PROMPTS
    )
    return MessageResponse(
        status="model_changed",
        message=f"LLM-modell ändrad till: {new_model_name}"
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
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",

        },
    )

async def _event_stream(request: MessageRequest):
    context = []

    if request.use_rag:
        queue: asyncio.Queue = asyncio.Queue()

        async def run_and_signal():
            result = await _run_rag_pipeline(request, queue)
            return result

        task = asyncio.ensure_future(run_and_signal())

        async for status in _read_queue(queue):
            yield _status_event(status)

        context = await task

    yield _status_event("Genererar svar...")
    async for chunk in llm.stream_response(request.text, context, request.feedback_type):
        yield chunk

async def _run_rag_pipeline(request: MessageRequest, queue: asyncio.Queue) -> list[str]:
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

    print(results)
    await queue.put("Förbereder återkoppling...")
    context = [
        match["metadata"]["text"]
        for result in results
        for match in result["matches"]
        if "text" in match.get("metadata", {})
    ]
    await queue.put(None)
    return context

async def _read_queue(queue: asyncio.Queue):
    while True:
        status = await queue.get()
        if status is None:
            break
        yield status

def _status_event(message: str) -> str:
    return f"data: {json.dumps({'type': 'status', 'message': message})}\n\n"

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