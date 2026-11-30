# Git & GitHub Installation Guide — Prohori AI ("প্রহরী")

*(Step-by-step instructions assuming zero prior setup. Covers Windows, macOS, Linux, and Docker.)*

---

## Step 1: Install Prerequisites & Verify Git

1. **Git (`2.40+`):** Download from [https://git-scm.com/downloads](https://git-scm.com/downloads)
   ```powershell
   git --version
   # Verified on this machine: git version 2.55.0.windows.3
   ```
2. **Python (`3.11`, `3.12`, or `3.13`):** Download from [https://www.python.org/downloads/](https://www.python.org/downloads/) *(Windows: check **"Add python.exe to PATH"**)*
   ```powershell
   python --version
   ```
3. **Node.js (`18+` / `20+` / `22+` LTS) & npm:** Download from [https://nodejs.org/](https://nodejs.org/)
   ```powershell
   node --version
   npm --version
   ```

---

## Step 2: Clone Prohori AI from GitHub

```powershell
# Default production branch (main):
git clone https://github.com/rahat4528/prohori-ai.git
cd prohori-ai

# Or latest hardened branch (with updated docs/SECURITY.md + Scania subproject):
# git clone -b scania-aps-prediction https://github.com/rahat4528/prohori-ai.git
# cd prohori-ai
```

---

## Step 3: Create Local Environment Config (`.env`)

```powershell
# Windows:
copy .env.example .env

# macOS / Linux:
cp .env.example .env
```

*(Default `.env` runs 100% locally in offline Sovereign RAG mode with SQLite fallback — zero cloud API keys needed!)*

---

## Step 4: Install Backend (`.venv`) & Frontend (`web/node_modules`) Dependencies

**Windows (PowerShell):**
```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
npm --prefix web install
```

**macOS / Linux (`bash` / `zsh`):**
```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
npm --prefix web install
```

---

## Step 5: Launch & Verify Everything

### Option A: One-Click Launcher (Windows)
```powershell
.\start_all.bat
# Or in PowerShell: powershell -ExecutionPolicy Bypass -File .\run.ps1
```
Opens **[http://localhost:3000](http://localhost:3000)** (Console), **`:8000`** (API/Docs), **`:8081`** (Honeypot), **`:8082`** (Abuse Guard), and **`:8083`** (Discovery Scanner).

### Option B: Manual Terminals (Windows / macOS / Linux)
- **API (`:8000`):** `$env:PYTHONPATH="api;."; .\.venv\Scripts\python.exe -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload`
- **Deception (`:8081`):** `$env:PYTHONPATH="api;."; .\.venv\Scripts\python.exe -m uvicorn sensors.deception.main:app --host 0.0.0.0 --port 8081 --reload`
- **Abuse Guard (`:8082`):** `$env:PYTHONPATH="api;."; $env:UPSTREAM_URL="http://127.0.0.1:8000"; $env:EVENT_API_URL="http://127.0.0.1:8000"; .\.venv\Scripts\python.exe -m uvicorn sensors.ratelimiter.main:app --host 0.0.0.0 --port 8082 --reload`
- **Discovery (`:8083`):** `$env:PYTHONPATH="api;."; $env:EVENT_API_URL="http://127.0.0.1:8000"; .\.venv\Scripts\python.exe -m uvicorn sensors.discovery.main:app --host 0.0.0.0 --port 8083 --reload`
- **Frontend (`:3000`):** `npm --prefix web run dev`

### Option C: Docker Compose (6 Containers + PostgreSQL/pgvector)
```bash
docker compose -f infra/docker-compose.yml up --build -d
```

### Verification Commands (Verified: 63/63 Tests Pass, 0 Errors)
```powershell
.\.venv\Scripts\python.exe -m pytest -v
.\.venv\Scripts\python.exe -m ruff check .
.\.venv\Scripts\python.exe -m mypy .
.\.venv\Scripts\python.exe scripts\check_palette.py
npm --prefix web run lint
npm --prefix web run build
```
