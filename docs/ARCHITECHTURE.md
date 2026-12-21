# Systemarkitektur – AI Rapportåterkoppling

## Översikt

Systemet ger AI-genererad återkoppling på studentrapporter. Det består av:

- en frontend i Next.js 14 (TypeScript, React 18)
- en backend i FastAPI (Python, Uvicorn)
- språkmodellen Gemini 2.5 Pro via Google GenAI SDK
- embeddingmodellen `gemini-embedding-001` (3072 dimensioner)
- vektordatabasen Pinecone, som innehåller embeddat kursmaterial

Återkopplingen förstärks med RAG (Retrieval-Augmented Generation): relevanta delar av kursmaterialet hämtas från Pinecone och läggs in i modellens systemprompt.

---

## Arkitekturdiagram (förenklat)

```text
┌──────────────────────────────┐
│     Frontend (Next.js)       │
│  /  (chatt)   /analyze       │
└──────────────┬───────────────┘
               │ HTTP (JSON, multipart) / SSE
               v
┌──────────────────────────────┐
│     FastAPI-backend          │
│     (app.py, API-router)     │
└──────┬─────────────────┬─────┘
       │ 1. RAG          │ 2. Generering
       v                 v
┌──────────────┐   ┌────────────────────┐
│ Embedding-   │   │ LLM-provider       │
│ Service      │   │ (GeminiProvider)   │
│   └ Client   │   │   └ PromptBuilder  │
└──────┬───────┘   └─────────┬──────────┘
       │                     │
       v                     v
┌──────────────┐   ┌────────────────────┐
│ Retrieval-   │   │ Gemini 2.5 Pro     │
│ Service      │   │ (Google)           │
└──────┬───────┘   └────────────────────┘
       v
┌──────────────┐
│ Pinecone     │
└──────────────┘
```

API-routern kör stegen i tur och ordning: först RAG-pipelinen, sedan LLM:en med den hämtade kontexten.

---

## Komponenter

### 1. Frontend (`frontend/`)

Frontend är en Next.js-app med två sidor:

- **`/`** (`app/page.tsx`) är ett chattgränssnitt där användaren skriver text eller laddar upp en PDF och väljer återkopplingstyp i en rullista (`FeedbackTypeDropdown`). Svaret streamas från `/api/feedback` eller `/api/feedback/pdf`.
- **`/analyze`** (`app/analyze/page.tsx`) är analysvyn. Användaren laddar upp en PDF (`UploadPage`), som skickas till `/api/analyze/pdf`. Rapporttexten visas med markerade passager (`ReportView`, `Hightlight`) och kommentarer i popup-rutor (`CommentPopup`). I sidopanelen (`AssistantSidebar`) kan användaren ställa följdfrågor, som skickas till `/api/feedback` med typen `side_bar_chat`.

Backendens adress läses från `NEXT_PUBLIC_API_URL`, med `http://localhost:8000` som standard. Alla anrop skickar cookies (`credentials: "include"`) så att backend kan koppla dem till rätt session. Analysresultatet sparas i `sessionStorage` så att det finns kvar när sidan laddas om.

---

### 2. Backend och API-router (`backend/src/app.py`)

Ansvar:

- ta emot HTTP-anrop och validera dem med Pydantic-modellerna i `message_models.py`
- extrahera text ur PDF:er
- avgöra återkopplingstyp när `auto` väljs (`detect_feedback_type`, med orden i `keywords.json`)
- köra RAG-pipelinen (`run_rag_pipeline`) och sedan LLM:en
- streama svaret till klienten med SSE, eller returnera strukturerad JSON

Endpoints (se [API.md](API.md) för detaljer):

- `GET /` – hälsokontroll, sätter cookien `session_id`
- `POST /api/feedback` – återkoppling på text (SSE)
- `POST /api/feedback/pdf` – återkoppling på PDF (SSE)
- `POST /api/analyze/pdf` – strukturerad analys av PDF (JSON)
- `POST /api/change_model` – byter modell och provider
- `POST /api/message` – testendpoint

**PDF-hantering.** Texten extraheras med PyMuPDF (`fitz`) i läsordning (`sort=True`). Rader som liknar en innehållsförteckning och ensamma sidnummer tas bort. Texten som skickas till LLM:en kortas till `MAX_LLM_CHARS` tecken (standard 50 000).

---

### 3. Embedding Service (`backend/src/embeddings/`)

Ansvar: dela upp text i chunks och omvandla dem till vektorer.

- `Client` (`client.py`) anropar `gemini-embedding-001` asynkront via Google GenAI SDK. `task_type` är `RETRIEVAL_QUERY` för användarens text och `RETRIEVAL_DOCUMENT` när kursmaterial indexeras.
- `EmbeddingService` (`embedding_service.py`) får en `Client` injicerad och erbjuder tre chunkingstrategier:

| Strategi | Hur | Används för |
| -------- | --- | ----------- |
| `recursive` | Delar efter stycken, rader, meningar och ord. Delar kortare än 200 tecken slås ihop. | `general`, `question` |
| `semantic` | Embeddar varje mening och grupperar efterföljande meningar med cosine similarity ≥ 0,75. Minst två meningar per chunk. | `talsprak`, `struktur`, `grammatik`, `side_bar_chat` |
| `fixed` | Ordchunks med fast storlek (100 ord, 10 ords överlapp) | Används inte av API:et, finns kvar för bakåtkompatibilitet |

Embeddings skapas i batchar om 100 och returneras som `Embedding`-objekt (`embedding_model.py`) med text, vektor, modellnamn och chunkindex.

`EmbeddingService` beror direkt på den konkreta klassen `Client`, inte på en abstrakt basklass. Att byta embeddingleverantör kräver därför en ny klient med samma gränssnitt (`embed_batch` och `model_name`).

---

### 4. Retrieval Service (`backend/src/models/retrieval.py`)

Ansvar: kommunikationen med Pinecone.

- Ansluter till indexet `ai-rapportaterkoppling-gemini` och skapar det om det saknas (3072 dimensioner, cosine similarity, serverless på AWS `us-east-1`).
- `retrieve_similar(embedding, top_k=5)` hämtar de mest lika textbitarna med metadata.
- `store_embedding(id, embedding, metadata)` lagrar en embedding, används vid indexering.

Pinecone-klienten är synkron. I `run_rag_pipeline` körs därför en sökning per chunk parallellt i en trådpool (`run_in_executor` och `asyncio.gather`), så att event loopen inte blockeras.

---

### 5. Vektordatabas (Pinecone) och kursmaterial

Indexet innehåller förchunkat kursmaterial från `coursmaterial/` (föreläsningar och rapportmaterial i JSON). Varje post har metadata med fältet `text`, som är det som hämtas som kontext, samt bland annat modellnamn och chunkindex.

Skript för indexering finns i `backend/src/scripts/`:

- `ingest_course_material.py` – läser in kursmaterialet i `coursmaterial/`. Obs: skriptet har fortfarande `MODEL_NAME = "qwen3-embedding:4b"` och måste ändras till `gemini-embedding-001` innan det körs igen.
- `index_rapportmall.py` – indexerar rapportmallen
- `migrate_to_gemini.py` – flyttade data från det gamla indexet `ai-rapportaterkoppling` (Qwen3-embeddings) till det nya Gemini-indexet. Ett nytt index behövdes eftersom vektordimensionen ändrades.

---

### 6. LLM Provider (`backend/src/llm/`)

Ansvar: bygga prompten och generera återkopplingen.

- `BaseLLMProvider` (`base.py`) är en abstrakt basklass med `stream_response()` och `generate_structured()`. Varje provider har en egen `PromptBuilder`.
- `create_provider()` (`__init__.py`) är en fabriksfunktion som skapar rätt provider utifrån namn: `gemini`, `openai` eller `ollama`.
- `GeminiProvider` är den provider som används (`gemini-2.5-pro`).
- `OllamaProvider` och `OpenAIProvider` finns kvar från tidigare versioner men har inte uppdaterats med sessionshantering och strukturerad output, och fungerar därför inte med det nuvarande API:et.

**Prompter.** `PromptBuilder` (`models/prompt_model/base.py`) hämtar systemprompten för vald återkopplingstyp ur `SYSTEM_PROMPTS` (`models/prompt_model/feedback.py`) och lägger till den hämtade kontexten under rubriken `KONTEXT (hämtad via RAG):`. Typerna `general`, `talsprak`, `struktur` och `grammatik` instrueras att svara med JSON enligt kommentarsschemat, medan `question` och `side_bar_chat` svarar med löptext.

**Streaming.** Google GenAI SDK:s strömmande anrop är synkront. `GeminiProvider` kör det därför i en separat tråd (`run_in_executor`) som lägger varje token i en `asyncio.Queue`. Den asynkrona generatorn läser från kön och skickar varje token som en SSE-händelse.

**Strukturerad output.** `generate_structured()` sätter `response_mime_type="application/json"` och ett `response_schema`, så att Gemini returnerar giltig JSON med `summary` och `comments`. Backend filtrerar sedan bort kommentarer vars `passage_text` inte finns ordagrant i rapporten.

**Sessioner.** Varje `session_id` får ett eget chattobjekt hos Gemini, som sparas i minnet. När återkopplingstypen eller schemat ändras skapas ett nytt chattobjekt med en ny systemprompt, men historiken förs över. Det gör att sidopanelens följdfrågor kan referera till den tidigare analysen. Sessionerna försvinner när servern startas om.

**Felhantering.** Vid 503 från Gemini görs upp till tre försök med exponentiell väntetid.

---

## Dataflöde

### Text eller PDF till chatten (`/api/feedback`, `/api/feedback/pdf`)

1. Användaren skickar text eller en PDF från frontend.
2. Vid PDF extraheras och rensas texten.
3. Vid `auto` bestäms återkopplingstypen med nyckelord.
4. Texten delas upp i chunks enligt den strategi som hör till typen och embeddas med `gemini-embedding-001`.
5. För varje chunk hämtas de 5 mest lika textbitarna från Pinecone.
6. Kontexten läggs in i systemprompten och texten skickas till Gemini.
7. Statusmeddelanden och tokens streamas till frontend med SSE.

### Analysvyn (`/api/analyze/pdf`)

1. Användaren laddar upp en PDF på `/analyze`.
2. Texten extraheras och RAG-pipelinen körs med typen `general`.
3. Gemini returnerar strukturerad JSON med en sammanfattning och kommentarer.
4. Kommentarer som inte går att hitta ordagrant i texten filtreras bort.
5. Frontend visar rapporten med markerade passager och kommentarer.
6. Följdfrågor i sidopanelen går till `/api/feedback` med typen `side_bar_chat` i samma session.

---

## Streaming (SSE)

SSE används för att visa modellens svar i realtid, så att användaren slipper vänta på hela svaret. Det är implementerat med FastAPI:s `StreamingResponse` och `Content-Type: text/event-stream`. Varje händelse är ett JSON-objekt: en status (`{"type": "status", ...}`), en token (`{"token": ...}`), ett avslut (`{"done": true}`) eller ett fel (`{"type": "error", ...}`).

SSE valdes framför WebSockets eftersom kommunikationen bara behöver gå från server till klient under ett svar, och SSE fungerar över vanlig HTTP.

---

## Driftsättning

- Frontend är byggd för att driftsättas på Vercel (`vercel.json`).
- Backend körs med Uvicorn på port 8000 och kan exponeras publikt via en tunnel, till exempel Cloudflare Tunnel. Tillåtna ursprung för CORS sätts med `ALLOWED_ORIGINS`.
- API-nycklar (`GEMINI_API_KEY`, `PINECONE_API_KEY`) läses från `backend/.env`.
- GitHub Actions (`.github/workflows/python-app.yml`) kör flake8 och pytest på backend vid push och pull requests mot `main` och `dev`.

---

## Designprinciper

- **Separation of concerns:** embeddings, retrieval, promptbygge och LLM-anrop ligger i separata moduler.
- **Utbytbar LLM:** providers implementerar en gemensam basklass och skapas via en fabriksfunktion. Embeddingklienten saknar motsvarande abstraktion.
- **Asynkron hantering:** synkrona SDK-anrop körs i trådpoolen och Pinecone-sökningar körs parallellt.
- **Pålitliga kommentarer:** strukturerad output och filtrering på exakta passager gör att varje kommentar kan kopplas till texten.
