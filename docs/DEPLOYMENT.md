# Prohori AI ("প্রহরী") — Deployment & Hosting Guide

**Team Orionids · Department of Computer Science & Engineering**  
**International AI Builders Congress 2026 (Venue: Daffodil International University) · Domain: InfraSphere AI &rarr; SecureAI**  
**Official Repository**: [https://github.com/rahat4528/prohori-ai](https://github.com/rahat4528/prohori-ai)

---

## 1. System Overview & Deployment Topology

Prohori AI is engineered as a **modular, defense-in-depth cybersecurity platform** with a decoupled microservice architecture. It can run in three primary deployment topologies depending on operational constraints, institutional security requirements, and data sovereignty policies:

```
                                 [ INTERNET / ENTERPRISE NETWORK ]
                                                │
                 ┌──────────────────────────────┼──────────────────────────────┐
                 ▼                              ▼                              ▼
      ┌──────────────────────┐      ┌──────────────────────┐      ┌──────────────────────┐
      │  Deception Honeypot  │      │   API Abuse Guard    │      │   Discovery Sensor   │
      │   (Simulated Trap)   │      │ (Reverse Proxy & RL) │      │  (Allowlisted Scan)  │
      │     [Port 8081]      │      │     [Port 8082]      │      │     [Port 8083]      │
      └──────────┬───────────┘      └──────────┬───────────┘      └──────────┬───────────┘
                 │ (HTTP REST)                 │ (Proxy/Events)              │ (HTTP REST)
                 └──────────────────────┐       │       ┌─────────────────────┘
                                        ▼       ▼       ▼
                               ┌─────────────────────────────────┐
                               │   Event Ingestion Bus (FastAPI) │
                               │    • PII / Secret Scrubbing     │
                               │    • Triage & Correlation Core  │
                               │           [Port 8000]           │
                               └────────┬───────────────┬────────┘
                                        │               │
                        (Async SQLAlchemy)             (WebSocket /stream & REST)
                                        │               │
                                        ▼               ▼
                 ┌──────────────────────────────┐  ┌──────────────────────────────┐
                 │    Database Storage Layer    │  │   Operator Console (Web)     │
                 │  • SQLite: data/prohori.db   │  │  • React 19 + Vite + Custom  │
                 │  • Postgres (pgvector-ready) │  │    90/10 CSS Tokens          │
                 │  • Cloud: Supabase / Neon    │  │  • 100% Offline Local Fonts  │
                 └──────────────────────────────┘  │         [Port 3000]          │
                                                   └──────────────────────────────┘
                                        │
                                (Opt-In / Decoupled)
                                        │
                                        ▼
                 ┌──────────────────────────────────────────────┐
                 │        AI SOC Analyst Inference Core         │
                 │  • Plane 1: Deterministic RAG (32ms median)  │
                 │  • Plane 2 (Local): Ollama Llama 3.2 (11434) │
                 │  • Plane 2 (Cloud): Google Gemini / Groq     │
                 └──────────────────────────────────────────────┘
```

---

## 2. Master Services & Deployment Matrix

Every service, its runtime environment, port assignment, live endpoint, and health check are documented below. All services have been empirically verified and are active:

| Subsystem / Service | Tech Stack | Deployment Platform | Port / Protocol | Local / Live URL | Healthcheck / Status Endpoint | Operational Role |
|---|---|---|---|---|---|---|
| **Operator Console** | React 19, TypeScript, Vite, Custom 90/10 CSS Tokens | Local Host / Vercel | 3000 (HTTP) / HTTPS | [http://127.0.0.1:3000](http://127.0.0.1:3000) &bull; [https://prohori-ai.vercel.app](https://prohori-ai.vercel.app) | Root DOM render (HTTP 200) | Simplified 2-column tactical SOC console for operator triage, HITL approvals, and bilingual reasoning. |
| **Event API & AI Core** | Python 3.11–3.13, FastAPI, Uvicorn, Pydantic | Local Host / Render | `8000` (HTTP/WS) | [http://127.0.0.1:8000](http://127.0.0.1:8000) | `http://127.0.0.1:8000/healthz` | Core telemetry ingestion bus, secret scrubbing, fast deterministic triage, and incident correlation. |
| **Interactive API Docs** | Swagger UI (OpenAPI 3.1) | FastAPI built-in | `8000` (HTTP) | [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs) | `http://127.0.0.1:8000/docs` | Interactive API sandbox for exploring and testing all backend REST endpoints. |
| **ReDoc API Reference** | ReDoc | FastAPI built-in | `8000` (HTTP) | [http://127.0.0.1:8000/redoc](http://127.0.0.1:8000/redoc) | `http://127.0.0.1:8000/redoc` | Clean, printable technical reference documentation for the OpenAPI specification. |
| **Live Telemetry Stream** | Native WebSocket | FastAPI WebSocket | `8000` (WS) | `ws://127.0.0.1:8000/stream` | Connection handshake (`101 Switching Protocols`) | Authenticated push stream broadcasting `new_event`, `event_enriched`, and `incident_updated` frames. |
| **Deception Honeypot** | Python, FastAPI, Decoy Engine | Local Host / Render | `8081` (HTTP) | [http://127.0.0.1:8081](http://127.0.0.1:8081) | [http://127.0.0.1:8081/healthz](http://127.0.0.1:8081/healthz) (`HTTP 200`) | Simulates vulnerable services; captures recon probes (`/.env`, `/admin`, `/phpmyadmin`) and login traps (`/login`, `/wp-login.php`, `/api/login`). |
| **API Abuse Guard** | Python, FastAPI, httpx, Starlette | Local Host / Docker | `8082` (HTTP) | [http://127.0.0.1:8082](http://127.0.0.1:8082) | `http://127.0.0.1:8082/guard/status` | Defensive reverse proxy enforcing progressive token-bucket rate limits and active IP containment blocks. |
| **Discovery Scanner** | Python, FastAPI, Socket, CIDR Guard | Local Host / Docker | `8083` (HTTP) | [http://127.0.0.1:8083](http://127.0.0.1:8083) | `http://127.0.0.1:8083/healthz` | Scans allowlisted subnets (`127.0.0.0/8` default) for exposed services; fail-closed auth and HTTP 403 on off-list targets. |
| **Local LLM Daemon** | Ollama, Llama 3.2 (3B) | Local Host (Native) | `11434` (HTTP) | [http://127.0.0.1:11434](http://127.0.0.1:11434) | `http://127.0.0.1:11434/api/tags` | Sovereign neural LLM execution. Zero cloud network egress when local; keeps weights pinned via `keep_alive="60m"`. |
| **Database Storage** | SQLite (`data/prohori.db`) / PostgreSQL | Local / Cloud | `5432` / File | `sqlite+aiosqlite:///data/prohori.db` | Verified via `/healthz` (`db: connected`) | Persistent storage for events, correlated incidents, and SHA-256 hash-chained audit logs. |

---

## 3. Database Architecture & Storage Details

### 3.1 Dual-Engine Architecture with Automatic Fallback
Prohori AI utilizes SQLAlchemy 2.0 with asynchronous drivers (`aiosqlite` and `asyncpg`) configured in [`api/app/database.py`](../api/app/database.py):
1. **Default Local Engine (SQLite)**:
   - URI: `sqlite+aiosqlite:///prohori.db`
   - Zero-configuration, zero-dependency embedded database ideal for hackathon evaluation, local development, and air-gapped demo runs.
   - Pre-seeded with 256 realistic security events, 25 multi-stage incidents, and 310 append-only audit entries.
2. **Enterprise Production Engine (PostgreSQL 16 — pgvector-ready roadmap)**:
   - URI: `postgresql+asyncpg://[USER]:[PASSWORD]@localhost:5432/prohori`
   - Supports PostgreSQL schema with `pgvector` extension planned for future dense vector similarity search. Active local retrieval uses deterministic keyword token-overlap with technique-ID boosting over the 31 curated records in `knowledge/data/curated_kb.py` (no STIX bundle/library in runtime).
3. **Automatic Fallback Mechanics**:
   - On server startup (`init_db()`), the API attempts to connect to the configured PostgreSQL instance.
   - If PostgreSQL is unreachable or connection is refused, the database subsystem **automatically falls back to local SQLite** (`prohori.db`) without throwing fatal runtime exceptions.

### 3.2 Cloud Database Providers
Teammates wishing to connect a managed cloud PostgreSQL instance can set `DATABASE_URL` in `.env` to any of the following verified providers:
- **Supabase**: `postgresql+asyncpg://postgres:[PASSWORD]@db.[PROJECT-REF].supabase.co:5432/postgres`
- **Neon Serverless Postgres**: `postgresql+asyncpg://[USER]:[PASSWORD]@[ENDPOINT].neon.tech/prohori?sslmode=require`
- **Render Managed PostgreSQL**: `postgresql+asyncpg://[USER]:[PASSWORD]@[HOST].render.com:5432/[DB]`
- **Railway PostgreSQL**: `postgresql+asyncpg://postgres:[PASSWORD]@[HOST]:[PORT]/railway`

### 3.3 Core Database Tables & Schemas

| Table Name | Model Class | Primary Key | Description & Key Columns |
|---|---|---|---|
| `events` | `EventRecord` | `id` (UUID / CHAR(36)) | Ingested security alerts, scrubbed details (`CompatibleJSON`), AI severity triage, MITRE citations, and `llm_enriched` flag. Indexed on `(source, severity)` and `(ts, severity)`. |
| `incidents` | `IncidentRecord` | `id` (UUID / CHAR(36)) | Correlated attack campaigns. Columns: `incident_id` (e.g. `INC-2026-0001`), `source_ip`, `severity`, `status` (`ACTIVE`, `CONTAINED`, `RESOLVED`), `event_count`, `summary_en`, `summary_bn`, `event_ids`. |
| `audit_logs` | `AuditRecordModel` | `id` (UUID / CHAR(36)) | Append-only SHA-256 hash-chained audit trail (`prev_hash`, `row_hash`, `ts`, `action_type`, `actor`, `model_used`, `citations`, `verdict`, `human_approved`, `operator_id`). Verified via `GET /audit/verify`. |
| `knowledge/data/curated_kb.py` | Curated In-Memory KB | `id` (String) | Curated 31-document offline knowledge base (16 MITRE ATT&CK techniques, 8 CVEs, 7 CWEs) grounded at triage time. |

---

## 4. Deployment Models & Step-by-Step Instructions

### Model A: Local On-Premises Sovereign Deployment (Recommended)
This is the verified, zero-cloud baseline used for hackathon evaluation and air-gapped security operations.

#### Windows (One-Click Launchers)
1. Launch the complete dev stack (Recommended):
   ```cmd
   .\start_all.bat
   ```
2. Or via PowerShell launcher:
   ```powershell
   powershell -ExecutionPolicy Bypass -File .\run.ps1
   ```

3. **Optional Local Network (LAN) Multi-Device Access (Trusted Networks Only)**:
   By default all services bind safely to `127.0.0.1` (loopback). To share across phones/laptops on a trusted local Wi-Fi, launch with `.\run.ps1 -Lan` (or `./start.sh --lan`) and allow **Private networks** (ports `3000,8000,8081,8082,8083`) in Windows Firewall.

#### Manual Terminal Launch (5 Services — Windows / Linux / macOS)
Run from the repository root (first export `PROHORI_API_KEY` from `.env`, e.g. `$env:PROHORI_API_KEY = (Get-Content .env | Where-Object { $_ -match '^PROHORI_API_KEY=' }) -replace '^PROHORI_API_KEY=', ''` on PowerShell or `set -a; source .env; set +a` on bash):
```bash
# Terminal 1: Event API & AI Core
export PYTHONPATH="api:."   # PowerShell: $env:PYTHONPATH="api;."
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload

# Terminal 2: Deception Honeypot Sensor
export PYTHONPATH="api:."
python -m uvicorn sensors.deception.main:app --host 127.0.0.1 --port 8081

# Terminal 3: API Abuse Guard & Rate Limiter
export PYTHONPATH="api:."
export UPSTREAM_URL="http://127.0.0.1:8000"
export EVENT_API_URL="http://127.0.0.1:8000"
python -m uvicorn sensors.ratelimiter.main:app --host 127.0.0.1 --port 8082

# Terminal 4: Asset Discovery Sensor
export PYTHONPATH="api:."
export EVENT_API_URL="http://127.0.0.1:8000"
python -m uvicorn sensors.discovery.main:app --host 127.0.0.1 --port 8083

# Terminal 5: React Operator Console
npm --prefix web run dev -- --host 127.0.0.1 --port 3000
```

---

### Model B: Multi-Container Docker Deployment (`infra/docker-compose.yml`)

The repository includes a production multi-container Docker specification orchestrating 6 isolated services (always pass `--env-file .env` when running from the repository root):

```bash
# From repository root (ensure .env exists with PROHORI_API_KEY and POSTGRES_PASSWORD)
docker compose -f infra/docker-compose.yml --env-file .env up --build -d
```

Containers provisioned:
1. `prohori-db`: PostgreSQL 16 on port `5432`.
2. `prohori-api`: FastAPI backend & AI core on port `8000`.
3. `prohori-deception-sensor`: Honeypot decoy trap on port `8081`.
4. `prohori-ratelimiter-guard`: Edge proxy & rate limiter on port `8082`.
5. `prohori-discovery-sensor`: Port scanner on port `8083`.
6. `prohori-web-console`: Nginx-served React console on port `3000`.

To stop the containers:
```bash
docker compose -f infra/docker-compose.yml down
```

---

### Model C: Cloud Hosting & Distributed Architecture

#### 1. Backend API & Honeypot on Render (`render.yaml`)

Prohori AI's cloud backend infrastructure is declared declaratively via an Infrastructure-as-Code Render Blueprint specification in [`render.yaml`](../render.yaml).

- **Hosting Platform**: **Render** (Cloud Application Platform, Free Tier Linux container, Python 3.13 runtime, Uvicorn ASGI server).
- **Blueprint Instance ID**: `exs-dbrh0kec6qcc73dstli0`
- **Render Blueprint Management Console**: [https://dashboard.render.com/blueprints/exs-dbrh0kec6qcc73dstli0](https://dashboard.render.com/blueprints/exs-dbrh0kec6qcc73dstli0)
- **Local Sovereign Backend (On-Premises)**: `http://127.0.0.1:8000` (Verified locally; 110+ backend pytest tests & 6 Vitest tests)
- **Production Frontend Console**: [https://prohori-ai.vercel.app](https://prohori-ai.vercel.app) (Certified live on Vercel)

##### Deployed Services in Blueprint `exs-dbrh0kec6qcc73dstli0`:
1. **`prohori-api`** (Main Event Bus & AI SOC Analyst Core):
   - **Runtime**: Python 3.13 (`uvicorn app.main:app --host 0.0.0.0 --port $PORT`)
   - **Service Role**: Telemetry ingestion, secret scrubbing, fast deterministic triage, RAG reasoning over MITRE ATT&CK & CVEs, and incident correlation.
   - **Service Endpoint**: Access via your Render service overview under Blueprint [`exs-dbrh0kec6qcc73dstli0`](https://dashboard.render.com/blueprints/exs-dbrh0kec6qcc73dstli0).
2. **`prohori-honeypot`** (Simulated Deception Trap):
   - **Runtime**: Python 3.13 (`uvicorn sensors.deception.main:app --host 0.0.0.0 --port $PORT`)
   - **Service Role**: High-interaction decoy traps capturing unauthorized reconnaissance probes (`/.env`, `/wp-admin`) and password guessing attacks (`/auth/login`). Automatically forwards security events to `prohori-api`.

##### Exhaustive Backend API Endpoints Reference:
The backend exposes 18 verified REST & WebSocket endpoints across 4 functional domains:

| Method | Endpoint Path | Module | Authentication | Request Payload / Params | Purpose & Operational Behavior |
|---|---|---|---|---|---|
| `GET` | `/healthz` | System | Public | None | Health check returning API uptime, database status (`connected`), and version (`1.0.0`). |
| `POST` | `/events` | Ingestion | Opt-in (`X-API-Key`) | `EventCreate` (JSON) | Ingests raw telemetry; immediately redacts credentials/PII; triggers autonomous triage (<35ms). |
| `GET` | `/events` | Ingestion | Required (`X-API-Key` / cookie) | `limit`, `offset`, `source`, `severity` | Retrieves historical and live security events with pagination and filtering. |
| `GET` | `/events/{id}` | Ingestion | Required (`X-API-Key` / cookie) | Path: `id` (UUID) | Retrieves specific event with full forensic details, MITRE citations, and analyst narratives. |
| `POST` | `/demo/reset` | Testing | Required (`X-API-Key` / cookie) | None | Resets events, incidents, and blocked IPs/denylist while preserving hash-chained audit logs. |
| `POST` | `/analyst/triage/{id}` | Analyst | Required (`X-API-Key` / cookie) | Path: `id` (UUID) | Manually re-runs autonomous AI triage and MITRE ATT&CK grounding on an event. |
| `POST` | `/analyst/ask` | Chatbot | Required (`X-API-Key` / cookie, rate-limited) | `AskRequest` (`query`, `language`, `event_context`) | AI SOC Analyst Q&A (60s per-IP window, 2,000-char cap) in EN/BN. |
| `POST` | `/analyst/ask/stream` | Chatbot | Required (`X-API-Key` / cookie, rate-limited) | `AskRequest` (`query`, `language`) | Simulated chunked SSE stream over completed analyst answer. |
| `GET` | `/analyst/incidents` | Correlation | Required (`X-API-Key` / cookie) | None | Read-only list of correlated attack incidents grouped by source IP & time window. |
| `PATCH` | `/analyst/incidents/{id}/status` | Incident | Required (`X-API-Key` / cookie) | `IncidentStatusUpdate` (`status`: ACTIVE/CONTAINED/RESOLVED) | Human operator transitions incident lifecycle; binds actor to verified principal. |
| `GET` | `/analyst/knowledge/{doc_id}` | Grounding | Required (`X-API-Key` / cookie) | Path: `doc_id` (e.g. `T1110.001`) | Retrieves curated 31-document KB entry, CWE mapping, and mitigation steps. |
| `POST` | `/audit/approve` | HITL Gate | Required (`X-API-Key` / cookie) | `action_id`, `target`, `action_type` | Validates IP (`422` on invalid IP for IP actions), enforces block honestly, and records hash-chained entry. |
| `GET` | `/audit` | Audit | Required (`X-API-Key` / cookie) | `limit`, `offset` | Retrieves append-only SHA-256 hash-chained audit trail. |
| `GET` | `/audit/verify` | Audit | Required (`X-API-Key` / cookie) | None | Verifies SHA-256 hash-chain continuity across ordered audit entries. |
| `GET` | `/audit/handover` | Audit | Required (`X-API-Key` / cookie) | `hours` (1–720), `lang` (`en` \| `bn`) | Generates deterministic offline EN/BN shift handover report grounded in DB rows. |
| `GET` | `/sovereignty/status` | Sovereignty | Required (`X-API-Key` / cookie) | None | Returns active data sovereignty mode (`BANGLADESH_ON_PREM_ONLY` / `CLOUD_HYBRID`) and active backend. |
| `POST` | `/sovereignty/toggle` | Sovereignty | Required (`X-API-Key` / cookie) | `{"mode": "local" \| "cloud"}` | Persists sovereignty toggle in DB and hot-reloads provider instances. |
| `WS` | `/stream` | Real-Time | Required (header / cookie / subprotocol / query) | Native WebSocket handshake | Real-time event bus broadcasting `new_event`, `event_enriched`, and `incident_status_changed`. |
| `GET` | `/docs` | Documentation | Public | None | Interactive OpenAPI Swagger UI documentation sandbox. |

##### Environment Variables Required on Render:

| Variable Name | Required? | Default / Recommended Value | Description & Security Policy |
|---|---|---|---|
| `PYTHONPATH` | **Required** | `api:.` | Ensures the Python interpreter resolves `app` and `sensors` modules cleanly. |
| `PORT` | **Required** | `10000` (injected by Render) | Bind port for Uvicorn ASGI server. Render automatically maps this to external HTTPS port 443. |
| `ENVIRONMENT` | Optional | `production` | Production mode; disables internal debug traces. |
| `DEBUG` | Optional | `false` | Controls verbose logging and error backtraces. |
| `DATABASE_URL` | Optional | `sqlite+aiosqlite:///prohori.db` | Async SQLAlchemy database connection string. Can be pointed to managed PostgreSQL. |
| `CORS_ORIGINS` | **Required** | `["*"]` or `["https://prohori-ai.vercel.app"]` | Whitelisted frontend origins allowed to make cross-origin requests. |
| `LLM_PROVIDER` | Optional | `auto` | Reasoning engine: `auto` (defaults to deterministic offline RAG if no keys), `offline`, `ollama`, `gemini`, `groq`. |
| `GEMINI_API_KEY` | Optional | `[SECURE_USER_SECRET]` | Optional Google Gemini API key for cloud LLM acceleration. Set in Render Environment tab. |
| `GROQ_API_KEY` | Optional | `[SECURE_USER_SECRET]` | Optional Groq API key for Llama 3.3 cloud acceleration. Set in Render Environment tab. |
| `PROHORI_API_KEY` | Optional | `[SECURE_USER_SECRET]` | Optional API shared secret. When set, protects write endpoints with `X-API-Key` header. |

##### How the Frontend Connects to the Backend:
The React operator console ([`web/`](../web/)) establishes dual-channel communication with the backend:
1. **REST API Ingestion & Queries**: All user actions (triage, asking questions, approving countermeasures) send HTTP requests to `${VITE_API_BASE}` (e.g. `POST ${VITE_API_BASE}/analyst/ask`).
2. **Real-Time WebSocket Stream**: The console establishes a persistent duplex stream with `${VITE_WS_URL}` (`ws://.../stream` or `wss://.../stream`), immediately displaying incoming alerts without polling.
3. **Resilient Client-Side Offline Fallback**: In the event that the Render backend is sleeping (cold start on free tier) or running offline, the frontend's built-in client-side engine ([`web/src/utils/analystFallback.ts`](../web/src/utils/analystFallback.ts)) provides instant grounded threat analysis, firewall rules, and MITRE citations, preventing any console breakage.

##### How to Run, Test, and Redeploy the Backend:

```bash
# 1. Run Backend Locally (Windows PowerShell)
$env:PYTHONPATH = "api;."
.venv\Scripts\python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload

# 2. Run Backend Locally (Linux / macOS)
export PYTHONPATH="api:."
source .venv/bin/activate
uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload

# 3. Execute Complete Backend Test Suite
python -m pytest

# 4. Execute End-to-End Architectural Verification (15/15 Checks)
python scripts/verify_e2e.py

# 5. Redeploying on Render:
# Option A (Continuous Deployment): Any push to the main branch of https://github.com/rahat4528/prohori-ai
# triggers an automatic zero-downtime rebuild via Blueprint exs-dbrh0kec6qcc73dstli0.
# Option B (Manual Redeploy): Open https://dashboard.render.com/blueprints/exs-dbrh0kec6qcc73dstli0,
# click on 'prohori-api' -> 'Manual Deploy' -> 'Deploy latest commit'.
```

#### 2. React Operator Console on Vercel (`vercel.json` & `web/vercel.json`)
The frontend is configured with native Single-Page Application (SPA) routing:
- **Build Command**: `npm run build`
- **Output Directory**: `dist` (or `web/dist` from repo root)
- **Framework Preset**: Vite

**How to Deploy on Vercel**:
1. Import repository `https://github.com/rahat4528/prohori-ai` into [Vercel](https://vercel.com/new).
2. Configure project settings:
   - **Root Directory**: `web`
   - **Build Command**: `npm run build`
   - **Output Directory**: `dist`
3. Configure Environment Variables:
   - `VITE_API_BASE`: `https://prohori-api.onrender.com` (your deployed backend API)
   - `VITE_WS_URL`: `wss://prohori-api.onrender.com/stream` (your deployed WebSocket)
4. Click **Deploy**. Vercel creates the permanent production deployment at **[https://prohori-ai.vercel.app](https://prohori-ai.vercel.app)**.
5. **Verified Live Status**: Deployed and certified live on Vercel Production.

---

## 5. Teammate Onboarding & Collaboration Guide

For teammates joining the project, follow this exact checklist to establish a pristine development environment without configuration drift:

```mermaid
flowchart TD
    A["Clone Repository"] --> B["Run start_all.bat / start.sh"]
    B --> C["Auto-checks Python 3.11-3.13 & Node ^20.19 / >=22.12"]
    C --> D["Generates/Heals .env & installs pip/npm"]
    D --> E["Polls all 5 Services Ready on 127.0.0.1"]
    E --> F["Sign in at 127.0.0.1:3000 with PROHORI_API_KEY"]
    F --> G["Run pytest / npm test"]
```

### Step 1: Clone & Branch Hygiene *(skip `git clone` if already on your device)*
```bash
# First time only (skip if already cloned — just cd into it and run `git pull`):
git clone https://github.com/rahat4528/prohori-ai.git
cd prohori-ai
git checkout main
```

### Step 2: Environment Configuration (Do NOT copy `.env.example`)
Run `.\start_all.bat` (Windows) or `./start.sh` (Linux/macOS) once so the launcher creates `.env` with freshly generated random secrets (`PROHORI_API_KEY` and `POSTGRES_PASSWORD`) — copying `.env.example` leaves placeholder secrets that fail closed on startup.

### Step 3: Backend Python Environment (if installing manually)
```bash
python -m venv .venv
# Windows: .\.venv\Scripts\python.exe -m pip install -r requirements.txt -r requirements-dev.txt
# Linux / macOS: .venv/bin/python -m pip install -r requirements.txt -r requirements-dev.txt
```

### Step 4: Frontend Dependencies
```bash
npm --prefix web ci
npm --prefix web run build
```

### Step 5: Verification & Quality Gate
Run the verification suites before making any commit:
```bash
# 1. Python Unit & Integration Tests (110+ tests) + Vitest (6 tests)
pytest
npm --prefix web test

# 2. Python Linter & Type Checker
ruff check .
mypy .

# 3. Web Console Linter & Build
npm.cmd --prefix web run lint   # bash: npm --prefix web run lint
npm.cmd --prefix web run build  # bash: npm --prefix web run build

# 4. End-to-End System Verification (live stack)
python scripts/verify_e2e.py
```

---

## 6. Complete API & WebSocket Endpoint Reference

The backend exposes 18 verified endpoints across ports 8000, 8081, 8082, and 8083:

| HTTP Method | Route Path | Port | Auth Required? | Request Payload | Response Code & Output | Description |
|---|---|---|---|---|---|---|
| `GET` | `/healthz` | 8000 | None | None | `200 OK` (JSON) | Healthcheck reporting system status and SQLite/PostgreSQL connectivity. |
| `GET` | `/docs` | 8000 | None | None | `200 OK` (HTML) | Interactive OpenAPI Swagger UI documentation sandbox. |
| `GET` | `/redoc` | 8000 | None | None | `200 OK` (HTML) | ReDoc structured API reference documentation. |
| `GET` | `/openapi.json` | 8000 | None | None | `200 OK` (JSON) | Raw OpenAPI 3.1 schema specification. |
| `GET` | `/architecture` | 8000 | None | None | `200 OK` (JSON) | Structured architectural metadata and subsystem topology. |
| `GET` | `/security` | 8000 | None | None | `200 OK` (JSON) | Security controls, isolation boundaries, and PII scrubbing policies. |
| `GET` | `/events` | 8000 | None | Query params: `limit`, `offset`, `severity`, `source` | `200 OK` (List[JSON]) | Retrieve ingested security events with filtering and pagination. |
| `GET` | `/events/{id}` | 8000 | Required (`X-API-Key` / cookie) | Path: UUID | `200 OK` / `404 Not Found` | Fetch detailed alert telemetry, scrubbed payload, and AI verdicts. |
| `POST` | `/events` | 8000 | Required (`X-API-Key` / cookie) | `source`, `severity`, `type`, `details` | `201 Created` | Ingest security telemetry. Performs fast deterministic triage (~30ms) and schedules async LLM enrichment. |
| `POST` | `/analyst/triage/{id}` | 8000 | Required (`X-API-Key` / cookie) | Path: UUID | `200 OK` (JSON) | Re-runs AI triage agent against updated MITRE ATT&CK knowledge base. |
| `POST` | `/analyst/ask` | 8000 | Required (`X-API-Key` / cookie, rate-limited) | `query` (string, EN or বাংলা) | `200 OK` (JSON) | Interactive bilingual AI threat investigation and reasoning Q&A. |
| `POST`| `/analyst/ask/stream`| 8000 | Required (`X-API-Key` / cookie, rate-limited) | JSON: `query` | `200 OK` (SSE) | Simulated chunked SSE stream over completed analyst answer. |
| `GET` | `/analyst/incidents`| 8000 | Required (`X-API-Key` / cookie) | None | `200 OK` (List[JSON]) | Read-only list of correlated attack campaigns. |
| `PATCH`| `/analyst/incidents/{id}/status` | 8000 | Required (`X-API-Key` / cookie) | `status`: `ACTIVE` / `CONTAINED` / `RESOLVED` | `200 OK` (JSON) | Transitions incident lifecycle state; updates incident timeline. |
| `GET` | `/analyst/knowledge/{id}` | 8000 | Required (`X-API-Key` / cookie) | Path: MITRE ID or CVE | `200 OK` (JSON) | Retrieves curated KB entry or CVE mitigation record. |
| `GET` | `/sovereignty/status` | 8000 | Required (`X-API-Key` / cookie) | None | `200 OK` (JSON) | Returns current mode (`BANGLADESH_ON_PREM_ONLY` or `CLOUD_HYBRID`). |
| `POST` | `/sovereignty/toggle` | 8000 | Required (`X-API-Key` / cookie) | `mode` (`"local"` \| `"cloud"`) | `200 OK` (JSON) | Toggles between local sovereignty (default) and cloud mode (persisted in DB). |
| `GET` | `/audit` | 8000 | Required (`X-API-Key` / cookie) | Query: `limit`, `offset` | `200 OK` (List[JSON]) | Queries append-only SHA-256 hash-chained audit trail. |
| `GET` | `/audit/verify` | 8000 | Required (`X-API-Key` / cookie) | None | `200 OK` (JSON) | Verifies SHA-256 hash-chain integrity across audit rows. |
| `GET` | `/audit/handover` | 8000 | Required (`X-API-Key` / cookie) | `hours`, `lang` (`en` \| `bn`) | `200 OK` (JSON) | Deterministic offline EN/BN shift handover report. |
| `POST` | `/audit/approve` | 8000 | Required (`X-API-Key` / cookie) | `action_id`, `target`, `action_type` | `200 OK` / `422` | Human-in-the-Loop approval (`PERIMETER_FIREWALL_DROP`, `FIREWALL_BLOCK_IP`, etc.). |
| `DELETE` | `/ratelimiter/denylist/{ip}` | 8000 | Required (`X-API-Key` / cookie) | Path: IP | `200 OK` (JSON) | Operator unblock action; logs `DENYLIST_UNBLOCKED` audit entry. |
| `GET` | `/stream` | 8000 | Required (header / cookie / subprotocol / query) | WebSocket Protocol | `101 Switching Protocols` | Bi-directional WebSocket stream broadcasting live alerts and updates. |
| `GET` | `/guard/status` | 8082 | None | None | `200 OK` (JSON) | API Abuse Guard status, emit health, and active block counts. |
| `GET` | `/allowlist` | 8083 | Required (`X-API-Key`) | None | `200 OK` (JSON) | Asset Discovery allowed CIDR subnets (loopback only by default). |
| `POST` | `/scan` | 8083 | Required (`X-API-Key`) | `target`, `ports` | `200 OK` (JSON) | Triggers allowlisted host vulnerability and open port discovery. |
