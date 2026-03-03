# AI-baserad återkoppling för akademiskt skrivande

Ett system för att ge studenter återkoppling på akademiska texter med hjälp av open-source språkmodeller.

## 📋 Om projektet!

Ett kandidatprojekt inom kursen TNM094 vid Linköpings universitet. Systemet ger återkoppling på svenska medietekniska kandidatrapporter genom att använda lokalt körda open-source språkmodeller.

### Funktioner

- Ladda upp akademiska texter (.txt, .md, PDF)
- Få återkoppling på språkbruk och struktur
- Visualisering av återkoppling i kontext till texten
- Körs lokalt utan externa API-kostnader

## 🏗️ Systemarkitektur

Systemet består av:
- **Frontend**: Next.js 14 + TypeScript + React
- **Backend**: Python FastAPI REST API
- **Språkmodell**: Mistral-7B via Ollama
- **Embeddingmodell**: Qwen3-embedding via Ollama
- **Vektordatabas**: Pineconde via API

## 🚀 Kom igång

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
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt

# Installera Ollama och ladda ner modell
ollama pull mistral:7B
```

### Kör utvecklingsmiljö

```bash
# Terminal 1: Starta Ollama
ollama serve

# Terminal 2: Starta backend
cd backend
source venv/bin/activate
python app.py

# Terminal 3: Starta frontend
cd frontend
npm run dev
```

Öppna http://localhost:3000 i din webbläsare.

## 📁 Projektstruktur

```
ailin-project/
├── frontend/          # Next.js frontend
│   ├── app/           # Next.js 14 App Router
│   ├── components/    # React komponenter
│   └── package.json
├── backend/           # Python backend
│   ├── app.py
│   ├── requirements.txt
│   └── tests/
├── docs/              # Dokumentation
│   ├── ARCHITECTURE.md
│   └── API.md
└── README.md
```

## 🧪 Testning

```bash
# Backend-tester
cd backend
pytest

# Frontend-tester
cd frontend
npm test
```

## 📚 Dokumentation

- [Systemarkitektur](docs/ARCHITECTURE.md)
- [API-dokumentation](docs/API.md)
- [Snabbstart](docs/QUICKSTART.md)

## 👥 Team

- [Ditt namn]
- [Teammedlem 2]
- [Teammedlem 3]

## 📄 Licens

Detta projekt är utvecklat som en del av kursen TNM094 vid Linköpings universitet.
