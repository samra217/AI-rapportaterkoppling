# AI-baserad återkoppling för akademiskt skrivande - Ett kandidatprojekt inom kursen TNM094 vid Linköpings universitet.

Detta är ett system som ger återkoppling på akademiska texter med hjälp av en RAG-pipeline. Relevant kursmaterial hämtas från en vektordatabas och skickas tillsammans med texten till en språkmodell. Systemet är modulärt, så språkmodellen kan bytas ut och fortfarande använda samma pipeline.

### Funktioner

- Ladda upp en rapport som PDF eller skriva in text direkt
- Få återkoppling på språkbruk, struktur, grammatik och talspråk, eller ställa frågor
- Visualisering av återkoppling i kontext till texten, med kommentarer kopplade till markerade passager
- Ställa följdfrågor om återkopplingen i en sidopanel

## Systemarkitektur

Systemet består av:

- **Frontend**: Next.js 14 + TypeScript + React
- **Backend**: Python FastAPI med streaming via Server-Sent Events (SSE)
- **Språkmodell**: Gemini 2.5 Pro
- **Embeddingmodell**: gemini-embedding-001
- **Vektordatabas**: Pinecone via API

Mer information finns i [Systemarkitektur](docs/ARCHITECHTURE.md) och [API-dokumentation](docs/API.md).

## Kom igång

### Krav

- Node.js 18+
- Python 3.10+
- API-nycklar till Gemini och Pinecone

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
```

Skapa filen `backend/.env` med API-nycklarna:

```
GEMINI_API_KEY=din-gemini-nyckel
PINECONE_API_KEY=din-pinecone-nyckel
```

### Kör utvecklingsmiljö

```bash
# Terminal 1: Starta backend
cd backend
#MacOS
source venv/bin/activate
#Windows
venv\Scripts\activate

cd src
python app.py

# Terminal 2: Starta frontend
cd frontend
npm run dev
```

Öppna http://localhost:3000 i din webbläsare. Analysvyn med uppladdning av PDF finns på http://localhost:3000/analyze.

## Testning

```bash
# Backend-tester (kräver API-nycklarna i backend/.env)
cd backend
pytest
```

## Dokumentation 
- [AI-Rapportåterkoppling](docs/AI-rapportåterkoppling.pdf)
- [System-Arkitektur](docs/ARCHITECHTURE.md)
- [API-dokumentation](docs/API.md)

## Team

- Samuel Swahn Rasch
- Aya Sinjab
- Jesper Treutiger Milén
- Sofia Lundström

## Licens

Detta projekt är utvecklat som en del av kursen TNM094 vid Linköpings universitet.
