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

# ── Konstanter ────────────────────────────────────────────────
MAX_LLM_CHARS: int = int(os.getenv("MAX_LLM_CHARS", "50000"))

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
                    "id", "passage_text", "prefix", "suffix",
                    "title", "description", "suggested_rewrite", "section"
                ],
                "additionalProperties": False,
            },
        },
    },
    "required": ["summary", "comments"],
}

# ── Init ──────────────────────────────────────────────────────
llm = create_provider(
    provider="gemini",
    model_name="gemini-2.5-flash",
    system_prompts=SYSTEM_PROMPTS,
)

_client = Client(model_name="gemini-embedding-001")
_embedding_service = EmbeddingService(client=_client, chunk_size=100, overlap=10)
_retrieval_service = RetrievalService()

# ── CORS ─────────────────────────────────────────────────────
_allowed_origins = os.getenv("ALLOWED_ORIGINS", "http://localhost:3000").split(",")
app.add_middleware(
    CORSMiddleware,
    allow_origins=_allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Helpers ───────────────────────────────────────────────────

def extract_text_from_pdf(pdf_bytes: bytes) -> str:
    reader = pypdf.PdfReader(io.BytesIO(pdf_bytes))
    return "\n\n".join(
        page.extract_text().strip()
        for page in reader.pages
        if page.extract_text()
    )

def truncate_for_llm(text: str) -> str:
    if len(text) <= MAX_LLM_CHARS:
        return text
    return text[:MAX_LLM_CHARS]

def _status_event(message: str) -> str:
    return f"data: {json.dumps({'type': 'status', 'message': message})}\n\n"

async def _read_queue(queue: asyncio.Queue):
    while True:
        item = await queue.get()
        if item is None:
            break
        yield item

_KEYWORDS = json.loads(
    (Path(__file__).parent / "keywords.json").read_text(encoding="utf-8")
)

def detect_feedback_type(text: str) -> str:
    text = (text or "").lower().strip()

    if text.endswith("?"):
        return "question"

    if any(w in text for w in _KEYWORDS.get("spoken_language", [])):
        return "talsprak"

    if any(w in text for w in _KEYWORDS.get("grammar_keywords", [])):
        return "grammatik"

    if any(w in text for w in _KEYWORDS.get("structure_keywords", [])):
        return "struktur"

    return "general"

# ── RAG ──────────────────────────────────────────────────────

async def run_rag_pipeline(
    text: str,
    feedback_type: str,
    queue: Optional[asyncio.Queue] = None,
) -> List[str]:

    if queue:
        await queue.put("Förbereder embedding...")

    strategy = "recursive" if feedback_type in {"general", "question"} else "semantic"

    embeddings = await _embedding_service.embed_full_text(
        text,
        chunking_strategy=strategy,
        task_type="RETRIEVAL_QUERY",
    )

    if queue:
        await queue.put("Söker kursmaterial...")

    results = [
        _retrieval_service.retrieve_similar(embedding=e, top_k=5)
        for e in embeddings
    ]

    context = [
        m["metadata"]["text"]
        for r in results
        for m in r.get("matches", [])
        if isinstance(m, dict) and "text" in m.get("metadata", {})
    ]

    if queue:
        await queue.put(None)

    return context

#För tests
async def _run_rag_pipeline(request: MessageRequest, queue: asyncio.Queue):
    return await run_rag_pipeline(request.text, request.feedback_type, queue)

def filter_comments(report_text: str, comments: list):
    return [
        c for c in comments
        if isinstance(c, dict) and c.get("passage_text") in report_text
    ]

# ── Routes ───────────────────────────────────────────────────

@app.get("/")
async def root(request: Request, response: Response):

    if "session_id" not in request.cookies:
        response.set_cookie("session_id", str(uuid.uuid4()))

    if "rag_variant" not in request.cookies:
        response.set_cookie("rag_variant", "true" if random.random() < 0.5 else "false")

    return {"message": "API running"}

@app.post("/api/message", response_model=MessageResponse)
async def recieve_message(request: MessageRequest):
    return MessageResponse(status="received", message=f"{request.text}")

@app.post("/api/feedback")
async def feedback(body: MessageRequest, request: Request):

    use_rag = request.cookies.get("rag_variant", "true") == "true"
    session_id = request.cookies.get("session_id", "default")

    async def stream():
        context = []

        if use_rag:
            queue = asyncio.Queue()
            task = asyncio.create_task(run_rag_pipeline(body.text, body.feedback_type, queue))

            async for s in _read_queue(queue):
                yield _status_event(s)

            context = await task

        async for chunk in llm.stream_response(body.text, context, body.feedback_type, session_id):
            yield chunk

    return StreamingResponse(stream(), media_type="text/event-stream")

@app.post("/api/analyze/pdf")
async def analyze_pdf(file: UploadFile, request: Request):

    if file.content_type != "application/pdf":
        raise HTTPException(400)

    text = extract_text_from_pdf(await file.read())

    context = await run_rag_pipeline(text, "general")

    if not hasattr(llm, "generate_structured"):
        raise HTTPException(501)

    structured = await llm.generate_structured(
        text[:MAX_LLM_CHARS],
        context,
        "general",
        STRUCTUREDANALYSIS_SCHEMA,
    )

    comments = filter_comments(text, structured.get("comments", []))

    return JSONResponse({
        "report_text": text,
        "summary": structured.get("summary", ""),
        "comments": comments,
    })
