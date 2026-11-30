"""Generate the Prohori AI Complete Study Guide PDF and Concise Presentation PPTX."""

from pathlib import Path

from PIL import Image
from playwright.sync_api import sync_playwright
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

OUT_DIR = Path(__file__).resolve().parent
ROOT_DIR = OUT_DIR.parent.parent
DOCS_DIR = ROOT_DIR / "docs"
PDF_PATH = OUT_DIR / "Prohori_AI_Complete_Study_Guide.pdf"
PPTX_PATH = OUT_DIR / "Prohori_AI_Presentation.pptx"


def build_study_pdf() -> None:
    html = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<title>Prohori AI ("প্রহরী") — Complete Study Guide</title>
<style>
  @page {
    size: A4;
    margin: 15mm 14mm 15mm 14mm;
    @bottom-left {
      content: "Prohori AI — Complete Tools, GitHub Install, Script & Q&A Study Guide";
      font-size: 8pt;
      color: #64748b;
      font-family: "Segoe UI", Arial, sans-serif;
    }
    @bottom-right {
      content: "Page " counter(page) " of " counter(pages);
      font-size: 8pt;
      color: #64748b;
      font-family: "Segoe UI", Arial, sans-serif;
    }
  }
  * { box-sizing: border-box; }
  body {
    font-family: "Segoe UI", -apple-system, BlinkMacSystemFont, Roboto, Arial, sans-serif;
    color: #14213d;
    line-height: 1.48;
    font-size: 9.3pt;
    margin: 0;
  }
  a { color: #0369a1; text-decoration: underline; word-break: break-word; }
  code {
    background: #f1f5f9;
    border: 1px solid #e2e8f0;
    padding: 1px 4px;
    border-radius: 3px;
    font-family: Consolas, "Courier New", monospace;
    font-size: 8.3pt;
  }
  pre {
    background: #14213d;
    color: #f4ede0;
    padding: 9px 11px;
    border-radius: 6px;
    font-family: Consolas, "Courier New", monospace;
    font-size: 8pt;
    line-height: 1.42;
    white-space: pre-wrap;
    margin: 7px 0 11px;
  }
  .cover {
    background: #14213d;
    color: #f4ede0;
    padding: 20px 22px;
    border-radius: 10px;
    border-left: 7px solid #ff6258;
    margin-bottom: 14px;
  }
  .cover .tag {
    color: #ff6258;
    font-size: 8.5pt;
    font-weight: 800;
    text-transform: uppercase;
    letter-spacing: 1px;
    margin-bottom: 6px;
  }
  .cover h1 { margin: 0 0 8px; font-size: 20pt; line-height: 1.2; }
  .cover p { margin: 0; color: #e2e8f0; font-size: 9.8pt; }
  .kpi-row {
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: 8px;
    margin-bottom: 14px;
  }
  .kpi {
    background: #f4ede0;
    border: 1px solid #cbd5e1;
    border-top: 3px solid #ff6258;
    border-radius: 6px;
    padding: 8px 10px;
    text-align: center;
  }
  .kpi .val { font-size: 13.5pt; font-weight: 800; color: #14213d; }
  .kpi .lbl { font-size: 7.4pt; color: #334155; text-transform: uppercase; font-weight: 700; }
  h2 {
    font-size: 12.8pt;
    color: #14213d;
    border-bottom: 2px solid #ff6258;
    padding-bottom: 4px;
    margin: 16px 0 9px;
    page-break-after: avoid;
  }
  .callout {
    background: #fff7ed;
    border: 1px solid #fed7aa;
    border-left: 4px solid #ff6258;
    border-radius: 5px;
    padding: 8px 11px;
    margin: 9px 0;
  }
  table {
    width: 100%;
    border-collapse: collapse;
    margin: 7px 0 13px;
    font-size: 8.2pt;
  }
  th {
    background: #14213d;
    color: #f4ede0;
    text-align: left;
    padding: 6px 7px;
    font-weight: 700;
  }
  td {
    border: 1px solid #cbd5e1;
    padding: 5.5px 7px;
    vertical-align: top;
  }
  tr:nth-child(even) td { background: #f8fafc; }
  tr, .callout, .script-box { break-inside: avoid; }
  .script-box {
    background: #f8fafc;
    border: 1px solid #cbd5e1;
    border-left: 5px solid #ff6258;
    border-radius: 6px;
    padding: 6px 10px;
    margin: 5.5px 0;
    font-size: 8.6pt;
    line-height: 1.38;
  }
  .script-box h4 {
    margin: 0 0 2px;
    color: #14213d;
    font-size: 8.6pt;
    text-transform: uppercase;
  }
  .script-box p { margin: 2px 0 0; }
  .page-break { page-break-before: always; }
  ol, ul { margin: 5px 0 10px 18px; padding: 0; }
  li { margin-bottom: 4px; }
</style>
</head>
<body>

<div class="cover">
  <div class="tag">Complete Zero-to-Hero Study &amp; Architecture Manual · Team Orionids (DIU)</div>
  <h1>Prohori AI ("প্রহরী") — Bilingual AI SOC Analyst</h1>
  <p>A complete self-study guide assuming zero prior knowledge: plain-English architecture, every tool explained, step-by-step GitHub installation, clickable URLs, live demo speaking script, and 1-line viva Q&amp;A.</p>
</div>

<div class="kpi-row">
  <div class="kpi"><div class="val">63 / 63</div><div class="lbl">Pytest Suite Passing</div></div>
  <div class="kpi"><div class="val">32.03 ms</div><div class="lbl">Median Offline Triage</div></div>
  <div class="kpi"><div class="val">0 CVEs</div><div class="lbl">pip-audit &amp; npm audit</div></div>
  <div class="kpi"><div class="val">EN / বাংলা</div><div class="lbl">100% Bilingual Parity</div></div>
</div>

<h2>1. Project Overview (Assuming Zero Prior Knowledge)</h2>
<p><strong>What problem does Prohori AI solve?</strong> Hospitals, factories, regional banks, and universities face thousands of automated cyber probes every night, but enterprise SIEM/SOC platforms cost $50,000–$250,000/year, require 24/7 analysts, send sensitive logs to foreign clouds, and output cryptic English-only alerts.</p>
<p><strong>How Prohori AI works in simple steps:</strong></p>
<ol>
  <li><strong>3 Defensive Lab Sensors Watch Traffic:</strong> A fake login decoy <em>Deception Honeypot</em> (<code>:8081</code>), a flood-blocking <em>API Abuse Guard</em> (<code>:8082</code>), and an allowlisted <em>Asset Discovery Scanner</em> (<code>:8083</code>).</li>
  <li><strong>Unified Event Bus Sanitizes &amp; Stores (<code>:8000</code>):</strong> FastAPI receives events, scrubs passwords/tokens/emails via <code>analyst/redaction.py</code>, groups flood duplicates, and saves rows in SQLite (or PostgreSQL).</li>
  <li><strong>Dual-Plane AI Analyzes Offline in Both Languages:</strong> Instant deterministic RAG matches real <code>MITRE ATT&amp;CK</code> &amp; <code>NVD CVE</code> records in ~32 ms, generating plain explanations in <strong>English &amp; Bengali (বাংলা)</strong>. Local <code>Ollama (llama3.2)</code> or opt-in cloud LLMs can add deeper reasoning when enabled.</li>
  <li><strong>Human-in-the-Loop Operator Console (<code>:3000</code>):</strong> A React web console streams live alerts over WebSockets, lets staff ask questions (including firewall rules), and blocks attackers ONLY when a human clicks <strong>"Approve Defense"</strong> — recording every decision in an append-only <code>audit_logs</code> ledger.</li>
</ol>

<div class="callout">
  <strong>Security Architecture Highlights (Verified Nov 27, 2026):</strong> Opt-in <code>PROHORI_API_KEY</code> protects all write/control/WebSocket endpoints; <code>DISCOVERY_ALLOWLIST</code> blocks external scans, cloud metadata SSRF, IPv4-mapped IPv6 bypasses, and CRLF header injection; <code>TRUSTED_PROXY_IPS</code> prevents <code>X-Forwarded-For</code> spoofing; and operator blocks persist across restarts via <code>BlockedIPRecord</code>.
</div>

<h2>2. Complete Tool Stack Explained (What It Is &amp; Why Used)</h2>
<table>
  <thead>
    <tr><th style="width:20%;">Tool / Technology</th><th style="width:27%;">What It Is</th><th style="width:53%;">Why It Is Used &amp; Where It Appears in Prohori AI</th></tr>
  </thead>
  <tbody>
    <tr><td><strong>Git &amp; GitHub</strong></td><td>Distributed version control and remote repo host.</td><td>Tracks source code, docs, and CI blueprints at <code>github.com/rahat4528/prohori-ai</code> for clean cloning and Render/Vercel deploys.</td></tr>
    <tr><td><strong>Python 3.13 &amp; venv</strong></td><td>Backend programming runtime and isolated <code>.venv/</code> container.</td><td>Runs the FastAPI Event Bus, AI agents, all 3 microservices, and automated test scripts cleanly.</td></tr>
    <tr><td><strong>FastAPI &amp; Uvicorn</strong></td><td>High-speed async Python web framework &amp; ASGI server.</td><td>Serves 18+ REST endpoints, Swagger <code>/docs</code>, SSE streaming, <code>/stream</code> WebSockets (<code>:8000</code>), and sensors (<code>:8081–8083</code>).</td></tr>
    <tr><td><strong>Pydantic &amp; pydantic-settings</strong></td><td>Runtime schema validator and <code>.env</code> config loader.</td><td>Validates incoming alerts/requests and reads typed environment config safely from <code>.env</code>.</td></tr>
    <tr><td><strong>SQLAlchemy 2.0 (Async)</strong></td><td>Typed ORM mapping Python classes to relational tables.</td><td>Persists <code>EventRecord</code>, <code>IncidentRecord</code>, <code>AuditRecordModel</code>, and persistent <code>BlockedIPRecord</code> across SQLite &amp; PostgreSQL.</td></tr>
    <tr><td><strong>aiosqlite &amp; SQLite (WAL)</strong></td><td>Async embedded file database with Write-Ahead Logging.</td><td>Zero-config default database (<code>prohori.db</code>) supporting concurrent writes and instant clean-PC demo startup.</td></tr>
    <tr><td><strong>PostgreSQL 16, asyncpg &amp; pgvector</strong></td><td>Production SQL database + vector similarity extension.</td><td>Enterprise database provisioned in <code>infra/docker-compose.yml</code> when deploying beyond local SQLite.</td></tr>
    <tr><td><strong>httpx &amp; websockets</strong></td><td>Async HTTP client/reverse proxy &amp; duplex WebSocket library.</td><td>Powers sensor-to-API forwarding, Abuse Guard proxying, Playwright/pytest checks, and live console streams.</td></tr>
    <tr><td><strong>Deterministic Offline RAG</strong></td><td>Local token retrieval + ID boosting over STIX/NVD files.</td><td>Matches events to curated MITRE ATT&amp;CK &amp; CVE IDs (e.g. <code>T1110.001</code>) in ~32 ms with zero hallucinations or internet.</td></tr>
    <tr><td><strong>Ollama (Llama 3.2) / Gemini / Groq</strong></td><td>Local CPU neural LLM daemon and optional cloud LLM APIs.</td><td>Optional deep incident narrator behind <code>SOVEREIGNTY_STATE["cloud_egress_blocked"]</code> and a 30s circuit breaker.</td></tr>
    <tr><td><strong>PII Scrubber (<code>redaction.py</code>)</strong></td><td>Custom regex and dictionary key redaction engine.</td><td>Strips passwords, JWTs, Bearer tokens, emails, and vendor API keys before DB storage or prompting.</td></tr>
    <tr><td><strong>React 19, TypeScript &amp; Vite</strong></td><td>Modern UI framework, strict static JS typing, and bundler.</td><td>Powers the 2-column Operator Console (<code>web/</code>, <code>:3000</code>) with strict 90/10 Navy/Cream/Coral tokens and offline fonts.</td></tr>
    <tr><td><strong>Node.js, npm &amp; Lucide</strong></td><td>JS runtime, package manager, and SVG icon library.</td><td>Installs frontend packages (<code>npm --prefix web install</code>), builds static assets, and renders crisp security icons.</td></tr>
    <tr><td><strong>Docker Compose</strong></td><td>Multi-container local orchestration tool.</td><td>Spins up 6 isolated containers (<code>db</code>, <code>api</code>, <code>deception</code>, <code>ratelimiter</code>, <code>discovery</code>, <code>web</code>) via <code>infra/docker-compose.yml</code>.</td></tr>
    <tr><td><strong>Render &amp; Vercel</strong></td><td>Cloud PaaS hosting for Python APIs and React SPAs.</td><td>Publishes the live UI (<code>prohori-ai.vercel.app</code>) and backend blueprint (<code>render.yaml</code>).</td></tr>
    <tr><td><strong>pytest, Ruff, Mypy, Oxlint</strong></td><td>Automated test runner, linters, and static type checker.</td><td>Verifies <code>63/63</code> passing tests, 0 Python/JS lint issues, 0 mypy errors across 80 files, and 100% palette compliance.</td></tr>
    <tr><td><strong>pip-audit, npm audit &amp; Playwright</strong></td><td>Dependency CVE auditors and headless browser QA engine.</td><td>Confirms <code>0</code> backend &amp; frontend CVEs, executes 10/10 live Chrome UI walkthrough checks, and generates PDFs.</td></tr>
  </tbody>
</table>

<div class="page-break"></div>
<h2>3. Step-by-Step Installation from GitHub &amp; Environment Setup</h2>
<ol>
  <li><strong>Verify Prerequisites:</strong> Install Git (<a href="https://git-scm.com/downloads">git-scm.com</a>), Python 3.11+ (<a href="https://www.python.org/downloads/">python.org</a>, check <em>Add to PATH</em>), and Node.js 18+ LTS (<a href="https://nodejs.org/">nodejs.org</a>). Confirm: <code>git --version</code> (<code>2.55.0</code> verified), <code>python --version</code>, <code>node --version</code>, <code>npm --version</code>.</li>
  <li><strong>Clone Repository &amp; Copy Environment Template:</strong>
<pre>git clone https://github.com/rahat4528/prohori-ai.git
cd prohori-ai
# (Optional: switch to latest hardened branch: git checkout scania-aps-prediction)
copy .env.example .env    # macOS/Linux: cp .env.example .env</pre>
    <p><em>Zero cloud keys required!</em> Default <code>.env</code> runs 100% locally in offline Sovereign Mode (<code>LLM_PROVIDER=offline</code>). Set <code>PROHORI_API_KEY</code> in production to enforce <code>X-API-Key</code> protection.</p>
  </li>
  <li><strong>Install Backend &amp; Frontend Dependencies:</strong>
<pre># Windows PowerShell:
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
npm --prefix web install

# macOS / Linux:
python3 -m venv .venv &amp;&amp; source .venv/bin/activate
pip install --upgrade pip &amp;&amp; pip install -r requirements.txt &amp;&amp; npm --prefix web install</pre>
  </li>
  <li><strong>Launch the Stack &amp; Run Quality Verification:</strong>
<pre># Windows 1-Click Launcher (starts all 5 services + opens browser at http://localhost:3000):
.\start_all.bat

# Automated Test &amp; Audit Verification (63/63 passing):
.\.venv\Scripts\python.exe -m pytest -v
.\.venv\Scripts\python.exe -m ruff check . &amp;&amp; .\.venv\Scripts\python.exe -m mypy .
npm --prefix web run lint &amp;&amp; npm --prefix web run build</pre>
  </li>
</ol>

<h2>4. All Relevant Clickable URL Links</h2>
<table>
  <thead><tr><th style="width:35%;">Resource / Platform</th><th style="width:65%;">Direct URL</th></tr></thead>
  <tbody>
    <tr><td>GitHub Repository</td><td><a href="https://github.com/rahat4528/prohori-ai">https://github.com/rahat4528/prohori-ai</a></td></tr>
    <tr><td>Live Web Console (Vercel)</td><td><a href="https://prohori-ai.vercel.app">https://prohori-ai.vercel.app</a></td></tr>
    <tr><td>Render Cloud Blueprint</td><td><a href="https://dashboard.render.com/blueprints/exs-dbrh0kec6qcc73dstli0">https://dashboard.render.com/blueprints/exs-dbrh0kec6qcc73dstli0</a></td></tr>
    <tr><td>Local Stack Endpoints</td><td><a href="http://localhost:3000">http://localhost:3000</a> &bull; <a href="http://127.0.0.1:8000/docs">http://127.0.0.1:8000/docs</a> &bull; <a href="http://127.0.0.1:8000/healthz">http://127.0.0.1:8000/healthz</a></td></tr>
    <tr><td>Core Stack Official Docs</td><td><a href="https://fastapi.tiangolo.com/">FastAPI</a> &bull; <a href="https://docs.sqlalchemy.org/">SQLAlchemy</a> &bull; <a href="https://react.dev/">React</a> &bull; <a href="https://vite.dev/">Vite</a> &bull; <a href="https://ollama.com/">Ollama</a> &bull; <a href="https://attack.mitre.org/">MITRE ATT&amp;CK</a> &bull; <a href="https://nvd.nist.gov/">NIST NVD</a></td></tr>
    <tr><td>Installers &amp; QA Tools</td><td><a href="https://git-scm.com/downloads">Git</a> &bull; <a href="https://www.python.org/downloads/">Python</a> &bull; <a href="https://nodejs.org/">Node.js</a> &bull; <a href="https://docs.docker.com/compose/">Docker</a> &bull; <a href="https://docs.pytest.org/">pytest</a> &bull; <a href="https://docs.astral.sh/ruff/">Ruff</a> &bull; <a href="https://mypy.readthedocs.io/">Mypy</a></td></tr>
  </tbody>
</table>

<div class="page-break"></div>
<h2>5. Live Demo Speaking Script (140 Seconds / 308 Spoken Words)</h2>
<p><em>Source: <code>docs/DEMO_VIDEO_SCRIPT.md</code> | Cadence: ~132 words/minute</em></p>
<div class="script-box"><h4>0:00 – 0:18 · Scene 1: Problem &amp; Sovereign Mission</h4><p>"Every thirty-nine seconds, an institution somewhere in the world faces a cyberattack. But regional banks, universities, and hospitals across Bangladesh cannot afford hundred-thousand-dollar commercial SIEMs or twenty-four-seven security teams. Worse, sending internal network logs to foreign clouds violates national data sovereignty. This is <strong>PROHORI AI</strong> — Bangladesh's first self-hostable, bilingual AI SOC analyst, engineered to deliver autonomous cyber defense entirely on local infrastructure."</p></div>
<div class="script-box"><h4>0:18 – 0:38 · Scene 2: Layer-2 Asset Discovery [Click Devices &rarr; Scan LAN]</h4><p>"Before defending a perimeter, you must know what is on your network. Prohori features automated Layer-Two ARP asset discovery. With a single click, it scans the local subnet, identifying workstations, routers, and IoT devices with zero agents required. Unknown or rogue devices are cataloged immediately, establishing an authoritative baseline in seconds."</p></div>
<div class="script-box"><h4>0:38 – 0:56 · Scene 3: Multi-Sensor Attack Ingestion [Click Run Demo]</h4><p>"Now, let's watch Prohori respond to an active multi-vector attack. As adversaries probe our perimeter, our edge sensors respond. Our deception honeypot traps unauthorized credential probes, while our rate limiter blocks aggressive reconnaissance floods. In under thirty-five milliseconds, raw telemetry is ingested, scrubbed of passwords and secrets, and streamed live to the operator."</p></div>
<div class="script-box"><h4>0:56 – 1:18 · Scene 4: Grounded AI Triage &amp; MITRE Citations</h4><p>"Here is Prohori's greatest breakthrough: hallucination-free, explainable AI. Operating through an on-premise Offline RAG engine, Prohori reconciles threat severity by cross-referencing telemetry with curated MITRE ATT&amp;CK techniques and NVD CVE records. Every single diagnostic claim is backed by verified technique citations like <strong>T-eleven-ten</strong>. No hallucinations—only grounded, defensible intelligence."</p></div>
<div class="script-box"><h4>1:18 – 1:38 · Scene 5: Native Bengali Parity [Click Bangla Toggle]</h4><p>"Traditional security tools overwhelm junior sysadmins with cryptic English telemetry. Prohori bridges this national talent gap with one-hundred-percent native Bengali linguistic parity. At the touch of a button, root causes, impact assessments, and remediation playbooks are translated into clear, professional Bangla—empowering local IT administrators across regional institutions to respond with confidence."</p></div>
<div class="script-box"><h4>1:38 – 1:56 · Scene 6: Human-in-the-Loop Containment [Click Approve Defense]</h4><p>"Responsible AI is non-negotiable. Prohori strictly enforces Human-in-the-Loop governance. It never executes destructive autonomous actions. Instead, the AI generates precision OS-level containment scripts—such as iptables rules or Windows firewall commands—and pauses for operator approval. When the analyst clicks <strong>'Approve Defense'</strong>, the adversary is instantly severed at the firewall."</p></div>
<div class="script-box"><h4>1:56 – 2:20 · Scenes 7–8: Audit Ledger &amp; Sovereign Vision [Open Audit Log &rarr; Pitch Deck]</h4><p>"For compliance and forensic accountability, every event triage, prompt trace, model version, and human approval is cryptographically committed to an immutable, append-only audit ledger. Institutional leadership and auditors can verify exactly why an alert was triggered and who authorized containment. <strong>PROHORI AI</strong>: one-hundred-percent sovereign, self-hostable in under five minutes, and accessible in our mother tongue. Empowering Bangladesh with resilient digital defense. Thank you."</p></div>

<div class="page-break"></div>
<h2>6. One-Line Answers for Every Tool (What / Why / Where Used)</h2>
<table>
  <thead><tr><th style="width:23%;">Tool / Module</th><th style="width:77%;">One-Line Answer (What It Does + Why Used + Why It Appears Here)</th></tr></thead>
  <tbody>
    <tr><td><strong>Git &amp; GitHub</strong></td><td>Version control and remote host storing <code>rahat4528/prohori-ai</code> for clean cloning, branch isolation, and CI deploys.</td></tr>
    <tr><td><strong>Python 3.13 &amp; venv</strong></td><td>Core backend language and isolated <code>.venv/</code> container running FastAPI, sensors, AI agents, and automated tests cleanly.</td></tr>
    <tr><td><strong>FastAPI &amp; Uvicorn</strong></td><td>Async Python API framework and ASGI server running the <code>:8000</code> ingestion bus, 18+ endpoints, and 3 lab sensors.</td></tr>
    <tr><td><strong>Pydantic / pydantic-settings</strong></td><td>Strict data validator enforcing schemas on incoming alert payloads and reading typed configuration from <code>.env</code>.</td></tr>
    <tr><td><strong>SQLAlchemy 2.0 (Async)</strong></td><td>Typed ORM persisting <code>EventRecord</code>, <code>IncidentRecord</code>, <code>AuditRecordModel</code>, and <code>BlockedIPRecord</code> across SQLite and PostgreSQL.</td></tr>
    <tr><td><strong>aiosqlite &amp; SQLite (WAL)</strong></td><td>Zero-setup async embedded database supporting concurrent writes and instant offline demo fallback.</td></tr>
    <tr><td><strong>PostgreSQL 16 &amp; pgvector</strong></td><td>Production relational + vector store configured in <code>infra/docker-compose.yml</code> for enterprise multi-container scaling.</td></tr>
    <tr><td><strong>httpx &amp; WebSockets</strong></td><td>Async HTTP client/proxy used by sensors and live duplex <code>/stream</code> WebSocket broadcasting alerts to browsers.</td></tr>
    <tr><td><strong>Offline RAG (STIX/NVD)</strong></td><td>Zero-egress retrieval matching alerts to verified MITRE ATT&amp;CK &amp; CVE records in ~32 ms without hallucinations.</td></tr>
    <tr><td><strong>Ollama (Llama 3.2)</strong></td><td>Optional local CPU LLM daemon protected by a 30s circuit breaker for sovereign multi-paragraph threat narratives.</td></tr>
    <tr><td><strong>Gemini / Groq (Opt-In)</strong></td><td>Cloud LLM adapters strictly blocked by <code>cloud_egress_blocked=True</code> unless an operator enables cloud mode.</td></tr>
    <tr><td><strong>redaction.py</strong></td><td>Mandatory regex/key scrubber removing passwords, JWTs, emails, and API keys before persistence or prompting.</td></tr>
    <tr><td><strong>Deception Sensor (:8081)</strong></td><td>Simulated decoy login/recon trap containing zero shell execution to safely detect credential probes.</td></tr>
    <tr><td><strong>Abuse Guard (:8082)</strong></td><td>Sliding-window rate limiter returning HTTP <code>429</code> on floods and enforcing DB-persisted HITL blocks (<code>403</code>) with anti-lockout.</td></tr>
    <tr><td><strong>Discovery Sensor (:8083)</strong></td><td>Allowlisted TCP/CVE scanner enforcing <code>DISCOVERY_ALLOWLIST</code>, metadata IPv6-mapped SSRF guards, and CRLF regex validation.</td></tr>
    <tr><td><strong>ip_utils.py</strong></td><td>Right-to-left <code>X-Forwarded-For</code> extractor rejecting spoofed proxy headers unless peer IP is in <code>TRUSTED_PROXY_IPS</code>.</td></tr>
    <tr><td><strong>React 19, TypeScript &amp; Vite</strong></td><td>Strictly typed frontend console stack bundling the bilingual 90/10 Navy/Cream/Coral UI with zero external fonts.</td></tr>
    <tr><td><strong>Docker Compose</strong></td><td>Multi-container deployment spec launching Postgres, API, all 3 sensors, and Nginx console in one command.</td></tr>
    <tr><td><strong>Render &amp; Vercel</strong></td><td>Cloud hosting platforms running the public React console (<code>prohori-ai.vercel.app</code>) and FastAPI blueprint.</td></tr>
    <tr><td><strong>pytest, Ruff, Mypy, Oxlint</strong></td><td>Automated QA gate verifying <code>63/63</code> passing tests, 0 Python/JS lint issues, and 0 static type errors.</td></tr>
    <tr><td><strong>pip-audit, npm audit, Playwright</strong></td><td>Security auditors confirming <code>0</code> CVEs across Python &amp; npm packages plus 10/10 live Chrome UI walkthrough checks.</td></tr>
  </tbody>
</table>

</body>
</html>"""

    with sync_playwright() as p:
        browser = p.chromium.launch(channel="msedge")
        page = browser.new_page()
        page.set_content(html, wait_until="networkidle")
        page.pdf(
            path=str(PDF_PATH),
            format="A4",
            print_background=True,
            display_header_footer=False,
        )
        browser.close()
    print(f"PDF generated: {PDF_PATH} ({PDF_PATH.stat().st_size:,} bytes)")


def add_picture_fit(slide, img_path: Path, left: float, top: float, max_w: float, max_h: float) -> None:
    """Place image preserving exact aspect ratio inside bounding box."""
    with Image.open(img_path) as im:
        iw, ih = im.size
    ratio = min(max_w / iw, max_h / ih)
    w = iw * ratio
    h = ih * ratio
    x = left + (max_w - w) / 2.0
    y = top + (max_h - h) / 2.0
    slide.shapes.add_picture(str(img_path), Inches(x), Inches(y), width=Inches(w), height=Inches(h))


def build_concise_pptx() -> None:
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]

    NAVY = RGBColor(0x14, 0x21, 0x3D)
    CREAM = RGBColor(0xF4, 0xED, 0xE0)
    CORAL = RGBColor(0xFF, 0x62, 0x58)
    SLATE = RGBColor(0x1E, 0x2F, 0x52)

    def set_bg(slide):
        bg = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, Inches(13.333), Inches(7.5))
        bg.fill.solid()
        bg.fill.fore_color.rgb = NAVY
        bg.line.fill.background()

    def add_header(slide, tag: str, title: str):
        tb1 = slide.shapes.add_textbox(Inches(0.65), Inches(0.35), Inches(12.0), Inches(0.3))
        tf1 = tb1.text_frame
        tf1.margin_left = tf1.margin_top = tf1.margin_right = tf1.margin_bottom = 0
        p1 = tf1.paragraphs[0]
        p1.text = tag.upper()
        p1.font.name = "Arial"
        p1.font.size = Pt(11)
        p1.font.bold = True
        p1.font.color.rgb = CORAL

        tb2 = slide.shapes.add_textbox(Inches(0.65), Inches(0.65), Inches(12.0), Inches(0.6))
        tf2 = tb2.text_frame
        tf2.margin_left = tf2.margin_top = tf2.margin_right = tf2.margin_bottom = 0
        p2 = tf2.paragraphs[0]
        p2.text = title
        p2.font.name = "Arial"
        p2.font.size = Pt(26)
        p2.font.bold = True
        p2.font.color.rgb = CREAM

    def add_card(slide, x, y, w, h, fill=CREAM, border=None):
        c = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
        c.fill.solid()
        c.fill.fore_color.rgb = fill
        if border:
            c.line.color.rgb = border
            c.line.width = Pt(1.5)
        else:
            c.line.fill.background()
        return c

    def add_bullets(card, heading: str, bullets: list[str], h_size=13, b_size=14.5, space=12):
        tf = card.text_frame
        tf.word_wrap = True
        tf.vertical_anchor = MSO_ANCHOR.TOP
        tf.margin_left = tf.margin_right = Inches(0.28)
        tf.margin_top = tf.margin_bottom = Inches(0.24)
        p0 = tf.paragraphs[0]
        p0.text = heading
        p0.font.name = "Arial"
        p0.font.size = Pt(h_size)
        p0.font.bold = True
        p0.font.color.rgb = CORAL
        p0.space_after = Pt(10)
        for b in bullets:
            p = tf.add_paragraph()
            p.text = f"• {b}"
            p.font.name = "Arial"
            p.font.size = Pt(b_size)
            p.font.color.rgb = NAVY
            p.space_after = Pt(space)

    def add_notes(slide, txt: str):
        slide.notes_slide.notes_text_frame.text = txt

    # SLIDE 1: Title & Snapshot
    s1 = prs.slides.add_slide(blank)
    set_bg(s1)
    add_header(s1, "Team Orionids · Daffodil International University · SecureAI", 'Prohori AI ("প্রহরী")')
    tb = s1.shapes.add_textbox(Inches(0.65), Inches(1.4), Inches(12.0), Inches(0.6))
    p = tb.text_frame.paragraphs[0]
    p.text = "Self-hostable, bilingual (English + বাংলা) AI SOC analyst engineered for 100% on-premises data sovereignty."
    p.font.name = "Arial"
    p.font.size = Pt(17)
    p.font.color.rgb = CREAM

    kpis = [
        ("63 / 63", "Automated Tests\nPassing Cleanly"),
        ("32.03 ms", "Median Offline\nRAG Triage"),
        ("100%", "English & বাংলা\nLinguistic Parity"),
        ("0 CVEs", "Python & npm\nAudited Nov 2026"),
    ]
    for idx, (v, l) in enumerate(kpis):
        kc = add_card(s1, 0.65 + idx * 3.08, 2.55, 2.88, 2.45, fill=SLATE, border=CORAL)
        tfk = kc.text_frame
        tfk.word_wrap = True
        tfk.vertical_anchor = MSO_ANCHOR.MIDDLE
        pk1 = tfk.paragraphs[0]
        pk1.alignment = PP_ALIGN.CENTER
        pk1.text = v
        pk1.font.name = "Arial"
        pk1.font.size = Pt(32)
        pk1.font.bold = True
        pk1.font.color.rgb = CORAL
        pk1.space_after = Pt(8)
        pk2 = tfk.add_paragraph()
        pk2.alignment = PP_ALIGN.CENTER
        pk2.text = l
        pk2.font.name = "Arial"
        pk2.font.size = Pt(13)
        pk2.font.color.rgb = CREAM
    add_notes(s1, "Scene 1: Prohori AI is Bangladesh's first self-hostable, bilingual AI SOC analyst delivering autonomous cyber defense entirely on local infrastructure.")

    # SLIDE 2: Problem
    s2 = prs.slides.add_slide(blank)
    set_bg(s2)
    add_header(s2, "01 · Why Existing SOC Tools Fail", "Three Barriers Leaving Local Institutions Exposed")
    cards = [
        ("COST BARRIER", "Enterprise SIEMs cost $50k–$250k+/year — unaffordable for SMEs, hospitals, and universities."),
        ("SOVEREIGNTY RISK", "Foreign cloud SOC platforms force sensitive auth logs and network data outside national borders."),
        ("LANGUAGE GAP", "Cryptic English-only alerts overwhelm overnight IT admins with zero native Bengali guidance."),
    ]
    for i, (h, body) in enumerate(cards):
        c = add_card(s2, 0.65 + i * 4.1, 1.75, 3.85, 4.9, border=CORAL if i == 1 else None)
        add_bullets(c, h, [body], h_size=14, b_size=17, space=10)
    add_notes(s2, "Regional banks, hospitals, and universities cannot afford six-figure commercial SIEMs or send regulated logs to foreign clouds.")

    # SLIDE 3: Architecture
    s3 = prs.slides.add_slide(blank)
    set_bg(s3)
    add_header(s3, "02 · Defensive Architecture", "3 Lab Sensors -> FastAPI Bus -> Dual AI -> Console")
    cols = [
        ("DEFENSIVE SENSORS", ["Deception Honeypot (:8081)", "API Abuse Guard (:8082)", "Allowlisted Scanner (:8083)", "Layer-2 ARP LAN Discovery"]),
        ("INGESTION & AI CORE (:8000)", ["PII & secret redaction first", "Deterministic RAG (~32 ms)", "MITRE ATT&CK & CVE cited", "Local Ollama or Cloud opt-in"]),
        ("OPERATOR CONSOLE (:3000)", ["React 19 + TypeScript UI", "Live WebSocket stream", "Bilingual EN / বাংলা toggle", "One-click HITL approval"]),
    ]
    for i, (h, blts) in enumerate(cols):
        c = add_card(s3, 0.65 + i * 4.1, 1.65, 3.85, 5.05, border=CORAL if i == 1 else None)
        add_bullets(c, h, blts, h_size=13, b_size=14.5, space=16)
    add_notes(s3, "Three defensive sensors feed the FastAPI event bus, scrubbing secrets, matching local MITRE/CVE intelligence, and streaming alerts to the React console.")

    # SLIDE 4: Live Bilingual Console
    s4 = prs.slides.add_slide(blank)
    set_bg(s4)
    add_header(s4, "03 · Live Operator Console", "Strict 90/10 Accessibility + Native Bilingual Parity")
    add_card(s4, 0.65, 1.45, 5.9, 5.4, fill=SLATE, border=CORAL)
    add_picture_fit(s4, DOCS_DIR / "screenshots" / "after_palette" / "dashboard_1920x1080_en.png", 0.75, 1.55, 5.7, 5.2)
    add_card(s4, 6.78, 1.45, 5.9, 5.4, fill=SLATE, border=CORAL)
    add_picture_fit(s4, DOCS_DIR / "screenshots" / "after_palette" / "dashboard_1920x1080_bn.png", 6.88, 1.55, 5.7, 5.2)
    add_notes(s4, "Operators switch seamlessly between English and native Bengali (বাংলা) while retaining 13.72:1 WCAG AAA contrast and zero external font egress.")

    # SLIDE 5: Grounded AI Triage Demo
    s5 = prs.slides.add_slide(blank)
    set_bg(s5)
    add_header(s5, "04 · Grounded AI Triage", "Explainable Alerts Grounded in MITRE & NVD CVEs")
    c5_l = add_card(s5, 0.65, 1.5, 4.3, 5.3)
    add_bullets(c5_l, "ZERO-HALLUCINATION RAG", [
        "Cites real MITRE & CVE IDs only",
        "Strips ungrounded LLM citations",
        "Correlates IPs into kill chains",
        "Ask AI Analyst chatbot + firewall SQL/iptables rules",
    ], b_size=14, space=15)
    add_card(s5, 5.15, 1.5, 7.53, 5.3, fill=SLATE, border=CORAL)
    add_picture_fit(s5, DOCS_DIR / "screenshots" / "live_verification" / "03_incident_dossier.png", 5.25, 1.58, 7.33, 5.14)
    add_notes(s5, "Scene 4: TriageAgent validates returned MITRE ATT&CK and CVE IDs against local knowledge files so no fabricated citations appear.")

    # SLIDE 6: HITL Security & Auditability
    s6 = prs.slides.add_slide(blank)
    set_bg(s6)
    add_header(s6, "05 · Security, Sovereignty & HITL Control", "Human-Approved Blocking + Persistent Audit Ledger")
    c6_l = add_card(s6, 0.65, 1.5, 4.7, 5.3)
    add_bullets(c6_l, "HARDENED GUARDRAILS", [
        "No autonomous firewall blocking",
        "DB-persisted denylist (403) + TTL",
        "Opt-in X-API-Key on write/WS routes",
        "DISCOVERY_ALLOWLIST SSRF/CRLF guard",
        "Append-only audit_logs compliance",
    ], b_size=14, space=14)
    add_card(s6, 5.55, 1.5, 7.13, 5.3, fill=SLATE, border=CORAL)
    add_picture_fit(s6, DOCS_DIR / "screenshots" / "after_palette" / "audit_1920x1080_en.png", 5.65, 1.58, 6.93, 5.14)
    add_notes(s6, "Scene 6 & 7: Clicking Approve Defense updates BlockedIPRecord persistently across restarts, protects admin CIDRs against self-lockout, and logs every action.")

    # SLIDE 7: Engineering Quality & Load Proof
    s7 = prs.slides.add_slide(blank)
    set_bg(s7)
    add_header(s7, "06 · Verified Quality & Scale", "Battle-Tested Engineering Across Backend, AI & UI")
    proofs = [
        ("TESTS & TYPES", ["63 / 63 pytest tests pass", "0 ruff lint errors", "0 mypy errors (80 files)", "0 oxlint / Vite TS errors"]),
        ("LOAD & LIVE QA", ["1,000-event HTTP burst: 0 errors", "82.8 req/s ingestion throughput", "200 flood -> 1 deduped alert", "10 / 10 live Chrome UI pass"]),
        ("SECURITY AUDIT", ["0 pip-audit Python CVEs", "0 npm audit CVEs (98 deps)", "100% 90/10 palette audit", "Trusted-proxy XFF anti-spoofing"]),
    ]
    for i, (h, blts) in enumerate(proofs):
        c = add_card(s7, 0.65 + i * 4.1, 1.65, 3.85, 5.05, border=CORAL if i == 2 else None)
        add_bullets(c, h, blts, h_size=13, b_size=14.5, space=16)
    add_notes(s7, "All 63 automated tests, linters, type checks, palette checks, load benchmarks, and dependency vulnerability audits pass cleanly.")

    # SLIDE 8: Team Orionids & QR Repository Access
    s8 = prs.slides.add_slide(blank)
    set_bg(s8)
    add_header(s8, "07 · Team Orionids & Live Links", "Daffodil International University (DIU) · SecureAI")
    c8_l = add_card(s8, 0.65, 1.6, 8.0, 5.1)
    add_bullets(c8_l, "TEAM ORIONIDS & DEPLOYMENT", [
        "Mahamudol Hasan Rahat — Team Lead & Backend Architect",
        "Fahim Safwan — Team Lead & Microservices / QA",
        "Adnan Sami — AI / ML & Sovereign RAG",
        "AS Nehal & Rajimul Islam — Security UX & Bilingual UI",
        "Live Console: https://prohori-ai.vercel.app",
        "Repo: https://github.com/rahat4528/prohori-ai",
    ], b_size=13.5, space=12)
    c8_r = add_card(s8, 8.95, 1.6, 3.73, 5.1, border=CORAL)
    tfr = c8_r.text_frame
    tfr.margin_top = Inches(0.25)
    pr = tfr.paragraphs[0]
    pr.alignment = PP_ALIGN.CENTER
    pr.text = "SCAN GITHUB REPO"
    pr.font.name = "Arial"
    pr.font.size = Pt(13)
    pr.font.bold = True
    pr.font.color.rgb = CORAL
    qr_path = DOCS_DIR / "repo_qr.png"
    if qr_path.exists():
        add_picture_fit(s8, qr_path, 9.25, 2.25, 3.13, 3.13)
    tb_q = s8.shapes.add_textbox(Inches(9.05), Inches(5.65), Inches(3.53), Inches(0.8))
    tfq = tb_q.text_frame
    tfq.word_wrap = True
    pq = tfq.paragraphs[0]
    pq.alignment = PP_ALIGN.CENTER
    pq.text = "github.com/rahat4528/prohori-ai\n63/63 Tests · 0 CVEs"
    pq.font.name = "Arial"
    pq.font.size = Pt(11)
    pq.font.bold = True
    pq.font.color.rgb = NAVY
    add_notes(s8, "Prohori AI is ready to deploy in under five minutes on commodity hardware or Docker. Scan the QR code to explore the repository.")

    prs.save(str(PPTX_PATH))
    print(f"PPTX generated: {PPTX_PATH} ({PPTX_PATH.stat().st_size:,} bytes, {len(prs.slides)} slides)")


if __name__ == "__main__":
    build_study_pdf()
    build_concise_pptx()
