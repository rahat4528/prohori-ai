# URL Links & One-Line Tool Answers — Prohori AI ("প্রহরী")

---

## 1. All Relevant Project, Deployment & Tool URLs

| Resource / Tool | Verified URL |
| --- | --- |
| **GitHub Repository** | [https://github.com/rahat4528/prohori-ai](https://github.com/rahat4528/prohori-ai) |
| **Live Production Web Console (Vercel)** | [https://prohori-ai.vercel.app](https://prohori-ai.vercel.app) |
| **Render Cloud Blueprint (`exs-dbrh0kec6qcc73dstli0`)** | [https://dashboard.render.com/blueprints/exs-dbrh0kec6qcc73dstli0](https://dashboard.render.com/blueprints/exs-dbrh0kec6qcc73dstli0) |
| **Local Web Console / API / Swagger Docs** | `http://localhost:3000` &bull; `http://127.0.0.1:8000/healthz` &bull; `http://127.0.0.1:8000/docs` |
| **Git / Python / Node.js Downloads** | [https://git-scm.com/downloads](https://git-scm.com/downloads) &bull; [https://www.python.org/downloads/](https://www.python.org/downloads/) &bull; [https://nodejs.org/](https://nodejs.org/) |
| **FastAPI & Uvicorn** | [https://fastapi.tiangolo.com/](https://fastapi.tiangolo.com/) &bull; [https://www.uvicorn.org/](https://www.uvicorn.org/) |
| **Pydantic & pydantic-settings** | [https://docs.pydantic.dev/latest/](https://docs.pydantic.dev/latest/) |
| **SQLAlchemy 2.0 & PostgreSQL / pgvector** | [https://docs.sqlalchemy.org/](https://docs.sqlalchemy.org/) &bull; [https://github.com/pgvector/pgvector](https://github.com/pgvector/pgvector) |
| **React 19, TypeScript & Vite** | [https://react.dev/](https://react.dev/) &bull; [https://www.typescriptlang.org/](https://www.typescriptlang.org/) &bull; [https://vite.dev/](https://vite.dev/) |
| **Lucide Icons & Oxlint** | [https://lucide.dev/](https://lucide.dev/) &bull; [https://oxc.rs/docs/guide/usage/linter](https://oxc.rs/docs/guide/usage/linter) |
| **Ollama (Local LLM) & Llama 3.2** | [https://ollama.com/](https://ollama.com/) &bull; [https://ollama.com/library/llama3.2](https://ollama.com/library/llama3.2) |
| **Google Gemini API & Groq API** | [https://ai.google.dev/](https://ai.google.dev/) &bull; [https://console.groq.com/docs](https://console.groq.com/docs) |
| **MITRE ATT&CK & NIST NVD CVE** | [https://attack.mitre.org/](https://attack.mitre.org/) &bull; [https://nvd.nist.gov/](https://nvd.nist.gov/) |
| **Docker Compose & Render / Vercel Docs** | [https://docs.docker.com/compose/](https://docs.docker.com/compose/) &bull; [https://render.com/docs](https://render.com/docs) &bull; [https://vercel.com/docs](https://vercel.com/docs) |
| **pytest, Ruff, Mypy, pip-audit, Playwright** | [https://docs.pytest.org/](https://docs.pytest.org/) &bull; [https://docs.astral.sh/ruff/](https://docs.astral.sh/ruff/) &bull; [https://mypy.readthedocs.io/](https://mypy.readthedocs.io/) &bull; [https://playwright.dev/python/](https://playwright.dev/python/) |

---

## 2. One-Line Tool Answers (What It Does / Why Used / Why In Project)

1. **Git & GitHub:** Distributed version control and remote host storing `rahat4528/prohori-ai` for reproducible clones, branch isolation, and Render/Vercel CI deploys.
2. **Python 3.13 & venv:** Core backend/sensor language and `.venv` environment isolator running FastAPI, async DB drivers, sensors, AI agents, and QA tests cleanly.
3. **FastAPI:** High-speed async Python web framework powering the `:8000` Event Ingestion Bus, 18+ REST endpoints, OpenAPI `/docs`, and `/stream` WebSockets.
4. **Uvicorn (`[standard]`):** Lightning-fast ASGI server running the main Event API and all three defensive sensor microservices concurrently.
5. **Pydantic & `pydantic-settings`:** Strict type-validation engine enforcing schemas on incoming alerts/requests and loading `.env` settings (`Settings`, `ConfigDict`) safely.
6. **SQLAlchemy 2.0 (Async ORM):** Typed database layer storing `EventRecord`, `IncidentRecord`, `AuditRecordModel`, and persistent `BlockedIPRecord` rows across SQLite and PostgreSQL.
7. **`aiosqlite` & SQLite (WAL mode):** Zero-config embedded async SQLite driver enabling instant local evaluation with WAL concurrency and automatic PostgreSQL fallback.
8. **PostgreSQL 16, `asyncpg` & `pgvector`:** Production relational + vector-extension database backend ready for enterprise multi-container deployment in `infra/docker-compose.yml`.
9. **`httpx` & `websockets`:** Async HTTP client/proxy (used by sensors and tests) and duplex WebSocket library streaming live alerts to the Operator Console.
10. **`python-dotenv` & `.env.example`:** Environment config loader cleanly separating secrets (`PROHORI_API_KEY`, optional cloud keys) from tracked source files.
11. **Deterministic Offline RAG Engine (`knowledge/retriever.py`):** Zero-dependency normalized token retrieval over local MITRE ATT&CK STIX & NVD CVE docs, delivering 32ms offline triage with zero hallucinations.
12. **MITRE ATT&CK STIX 2.1 & NVD CVE Store:** Curated security knowledge base grounding AI verdicts in verified real-world identifiers like `[T1110.001]` and `[CVE-2023-38606]`.
13. **PII & Secret Redaction (`analyst/redaction.py`):** Mandatory regex/key scrubber stripping passwords, JWTs, emails, Bearer tokens, and vendor API keys before storage or LLM calls.
14. **Ollama (`llama3.2`):** Optional local neural LLM daemon providing multi-paragraph CPU reasoning with a 30s circuit breaker and 100% on-premises data sovereignty.
15. **Google Gemini & Groq Providers (Optional):** Cloud LLM adapters gated behind `SOVEREIGNTY_STATE["cloud_egress_blocked"]` so external traffic stays strictly opt-in.
16. **Deception Sensor (`sensors/deception`, `:8081`):** Isolated simulated login & recon decoy trap (`.env`, `/wp-login.php`) containing zero shell execution to safely detect brute-force probes.
17. **API Abuse Guard (`sensors/ratelimiter`, `:8082`):** Sliding-window reverse proxy escalating floods to HTTP `429` and enforcing DB-persisted HITL denylist blocks (`403`) with CIDR anti-lockout.
18. **Asset Discovery Sensor (`sensors/discovery`, `:8083`):** Strictly allowlisted TCP port/CVE scanner (`DISCOVERY_ALLOWLIST`) blocking off-list IPs, cloud metadata SSRF, and CRLF injection (`403`).
19. **Trusted-Proxy IP Utility (`sensors/ip_utils.py`):** Right-to-left `X-Forwarded-For` parser ignoring spoofed headers unless the direct peer matches `TRUSTED_PROXY_IPS`.
20. **React 19 + TypeScript (`web/`):** Strictly typed frontend UI framework powering the 2-column Operator Console, live alert dossier, and bilingual English/বাংলা switcher.
21. **Vite (`v8.3.x`) & `lucide-react`:** Sub-second frontend dev server/bundler and crisp SVG icon pack bundled offline with zero external Google Fonts egress.
22. **Node.js & npm:** JavaScript runtime and package manager installing frontend packages (`npm --prefix web install`) and running builds/linters.
23. **Docker & Docker Compose (`infra/docker-compose.yml`):** 6-container deployment spec packaging Postgres, API, all 3 sensors, and Nginx-served web UI reproducibly.
24. **Render (`render.yaml`) & Vercel (`vercel.json`):** Cloud PaaS deployment specs hosting the public React console (`prohori-ai.vercel.app`) and FastAPI backend blueprint.
25. **pytest, Ruff, Mypy & Oxlint:** Automated verification suite checking 63 unit/security tests, zero Python lint errors, zero static type errors across 80 files, and zero frontend lint issues.
26. **`pip-audit`, `npm audit` & Playwright:** Security scanners verifying `0` known backend/frontend CVEs plus headless Chromium E2E UI verification (`10/10` pass) and printable PDF generation.
