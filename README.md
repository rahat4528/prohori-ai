# Prohori AI ("প্রহরী") — Self-Hostable, Bilingual AI SOC Analyst

**Built by Team Orionids · International AI Builders Congress 2026 · Track: InfraSphere AI &rarr; SecureAI**

[![Live Console](https://img.shields.io/badge/Live%20Demo-prohori--ai.vercel.app-FF6258?style=for-the-badge&logo=vercel&logoColor=14213D)](https://prohori-ai.vercel.app)
[![Render Blueprint](https://img.shields.io/badge/Render%20Blueprint-exs--dbrh0kec6qcc73dstli0-14213D?style=for-the-badge&logo=render&logoColor=F4EDE0)](https://dashboard.render.com/blueprints/exs-dbrh0kec6qcc73dstli0)
[![Design System](https://img.shields.io/badge/90%2F10%20Palette-Strict%20Navy%2FCream%2FCoral-14213D?style=for-the-badge&logoColor=FF6258)](#6-strict-9010-color-discipline--design-system)
[![Tests Passing](https://img.shields.io/badge/tests-pytest%20%2B%20vitest-14213D?style=for-the-badge&logo=pytest&logoColor=46E3B7)](#8-testing-verification--code-quality)
[![Data Sovereignty](https://img.shields.io/badge/Data%20Sovereignty-100%25%20On--Prem%20Air--Gapped-14213D?style=for-the-badge&logo=shield&logoColor=F4EDE0)](#3-key-technical-differentiators--innovations)
[![Bilingual Parity](https://img.shields.io/badge/Languages-English%20%7C%20বাংলা-14213D?style=for-the-badge)](#3-key-technical-differentiators--innovations)

> **Prohori (প্রহরী = sentinel / guardian)** is an autonomous, self-hostable, bilingual (Bangla + English) AI SOC analyst built to protect institutions that cannot afford a dedicated 24/7 security operations center.
> Three lightweight defensive lab sensors feed a unified event ingestion bus, where an **AI SOC Analyst core** autonomously triages telemetry, correlates attack campaigns, and explains threats in plain English and native Bengali (বাংলা).
> In default sovereign mode (Ollama / Llama 3.2 or deterministic offline RAG), all telemetry remains 100% on-premises — ensuring sensitive infrastructure security logs **never leave the organization**.

---

## ⚡ Try It Right Now (60-Second Interactive Guided Tour)

You can experience the complete Prohori AI detection, triage, and mitigation workflow immediately in your browser — **zero installation, zero terminal commands, zero setup required**:

👉 **[Launch Live Operator Console (prohori-ai.vercel.app)](https://prohori-ai.vercel.app)**

```
 ┌────────────────────────────────────────────────────────────────────────────────────────┐
 │                              60-SECOND EVALUATION WORKFLOW                             │
 ├────────────────────────────────────────────────────────────────────────────────────────┤
 │ 1. Ingest Attacks  👉 Click "Run demo" in the top header. Watch live threats stream in.│
 │ 2. Inspect Triage  👉 Click "Brute Force Suspected (198.51.100.189)" in the alert list. │
 │ 3. Ask AI Analyst  👉 Click the "Firewall commands" chip inside the threat chat panel. │
 │ 4. Verify Commands 👉 See instant iptables/nftables firewall rules generated for the IP│
 │ 5. Approve Defense 👉 Click "Approve Defense Countermeasure" (Human-in-the-Loop gate). │
 │ 6. Regional Parity 👉 Click "বাংলা" in the header to view the full interface in Bengali│
 │ 7. Audit Trail     👉 Click "..." in header → "Audit Log" to verify the hash-chained log. │
 └────────────────────────────────────────────────────────────────────────────────────────┘
```

![Prohori AI Operator Console (English)](docs/screenshots/after_palette/dashboard_1920x1080_en.png)

---

## 🚀 Fresh GitHub Clone — Simple Copy-Paste Guide (New PC)

Install these 3 tools once: **Python 3.12 or 3.13** from [python.org](https://www.python.org/downloads/) (tick **"Add python.exe to PATH"**), **Node.js 22 LTS (`>=22.12`)** from [nodejs.org](https://nodejs.org/), and **Git** from [git-scm.com](https://git-scm.com/). Then open **PowerShell** and paste **one** block:

**1. Standard fresh clone (Windows PowerShell):**
```powershell
cd C:\
git clone https://github.com/rahat4528/prohori-ai.git
cd C:\prohori-ai
.\start_all.bat
```

**Fast clone if Wi-Fi is slow (~1.6 MB app files only instead of ~85 MiB full repo):**
```powershell
cd C:\
git clone --depth 1 --filter=blob:none --sparse https://github.com/rahat4528/prohori-ai.git
cd C:\prohori-ai
git sparse-checkout set api analyst knowledge sensors web scripts infra
.\start_all.bat
```

*(Linux / macOS: `git clone https://github.com/rahat4528/prohori-ai.git && cd prohori-ai && ./start.sh`)*

**2. Sign in when the browser opens `http://127.0.0.1:3000`:**
- Do **not** copy `.env.example` — `.\start_all.bat` creates `.env` with a fresh random `PROHORI_API_KEY` automatically, installs Python & web packages, starts all 5 services, and **auto-copies the key to your Windows clipboard**.
- Click **Operator Sign-In**, press **`Ctrl+V`**, and click **Sign In**. *(If you ever need the key again: run `notepad .env` inside `C:\prohori-ai` and copy the text after `PROHORI_API_KEY=`.)*
- **Not asked for a key?** If you already signed in with the same `PROHORI_API_KEY`, your browser keeps an **8-hour `HttpOnly` session cookie** (`prohori_session`, derived from that key so it even survives API restarts). Click **Sign Out** (or open Incognito / rotate `PROHORI_API_KEY`) to see the sign-in dialog again.

**3. Already cloned on this PC? (Skip `git clone`):**
```powershell
cd C:\prohori-ai
.\run.ps1 -Stop
git pull
.\start_all.bat
```

---

## 🧭 Master Documentation & Repository Index

Everything about Prohori AI — from clean PC setup to deep engineering architecture, deployment topology, and pitch materials — is comprehensively documented:

| Document / Asset | Description | Direct Link |
|---|---|---|
| **Complete Engineering Manual** | **All-in-one manual: Project details, history, setup, testing & deployment** | [`docs/COMPLETE_DOCUMENTATION.md`](docs/COMPLETE_DOCUMENTATION.md) |
| **How to Test Locally (Clean PC)** | **Step-by-step beginner guide to clone, run, and test on any clean computer** | [`docs/HOW_TO_TEST_LOCALLY.md`](docs/HOW_TO_TEST_LOCALLY.md) |
| **Development Log & Engineering History** | **Complete chronological record of all implementation phases, fixes, and decisions** | [`docs/DEVELOPMENT_LOG.md`](docs/DEVELOPMENT_LOG.md) |
| **Deployment & Cloud Hosting Guide** | Render Blueprint (`exs-dbrh0kec6qcc73dstli0`), Vercel, and Docker setup | [`docs/DEPLOYMENT.md`](docs/DEPLOYMENT.md) |
| **Strict 90/10 Design System & Palette** | Mathematical Navy/Cream/Coral tokens, WCAG AAA ratios, and automated linters | [`docs/DESIGN_SYSTEM.md`](docs/DESIGN_SYSTEM.md) |
| **Project Summary & Master Report** | Complete technical report, benchmark results, and system reproducibility | [`docs/PROJECT_SUMMARY.md`](docs/PROJECT_SUMMARY.md) |
| **Judge Q&A Defense Guide** | Grounded technical answers to the 8 toughest hackathon judge questions | [`docs/JUDGE_QA.md`](docs/JUDGE_QA.md) |
| **Bengali Parity & Translation Review** | Native Bengali terminology audit, security glossaries, and UI strings | [`docs/BANGLA_REVIEW.md`](docs/BANGLA_REVIEW.md) |
| **Pitch Deck (Markdown Presentation)** | Official 8-slide presentation deck calibrated to measured live demo timings | [`docs/PITCH_DECK.md`](docs/PITCH_DECK.md) |
| **Pitch Deck (PowerPoint PPTX)** | 16:9 widescreen presentation deck with embedded high-contrast QR code | [`docs/Prohori_AI_Pitch_Deck.pptx`](docs/Prohori_AI_Pitch_Deck.pptx) |
| **Demo Video & Pitch Script** | 3-minute pitch script (90% AI core focus) + 75s backup recording protocol | [`docs/DEMO_VIDEO_SCRIPT.md`](docs/DEMO_VIDEO_SCRIPT.md) |
| **Start Here (10-Minute Checklist)** | 4-step actionable checklist to finalize team submission and review | [`docs/START_HERE.md`](docs/START_HERE.md) |
| **LinkedIn & Social Media Draft** | Ready-to-publish announcement, community retrospectives, and media checklist | [`docs/LINKEDIN_POST.md`](docs/LINKEDIN_POST.md) |
| **26 Dec Pitch Deck (PowerPoint PPTX)** | 12-slide, 3-minute, 5-member presentation deck in 90/10 Prohori theme | [`Last-09/Prohori_AI_26Dec_Pitch_Deck.pptx`](Last-09/Prohori_AI_26Dec_Pitch_Deck.pptx) |
| **Complete Boxed Engineering Report (PDF)** | 15-page report covering architecture, DB, APIs, tools, all audit fixes & open risks | [`Last-09/Prohori_AI_Complete_Report_Boxed.pdf`](Last-09/Prohori_AI_Complete_Report_Boxed.pdf) |
| **3-Minute 5-Member Stage Script** | Word-for-word timed presentation script matching every team member's confirmed role | [`Last-09/Three_Minute_5_Member_Script.md`](Last-09/Three_Minute_5_Member_Script.md) |
| **Repository QR Code** | High-contrast QR code for instant mobile deck-to-repo access | [`docs/assets/repo_qr_code.png`](docs/assets/repo_qr_code.png) |

---

## 1. The Problem & Why Prohori AI Matters

Modern organizations face relentless cyberattacks, but conventional defense solutions fail emerging-economy institutions:

```
  ┌─────────────────────────────────┐       ┌─────────────────────────────────┐
  │  THE ENTERPRISE REALITY ($$$)   │  vs   │  THE PROHORI AI REALITY (FREE)  │
  ├─────────────────────────────────┤       ├─────────────────────────────────┤
  │ • Typical Commercial SIEM: high annual fees│       │ • 100% Free & Open Source       │
  │ • Requires dedicated 24/7 team  │       │ • Autonomous AI Analyst built-in│
  │ • Mandatory US/EU cloud upload  │       │ • 100% On-Premises Air-Gapped   │
  │ • Cryptic English-only alerts   │       │ • Bilingual English & বাংলা     │
  │ • High false-positive fatigue   │       │ • MITRE-grounded with HITL gate │
  └─────────────────────────────────┘       └─────────────────────────────────┘
```

1. **The Cost Barrier**: Regional hospitals, commercial bank branches, academic universities, and RMG manufacturing plants cannot budget \$100,000+ annually for enterprise SIEM subscriptions or maintain full-time Tier-1/Tier-2 SOC analysts.
2. **The Data Sovereignty Wall**: Strict national regulations and compliance mandates prohibit streaming internal authentication logs, network telemetry, and employee credentials to external multi-tenant cloud APIs.
3. **The Language & Skill Gap**: Most security tooling presents complex, English-only regex logs. Night-shift IT staff in Bangladesh and regional hubs need intuitive, plain-language threat narratives in both English and native Bengali (বাংলা) to make urgent, accurate containment decisions.

**Prohori AI solves all three**: It is free, self-hostable on standard commodity hardware, runs 100% air-gapped without internet, and explains complex cyber threats in clear, accessible language.

---

## 2. End-to-End System Architecture

```
                    ┌──────────────── DEFENSIVE LAB SENSORS ────────────────┐
                    │                                                       │
             Asset Discovery       Deception Sensor       API Abuse Guard   │
             (allowlisted scan)    (simulated honeypot)   (rate limiter)    │
             [Port 8083]           [Port 8081]            [Port 8082]       │
                    │                     │                      │          │
                    └──────────┬──────────┴───────────┬──────────┘          │
                               ▼                      ▼                     │
                      ┌─────────────────────────────────────────┐           │
                      │       EVENT INGESTION BUS (FastAPI)     │ ◄── abuse │
                      │       • Strict unified event schema     │     guard │
                      │       • PII & Credential scrubbing      │           │
                      │       • Deduplication & rate control    │           │
                      └────────────────────┬────────────────────┘           │
                                           ▼                                 │
                               Postgres / SQLite Database                 │
                               (Events + ATT&CK / CVE Store)                │
                               (Curated 31-Doc Token KB)             │
                                           │                                 │
                      ┌────────────────────▼────────────────────┐           │
                      │        AI SOC ANALYST (Core Engine)     │           │
                      │   • Dual-Engine: RAG (<50ms) + Neural   │           │
                      │   • Correlation Agent (Kill Chain)      │           │
                      │   • Grounded RAG (MITRE ATT&CK / CVE)   │           │
                      │   • Bilingual Narrator (English & বাংলা)│           │
                      │   • Threat Chatbot (Firewall Gen)       │           │
                      │   • Human-in-the-Loop Countermeasures   │           │
                      │   • 100% On-Premises Data Sovereignty   │           │
                      └────────────────────┬────────────────────┘           │
                                           ▼                                 │
                         WebSocket /stream │ HTTP REST                      │
                                           ▼                                 │
                             OPERATOR CONSOLE (React 19 + Vite)             │
                             • Strict 90/10 Palette (Navy/Cream/Coral)      │
                             • 2-column layout (5-second comprehension)     │
                             • Live alert stream with severity badges       │
                             • Grounded intelligence panel (EN / বাংলা)     │
                             • Interactive Threat Chatbot with chips        │
                             • One-click HITL "Approve Defense" action      │
                             • Append-only hash-chained audit trail drawer  │
```

---

## 3. Key Technical Differentiators & Innovations

### 1. Dual-Engine Triage Architecture (Speed + Depth)
- **Fast Deterministic RAG (Sub-50ms)**: Provides instant severity scoring, MITRE ATT&CK technique mapping (`T1110.001`, `T1499.002`, `T1595.002`), and immediate defensive recommendations in **32.03 ms median latency**. Ingestion is never blocked.
- **Deep Neural Reasoning (Background LLM)**: Powered by local Ollama (`llama3.2`) on standard CPU, generating rich multi-paragraph incident analyses and remediation protocols without cloud dependency.
- **Optional Cloud Acceleration**: Supports Google Gemini (`gemini-1.5-flash`) and Groq (`llama-3.3-70b-versatile`) when sovereignty mode is toggled off for high-throughput cloud environments.

### 2. National Data Sovereignty & Zero Cloud Egress
- In default **Bangladesh On-Premises Sovereign Mode**, zero bytes leave the local host (`127.0.0.1`).
- All MITRE ATT&CK STIX documents, CVE records, keyword retrieval (31 curated KB documents; `pgvector` semantic embeddings are planned roadmap), and local LLM reasoning run 100% air-gapped on the local machine.
- Mandatory PII scrubbing scrubs passwords, API keys, JWT bearer tokens, and employee emails *before* logs reach any model or database.

### 3. Native Bilingual Bengali (বাংলা) & English Parity
- Rather than superficial machine translation, Prohori AI features a dedicated bilingual security narrator trained on standardized cybersecurity terminology.
- Instantly switch between English and native Bengali (`বাংলা`) with a single click. Every incident explanation, threat context, and remediation step is natively articulated in both languages.

![Prohori AI Operator Console (Bengali)](docs/screenshots/after_palette/dashboard_1920x1080_bn.png)

### 4. Interactive Threat Chatbot & Firewall Generation
- The built-in **"Ask AI Analyst"** interface enables operators to query alerts in natural language.
- Context-aware intent parsing recognizes operator queries and generates actionable firewall commands:
  - **"Firewall commands"**: Immediately outputs production-ready `iptables -A INPUT -s <IP> -j DROP` and `nft add rule ip filter input ip saddr <IP> drop` rules.
  - **"Primary vector?"**: Explains the exact entry point (e.g., simulated admin honeypot login or brute force rate limit trip).
  - **"Insider or external?"**: Automatically performs RFC 1918 private IP range verification (`10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16`) to classify whether the attack originated inside or outside the organization.

### 5. Human-in-the-Loop (HITL) Containment Gate & Audit Trail
- AI never autonomously blocks network traffic without human oversight.
- The **"Approve Defense Countermeasure"** button acts as a formal gatekeeper:
  1. Operator reviews AI recommendation and verified MITRE citations.
  2. Clicking "Approve" adds the attacker IP to the active API Abuse Guard denylist and simulates perimeter firewall enforcement.
  3. The decision, model version, timestamp, and justification are committed to an **append-only, SHA-256 hash-chained audit trail** (`audit_logs` table, verifiable via `GET /audit/verify`). Note: the authenticated principal is derived from the verified `X-API-Key`/session cookie; any optional client `X-Operator-Id` header is treated as an advisory label only, not identity.

### 6. Trio of Defensive Lab Sensors
- **Deception Honeypot (Port 8081)**: Lightweight decoy web service exposing fake login (`/auth/login`) and sensitive paths (`/.env`, `/wp-login.php`). Captures attacker reconnaissance without executing arbitrary code or touching host files.
- **API Abuse Guard (Port 8082)**: High-performance reverse proxy implementing sliding token-bucket rate limiting (warn &rarr; temp block &rarr; extended block) returning HTTP 429, plus a rate-limited `/stream` WebSocket proxy and persistent disk spool with background flush.
- **Asset Discovery Sensor (Port 8083)**: Network reconnaissance sensor that checks local infrastructure for unpatched CVEs, strictly enforcing target CIDR allowlists with HTTP 403.

---

## 4. Repository Directory & Architecture Map

This codebase is structured with clear separation of concerns across microservices, AI core, defensive sensors, and frontend console:

```
prohori-ai/
├── api/                             # Central Event Ingestion Bus & REST API (FastAPI)
│   ├── app/
│   │   ├── main.py                  # API entrypoint, routes, CORS, WebSocket /stream & discovery
│   │   ├── database.py              # Async SQLAlchemy engine (SQLite dev fallback, PostgreSQL in production)
│   │   ├── models.py                # Database schemas (events, incidents, audit_logs, knowledge)
│   │   └── scrubber.py              # PII and credential redaction engine (passwords, tokens, keys)
│   └── tests/                       # Pytest test suite for API endpoints and event ingestion
│
├── analyst/                         # AI SOC Analyst Core Intelligence Engine
│   ├── core/
│   │   ├── triage.py                # Dual-engine triage agent (deterministic RAG + neural LLM)
│   │   ├── correlator.py            # Kill-chain correlation agent aggregating events into incidents
│   │   ├── rag.py                   # Grounded retrieval-augmented generation over STIX & CVEs
│   │   └── narrator.py              # Bilingual narrator generating English and native Bengali text
│   ├── llm/
│   │   ├── provider.py              # Unified LLM interface (Ollama, Gemini, Groq, deterministic)
│   │   ├── ollama_client.py         # Local Ollama client (Llama 3.2 on CPU, 60m weight pinning)
│   │   └── cloud_clients.py         # Google Gemini & Groq cloud API adapters
│   └── tests/                       # Unit tests for triage, correlation, and bilingual narration
│
├── sensors/                         # Lightweight Defensive Lab Sensors
│   ├── deception/                   # Simulated Honeypot Web Service (Port 8081)
│   │   ├── main.py                  # Decoy endpoints (/auth/login, /.env) trapping recon probes
│   │   └── tests/                   # Tests verifying decoy containment and telemetry dispatch
│   ├── ratelimiter/                 # API Abuse Guard Reverse Proxy (Port 8082)
│   │   ├── main.py                  # Token-bucket sliding-window rate limiter & active IP denylist
│   │   └── tests/                   # Tests verifying progressive HTTP 429 rate limiting
│   └── discovery/                   # Network Reconnaissance & Port Scanner (Port 8083)
│       ├── main.py                  # Asset discovery sensor strictly guarded by target allowlist
│       └── tests/                   # Tests verifying HTTP 403 on non-allowlisted scanning
│
├── web/                             # Operator Web Console (React 19 + TypeScript + Vite)
│   ├── src/
│   │   ├── App.tsx                  # Main console coordinator, state management & API polling
│   │   ├── App.css / index.css      # Strict 90/10 CSS custom property tokens and typography
│   │   ├── components/
│   │   │   ├── Header.tsx           # Navigation, language switch (EN/BN), demo trigger, "..." menu
│   │   │   ├── AlertList.tsx        # Real-time incoming threat feed with severity badges
│   │   │   ├── SelectedAlertPanel.tsx # Threat narrative, MITRE badges, recommended defense & HITL gate
│   │   │   ├── AuditLogDrawer.tsx   # Append-only hash-chained audit trail inspection drawer
│   │   │   └── PitchDeckModal.tsx   # Built-in 8-slide pitch presentation modal
│   │   └── utils/
│   │       ├── alertUtils.ts        # Threat parsing and severity badge formatting
│   │       └── analystFallback.ts   # Client-side offline RAG engine for zero-network resilience
│   └── package.json                 # Web console dependencies
│
├── knowledge/                       # Cybersecurity Threat Intelligence Knowledge Base
│   ├── data/curated_kb.py           # Pre-seeded 31 MITRE ATT&CK, NVD CVE, and CWE documents
│   └── retriever.py                 # Deterministic token-overlap retriever & citation grounding filter
│
├── docs/                            # Comprehensive Project Documentation & Presentation Materials
│   ├── HOW_TO_TEST_LOCALLY.md       # Step-by-step local testing guide for clean computers
│   ├── DEVELOPMENT_LOG.md           # Exhaustive chronological engineering record of all sessions
│   ├── DEPLOYMENT.md                # Hosting topology, Render blueprint, endpoints, and env vars
│   ├── DESIGN_SYSTEM.md             # Strict 90/10 design system, WCAG AAA contrast, and token specs
│   ├── PROJECT_SUMMARY.md           # Master project report and technical summary
│   ├── JUDGE_QA.md                  # Grounded answers to the 8 toughest hackathon judge questions
│   ├── BANGLA_REVIEW.md             # Bengali cybersecurity terminology review and glossaries
│   ├── PITCH_DECK.md                # Official 8-slide presentation deck calibrated to demo timings
│   ├── Prohori_AI_Pitch_Deck.pptx   # 16:9 widescreen presentation deck with embedded QR code
│   └── screenshots/                 # Multi-resolution verified screenshots (before and after)
│
├── infra/                           # Infrastructure-as-Code & Container Orchestration
│   └── docker-compose.yml           # Production multi-container spec (Postgres db, API, Sensors, Web)
│
├── run.ps1                          # Canonical Windows launcher (loopback bind, random key gen, PID tracking)
├── start_all.bat                    # Windows wrapper calling run.ps1
├── start.sh                         # Cross-platform Linux / macOS launcher
├── infra/ci.github-actions.yml      # GitHub Actions CI workflow template (copy to .github/workflows/ci.yml with workflow scope)
└── requirements.txt                 # Production Python dependencies (dev tools in requirements-dev.txt)
```

---

## 5. Setup & Local Deployment Guide

> 💡 **Testing on a fresh or unfamiliar computer?** Follow our comprehensive, beginner-friendly guide:  
> 👉 [**Step-by-Step Clean PC Testing Guide (`docs/HOW_TO_TEST_LOCALLY.md`)**](docs/HOW_TO_TEST_LOCALLY.md)

### 🪟 Windows Quick Path (Primary — PowerShell 5.1, Exact Click/Type Sequence)

Windows 10/11 with the built-in PowerShell 5.1 is the primary, best-tested path. Follow these steps in order; Linux/macOS notes are secondary and appear under each launch method.

**1. Install the three tools (once):**
   - **Python 3.12 or 3.13** from [python.org/downloads](https://www.python.org/downloads/): run the installer and **tick "Add python.exe to PATH"** on the first screen before clicking Install. Do not use the Microsoft Store version.
   - **Node.js 22 LTS (`>=22.12`)** from [nodejs.org](https://nodejs.org/): run the `.msi` installer with default options (Vite 8 requires Node `^20.19.0 || >=22.12.0` — Node 18, 21, and 22.0–22.11 will fail).
   - **Git for Windows** from [git-scm.com](https://git-scm.com/): default options are fine.
   - Close and reopen PowerShell, then verify all three:
     ```powershell
     python --version   # expect Python 3.12.x or 3.13.x (3.11-3.13 supported)
     node --version     # expect v22.12+ (or ^20.19)
     git --version
     ```
   - ⚠️ **Microsoft Store stub trap:** if `python --version` opens the Microsoft Store (or prints nothing), Python is not properly installed/on PATH. Fix: install Python 3.12/3.13 from python.org with the PATH box ticked, then go to **Settings -> Apps -> Advanced app settings -> App execution aliases** and switch **off** `python.exe` and `python3.exe`. Reopen PowerShell and re-verify (`py --version` should also work via the Python launcher).

**2. Clone to a short path (if already on your device, skip `git clone` — just `cd C:\prohori-ai` and run `git pull`):**
   ```powershell
   # First time only (skip if C:\prohori-ai is already on your device):
   cd C:\
   git clone https://github.com/rahat4528/prohori-ai.git
   cd C:\prohori-ai
   ```
   *(Already cloned before? Run `cd C:\prohori-ai` then `git pull` instead of cloning again.)*
   Use a short local path like `C:\prohori-ai`. Do **not** clone into OneDrive, Desktop, or Documents (sync/antivirus locking can break `.venv` and `node_modules`), and avoid folders with spaces in the name. If you copy the folder from another PC, delete any old `.venv` and `web\node_modules` first so the launcher rebuilds them cleanly. Every command below assumes your prompt shows `C:\prohori-ai>`.

**3. Do NOT copy `.env.example`:**
   Skip any `copy .env.example .env` step from older guides — its placeholder secrets either stop the stack from starting or leave it protected by a known placeholder. The launcher creates `.env` with a fresh random `PROHORI_API_KEY` automatically (or replaces placeholder/empty keys unless `DEMO_MODE=true`).

**4. Launch:**
   ```powershell
   .\start_all.bat
   ```
   (The `.\` prefix is required in PowerShell; double-clicking `start_all.bat` in File Explorer also works.) First run takes a few minutes: it creates `.env` + `.venv`, installs Python and frontend dependencies, checks ports, starts **all 5 services** bound to `127.0.0.1`, verifies health endpoints, and opens the browser. Stop everything cleanly later with `.\run.ps1 -Stop` (or `.\start_all.bat -Stop`).
   - **Execution policy:** `start_all.bat` bypasses PowerShell's script policy per process. If you run `run.ps1` directly and see *"running scripts is disabled on this system"*, use:
     ```powershell
     powershell -ExecutionPolicy Bypass -File .\run.ps1
     ```
   - **Windows Firewall prompt:** loopback mode (`127.0.0.1`) needs no inbound LAN access. If you explicitly opt into LAN mode (`.\run.ps1 -Lan` on trusted networks only), allow **Private networks** (leave Public unticked).

**5. Sign in:**
   The browser opens <http://127.0.0.1:3000>. On Windows, `start_all.bat` **auto-copies `PROHORI_API_KEY` to your clipboard** — click **Operator Sign-In**, press **`Ctrl+V`**, and click **Sign In**. *(Backup: run `notepad .env` in `C:\prohori-ai` and copy everything after `PROHORI_API_KEY=`.)* If the browser was already signed in with the same key, it keeps an **8-hour `HttpOnly` session cookie** (which persists across API restarts while `PROHORI_API_KEY` is unchanged) until you click **Sign Out** or open Incognito. Live telemetry stays locked until signed in — that is expected fail-closed behavior. Never commit `.env` or share the key. (Launchers start Uvicorn with `--no-proxy-headers` by default so loopback `X-Forwarded-For` headers cannot spoof source IPs.)

**6. Ports (all loopback `127.0.0.1` by default):**

   | Port | Service | URL |
   |---|---|---|
   | 3000 | Operator Console | <http://127.0.0.1:3000> |
   | 8000 | Event API & AI SOC Core | <http://127.0.0.1:8000/docs> |
   | 8081 | Deception Honeypot | <http://127.0.0.1:8081> |
   | 8082 | API Abuse Guard | <http://127.0.0.1:8082/guard/status> |
   | 8083 | Asset Discovery Sensor | <http://127.0.0.1:8083/healthz> |

---

### 🚀 Universal 1-Click Launch (Runs from ANY folder in PowerShell)

If you just want to run everything with a single copy-paste, run this in PowerShell:

```powershell
if (Test-Path ".git") { git pull } elseif (Test-Path "prohori-ai\.git") { cd prohori-ai; git pull } else { git clone https://github.com/rahat4528/prohori-ai.git; cd prohori-ai }; .\start_all.bat
```

> 💡 **What this line does automatically:**
> - Detects whether you are already inside `prohori-ai`, in the parent directory (`<your-home-folder>`), or starting on a clean computer.
> - Automatically clones or pulls the latest code.
> - Enters the project root folder and executes `start_all.bat` seamlessly (requires Python 3.11–3.13 and Node.js 22 LTS `>=22.12` or `^20.19`; first run creates `.env` with a random key and auto-copies it to your clipboard — press **`Ctrl+V`** in **Operator Sign-In**).

---

### 1. System Requirements

#### Supported Operating Systems
- **Windows**: Windows 10 or Windows 11 (64-bit) — PowerShell 5.1+, Windows Terminal, or Command Prompt (CMD).
- **macOS**: macOS 12 (Monterey), 13 (Ventura), 14 (Sonoma), 15 (Sequoia) — Apple Silicon (M1/M2/M3/M4) or Intel.
- **Linux**: Ubuntu 20.04+, Debian 11+, Fedora, Arch Linux, or any modern systemd/kernel 5.4+ distribution.

#### Minimum vs. Recommended Hardware Requirements

| Component | Minimum Specification (Standard / Deterministic Mode) | Recommended Specification (Local Ollama / Llama 3.2 LLM) |
|---|---|---|
| **Processor (CPU)** | 2 Cores (Intel Core i3 / AMD Ryzen 3 or equivalent) | 4+ Cores (Intel Core i5/i7 / AMD Ryzen 5/7 / Apple M-series) |
| **Memory (RAM)** | 4 GB RAM | 8 GB – 16 GB RAM |
| **Disk Storage** | 2 GB free disk space (code, node_modules, and .venv) | 10 GB free disk space (to store local 3B LLM model weights) |
| **Network** | Air-gapped capable (Internet required only for initial clone & pip/npm install) | Air-gapped capable |
| **Display** | 1280 × 720 minimum resolution | 1920 × 1080 Full HD (optimized for high-density SOC view) |

#### Required Software, Tools & Runtimes (All Free & Open Source)
Before installing, verify these 3 tools in your terminal:
1. **Git**: Distributed version control.  
   *Verify*: `git --version` (e.g. `git version 2.40+`)
2. **Python 3.11–3.13** (on Windows install **3.12 or 3.13** from python.org; Python 3.14+ and <3.11 are unsupported): Python runtime for AI Core and microservice sensors.  
   *Verify*: `python --version`  
   *(⚠️ Windows: you MUST tick **"Add python.exe to PATH"** in the python.org installer, and avoid the Microsoft Store stub — if `python` opens the Store, turn off the `python.exe`/`python3.exe` App execution aliases in Settings).*
3. **Node.js 22 LTS (`>=22.12`) or `^20.19` & npm** (the React 19 console uses Vite 8, which rejects Node 18, 21, and 22.0–22.11): JavaScript runtime for the Operator Console.  
   *Verify*: `node --version` and `npm --version`
4. **Modern Web Browser**: Google Chrome, Microsoft Edge, Brave, Firefox, or Safari (no browser extensions required).

---

### 2. Installation Steps (Numbered Step-by-Step)

Follow these clear steps to install Prohori AI from scratch:

#### Step 1: Verify Prerequisites
Open your terminal (PowerShell, Command Prompt, or bash) and run:
```powershell
git --version
python --version
node --version
npm --version
```
*If any tool is missing, install it from [git-scm.com](https://git-scm.com/), [python.org](https://www.python.org/), or [nodejs.org](https://nodejs.org/).*

#### Step 2: Clone the Repository *(if already on your device, skip `git clone` and run `git pull`)*
On Windows, clone to a short local path with no spaces (not OneDrive, Desktop, or Documents):
```powershell
# First time only (skip if already on your device):
cd C:\
git clone https://github.com/rahat4528/prohori-ai.git
cd C:\prohori-ai
```
*(Linux/macOS: `git clone https://github.com/rahat4528/prohori-ai.git && cd prohori-ai` in a path without spaces).*
*(Already cloned before? Skip `git clone`, run `cd C:\prohori-ai` and `git pull`, then continue to Step 3.)*

#### Step 3: Enter the Project Root Directory
Navigate into the project folder:
```powershell
cd C:\prohori-ai   # or cd prohori-ai
```
> ⚠️ **CRITICAL NOTE**: You **MUST** run all subsequent commands from inside the `prohori-ai` folder! If your terminal prompt displays `<your-home-folder>>` instead of `...\prohori-ai>`, running scripts will fail with `File does not exist` or `ModuleNotFoundError`.

#### Step 4: Local Environment Configuration (`.env`) — Do NOT Copy `.env.example`
> ⚠️ **Placeholder trap:** Do **not** run `copy .env.example .env` / `cp .env.example .env`. `.env.example` contains placeholder secrets (`PROHORI_API_KEY=CHANGE_ME_GENERATE_RANDOM_KEY`, `POSTGRES_PASSWORD=CHANGE_ME_BEFORE_DOCKER_UP`). The launchers intentionally refuse to export the placeholder key, and the API + Discovery sensor fail closed when `PROHORI_API_KEY` is missing or invalid.

Let `.\start_all.bat` (Windows) or `./start.sh` (Linux/macOS) create `.env` automatically with freshly generated random secrets — or auto-heal an existing placeholder `.env` (unless `DEMO_MODE=true`). After launching, copy `PROHORI_API_KEY` from `.env` into **Operator Sign-In** in the web console.

#### Step 5: Provision Python Virtual Environment & Install Dependencies
Create a dedicated virtual environment (`.venv`) and install all pinned backend dependencies (automatically handled by Method A, or run manually for Method B/C):
```powershell
# Create virtual environment:
python -m venv .venv

# Install dependencies directly into .venv (bypasses Windows script execution policy restrictions):
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
# For running tests / linters (Method C), also install dev tools:
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
```
*(On macOS/Linux: `.venv/bin/python -m pip install -r requirements.txt -r requirements-dev.txt`)*

#### Step 6: Install Frontend Dependencies
Install the React 19 web console packages from locked dependencies:
```powershell
npm.cmd --prefix web ci    # Linux/macOS: npm --prefix web ci
```
*(In PowerShell 5.1, `npm.cmd` avoids execution-policy errors on `npm.ps1`; `--prefix web` keeps you in the project root without `cd web && ...`.)*

---

### 3. Launch Methods

Choose the launch method that fits your workflow:

#### ⚡ Method A: Automated One-Click Setup (Recommended for Windows & Linux/macOS)

- **What it does**: Validates Python (`3.11–3.13`) and Node (`^20.19` or `>=22.12`), generates `.env` with random secrets (and auto-heals placeholder `.env` files), provisions `.venv` + dependencies + `npm ci`, checks that ports `8000`, `8081`, `8082`, `8083`, `3000` are free, starts **all 5 services** bound safely to `127.0.0.1` by default (use `-Lan` on trusted networks only), polls all 5 health/readiness endpoints, and opens the browser.
- **When to use it**: Recommended for all Windows users, hackathon evaluators, and quick demonstrations.
- **Exact Copy-Paste Command**:
  ```powershell
  if (Test-Path "prohori-ai") { cd prohori-ai }; .\start_all.bat
  ```
  *(Or double-click `start_all.bat` directly inside the `prohori-ai` folder in Windows File Explorer; on Linux/macOS run `./start.sh`. Stop anytime with `.\run.ps1 -Stop` or `./start.sh --stop`.)*
- **Expected Output**:
  The launcher reports a masked API key preview (`PROHORI_API_KEY=abcd...`), prints `.env` sign-in instructions, verifies all 5 ports healthy, and opens your browser to <http://127.0.0.1:3000>:
  ```text
  ======================================================================
   Prohori AI — Ready! (All 5 services verified healthy)
  ======================================================================
    Operator Console:   http://127.0.0.1:3000
    Event API & Core:   http://127.0.0.1:8000/docs
    Deception Honeypot: http://127.0.0.1:8081
    API Abuse Guard:    http://127.0.0.1:8082/guard/status
    Discovery Sensor:   http://127.0.0.1:8083/healthz
  ======================================================================
  ```
- **How to verify it worked**: Open [**http://127.0.0.1:3000**](http://127.0.0.1:3000), click **Operator Sign-In**, and paste the `PROHORI_API_KEY=` value from `.env`.

> [!TIP]
> **Optional Local Network (LAN) Multi-Device Access (Trusted Networks Only)**:  
> By default all services bind strictly to `127.0.0.1`. To demonstrate phone/tablet Wi-Fi access on a trusted private network, launch with `.\run.ps1 -Lan` (or `./start.sh --lan`) and allow **Private networks** in the Windows Firewall prompt if prompted.

---

#### 🛠️ Method B: Manual Setup (Terminal-by-Terminal, 5 Services)

- **What it does**: Runs each microservice individually in its own terminal window.
- **When to use it**: When debugging a specific microservice or inspecting live logs per process without the launcher.
- **Exact Copy-Paste Commands**:
  Open **5** separate terminal windows inside `prohori-ai`. In **every** terminal, first export the shared key from `.env` (or generate a random session key — **never** use the `CHANGE_ME...` placeholder):
  ```powershell
  # Windows PowerShell (run in each of terminals 1-4):
  $env:PROHORI_API_KEY = (Get-Content .env | Where-Object { $_ -match '^PROHORI_API_KEY=' }) -replace '^PROHORI_API_KEY=', ''
  $env:PYTHONPATH = "api;."
  ```
  ```bash
  # macOS / Linux (run in each of terminals 1-4):
  set -a; source .env; set +a
  export PYTHONPATH="api:."
  ```

  - **Terminal 1: Event API & AI SOC Core (Port 8000)**
    ```powershell
    .\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
    ```
    *(macOS/Linux: `.venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload`)*

  - **Terminal 2: Deception Honeypot Sensor (Port 8081)**
    ```powershell
    $env:EVENT_API_URL="http://127.0.0.1:8000"
    .\.venv\Scripts\python.exe -m uvicorn sensors.deception.main:app --host 127.0.0.1 --port 8081 --reload
    ```
    *(macOS/Linux: `EVENT_API_URL="http://127.0.0.1:8000" .venv/bin/python -m uvicorn sensors.deception.main:app --host 127.0.0.1 --port 8081 --reload`)*

  - **Terminal 3: API Abuse Guard Rate Limiter (Port 8082)**
    ```powershell
    $env:UPSTREAM_URL="http://127.0.0.1:8000"
    $env:EVENT_API_URL="http://127.0.0.1:8000"
    .\.venv\Scripts\python.exe -m uvicorn sensors.ratelimiter.main:app --host 127.0.0.1 --port 8082 --reload
    ```
    *(macOS/Linux: `UPSTREAM_URL="http://127.0.0.1:8000" EVENT_API_URL="http://127.0.0.1:8000" .venv/bin/python -m uvicorn sensors.ratelimiter.main:app --host 127.0.0.1 --port 8082 --reload`)*

  - **Terminal 4: Asset Discovery Sensor (Port 8083)**
    ```powershell
    $env:EVENT_API_URL="http://127.0.0.1:8000"
    .\.venv\Scripts\python.exe -m uvicorn sensors.discovery.main:app --host 127.0.0.1 --port 8083 --reload
    ```
    *(macOS/Linux: `EVENT_API_URL="http://127.0.0.1:8000" .venv/bin/python -m uvicorn sensors.discovery.main:app --host 127.0.0.1 --port 8083 --reload`)*

  - **Terminal 5: React Operator Console (Port 3000)**
    ```powershell
    npm.cmd --prefix web run dev -- --host 127.0.0.1 --port 3000
    ```
    *(macOS/Linux: `npm --prefix web run dev -- --host 127.0.0.1 --port 3000`)*
- **Expected Output**:
  - Terminals 1–4: `INFO: Uvicorn running on http://127.0.0.1:PORT (Press CTRL+C to quit)`.
  - Terminal 5: `VITE ... ready in ... ms -> Local: http://127.0.0.1:3000/`.
- **How to verify it worked**: Navigate to [**http://127.0.0.1:3000**](http://127.0.0.1:3000) and sign in with `PROHORI_API_KEY` from `.env`.

- **Docker Compose Alternative**: If running the containerized stack under `infra/`, pass the root `.env` explicitly:
  ```bash
  docker compose -f infra/docker-compose.yml --env-file .env up --build
  ```

---

#### 🧪 Method C: Development & Testing Mode

- **What it does**: Runs developer tests (`requirements-dev.txt`), type checking, linting, and automated color palette audits to verify code health.
- **When to use it**: Before committing code, during code reviews, or when verifying system integrity on a fresh development machine.
- **Exact Copy-Paste Commands**:
  From inside the `prohori-ai` directory (with dev dependencies installed: `.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt`), run:

  1. **Run Full Backend & Sensor Pytest Suite + Frontend Smoke Tests**:
     ```powershell
     .\.venv\Scripts\python.exe -m pytest -v
     npm.cmd --prefix web test
     ```

> **Single-Instance Operational Scope (Retention & Rate Limiting):**
> - In-memory sliding-window rate limits, 10-second event deduplication cache, and honeypot brute-force trackers run per API/sensor worker process (blocked operator IPs persist in `blocked_ips` across restarts; deploy a single API worker or shared store when scaling horizontally).
> - Event retention pruning (`EVENT_RETENTION_MAX`, default `5,000` rows) executes on the background cleanup cadence (~every 250 seconds), while the SHA-256 hash-chained `audit_logs` table remains append-only across telemetry resets.
  2. **Run Lint, Type-Checking & Strict 90/10 Palette Audit**:
     ```powershell
     .\.venv\Scripts\python.exe -m ruff check .
     .\.venv\Scripts\python.exe -m mypy .
     .\.venv\Scripts\python.exe scripts/check_palette.py
     ```
  3. **Build Frontend & Run Linter**:
     ```powershell
     npm.cmd --prefix web run lint
     npm.cmd --prefix web run build
     ```
  4. **Run Load Benchmark & Live Playwright Verification**:
     ```powershell
     .\.venv\Scripts\python.exe scripts/load_test.py
     .\.venv\Scripts\python.exe scripts/verify_live_ui.py
     ```
- **Expected Output**:
  - Pytest: `123 passed` (+ Vitest `9 passed`)
  - Ruff & Mypy: `All checks passed!` / `Success: no issues found`
  - Palette Linter: `[PASS] 100% Palette Compliance! Zero unauthorized colors detected.`
  - Oxlint: `Found 0 warnings and 0 errors.`
  - Vite Build: `✓ built` with `0` TypeScript errors
- **How to verify it worked**: All automated checks pass with exit code `0`. See [`docs/JUDGE_REVIEW.md`](docs/JUDGE_REVIEW.md) for the complete judge audit, load test results, and demo guide.

---

### 4. Troubleshooting (Common Errors & Step-by-Step Solutions)

| Error Message / Symptom | Root Cause | Step-by-Step Solution |
|---|---|---|
| `fatal: destination path 'prohori-ai' already exists and is not an empty directory.` | The repository has already been cloned to this location. | Do **not** re-run `git clone`. Simply navigate into the existing folder with `cd prohori-ai`. If you want to update it to the latest code, run `git pull`. |
| `The argument '.\run.ps1' to the -File parameter does not exist.` | Your terminal is sitting outside `prohori-ai`. | Enter the project directory first: run `cd C:\prohori-ai` (or `cd prohori-ai`), then run `.\start_all.bat`. |
| `SECURITY FAILURE: PROHORI_API_KEY is not set or uses a known placeholder` | `.env.example` was copied by hand (`CHANGE_ME...`), or a terminal launched uvicorn without exporting `PROHORI_API_KEY`. | Delete `.env` (or leave it with the placeholder) and run `.\start_all.bat` / `./start.sh`, which generates and exports a real key automatically. In manual shells, export `PROHORI_API_KEY` from `.env` before starting Uvicorn. |
| `python` opens Microsoft Store or is unsupported (`<3.11` or `>=3.14`) | Microsoft Store App Execution Alias intercepts `python`, or an unsupported Python version is active on `PATH`. | Install Python 3.12 or 3.13 from python.org with **"Add python.exe to PATH"** checked, then disable `python.exe`/`python3.exe` in **Settings -> Apps -> App execution aliases**. |
| `File ... Activate.ps1 cannot be loaded because running scripts is disabled on this system.` | Windows PowerShell defaults to `ExecutionPolicy Restricted` (blocks `.ps1` execution). | **Solution 1 (Recommended)**: Use `.\start_all.bat` (batch files have no script execution restrictions).<br>**Solution 2**: Run Python directly without activating: `.\.venv\Scripts\python.exe ...`<br>**Solution 3**: `powershell -ExecutionPolicy Bypass -File .\run.ps1`. |
| `Set-Location : A positional parameter cannot be found that accepts argument 'start_all.bat'` | Two commands were copied together and pasted onto one line (`cd prohori-ai start_all.bat`). | Execute commands one at a time: first type `cd prohori-ai` and press Enter, then type `.\start_all.bat` and press Enter. |
| `ModuleNotFoundError: No module named 'sensors'` or `No module named 'app'` | Terminal is not in the root directory, or `$env:PYTHONPATH` was not exported. | Run `cd prohori-ai` and set `$env:PYTHONPATH="api;."`, or simply run `.\start_all.bat` which configures paths automatically. |
| `File C:\Program Files\nodejs\npm.ps1 cannot be loaded` | Node.js `.ps1` wrapper is blocked by Windows script execution policy. | Run `npm.cmd --prefix web ci` or run `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass`. |
| `ERROR: [Errno 10048] ... port 8000` (or `3000`, `8081`, `8082`, `8083` already in use) | A previous session is still holding the port open. | Run `.\run.ps1 -Stop` cleanly, or locate the PID via `netstat -ano \| findstr :8000` and terminate only that Prohori process. |
| Cannot access Web Console from another phone/laptop on Wi-Fi | Default mode binds `127.0.0.1` only, or Windows Firewall blocks inbound LAN traffic. | Launch with `.\run.ps1 -Lan` on trusted private networks and allow **Private networks** (or ports `3000,8000,8081,8082,8083`) in Windows Defender Firewall. |

---

### 5. Final Verification (Component & Feature Checklist)

Use this checklist to confirm that all layers of the Prohori AI platform are functioning correctly:

#### Infrastructure & Service Health
- [ ] **React Operator Console**: Open [**http://127.0.0.1:3000**](http://127.0.0.1:3000) &rarr; Web UI loads cleanly in strict Navy (`#14213D`) and Cream (`#F4EDE0`).
- [ ] **Core Event API Health Check**: Open [**http://127.0.0.1:8000/healthz**](http://127.0.0.1:8000/healthz) &rarr; Returns `{"status": "healthy", "database": "connected"}`.
- [ ] **Interactive API Documentation**: Open [**http://127.0.0.1:8000/docs**](http://127.0.0.1:8000/docs) &rarr; Swagger UI renders all documented endpoints.
- [ ] **Deception Honeypot Trap**: Open [**http://127.0.0.1:8081**](http://127.0.0.1:8081) &rarr; Decoy web portal renders simulated credential traps.
- [ ] **API Abuse Guard Reverse Proxy**: Open [**http://127.0.0.1:8082/guard/status**](http://127.0.0.1:8082/guard/status) &rarr; Responds with active limiter configuration.
- [ ] **Asset Discovery Sensor**: Open [**http://127.0.0.1:8083/healthz**](http://127.0.0.1:8083/healthz) &rarr; Responds healthy with fail-closed auth enforced on `/scan` & `/allowlist`.

#### Operational SOC Workflow & Feature Verification
- [ ] **Operator Authentication**: Sign in via **Operator Sign-In** with `PROHORI_API_KEY` from `.env` (`HttpOnly` cookie session established).
- [ ] **Live Attack Ingestion ("Run demo")**: Click **"Run demo"** in the top navigation bar &rarr; Live simulated attacks stream into the Alert Feed tagged with clear `DEMO` / simulated labels.
- [ ] **Incident Dossier Triage**: Click any alert in the feed (e.g. `Remote Takeover Attempt (Log4Shell)` / `198.51.100.23` RFC 5737 TEST-NET-2) &rarr; The right panel renders the Incident Dossier with telemetry metrics and grounded MITRE technique tags.
- [ ] **AI Threat Consultation**: Click quick-action chips (e.g. "Firewall commands", "MITRE Details") &rarr; The AI analyst generates instant, contextual remediation guidance and iptables commands.
- [ ] **Human-in-the-Loop (HITL) Containment**: Click **"Approve Defense Countermeasure"** &rarr; The alert changes state to `APPROVED` (or honest enforcement status if limiter is detached), firewall rules lock in, and a hash-chained entry is recorded.
- [ ] **Hash-Chained Audit Trail**: Click **"Audit Log"** (`Shift + A`) &rarr; Verify that triage verdicts, analyst queries, and approved defense actions are recorded and pass `GET /audit/verify`, and test **Handover Report** (`EN` / `বাংলা`).
- [ ] **Bilingual Parity (English / বাংলা)**: Click the **"বাংলা"** button in the header &rarr; Entire interface, alerts, severity badges, and AI triage narratives switch immediately to native Bengali.
- [ ] **Multi-Device Wi-Fi Detection & Live Dashboard (Optional `-Lan` Mode)**: When started with `-Lan` on a trusted private network, open `http://<SERVER-IP>:3000` from another device &rarr; Both devices appear in **"Connected Devices"** with IP addresses and real-time `● Online` / `○ Offline` WebSocket presence.

---

## 6. Strict 90/10 Color Discipline & Design System

Prohori AI implements a mathematically disciplined **90/10 color system** built to minimize cognitive load during high-stress security operations:

| Role | Color Name | Hex Code | RGB | Approved Purpose & Placement |
|---|---|---|---|---|
| **Primary Dominant** | **Navy** | `#14213D` | `(20, 33, 61)` | Page background, header, dark structural panels, text on Cream cards |
| **Secondary Dominant** | **Cream** | `#F4EDE0` | `(244, 237, 224)` | Card surfaces, alert items, analyst panel, modals, text on Navy areas |
| **Accent (~10%)** | **Coral** | `#FF6258` | `(255, 98, 88)` | Primary CTAs (Run demo, Approve Defense), active alert indicator, key highlights |

```
 ┌────────────────────────────────────────────────────────────────────────┐
 │                      EMPIRICAL PIXEL SHARE BALANCE                     │
 ├────────────────────────────────────────────────────────────────────────┤
 │  Navy + Cream (Dominant 90% Surface Area)      ████████████  96.71%    │
 │  Coral (Actionable 10% Accent Area)            █              3.29%    │
 └────────────────────────────────────────────────────────────────────────┘
```

- **WCAG AAA Contrast**: Navy on Cream delivers an extraordinary **13.72:1 contrast ratio** (far exceeding WCAG AAA 7.0:1 requirement). Navy on Coral achieves **5.43:1** (exceeding WCAG AA 4.5:1).
- **Zero Third-Party Font Egress**: Bundles zero Google Fonts or external CDNs; typography is rendered via local system font stacks ensuring 100% offline air-gap compliance and immediate rendering of Bengali characters.
- **Automated Palette Linters**:
  - `python scripts/check_palette.py` &rarr; Static regex scan of all TSX, CSS, and HTML files for non-token color declarations.
  - `python scripts/check_runtime_palette.py` &rarr; Playwright DOM inspector asserting every rendered element conforms to approved tokens.

For complete color tokens, alpha transparency levels, and accessibility metrics, see [`docs/DESIGN_SYSTEM.md`](docs/DESIGN_SYSTEM.md).

---

## 7. Cloud Deployment & Live Endpoints

In addition to local on-premises execution, Prohori AI is deployed across high-availability cloud platforms:

| Component | Platform | Live URL / Identifier | Status |
|---|---|---|---|
| **Operator Console** | Vercel Production | [https://prohori-ai.vercel.app](https://prohori-ai.vercel.app) | 🟢 Live |
| **Event API & AI Core** | Render Cloud Blueprint | [Blueprint: `exs-dbrh0kec6qcc73dstli0`](https://dashboard.render.com/blueprints/exs-dbrh0kec6qcc73dstli0) | 🟢 Provisioned |
| **Interactive API Docs** | FastAPI Swagger UI | `/docs` on active API host | 🟢 Active |
| **ReDoc Technical Docs** | FastAPI ReDoc | `/redoc` on active API host | 🟢 Active |
| **WebSocket Event Stream**| FastAPI WebSocket | `/stream` on active API host | 🟢 Duplex |

### Core Backend REST & WebSocket Endpoints (19 Highlighted of 55 Registered Routes)

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/` | API discovery and platform version metadata |
| `GET` | `/healthz` | System health check and database connection status (`HTTP 200`) |
| `POST` | `/events` | Ingest raw sensor telemetry with secret scrubbing and instant triage |
| `GET` | `/events` | Query historical security events with pagination and filters |
| `GET` | `/events/{id}` | Retrieve full forensic event details |
| `POST` | `/analyst/triage/{id}` | On-demand autonomous AI triage and MITRE ATT&CK technique mapping |
| `POST` | `/analyst/ask` | Natural-language security Q&A with firewall command generation |
| `POST` | `/analyst/ask/stream` | Simulated chunked Server-Sent Events (SSE) stream over completed analyst answer |
| `GET` | `/analyst/incidents` | Query correlated attack campaigns and lifecycle states |
| `PATCH`| `/analyst/incidents/{id}/status` | Update incident lifecycle (`ACTIVE` &rarr; `CONTAINED` &rarr; `RESOLVED`) |
| `GET` | `/analyst/knowledge/{doc_id}` | Contextual knowledge retrieval from curated 31-document KB |
| `POST` | `/audit/approve` | Human-in-the-Loop containment approval and active firewall blocking |
| `GET` | `/audit` | Inspect append-only SHA-256 hash-chained audit trail entries |
| `GET` | `/audit/verify` | Verify SHA-256 hash-chain continuity across audit entries |
| `GET` | `/audit/handover` | Generate offline EN/BN shift handover report from real DB data (`?hours=12&lang=en\|bn`) |
| `GET` | `/sovereignty/status` | Query current data sovereignty mode (`BANGLADESH_ON_PREM_ONLY`) |
| `POST` | `/sovereignty/toggle` | Toggle sovereignty mode between on-premises and cloud-hybrid |
| `POST` | `/demo/reset` | Clean demo state and reseed standard forensic attack telemetry |
| `WS` | `/stream` | Duplex WebSocket stream broadcasting real-time security events |

For complete cloud configuration details, environment variables, and Docker parameters, see [`docs/DEPLOYMENT.md`](docs/DEPLOYMENT.md).

### Threat Model & Operational Limits
- **Protected boundaries**: Fail-closed `X-API-Key` / signed `HttpOnly` session cookies on all telemetry and control routes (`/` and `/healthz` public); constant-time comparisons; loopback-only default scanner allowlist; non-plaintext honeypot password metadata; SHA-256 hash-chained audit trail (`GET /audit/verify`); mandatory secret redaction prior to storage and LLM calls; strict timestamp skew (`±300s`, requiring NTP-synced sensor hosts) and `extra=forbid` payload validation.
- **What this does not protect against**: Compromise of the host OS running the API, leaked `PROHORI_API_KEY` (rotate immediately and restart to invalidate ephemeral session secrets), or multi-node distributed deployments (rate limiter, honeypot trackers, and dedup caches are currently per-process in-memory; retention pruning runs periodically inside the background loop).
- **Operator identity note**: `X-Operator-Id` is an advisory label only; audit actor attribution binds to the authenticated principal.
- **Data residency**: Zero cloud egress applies in default Sovereign Mode; optional Gemini/Groq paths only activate when explicitly switched out of Sovereign Mode.

---

## 8. Testing, Verification & Code Quality

Prohori AI includes an expanded, verified test and benchmark suite covering security, concurrency, sensors, AI grounding, and frontend quality (`docs/JUDGE_REVIEW.md` documents the full audit & results):

```bash
# 1. Run all Pytest suites (111+ passed; pinned snapshots in requirements.lock / requirements-dev.lock):
pytest -v

# 2. Run static analysis, type-checking, and palette audit:
ruff check .
mypy .
python scripts/check_palette.py

# 3. Run 1,000-event burst + 100-concurrent-dashboard load benchmark:
python scripts/load_test.py

# 4. Run 15-point End-to-End Architectural Verification (live stack):
python scripts/verify_e2e.py

# 5. Run Frontend Oxlint & Production Build:
npm --prefix web run lint
npm --prefix web run build
```

---

## 9. Live Demo Simulation Scripts

Two automated attack simulation scripts are bundled to demonstrate the real-time detection pipeline:

1. **Deterministic 60-Second Replay Sequence** *(export `PROHORI_API_KEY` from `.env` first)*:
   ```powershell
   # Windows PowerShell:
   $env:PROHORI_API_KEY = (Get-Content .env | Where-Object { $_ -match '^PROHORI_API_KEY=' }) -replace '^PROHORI_API_KEY=', ''
   .\.venv\Scripts\python.exe scripts\demo_replay.py
   ```
   ```bash
   # macOS / Linux:
   set -a; source .env; set +a
   .venv/bin/python scripts/demo_replay.py
   ```
   Replays a realistic multi-phase intrusion campaign (RFC 5737 / TEST-NET simulation IPs):  
   `Recon Probe` &rarr; `Credential Stuffing` &rarr; `Brute Force Burst` &rarr; `API Abuse Block` &rarr; `CVE Match` &rarr; `Correlated Incident`.

2. **Live Interactive Traffic Generator**:
   ```powershell
   .\.venv\Scripts\python.exe scripts\demo_traffic.py
   ```
   Fires live HTTP traffic against your local honeypot and rate limiter, tripping decoy traps and generating HTTP 429 rate limit containment events (pass `PROHORI_API_KEY` in env so it queries `/events` cleanly).

---

## 10. Responsible AI & Defensive Ethics

Prohori AI is built exclusively for defensive security operations within authorized organizational perimeters:
- **Strict Target Allowlisting**: The discovery sensor (`sensors/discovery/main.py`) validates targets against a hardcoded subnet allowlist and strictly aborts with `HTTP 403 Forbidden` if scanning outside authorized ranges.
- **Simulated Deception**: The honeypot sensor touches zero host files, executes no arbitrary shell commands, and serves entirely static decoy responses.
- **Mandatory Human-in-the-Loop (HITL)**: Autonomous AI models are never granted unattended firewall execution privileges; containment requires explicit operator confirmation.
- **Forensic Auditability**: Every reasoning step, model provider, prompt hash, and operator approval is permanently recorded in the append-only audit log.

---

## 11. Team Orionids

Prohori AI was engineered by **Team Orionids** for the **International AI Builders Congress 2026** (InfraSphere AI &rarr; SecureAI), hosted at **Daffodil International University (DIU)**.

### Team Members & Roles (CloudCamp Bangladesh Roster)
- **Mahamudol Hasan Rahat** (`@rahat4528`) — *Team Lead & Full-Stack Developer* (System Architecture, FastAPI Event Bus, WebSocket Synchronization)
- **Fahim Safwan** — *Team Lead & Full-Stack Developer* (Microservice Orchestration, API Abuse Guard, Deception Sensors)
- **Adnan Sami** — *AI / ML Engineer* (Autonomous Triage Engine, Local Ollama Llama 3.2 Reasoning, Sovereign RAG, MITRE Mapping)
- **AS Nehal** — *Product / UX Designer* (Security Console UX, Threat Breakdown Architecture, Incident Workflows)
- **Rajimul Islam** — *Product / UX Designer* (Visual Design, Strict 90/10 Palette Compliance, Bilingual English/Bengali UI Parity)

- **Competition Host / Venue**: Daffodil International University (DIU)
- **Team**: Team Orionids (5 Members · In-Person Attendance)
- **Repository**: [https://github.com/rahat4528/prohori-ai](https://github.com/rahat4528/prohori-ai)
- **Live Console**: [https://prohori-ai.vercel.app](https://prohori-ai.vercel.app)
- **Official Documentation**: See [`docs/TEAM.md`](docs/TEAM.md), [`docs/PITCH_DECK.md`](docs/PITCH_DECK.md), and [`docs/DEVELOPMENT_LOG.md`](docs/DEVELOPMENT_LOG.md).
