# AI Rapportåterkoppling – API

Backend är ett FastAPI-API (`backend/src/app.py`) som ger AI-genererad återkoppling på akademiska texter. Svaren genereras med Gemini 2.5 Pro och förstärks med kursmaterial som hämtas från Pinecone (RAG).

## Bas-URL

```
http://localhost:8000
```

Frontend läser adressen från miljövariabeln `NEXT_PUBLIC_API_URL` och faller tillbaka på `http://localhost:8000` om den saknas.

## Autentisering och sessioner

API:et kräver ingen autentisering. Sessioner hanteras med cookien `session_id`:

- `GET /` sätter `session_id` (ett UUID, `SameSite=Lax`) om cookien saknas.
- Övriga endpoints läser `session_id` och använder värdet `"default"` om cookien saknas.
- Klienten måste skicka med cookies (`credentials: "include"` i `fetch`) för att konversationshistoriken ska kopplas till rätt session.

Konversationshistoriken sparas i minnet i `GeminiProvider` och försvinner när servern startas om.

## Översikt

| Metod | Sökväg | Svarstyp | Beskrivning |
| ----- | ------ | -------- | ----------- |
| GET | `/` | JSON | Kontrollerar att API:et körs och sätter session-cookie |
| POST | `/api/feedback` | SSE | Återkoppling på text, streamas |
| POST | `/api/feedback/pdf` | SSE | Återkoppling på en uppladdad PDF, streamas |
| POST | `/api/analyze/pdf` | JSON | Strukturerad analys av en PDF med kommentarer kopplade till textpassager |
| POST | `/api/change_model` | JSON | Byter LLM-modell och provider under körning |
| POST | `/api/message` | JSON | Testendpoint som ekar tillbaka ett meddelande |

FastAPI genererar även interaktiv dokumentation på `/docs` (Swagger UI) och `/redoc`.

---

## Återkopplingstyper (`feedback_type`)

| Värde | Beskrivning | Svarsformat från modellen | Chunkingstrategi |
| ----- | ----------- | ------------------------- | ---------------- |
| `general` | Generell återkoppling (standard) | JSON enligt kommentarsschemat | recursive |
| `talsprak` | Talspråk till skriftspråk | JSON enligt kommentarsschemat | semantic |
| `struktur` | Struktur och röd tråd | JSON enligt kommentarsschemat | semantic |
| `grammatik` | Grammatik och formalia | JSON enligt kommentarsschemat | semantic |
| `question` | Fritt svar på en fråga | Löptext | recursive |
| `side_bar_chat` | Följdfrågor i sidopanelen på `/analyze` | Löptext | semantic |
| `auto` | Typen avgörs automatiskt, se nedan | Beror på vald typ | Beror på vald typ |

Systemprompterna finns i `backend/src/models/prompt_model/feedback.py`.

`auto` stöds bara av `/api/feedback`. Typen väljs då av `detect_feedback_type()` utifrån orden i `backend/src/keywords.json`:

1. `question` om texten slutar med `?`, börjar med ett frågeord eller har färre än 15 ord.
2. `talsprak` om texten innehåller talspråksord.
3. `grammatik` om texten innehåller grammatikrelaterade ord.
4. `struktur` om texten innehåller strukturrelaterade ord.
5. Annars `general`.

Ett okänt värde ger ett `KeyError` i `PromptBuilder`. Eftersom felet uppstår först när strömmen redan har startat får klienten inget 4xx-svar, utan strömmen avbryts.

---

## SSE-format

`/api/feedback` och `/api/feedback/pdf` svarar med `Content-Type: text/event-stream`. Varje händelse är en rad `data: <JSON>` följd av en tom rad. Följande händelser förekommer:

```text
data: {"type": "status", "message": "Förbereder embedding..."}

data: {"token": "Texten "}

data: {"token": "har en tydlig..."}

data: {"done": true}
```

| Händelse | Betydelse |
| -------- | --------- |
| `{"type": "status", "message": ...}` | Statusuppdatering under RAG-steget eller vid omförsök |
| `{"token": ...}` | En bit av modellens svar |
| `{"done": true}` | Svaret är komplett |
| `{"type": "error", "message": ...}` | Gemini-API:et är inte tillgängligt |

Statusmeddelandena kommer i ordningen `Analyserar typ av input...` (endast vid `auto`), `Förbereder embedding...`, `Söker efter relevant kursinformation...`, `Förbereder återkoppling...` och `Genererar svar...`.

Om Gemini svarar med 503 görs upp till tre försök med exponentiell väntetid (1 s, 2 s). Varje omförsök meddelas med en statushändelse.

---

## Endpoints

### GET /

Kontrollerar att API:et körs och sätter cookien `session_id` om den saknas.

**Svar**

```json
{
  "message": "API running"
}
```

---

### POST /api/feedback

Tar emot text och streamar återkoppling via SSE. Flödet är:

1. Om `feedback_type` är `auto` bestäms typen med `detect_feedback_type()`.
2. Texten delas upp i chunks och embeddas med `gemini-embedding-001`.
3. För varje chunk hämtas de 5 mest lika textbitarna från Pinecone.
4. Den hämtade kontexten läggs in i systemprompten och texten skickas till Gemini.
5. Svaret streamas tillbaka token för token.

RAG är alltid aktiverat.

**Request body** (`application/json`)

```json
{
  "text": "Din rapporttext här",
  "feedback_type": "general"
}
```

| Fält | Typ | Krav |
| ---- | --- | ---- |
| `text` | string | Obligatoriskt. Får inte vara tomt och högst 50 000 tecken. Inledande och avslutande blanktecken tas bort. |
| `feedback_type` | string | Valfritt, standard `general`. Se [Återkopplingstyper](#återkopplingstyper-feedback_type). |

**Svar:** SSE-ström, se [SSE-format](#sse-format).

**Exempel**

```javascript
const response = await fetch(`${API_URL}/api/feedback`, {
  method: "POST",
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify({ text: "Min rapporttext...", feedback_type: "auto" }),
  credentials: "include",
});

const reader = response.body.getReader();
const decoder = new TextDecoder();

while (true) {
  const { done, value } = await reader.read();
  if (done) break;

  for (const line of decoder.decode(value, { stream: true }).split("\n")) {
    if (!line.startsWith("data: ")) continue;
    const data = JSON.parse(line.slice(6));
    if (data.type === "status") console.log("Status:", data.message);
    if (data.token) console.log(data.token);
    if (data.done) break;
  }
}
```

---

### POST /api/feedback/pdf

Tar emot en PDF, extraherar texten med PyMuPDF och streamar återkoppling via SSE på samma sätt som `/api/feedback`.

Innehållsförteckningsrader (rader med fyra eller fler punkter i rad) och ensamma sidnummer rensas bort. RAG-sökningen körs på hela den extraherade texten, medan texten som skickas till LLM:en kortas till `MAX_LLM_CHARS` tecken (standard 50 000).

**Request body** (`multipart/form-data`)

| Fält | Typ | Krav |
| ---- | --- | ---- |
| `file` | fil | Obligatoriskt. Måste ha content-type `application/pdf`. |
| `feedback_type` | string | Valfritt, standard `general`. `auto` stöds inte här. |

**Svar:** SSE-ström, se [SSE-format](#sse-format).

**Fel**

| Kod | Orsak |
| --- | ----- |
| 400 | `Filen måste vara en PDF.` |
| 400 | `Kunde inte extrahera text från PDF:en.` |

**Exempel**

```javascript
const formData = new FormData();
formData.append("file", file);
formData.append("feedback_type", "general");

const response = await fetch(`${API_URL}/api/feedback/pdf`, {
  method: "POST",
  body: formData, // sätt inte Content-Type själv
  credentials: "include",
});
```

---

### POST /api/analyze/pdf

Används av analysvyn (`/analyze`). Endpointen extraherar texten ur en PDF, kör RAG-pipelinen med typen `general` och ber Gemini om ett strukturerat JSON-svar (`response_mime_type: application/json` med ett `response_schema`). Svaret streamas inte.

Kommentarer vars `passage_text` inte finns ordagrant i rapporttexten filtreras bort, så att varje kommentar som returneras går att markera i texten.

**Request body** (`multipart/form-data`)

| Fält | Typ | Krav |
| ---- | --- | ---- |
| `file` | fil | Obligatoriskt. Måste ha content-type `application/pdf`. |

**Svar** (`application/json`)

```json
{
  "report_text": "Hela den extraherade rapporttexten...",
  "summary": "Rapporten har en tydlig struktur men...",
  "comments": [
    {
      "id": "c1",
      "passage_text": "Vi kommer att kolla på",
      "prefix": "I detta kapitel ",
      "suffix": " hur systemet",
      "title": "Talspråkligt uttryck",
      "description": "Uttrycket är informellt. Använd en mer formell formulering.",
      "suggested_rewrite": "Kapitlet behandlar",
      "section": "Språk"
    }
  ]
}
```

| Fält | Beskrivning |
| ---- | ----------- |
| `report_text` | Den rensade text som extraherades ur PDF:en |
| `summary` | Sammanfattning av återkopplingen |
| `comments[].id` | Id i formatet `c1`, `c2`, ... |
| `comments[].passage_text` | Ordagrant utdrag ur `report_text` (högst 80 tecken, utan radbrytningar) |
| `comments[].prefix` / `suffix` | Upp till 40 tecken före och efter passagen, för att hitta rätt förekomst |
| `comments[].title` | Kort rubrik |
| `comments[].description` | Förklaring och förbättringsråd |
| `comments[].suggested_rewrite` | Förslag på omformulering, eller tom sträng |
| `comments[].section` | Avsnitt eller kategori, t.ex. `Inledning` eller `Språk` |

Analysen sparas i användarens session. Följdfrågor i sidopanelen skickas därefter till `/api/feedback` med `feedback_type: "side_bar_chat"`, så att modellen kan referera till den tidigare återkopplingen.

**Fel**

| Kod | Orsak |
| --- | ----- |
| 400 | `Filen måste vara en PDF.` |
| 400 | `Kunde inte extrahera text från PDF:en.` |
| 500 | `LLM structured output hade fel format.` |
| 500 | Modellens svar gick inte att tolka som JSON |
| 501 | Den aktiva providern saknar `generate_structured` (gäller allt utom Gemini) |

---

### POST /api/change_model

Byter LLM-modell och provider för hela servern. Bytet gäller alla användare tills servern startas om, och befintliga sessioner försvinner eftersom en ny provider skapas.

**Request body** (`application/json`)

```json
{
  "model_name": "gemini-2.5-flash",
  "provider_name": "gemini"
}
```

| Fält | Typ | Krav |
| ---- | --- | ---- |
| `model_name` | string | Obligatoriskt, får inte vara tomt |
| `provider_name` | string | Valfritt, standard `gemini`. Tillåtna värden: `gemini`, `openai`, `ollama` |

**Svar**

```json
{
  "status": "model_changed",
  "message": "LLM-modell ändrad till: gemini-2.5-flash"
}
```

En okänd provider ger ett `ValueError` som FastAPI returnerar som 500.

> **Begränsning:** `OllamaProvider` och `OpenAIProvider` tar inte emot parametern `session_id` i `stream_response()` och saknar `generate_structured()`. Efter ett byte till någon av dem misslyckas därför `/api/feedback` och `/api/feedback/pdf`, och `/api/analyze/pdf` svarar 501. I praktiken fungerar bara byten mellan Gemini-modeller.

---

### POST /api/message

Testendpoint som tar emot ett meddelande och returnerar en bekräftelse.

**Request body** (`application/json`)

```json
{
  "text": "Hej API!"
}
```

**Svar**

```json
{
  "status": "received",
  "message": "Message recieved: Hej API!"
}
```

---

## Datamodeller

Modellerna är definierade med Pydantic i `backend/src/message_models.py`.

### MessageRequest

```json
{
  "text": "string (1–50 000 tecken)",
  "feedback_type": "string (valfri, standard \"general\")"
}
```

### ModelChangeRequest

```json
{
  "model_name": "string",
  "provider_name": "string (valfri, standard \"gemini\")"
}
```

### MessageResponse

```json
{
  "status": "string",
  "message": "string"
}
```

### AnalyzeResponse och Comment

Se svaret från [`POST /api/analyze/pdf`](#post-apianalyzepdf). Samma struktur finns i frontend i `frontend/components/analyze/types.ts`.

---

## CORS

Tillåtna ursprung läses från miljövariabeln `ALLOWED_ORIGINS` (kommaseparerad lista). Standardvärdet är:

```
http://localhost:3000
```

Credentials är tillåtna, liksom alla metoder och headers.

## Miljövariabler

| Variabel | Används till | Standard |
| -------- | ------------ | -------- |
| `GEMINI_API_KEY` | LLM och embeddings (obligatorisk) | – |
| `PINECONE_API_KEY` | Vektordatabasen (obligatorisk) | – |
| `ALLOWED_ORIGINS` | CORS | `http://localhost:3000` |
| `MAX_LLM_CHARS` | Max antal tecken som skickas till LLM:en för PDF:er | `50000` |
| `OPENAI_API_KEY` | Endast om providern byts till `openai` | – |

Variablerna läses från `backend/.env`.

## Felhantering

| Kod | Betydelse |
| --- | --------- |
| 400 | Felaktig fil, eller ingen text kunde extraheras ur PDF:en |
| 422 | Valideringsfel i request body, t.ex. tom text eller saknat fält |
| 500 | Internt fel, t.ex. okänd provider eller ogiltigt svar från modellen |
| 501 | Den aktiva providern stöder inte strukturerad analys |

Fel som uppstår efter att en SSE-ström har startat kan inte returneras som statuskod. Strömmen avbryts då, eller så skickas en händelse med `"type": "error"`.
