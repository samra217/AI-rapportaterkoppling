# System Architecture – AI Rapportåterkoppling

## Översikt

Systemet är byggt för att ge AI-genererad återkoppling på studentrapporter genom att kombinera:

- En språkmodell (LLM)
- Embeddings
- En vektordatabas (Pinecone)
- En FastAPI-backend
- En Next.js-frontend

---

## Arkitekturdiagram (förenklad)

```id="x3c2dp"
[Frontend (Next.js)]
        |
        v
[FastAPI Backend]
        |
        +----------------------+
        |                      |
        v                      v
[Embedding Service]     [LLM (Ollama)]
        |
        v
[Vector DB (Pinecone)]
```

---

## Komponenter

### 1. Frontend (Next.js)

- Skickar användarens text till backend
- Tar emot streamad respons (SSE)
- Visar återkoppling i realtid

---

### 2. Backend (FastAPI)

Huvudansvar:

- Hantera HTTP-requests
- Koordinera flödet mellan embeddings, retrieval och LLM
- Streama svar tillbaka till klienten

Viktiga endpoints:

- `POST /api/feedback` – huvudflödet
- `POST /api/message` – test/health endpoint

---

### 3. Embedding Service

Ansvar:

- Omvandlar text till vektorer

Implementation:

- Modell: `qwen3-embedding:4b`
- Chunking:
  - chunk_size: 100
  - overlap: 10

---

### 4. Retrieval Service

Ansvar:

- Söker efter relevant kontext i Pinecone

Flöde:

1. Tar embedding från användarens text
2. Hämtar top-k liknande textbitar
3. Returnerar metadata (text)

---

### 5. Vector Database (Pinecone)

Lagrar:

- Embeddings av kursmaterial
- Metadata (text chunks)

Används för:

- Kontextuell förstärkning av LLM (RAG)

---

### 6. LLM Provider

Ansvar:

- Generera återkoppling

Implementation:

- Provider: Ollama
- Modell: `mistral:7B`
- System prompts: definierade i `prompt_model.py`

Input:

- Användartext
- Kontext från retrieval
- Feedback-typ

Output:

- Streamad text (SSE)

---

## Dataflöde (RAG Pipeline)

1. Användaren skickar text via frontend
2. Backend tar emot request
3. Texten omvandlas till embeddings
4. Embedding används för att hämta relevant kontext från Pinecone
5. Kontext + originaltext skickas till LLM
6. LLM genererar återkoppling
7. Svaret streamas tillbaka till frontend

---

## Streaming (SSE)

- Används för att skicka tillbaka LLM-svar i realtid
- Implementerat via `StreamingResponse`
- Content-Type: `text/event-stream`

Fördelar:

- Snabbare UX
- Mindre väntetid för användaren

---

## Designprinciper

- **Separation of concerns**
  - Embeddings, retrieval och LLM är separata lager

- **Asynkron hantering**
  - Används för bättre prestanda

- **Modularitet**
  - Lätt att byta modell eller vector DB

---

