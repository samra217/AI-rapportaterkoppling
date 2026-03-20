# AI-baserad återkoppling för akademiskt skrivande - Ett kandidatprojekt inom kursen TNM094 vid Linköpings universitet.

Detta är ett system som är skapat för att ge återkoppling på akademiska texter genom användning av en RAG-pipeline. Det ska till en början använda open-source modeller, men systemet är modulärt och kan bytas ut mot en extern API och fortfarande använda samma pipeline.

### Funktioner

- Ladda upp akademiska texter (.txt)
- Få återkoppling på språkbruk och struktur
- Visualisering av återkoppling i kontext till texten

## Systemarkitektur

Systemet består av:

- **Frontend**: Next.js 14 + TypeScript + React
- **Backend**: Python FastAPI REST API
- **Språkmodell**: Mistral-7B via Ollama
- **Embeddingmodell**: Qwen3-embedding via Ollama
- **Vektordatabas**: Pinecone via API

## Kom igång

### Krav

- Node.js 18+
- Python 3.10+
- Ollama installerat
- GPU med minst 6GB VRAM (rekommenderat)

### Installation

```bash
# Klona repot
git clone https://github.com/samra217/AI-rapportaterkoppling.git
cd AI-rapportaterkoppling

# Installera frontend
cd frontend
npm install

# Installera backend
cd ../backend
python -m venv venv
#MacOS
source venv/bin/activate
#Windows
venv\Scripts\activate

pip install -r requirements.txt

# Installera Ollama och ladda ner modell
ollama pull mistral:7B
ollama pull qwen3-embedding:4B
```

### Kör utvecklingsmiljö

```bash
# Terminal 1: Starta Ollama
ollama serve

# Terminal 2: Starta backend
cd backend
#MacOS
source venv/bin/activate
#Windows
venv\Scripts\activate

python app.py

# Terminal 3: Starta frontend
cd frontend
npm run dev
```

Öppna http://localhost:3000 i din webbläsare.

## 📁 Projektstruktur

```
AI-rapportaterkoppling/
├── frontend/
│   ├── app/
│   ├── components/
│   ├── styles/
│   └── package.json
├── backend/
│   ├── requirements.txt
│   ├── tests/
│   ├── src/
│       ├── app.py
│       ├── llm/
│       ├── embeddings/
│       ├── models/
├── docs/              # Dokumentation
│   ├── ARCHITECTURE.md
│   └── API.md
└── README.md
```

## Testning

```bash
# Backend-tester
cd backend
pytest

# Frontend-tester
cd frontend
npm test
```

## Dokumentation

- [Systemarkitektur](docs/ARCHITECTURE.md)
- [API-dokumentation](docs/API.md)
- [Snabbstart](docs/QUICKSTART.md)

## Team

- Samuel Swahn Rasch
- Aya Sinjab
- Jesper Treutiger Milén
- Sofia Lundström

## Licens

Detta projekt är utvecklat som en del av kursen TNM094 vid Linköpings universitet.
