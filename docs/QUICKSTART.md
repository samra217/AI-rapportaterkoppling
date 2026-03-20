# Snabbstart

## Förutsättningar

- [ ] **Next.js 14+**: https://nextjs.org/
- [ ] **Python 3.12-**: https://python.org/
- [ ] **Ollama**: https://ollama.com/
- [ ] **Git**: https://git-scm.com/

---

## Steg 1: Klona projektet

```bash
git clone https://github.com/samra217/AI-rapportaterkoppling.git
cd AI-rapportaterkoppling
```

---

## Steg 2: Installera Ollama och Mistral

### Installera Ollama

**macOS:**

```bash
brew install ollama
```

**Linux:**

```bash
curl -fsSL https://ollama.com/install.sh | sh
```

**Windows:**
Ladda ner installer från https://ollama.com/download

### Starta Ollama (håll detta terminalfönster öppet) WINDOWS SERVAR AUTOMATISKT, INGET KOMMANDO BEHÖVS

```bash
ollama serve
```

### Ladda ner ollamamodeller(nytt terminalfönster)

```bash
ollama pull mistral:7B
ollama pull qwen3-embedding:4B
```

---

## Steg 3: Backend (Python)

```bash
cd backend

# Skapa virtual environment
python3.12 -m venv venv

# Aktivera
# Mac/Linux:
source venv/bin/activate
# Windows:
venv\Scripts\activate

# Installera
pip install --upgrade pip
pip install -r requirements.txt

# Starta
python app.py
```

Backend körs på **http://localhost:8000**

---

## Steg 4: Frontend (Next.js)

Nytt terminalfönster:

```bash
cd frontend

# Installera dependencies
npm install

# Starta dev server
npm run dev
```

Frontend körs på **http://localhost:3000**

## Körande system

Tre terminalfönster:

```
Terminal 1: ollama serve          (Port 11434)
Terminal 2: python app.py         (Port 8000)
Terminal 3: npm run dev           (Port 3000)
```

---
