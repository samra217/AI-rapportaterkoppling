# AI Rapportåterkoppling API

## Base URL

```
http://localhost:8000
```

---

## Authentication

Ingen autentisering krävs just nu.

---

## Endpoints

### GET /

Kontrollerar att API:et körs.

#### Request

```
GET /
```

#### Response

```json
{
  "message": "API running"
}
```

---

### POST /api/feedback

Genererar AI-baserad återkoppling på en text genom att:

1. Skapa embeddings av texten
2. Hämta relevant kontext från Pinecone
3. Skicka allt till en LLM (Mistral via Ollama)
4. Streama tillbaka svaret (SSE)

#### Request Body

```json
{
  "text": "Din rapporttext här",
  "feedback_type": "grammar | structure | general"
}
```

#### Response

- **Content-Type:** `text/event-stream`
- Streamad text (SSE)

#### Example (JavaScript - frontend)

```javascript
const response = await fetch("http://localhost:8000/api/feedback", {
  method: "POST",
  headers: {
    "Content-Type": "application/json",
  },
  body: JSON.stringify({
    text: "Min rapporttext...",
    feedback_type: "general",
  }),
});

const reader = response.body.getReader();
```

---

### POST /api/change_model

Endpoint för att byta model i backend,
Provider har standard "gemini"

#### Request Body

```json
{
  "model_name": "gemini-2.5-flash",
  "provider": "gemini"
}
```

#### Response

```json
  {
  "status"="model_changed",
  "message"= "LLM-modell ändrad till: {new_model_name}"
  }
```

#### Example (JavaScript - frontend)

```javascript
const response = await fetch("http://localhost:8000/api/change_model", {
  method: "POST",
  headers: {
    "Content-Type": "application/json",
  },
  body: JSON.stringify({
    model_name: "gemini-2.5-flash",
    provider: "gemini",
  }),
});

const reader = response.body.getReader();
```

---

### POST /api/message

Tar emot ett meddelande och returnerar en bekräftelse.

#### Request Body

```json
{
  "text": "Hej API!"
}
```

#### Response

```json
{
  "status": "received",
  "message": "Message recieved: Hej API!"
}
```

---

## Data Models

### MessageRequest

```json
{
  "text": "string",
  "feedback_type": "string (optional)"
}
```

### MessageResponse

```json
{
  "status": "string",
  "message": "string"
}
```

### ModelChangeRequest

```json
{
  "model_name": "string",
  "provider": optional["string"]
}
```

---

## CORS

API:et tillåter requests från:

```
http://localhost:3000
```

---

## Felhantering

| Code | Meaning               |
| ---- | --------------------- |
| 400  | Bad Request           |
| 500  | Internal Server Error |

---
