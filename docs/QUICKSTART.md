# Snabbstart - AILin med Next.js

## Förutsättningar

- [ ] **Node.js 18+**: https://nodejs.org/
- [ ] **Python 3.12+**: https://python.org/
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

### Starta Ollama (håll detta terminalfönster öppet) BEHÖVS EJ PÅ WINDOWS

```bash
ollama serve
```

### Ladda ner Ministral-3(nytt terminalfönster)

```bash
ollama pull mistral:7B
ollama pull ministral-3:14B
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

---

## ✅ Testa!

1. Öppna http://localhost:3000
2. Klistra in testtext
3. Klicka "Få återkoppling"
4. Vänta 5-10 sekunder
5. Se resultatet!

---

## Körande system

Tre terminalfönster:

```
Terminal 1: ollama serve          (Port 11434)
Terminal 2: python app.py         (Port 8000)
Terminal 3: npm run dev           (Port 3000)
```

---

## Vanliga problem

### "Connection refused"

→ Kontrollera att backend körs: `curl http://localhost:8000`

### "Model not found"

→ Kontrollera: `ollama list`
→ Om Ministral-3 saknas: `ollama pull ministral-3:14B`

### Port redan används

**Mac/Linux:**

```bash
lsof -ti:3000 | xargs kill -9  # Frontend
lsof -ti:8000 | xargs kill -9  # Backend
```

---