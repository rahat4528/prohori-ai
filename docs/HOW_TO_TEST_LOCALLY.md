# Prohori AI ("প্রহরী") — Step-by-Step Local Testing Guide for Any Clean PC

This guide explains how anyone (teammate, judge, or evaluator) can clone, run, and test the entire Prohori AI cybersecurity platform locally on another computer from scratch. No prior setup knowledge is assumed.

---

## 📋 Prerequisites Checklist

Before you begin, make sure the following 3 free tools are installed on your computer:

1. **Git**: [https://git-scm.com/downloads](https://git-scm.com/downloads)
   - Verify in terminal: `git --version`
2. **Python** (version **3.11, 3.12, or 3.13**; Python 3.14+ and <3.11 are unsupported): [https://www.python.org/downloads/](https://www.python.org/downloads/)
   - **Crucial for Windows**: Ensure **"Add python.exe to PATH"** is checked during installation from python.org. Do not use the Microsoft Store stub (if `python` opens the Store, turn off `python.exe`/`python3.exe` under **Settings -> Apps -> Advanced app settings -> App execution aliases**).
   - Verify in terminal: `python --version` (or `py -3.13 --version`)
3. **Node.js 22 LTS (`>=22.12`) or `20.19+`** (the console uses Vite 8, which requires `^20.19.0 || >=22.12.0` — Node 18, 21, and 22.0–22.11 will fail): [https://nodejs.org/](https://nodejs.org/)
   - Verify in terminal: `node --version` and `npm --version`

> 💡 **Windows Path Tip**: Clone to a short local path like `C:\prohori-ai` (no spaces, not inside OneDrive/Desktop/Documents sync folders). If copying the project folder from another PC, delete any old `.venv/` and `web/node_modules/` first so the launcher creates clean local environments.

---

## ⚡ Fastest Fresh-Clone Setup (Recommended — Copy-Paste Only)

If you are on **Windows**, you do **not** need to create `.venv`, run `pip`, or run `npm` manually — `.\start_all.bat` does everything automatically:

```powershell
# Standard fresh clone (first time only — skip if C:\prohori-ai already exists):
cd C:\
git clone https://github.com/rahat4528/prohori-ai.git
cd C:\prohori-ai
.\start_all.bat
```

*(Slow Wi-Fi? Download only the ~1.6 MB app files instead of the ~85 MiB full repo:)*
```powershell
cd C:\
git clone --depth 1 --filter=blob:none --sparse https://github.com/rahat4528/prohori-ai.git
cd C:\prohori-ai
git sparse-checkout set api analyst knowledge sensors web scripts infra
.\start_all.bat
```

When <http://127.0.0.1:3000> opens:
- Click **Operator Sign-In**, press **`Ctrl+V`** (Windows auto-copies `PROHORI_API_KEY` to your clipboard), and click **Sign In**. *(Backup: run `notepad .env` inside `C:\prohori-ai` and copy everything after `PROHORI_API_KEY=`.)*
- **Not asked for a key?** Your browser keeps an **8-hour `HttpOnly` session cookie** (`prohori_session`) while the Event API stays running. Sign out or open an Incognito window to test the login popup again.
- **Already cloned before?** Run `cd C:\prohori-ai`, `.\run.ps1 -Stop`, `git pull`, then `.\start_all.bat`.

*(Linux / macOS: clone and run `./start.sh` — it generates `.env` and prints a masked key hint.)*

---

## 🛠️ Manual Step-by-Step Setup (Optional — skip if you used `start_all.bat` above)

## 🚀 Step 1: Clone the GitHub Repository *(skip if already on your device)*

If the repo is **already on your device**, skip `git clone` — just `cd` into the folder and run `git pull`. Otherwise, open your terminal (PowerShell, Command Prompt, or Terminal on Mac/Linux) and navigate to the directory where you want to keep the project:

```bash
# First time only (skip if already cloned on your device):
git clone https://github.com/rahat4528/prohori-ai.git
cd prohori-ai
```

*(Note: If the repository is private, make sure your GitHub account has been granted collaborator access, or use your personal access token).*

---

## 🐍 Step 2: Set Up the Python Virtual Environment

Create an isolated Python environment so dependencies don't conflict with system packages:

### On Windows (PowerShell or Command Prompt):
```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

### On macOS / Linux:
```bash
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install --upgrade pip
pip install -r requirements.txt
```

*(This installs FastAPI, Uvicorn, SQLAlchemy, SQLite/PostgreSQL drivers, and curated MITRE/CVE/CWE knowledge modules. For running `pytest`/`ruff`/`mypy`, also install `-r requirements-dev.txt`. Takes ~1–2 minutes).*

---

## ⚙️ Step 3: Environment Configuration (`.env`) — Do NOT Copy `.env.example`

> ⚠️ **Placeholder trap:** Do **not** run `copy .env.example .env` / `cp .env.example .env`. `.env.example` contains placeholder values (`PROHORI_API_KEY=CHANGE_ME_GENERATE_RANDOM_KEY`) that cause the API and Discovery sensor to fail closed on startup.

Instead, simply run `.\start_all.bat` (Windows) or `./start.sh` (Linux/macOS) in Step 5 — the launcher automatically generates `.env` with a strong random key (or heals a placeholder `.env` unless `DEMO_MODE=true`). After launching on Windows, press **`Ctrl+V`** (auto-copied to clipboard) or copy `PROHORI_API_KEY=` from `.env` into **Operator Sign-In** at `http://127.0.0.1:3000`.

> **Zero Cloud Keys Required**: The default configuration runs 100% locally in **Sovereign Mode** using our built-in Deterministic Offline RAG engine. You do NOT need any cloud LLM API keys to test.

---

## 💻 Step 4: Install Web Console Dependencies

Install the locked frontend packages directly from the project root:

```powershell
npm --prefix web ci
```

*(Takes ~15–30 seconds. You do not need to `cd web`, avoiding directory navigation issues).*

---

## 🎬 Step 5: Start the Full Stack

You can launch the entire platform either with the one-click launcher or manually terminal-by-terminal.

### Option A: Automated One-Click Launcher (Windows Primary — PowerShell 5.1)
In the project root folder (`C:\prohori-ai`), run:
```powershell
.\start_all.bat
```
*(Or double-click `start_all.bat` directly in Windows File Explorer; on Linux/macOS run `./start.sh`.)*

> 🌟 **What this does automatically:** Checks Python (`3.11–3.13`) and Node (`^20.19` or `>=22.12`), generates/heals `.env`, provisions `.venv`, installs pip and `npm ci` packages, verifies all 5 ports are free, binds **all 5 services** to `127.0.0.1` by default (use `.\run.ps1 -Lan` on trusted Wi-Fi networks only), waits for all 5 `/healthz` checks to turn green, prints a masked key hint, and opens `http://127.0.0.1:3000`! Stop anytime with `.\run.ps1 -Stop`.

*(Alternatively in PowerShell: `powershell -ExecutionPolicy Bypass -File .\run.ps1`)*

---

### Option B: Manual Startup (Windows / macOS / Linux — 5 Services)

> 💡 **Notice**: Each terminal stays in the `prohori-ai` root directory (`C:\prohori-ai`). Export `PROHORI_API_KEY` from `.env` in each backend terminal before launching Uvicorn.

Open **5** separate terminal windows:

- **Terminal 1: Event API & AI SOC Analyst Core (Port 8000)**
  ```powershell
  # Windows PowerShell:
  $env:PROHORI_API_KEY = (Get-Content .env | Where-Object { $_ -match '^PROHORI_API_KEY=' }) -replace '^PROHORI_API_KEY=', ''
  $env:PYTHONPATH="api;."
  .\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload

  # macOS / Linux:
  set -a; source .env; set +a
  export PYTHONPATH="api:."
  .venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
  ```

- **Terminal 2: Deception Honeypot Sensor (Port 8081)**
  ```powershell
  # Windows PowerShell:
  $env:PROHORI_API_KEY = (Get-Content .env | Where-Object { $_ -match '^PROHORI_API_KEY=' }) -replace '^PROHORI_API_KEY=', ''
  $env:PYTHONPATH="api;."
  $env:EVENT_API_URL="http://127.0.0.1:8000"
  .\.venv\Scripts\python.exe -m uvicorn sensors.deception.main:app --host 127.0.0.1 --port 8081 --reload

  # macOS / Linux:
  set -a; source .env; set +a
  export PYTHONPATH="api:."
  export EVENT_API_URL="http://127.0.0.1:8000"
  .venv/bin/python -m uvicorn sensors.deception.main:app --host 127.0.0.1 --port 8081 --reload
  ```

- **Terminal 3: API Abuse Guard & Rate Limiter (Port 8082)**
  ```powershell
  # Windows PowerShell:
  $env:PROHORI_API_KEY = (Get-Content .env | Where-Object { $_ -match '^PROHORI_API_KEY=' }) -replace '^PROHORI_API_KEY=', ''
  $env:PYTHONPATH="api;."
  $env:UPSTREAM_URL="http://127.0.0.1:8000"
  $env:EVENT_API_URL="http://127.0.0.1:8000"
  .\.venv\Scripts\python.exe -m uvicorn sensors.ratelimiter.main:app --host 127.0.0.1 --port 8082 --reload

  # macOS / Linux:
  set -a; source .env; set +a
  export PYTHONPATH="api:."
  export UPSTREAM_URL="http://127.0.0.1:8000"
  export EVENT_API_URL="http://127.0.0.1:8000"
  .venv/bin/python -m uvicorn sensors.ratelimiter.main:app --host 127.0.0.1 --port 8082 --reload
  ```

- **Terminal 4: Asset Discovery Sensor (Port 8083)**
  ```powershell
  # Windows PowerShell:
  $env:PROHORI_API_KEY = (Get-Content .env | Where-Object { $_ -match '^PROHORI_API_KEY=' }) -replace '^PROHORI_API_KEY=', ''
  $env:PYTHONPATH="api;."
  $env:EVENT_API_URL="http://127.0.0.1:8000"
  .\.venv\Scripts\python.exe -m uvicorn sensors.discovery.main:app --host 127.0.0.1 --port 8083 --reload

  # macOS / Linux:
  set -a; source .env; set +a
  export PYTHONPATH="api:."
  export EVENT_API_URL="http://127.0.0.1:8000"
  .venv/bin/python -m uvicorn sensors.discovery.main:app --host 127.0.0.1 --port 8083 --reload
  ```

- **Terminal 5: React Operator Console (Port 3000)**
  ```powershell
  npm --prefix web run dev -- --host 127.0.0.1 --port 3000
  ```

### Option C: Docker Compose Alternative
From the repository root, always pass `--env-file .env`:
```bash
docker compose -f infra/docker-compose.yml --env-file .env up --build
```

---

## 🌐 Step 6: Verify Access & Sign In

Open Google Chrome or any modern browser and visit:

| Service | URL | Expected Response |
|---|---|---|
| **Operator Console** | [http://127.0.0.1:3000](http://127.0.0.1:3000) | Prohori AI console renders in Navy `#14213D` and Cream `#F4EDE0`; click **Operator Sign-In** and paste `PROHORI_API_KEY` from `.env` |
| **API Health Check** | [http://127.0.0.1:8000/healthz](http://127.0.0.1:8000/healthz) | `{"status": "healthy", "database": "connected"}` |
| **Interactive API Sandbox** | [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs) | Interactive Swagger UI |
| **Deception Trap** | [http://127.0.0.1:8081](http://127.0.0.1:8081) | Simulated decoy login interface |
| **API Abuse Guard** | [http://127.0.0.1:8082/guard/status](http://127.0.0.1:8082/guard/status) | Active sliding-window rate limiter status |
| **Asset Discovery Sensor** | [http://127.0.0.1:8083/healthz](http://127.0.0.1:8083/healthz) | Healthy discovery sensor status (`/scan` requires API key) |

---

## 🎯 Step 7: Run the Full Live Demonstration Walkthrough

Perform the complete 6-stage operational test in your browser at [http://127.0.0.1:3000](http://127.0.0.1:3000) after signing in:

1. **Trigger Simulated Attack**:
   - Click the **"Run demo"** button in the header (or press keyboard shortcut `Shift + D`).
2. **Observe Real-Time Ingestion**:
   - Simulated attacks appear in the Alert Feed tagged clearly as `DEMO` (using RFC 5737 / TEST-NET simulation IPs such as `198.51.100.23` or `198.51.100.189`).
3. **Review AI Threat Analysis**:
   - Click an alert. The right panel immediately loads severity, originating IP, telemetry volume, and **grounded citations** (e.g. `[T1110.001]` / `[T1190]`, `[CWE-307]`).
   - Click **"বাংলা"** in the header to read the native Bengali translation.
4. **Interact with the AI SOC Analyst Chatbot**:
   - Scroll to **"Ask AI Analyst About This Threat"** and click **"🛡️ Firewall commands"** or **"👤 Insider or external?"**.
5. **Approve Defensive Countermeasure (Human-in-the-Loop)**:
   - Click **"Approve Defense Countermeasure"** to enforce the IP block on the rate limiter (or see honest enforcement status) and write to the hash-chained audit log.
6. **Inspect the Hash-Chained Audit Trail & Handover Report**:
   - Press `Shift + A` (or click **More -> Audit Log**) to inspect entries and verify hash-chain integrity, or open the **Handover Report** (`EN` / `বাংলা`).

---

## 🧪 Step 8: Run Automated Verification Tests

Install dev dependencies once (`.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt`), then run:

```powershell
# 1. Run Complete Backend & Sensor Pytest Suite (110+ tests) + Frontend Vitest Smoke Tests (6 tests)
.\.venv\Scripts\python.exe -m pytest -v
npm --prefix web test

# 2. Static Checks & Strict 90/10 Palette Compliance
.\.venv\Scripts\python.exe -m ruff check .
.\.venv\Scripts\python.exe -m mypy .
.\.venv\Scripts\python.exe scripts\check_palette.py

# 3. Verify Frontend Lint & Production Build
npm --prefix web run lint
npm --prefix web run build
```

**Verified Benchmark**:
- Pytest: **110+ PASSED** · Vitest: **6 PASSED**
- Ruff & Mypy: **Clean (0 issues)**
- Palette Compliance: **100% Compliant**
- Frontend Build: **Clean Vite build (0 TypeScript errors)**

---

## 🛠️ Step 9: Common Troubleshooting & Quick Fixes

### 1. "Port 8000 (or 3000) is already in use"
If an old process is lingering on a port:
- **Windows (PowerShell)**:
  ```powershell
  Get-NetTCPConnection -LocalPort 8000 | ForEach-Object { Stop-Process -Id $_.OwningProcess -Force }
  Get-NetTCPConnection -LocalPort 3000 | ForEach-Object { Stop-Process -Id $_.OwningProcess -Force }
  ```
- **macOS / Linux**:
  ```bash
  kill -9 $(lsof -t -i:8000)
  kill -9 $(lsof -t -i:3000)
  ```

### 2. "Running scripts is disabled on this system" (Windows PowerShell ExecutionPolicy)
Run PowerShell as Administrator or bypass for current process:
```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

### 3. "ModuleNotFoundError: No module named 'sensors'" or "'app'"
This error occurs when you run `python -m uvicorn ...` from your default user folder (e.g. `C:\Users\<YourName>>`) instead of inside the project repository!
- **Fix**:
  ```powershell
  cd prohori-ai
  .\.venv\Scripts\Activate.ps1
  $env:PYTHONPATH="api;."
  ```
  Or simply use `start_all.bat` which handles directory paths and PYTHONPATH automatically.

### 4. Browser Cache or Stale Session
If the browser shows an old layout, press `Ctrl + F5` (or `Cmd + Shift + R`) to force a hard refresh.

