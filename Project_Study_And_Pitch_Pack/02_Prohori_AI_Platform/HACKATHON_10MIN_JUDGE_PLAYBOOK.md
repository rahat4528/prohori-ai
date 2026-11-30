# 10-Minute Hackathon Judging Playbook — Prohori AI ("প্রহরী")

**Team:** Team Orionids (Department of CSE, Daffodil International University)  
**Format Covered:** 6–7 Minute Presentation + Live Demo | 3–4 Minute Tough Judge Q&A  
**Stage Backup 4K Recordings (Ready in Repo):** `docs/backup/prohori_demo_with_titles_4k.mp4` (`162 MB`) & `docs/backup/prohori_demo_without_titles_4k.mp4` (`156 MB`)

---

## 1. Problem Statement & Real-World Impact (Criterion 1)

- **Genuine Painful Problem:** Every night, Bangladeshi regional banks, hospitals, SMEs, and universities (personified by *Arif*, lone IT officer at a 150-person Gazipur garment factory) suffer automated credential stuffing, `.env` recon, and exploit scans—yet cannot deploy commercial SIEMs/SOCs due to three walls:
  1. **Cost:** Commercial SIEMs + 24/7 staffing cost **\$50,000–\$250,000/year**.
  2. **Sovereignty:** Cloud SOCs force patient, payroll, and institutional logs onto foreign servers.
  3. **Language & Skill Gap:** Alert tools flood junior sysadmins with cryptic English log dumps.
- **Target Users & Measurable Impact:**
  - *Primary users:* Under-staffed IT admins and campus/hospital/SME security operators in Bangladesh and emerging markets.
  - *Verified impact metrics:* **`32.03 ms`** median steady-state deterministic triage (`0` bytes external cloud egress), **`1,000/1,000` (`0` errors)** burst event ingestion in `12.08s`, **`200 -> 1`** atomic flood deduplication, and **100% English + native Bengali (`বাংলা`)** operator triage parity.

---

## 2. Working Prototype & Live Demo Plan (Criterion 2 — Heaviest Weight)

- **5 Live Coordinated Microservices (All Verified):**
  - Core Event Bus & API (`:8000`), Deception Honeypot (`:8081`), API Abuse Guard Reverse Proxy (`:8082`), Allowlisted Discovery Scanner (`:8083`), and React 19 Operator Console (`:3000`, plus static fallback UI on [`https://prohori-ai.vercel.app`](https://prohori-ai.vercel.app)).
- **Rock-Solid Core Demo Sequence (~2.5 minutes live):**
  1. Launch `.\start_all.bat` before going on stage and confirm header **On-Prem Sovereign Mode** pill (`:8000` health green).
  2. Click **Run demo (`Shift+D`)** (or run `.venv\Scripts\python.exe scripts/demo_replay.py`) → watch live honeypot & rate-limiter alerts stream over `/stream` WebSockets in sub-second time.
  3. Select the top critical alert → inspect MITRE `[T1110.001]` / CVE citations + PII-scrubbed payload → toggle **বাংলা (`Shift+L`)** to reveal full Bengali narrative & actionable containment steps → click a preset question in **Ask AI Analyst**.
  4. Click **Approve Defense** → show persistent denylist block (`BlockedIPRecord`) and open **Audit Trail (`Shift+A`)** confirming `COUNTERMEASURE_APPROVED`.
- **Stage Fail-Safe Backup:** Play `docs/backup/prohori_demo_with_titles_4k.mp4` (`162 MB`) or demo on [`https://prohori-ai.vercel.app`](https://prohori-ai.vercel.app) (static fallback mode cleanly loads curated alerts + deterministic offline EN/BN analyst answers without crashing).

---

## 3. Innovation & Uniqueness (Criterion 3)

1. **Dual-Plane AI Architecture (Honesty + Speed):** Combines a deterministic **32 ms** zero-hallucination offline RAG engine (handling alert volume and air-gapped networks cleanly) with opt-in local **Ollama `llama3.2`** (`30s` circuit breaker) or opt-in cloud LLMs—never forcing heavy GPUs or cloud keys to work.
2. **Citation Grounding Validator (`analyst/core/validator.py`):** Post-inference verifier automatically strips any LLM-fabricated MITRE/CVE ID (proven live when it caught invented `T1490.001` while keeping valid `T1490`).
3. **Zero-Lockout Human-in-the-Loop Containment:** Enforces edge HTTP `403`/`429` blocks persisted in SQL (`BlockedIPRecord`) while explicitly protecting caller IPs and `ADMIN_ALLOWLIST_IPS` CIDRs from self-lockout, and treats host OS `iptables`/`UFW` commands as copy-only safety playbooks.
4. **Native Bengali (`বাংলা`) SOC Parity:** Built first-class alongside English—not bolted-on post-translation chrome.

---

## 4. Technical Complexity, DB Design & Team Ownership (Criterion 4)

- **Relational Schema (`api/app/db_models.py` & `api/app/audit.py`, SQLite WAL dev / PostgreSQL 16 + pgvector prod):**
  1. `events` (`EventRecord`): `UUID PK`, indexed `(source, severity)` & `(ts, severity)`, `details` (`JSON`/`JSONB` scrubbed via `analyst/redaction.py`), `analyst` verdict JSON.
  2. `incidents` (`IncidentRecord`): `UUID PK`, deterministic `incident_id` (`INC-2026-<SHA256[:6]>` avoiding sequential race collisions), `source_ip`, `status` (`ACTIVE`/`CONTAINED`/`RESOLVED`), `event_count`, `summary_en`, `summary_bn`, `event_ids`.
  3. `blocked_ips` (`BlockedIPRecord`): persistent IP denylist with `ttl_seconds` `expires_at`, `action_id`, `operator_id`, `active` flag restored automatically on API startup.
  4. `audit_logs` (`AuditRecordModel`): append-only ledger logging `action_type`, `actor`, `input_event_id`, `model_used`, `citations`, `verdict`, `human_approved`, `operator_id`.
- **Hardened Engineering Details Judges Respect:**
  - `64`-shard `asyncio.Lock` deduplication collapsing `200` duplicate flood requests into `1` row cleanly (`0` `InvalidRequestError`).
  - Shared `sensors/ip_utils.py` right-to-left `X-Forwarded-For` parsing (`TRUSTED_PROXY_IPS`) blocking trivial IP framing.
  - Discovery Scanner (`:8083`) SSRF + CRLF guards unwrapping IPv4-mapped IPv6 (`::ffff:169.254.169.254`) and blocking metadata endpoints before socket dial.
- **Per-Member 45-Second Explanation Map (`TEAM.md` — all 5 DIU CSE members):**
  1. **Mahamudol Hasan Rahat (Team Lead & System Architect):** FastAPI Event Bus (`:8000`), `db_models.py` ORM, async Layer-2 LAN ARP discovery (`asyncio.to_thread` fix cutting test runtime `62.8s -> 14.56s`), WebSocket `/stream`, GitHub ops.
  2. **Fahim Safwan (Co-Lead & Microservices/QA):** Isolated Deception (`:8081`), Abuse Guard reverse proxy (`:8082`, sliding-window limiter + persistent denylist), Docker/test harness (`63/63` pytest + `1,000`-event load benchmark).
  3. **Adnan Sami (AI / ML Engineer):** Dual-plane triage (`offline.py` 32 ms RAG vs `ollama.py` 30s circuit breaker), STIX 2.1 MITRE & CVE ingestion, `validator.py` hallucination filter, `redaction.py` secret scrubber, `/sovereignty/toggle` egress killswitch.
  4. **AS Nehal (Product / UX Designer):** 2-column Operator Console information hierarchy, 5-second comprehension flows, guided Ask AI Analyst suggestion chips, HITL safety workflow.
  5. **Rajimul Islam (Product / UX Designer):** Strict `90/10` Navy/Cream/Coral (`#14213D` / `#F4EDE0` / `#FF6258`) visual token system (`scripts/check_palette.py` 100%), offline bundled fonts, EN/বাংলা layout parity, WCAG accessibility (`10/10` Chrome QA).

---

## 5. UI/UX & Usability Highlights (Criterion 5)

- Designed around **5-second alert comprehension**: severity + plain-English/Bangla incident title + grounded `[MITRE]` badge + one-click **Approve Defense** without nested configuration mazes.
- Offline bundled fonts & `0` external tracker requests so the console loads deterministically on restricted networks (`10/10` Playwright UI pass, `0` Oxlint issues, `0` TypeScript errors).

---

## 6. Feasibility, Scalability & Sustainability Model (Criterion 6)

*(Note: Infrastructure costs and pricing below are transparent architectural planning estimates / initial commercial hypotheses, not audited SaaS revenue.)*

| Deployment Scale | Architecture Topology | Measured / Expected Capacity | Est. Monthly Infra Cost (Planning) |
|---|---|---|---|
| **Pilot (`100` endpoints / 1 campus or SME)** | Docker Compose (`infra/docker-compose.yml`) on 1 node (`2–4 vCPU / 4–8 GB RAM`) + SQLite WAL or local Postgres | Measured single-node throughput: `82.8 ingest req/s` (`~7.1M` alerts/day capacity), `112 reads/s` | **\$0** (existing Linux/Windows server) or **\$18–\$35/mo** VPS (`~2,200–4,200 BDT/mo`) |
| **Mid-Market (`1,000` endpoints / 5–10 campuses)** | Dedicated FastAPI API (`2` uvicorn workers) + Managed PostgreSQL 16 + `pgvector` embeddings + Redis Streams dedup cache | `~400–600 req/s`, partitioned `events` by month | **\$85–\$150/mo** (`~10.2k–18k BDT/mo`) |
| **Scale (`10,000` endpoints / national multi-tenant)** | Horizontal stateless sensor proxies at branch edges + Kafka/Redis ingestion queue + multi-AZ Postgres/`pgvector` + optional quantized GPU/NPU Ollama cluster (`Llama 3.2`) | `5,000+ req/s` aggregate across regional collectors; telemetry stays local per tenant | **\$320–\$580/mo** (`~38.5k–70k BDT/mo`, **< \$0.06/endpoint/mo**) |

- **Practical Sustainability & GTM Model (Dual-Tier Open Core):**
  1. **Community Edition (Free, Open Source):** Self-hostable core console, 3 sensors, deterministic offline RAG, and Bengali parity for universities, NGOs, and SMEs.
  2. **Enterprise Compliance & Managed Support (Commercial Hypothesis):** **`\$99/month` hosted SaaS** or **`\$1,200/node/year` air-gapped on-prem support** for regulated banks/telecoms (Bangladesh Bank / National Cyber Security Act audit exports, custom SIEM/syslog connectors, 24/7 SLA).

---

## 7. 10-Minute Presentation Script & Q&A Pacing (`6:30 Pitch + 3:30 Q&A`)

### Exact Timeboxed Agenda (Finish Presentation by `6:30`!)

| Window | Duration | Presenter Lead | Focus | Screen / Action |
|---|---|---|---|---|
| **0:00 – 1:00** | `60s` | **Rahat / Narrative Lead** | **Problem & Persona (Arif in Gazipur)** | Slide 1–2 (`1,420 Unread` alerts, `\$50k–\$250k` cost, sovereignty, English barrier) |
| **1:00 – 2:00** | `60s` | **Fahim** | **Solution & 3-Sensor Architecture** | Slide 3–4 (`:8081`, `:8082`, `:8083` -> `:8000` PII scrub -> Dual AI -> `:3000`) |
| **2:00 – 4:30** | `150s` | **Fahim / Nehal (Driver)** | **Live 5-Service Console Demo** | **Run demo** -> inspect WebSocket alert + `[T1110.001]` -> toggle **বাংলা** -> ask analyst -> **Approve Defense** -> **Audit Trail (`Shift+A`)** |
| **4:30 – 5:45** | `75s` | **Adnan & Rajimul** | **Technical Depth, Security & `100->10k` Scale** | Show grounded RAG vs Ollama circuit breaker, `4`-table DB schema, `63/63` tests, `0` CVEs, `82.8 req/s` benchmark, `\$0.06/endpoint` scale |
| **5:45 – 6:30** | `45s` | **Rahat** | **Team Ownership & Business Close** | Slide 7–8 (Team Orionids DIU CSE, Open Core + Enterprise tier, QR code) |
| **6:30 – 10:00** | `210s` | **Team Rotation (Role-Matched)** | **Strict Judge Q&A** | Route infra/DB questions to **Rahat/Fahim**, AI/RAG to **Adnan**, UI/Bangla to **Nehal/Rajimul**. |

### Tough Edge-Case Judge Q&A (Ready 20-Second Honest Answers)

**Q1: If `pgvector` isn't actively computing dense embeddings today, why mention it?**  
*A:* *"Our PostgreSQL Docker Compose schema (`db_models.py` + `infra/`) provisions `pgvector` ready for multi-million-row enterprise scale, while active retrieval today uses normalized token overlap + exact MITRE/CVE ID boosting so any institution gets `32.03 ms` triage on CPU with zero GPU cost."*

**Q2: Does clicking 'Approve Defense' run `iptables` directly on Linux/Windows hosts?**  
*A:* *"Deliberately no—autonomous shell execution from a web backend is an unacceptable risk. Clicking Approve atomically persists the attacker IP to `blocked_ips` and activates HTTP `403`/`429` enforcement inside our `:8082` Abuse Guard reverse proxy & API middleware, while generating copy-ready `iptables`/`UFW`/Cisco ACL rules for host firewall teams."*

**Q3: Has your Ollama Bangla output been verified by native cybersecurity reviewers?**  
*A:* *"Deterministic Bangla templates cover core triage alerts cleanly, while free-form neural translations from small 3B local models (`llama3.2`) await formal native-speaker sign-off inside our 10-scenario rubric in `docs/BANGLA_REVIEW.md`—we never claim unverified linguistic perfection."*

**Q4: What happens if Ollama crashes or someone tries `X-Forwarded-For` / SSRF bypasses?**  
*A:* *"Verified by unit tests (`63/63`): Ollama trips a `30s` circuit breaker after `1s` connect timeout and falls back to offline RAG; `sensors/ip_utils.py` walks `XFF` right-to-left only from `TRUSTED_PROXY_IPS`; and `:8083` unwraps IPv4-mapped IPv6 (`::ffff:169.254.169.254`) and blocks metadata/CRLF before opening a socket."*
