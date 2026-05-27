
import asyncio
import io
import json
import os
import random
import uuid
from pathlib import Path
from typing import Any, AsyncGenerator, Dict, List, Optional

import pypdf
from fastapi import FastAPI, File, Form, HTTPException, UploadFile, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse, JSONResponse

from message_models import MessageRequest, MessageResponse, ModelChangeRequest
from llm import create_provider
from embeddings.client import Client
from embeddings.embedding_service import EmbeddingService
from models.retrieval import RetrievalService
from models.prompt_model import SYSTEM_PROMPTS


app = FastAPI(title="AI Rapportåterkoppling API")

# ── Konstanter ────────────────────────────────────────────────────────────────
# Tidigare 8000: gör det konfigurerbart via env.
MAX_LLM_CHARS: int = int(os.getenv("MAX_LLM_CHARS", "50000"))

# JSON-schema för structured output från LLM (summary + comments[])
STRUCTUREDANALYSIS_SCHEMA: Dict[str, Any] = {
    "type": "object",
    "properties": {
        "summary": {"type": "string"},
        "comments": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "id": {"type": "string"},
                    "passage_text": {"type": "string"},
                    "prefix": {"type": "string"},
                    "suffix": {"type": "string"},
                    "title": {"type": "string"},
                    "description": {"type": "string"},
                    "suggested_rewrite": {"type": "string"},
                    "section": {"type": "string"},
                },
                "required": [
                    "id",
                    "passage_text",
                    "prefix",
                    "suffix",
                    "title",
                    "description",
                    "suggested_rewrite",
                    "section",
                ],
                "additionalProperties": False,
            },
        },
    },
    "required": ["summary", "comments"],
    "additionalProperties": False,
}

# ── Initiera LLM-provider ─────────────────────────────────────────────────────
llm = create_provider(
    provider="gemini",
    model_name="gemini-2.5-flash",
    system_prompts=SYSTEM_PROMPTS,
)

# ── Initiera embedding- och retrievaltjänster ─────────────────────────────────
_client = Client(model_name="gemini-embedding-001")
_embedding_service = EmbeddingService(client=_client, chunk_size=100, overlap=10)
_retrieval_service = RetrievalService()

# ── CORS ─────────────────────────────────────────────────────────────────────
_allowed_origins = os.getenv("ALLOWED_ORIGINS", "http://localhost:3000").split(",")
print(f"DEBUG CORS origins: {_allowed_origins}")
app.add_middleware(
    CORSMiddleware,
    allow_origins=_allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Hjälpfunktioner ──────────────────────────────────────────────────────────

def extract_text_from_pdf(pdf_bytes: bytes) -> str:
    """Extraherar och rensar text från en PDF med pypdf."""
    reader = pypdf.PdfReader(io.BytesIO(pdf_bytes))
    pages: List[str] = []
    for page in reader.pages:
        text = page.extract_text()
        if text:
            pages.append(text.strip())
    return "\n\n".join(pages)


def truncate_for_llm(text: str, max_chars: int = MAX_LLM_CHARS) -> str:
    """Trunkerar texten till LLM för att passa kontextfönstret."""
    if len(text) <= max_chars:
        return text
    return text[:max_chars] + "\n\n[Texten har trunkerats för att passa modellens kontextfönster.]"


def _status_event(message: str) -> str:
    """SSE status-event."""
    return f"data: {json.dumps({'type': 'status', 'message': message})}\n\n"


async def _read_queue(queue: asyncio.Queue) -> AsyncGenerator[str, None]:
    while True:
        status = await queue.get()
        if status is None:
            break
        yield status


_KEYWORDS = json.loads(
    (Path(__file__).parent / "keywords.json").read_text(encoding="utf-8")
)


def detect_feedback_type(text: str) -> str:
    """Detekterar manuellt vad för typ av prompt som användaren kräver."""
    text_lower = (text or "").lower().strip()

    # Fråga (kort eller med frågetecken / frågeord)
    question_words = [w.strip() for w in _KEYWORDS.get("question_words", []) if isinstance(w, str)]
    if text_lower.endswith("?") or any(text_lower.startswith(w) for w in question_words if w):
        return "question"
    if len(text_lower.split()) < 15:
        return "question"

    # Talspråk, grammatik och struktur: substring-sök
    spoken = [w.strip() for w in _KEYWORDS.get("spoken_language", []) if isinstance(w, str)]
    grammar = [w.strip() for w in _KEYWORDS.get("grammar_keywords", []) if isinstance(w, str)]
    structure = [w.strip() for w in _KEYWORDS.get("structure_keywords", []) if isinstance(w, str)]

    if any(w and w in text_lower for w in spoken):
        return "talsprak"
    if any(w and w in text_lower for w in grammar):
        return "grammatik"
    if any(w and w in text_lower for w in structure):
        return "struktur"

    return "general"


async def run_rag_pipeline(
    text: str,
    feedback_type: str,
    queue: Optional[asyncio.Queue] = None,
) -> List[str]:
    """Kör RAG-pipeline för given text. Kan skriva statusmeddelanden till queue."""

    if queue is not None:
        await queue.put("Förbereder embedding...")

    # Välj chunkingstrategi baserat på feedback_type
    recursive_types = {"general", "question"}
    strategy = "recursive" if feedback_type in recursive_types else "semantic"

    embeddings = await _embedding_service.embed_full_text(
        text,
        chunking_strategy=strategy,
        task_type = "RETRIEVAL_QUERY",
    )

    if queue is not None:
        await queue.put("Söker efter relevant kursinformation...")

    # OBS: retrieve_similar verkar synkron – om den gör nätverksanrop kan det blocka event loop.
    # Minimal refaktor: behåll synkront här för enkelhet, men kan flyttas till executor vid behov.
    results = [
        _retrieval_service.retrieve_similar(embedding=embedding, top_k=5)
        for embedding in embeddings
    ]

    # Extrahera text-chunks
    context: List[str] = [
        match["metadata"]["text"]
        for result in results
        for match in result.get("matches", [])
        if isinstance(match, dict) and "text" in match.get("metadata", {})
    ]

    if queue is not None:
        await queue.put("Förbereder återkoppling...")
        await queue.put(None)

    return context


def filter_comments_by_exact_passage(
    report_text: str, comments: List[Dict[str, Any]]
) -> List[Dict[str, Any]]:
    """Filtrerar bort kommentarer vars passage_text inte finns ordagrant i report_text."""

    filtered: List[Dict[str, Any]] = []
    for c in comments or []:
        if not isinstance(c, dict):
            continue
        passage = c.get("passage_text")
        if isinstance(passage, str) and passage and passage in report_text:
            filtered.append(c)
    return filtered




# ── Routes ───────────────────────────────────────────────────────────────────

@app.get("/")
async def root(request: Request, response: Response):
    """Root: sätter cookies för A/B-test (RAG/no-RAG) och session-id."""


    variant = request.cookies.get("rag_variant")
    if variant is None:
        variant = "true" if random.random() < 0.5 else "false"
        response.set_cookie(
            key="rag_variant",
            value=variant,
            max_age=60 * 60 * 24 * 90,
            httponly=True,
            samesite="lax",
            secure=True,
        )

    session_id = request.cookies.get("session_id")
    if session_id is None:
        session_id = str(uuid.uuid4())
        response.set_cookie(
            key="session_id",
            value=session_id,
            samesite="lax",
        )

    return {"message": "API running"}


@app.post("/api/change_model")
async def change_model(request: ModelChangeRequest) -> MessageResponse:
    """Byter LLM-modell/provider."""

    global llm
    llm = create_provider(
        provider=request.provider_name,
        model_name=request.model_name,
        system_prompts=SYSTEM_PROMPTS,
    )
    return MessageResponse(
        status="model_changed",
        message=f"LLM-modell ändrad till: {request.model_name}",
    )


async def _event_stream(body: MessageRequest, use_rag: bool, session_id: str = "default"):
    """SSE event stream för text-feedback."""

    context: List[str] = []
    feedback_type = body.feedback_type

    if feedback_type == "auto":
        yield _status_event("Analyserar typ av input...")
        feedback_type = detect_feedback_type(body.text)

    if use_rag:
        queue: asyncio.Queue = asyncio.Queue()
        task = asyncio.ensure_future(run_rag_pipeline(body.text, feedback_type, queue))
        async for status in _read_queue(queue):
            yield _status_event(status)
        context = await task

    yield _status_event("Genererar svar...")

    async for chunk in llm.stream_response(body.text, context, feedback_type, session_id=session_id):
        yield chunk


@app.post("/api/feedback")
async def generate_feedback(body: MessageRequest, request: Request) -> StreamingResponse:
    """Tar emot text och streamar tillbaka återkoppling via SSE."""
    
    session_id = request.cookies.get("session_id", "default")
    variant = request.cookies.get("rag_variant", "true")
    use_rag = variant == "true"

    return StreamingResponse(
        _event_stream(body, use_rag, session_id=session_id),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "Connection": "keep-alive"},
    )


@app.post("/api/feedback/pdf")
async def generate_feedback_from_pdf(
    file: UploadFile = File(...),
    feedback_type: str = Form(default="general"),
    request: Request = None,
) -> StreamingResponse:
    """Tar emot PDF, extraherar text och streamar återkoppling via SSE."""
    # FastAPI injicerar normalt Request automatiskt, men om request skulle vara None:
    if request is None:
        raise HTTPException(status_code=500, detail="Request-injektion saknas.")

    if file.content_type != "application/pdf":
        raise HTTPException(status_code=400, detail="Filen måste vara en PDF.")

    pdf_bytes = await file.read()
    extracted_text = extract_text_from_pdf(pdf_bytes)
    if not extracted_text.strip():
        raise HTTPException(status_code=400, detail="Kunde inte extrahera text från PDF:en.")

    llm_text = truncate_for_llm(extracted_text)

    session_id = request.cookies.get("session_id", "default")
    variant = request.cookies.get("rag_variant", "true")
    use_rag = variant == "true"

    async def event_stream():
        context: List[str] = []

        if use_rag:
            queue: asyncio.Queue = asyncio.Queue()
            task = asyncio.ensure_future(run_rag_pipeline(extracted_text, feedback_type, queue))
            async for status in _read_queue(queue):
                yield _status_event(status)
            context = await task
        else:
            yield _status_event("Läser PDF...")

        yield _status_event("Genererar svar...")
        async for chunk in llm.stream_response(llm_text, context, feedback_type, session_id=session_id):
            yield chunk

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "Connection": "keep-alive"},
    )


@app.post("/api/analyze/pdf")
async def analyze_pdf(file: UploadFile = File(...), request: Request = None) -> JSONResponse:

    """Ny endpoint: extraherar rapporttext, kör RAG och returnerar structured feedback (JSON)."""
    if request is None:
        raise HTTPException(status_code=500, detail="Request-injektion saknas.")

    if file.content_type != "application/pdf":
        raise HTTPException(status_code=400, detail="Filen måste vara en PDF.")

    pdf_bytes = await file.read()
    report_text = extract_text_from_pdf(pdf_bytes)
    if not report_text.strip():
        raise HTTPException(status_code=400, detail="Kunde inte extrahera text från PDF:en.")

    # RAG förväntas alltid vara på här
    feedback_type = "general"
    context = await run_rag_pipeline(report_text, feedback_type, queue=None)

    llm_text = truncate_for_llm(report_text)
    session_id = request.cookies.get("session_id", "default")

    # Structured LLM-anrop (måste implementeras i providern)
    if not hasattr(llm, "generate_structured"):
        raise HTTPException(status_code=501, detail="generate_structured är inte implementerad i LLM-providern.")

    try:
        structured = await llm.generate_structured(
            text=llm_text,
            context=context,
            feedback_type=feedback_type,
            schema=STRUCTUREDANALYSIS_SCHEMA,
            system_prompt=None,
            session_id=session_id,
        )
    except TypeError:
        # Om provider inte accepterar keyword-args exakt som ovan
        structured = await llm.generate_structured(
            llm_text, context, feedback_type, STRUCTUREDANALYSIS_SCHEMA, session_id
        )

    if not isinstance(structured, dict):
        raise HTTPException(status_code=500, detail="LLM structured output hade fel format.")

    summary = structured.get("summary", "")
    comments = structured.get("comments", [])
    if not isinstance(comments, list):
        comments = []

    comments = filter_comments_by_exact_passage(report_text, comments)

    payload = {"report_text": report_text, "summary": summary, "comments": comments}
    return JSONResponse(content=payload)


@app.post("/api/message", response_model=MessageResponse)
async def recieve_message(request: MessageRequest) -> MessageResponse:
    """Tar emot ett textmeddelande från frontend och returnerar en bekräftelse."""
    return MessageResponse(status="received", message=f"Message recieved: {request.text}")


if __name__ == "__main__":
    import uvicorn

    print("🚀 Starting system backend with streaming support...")
    print("📡 Server-Sent Events enabled for real-time feedback")
    uvicorn.run(app, host="0.0.0.0", port=8000)
