r"""Generate the comprehensive, multi-section boxed PDF report for Prohori AI ("প্রহরী").

Output:
  c:\diu\Last-09\Prohori_AI_Complete_Report_Boxed.pdf

Includes:
  - Executive Identity, TOC & Confirmed Team Roles (International AI Builders Congress 2026 · 26 Dec)
  - Problem Statement, Target Users, Innovation & Rollout Hypothesis
  - Native SVG Architecture Diagram & 8-Stage Event Lifecycle
  - Deep Subsystem & File-by-File Explanations
  - Complete Database Schema (5 ORM Tables + SHA-256 Audit Chain)
  - Complete REST & WebSocket API Endpoint Matrix
  - Complete Tools, Dependencies, Pinned Versions & Official URLs
  - Full Audit Findings & Issues Remediation History (Judge Review F-01..F-16, Parts 1-3, Final, Clean-PC, Live Wi-Fi)
  - Honest Open Risks, Deferred Items & Manual Actions Register
  - Empirical Benchmarks (Ollama 20-Alert Run, Offline RAG, Load Test) & Latest Verified Test Counts (2026-12-24)
  - Complete Setup, Slow-Wi-Fi Sparse Clone, Manual 5-Terminal, Docker & Troubleshooting Runbook
  - 3-Minute 5-Member Stage Script, Live Demo Checklist & 10-Question Judge Q&A Bank
"""

from __future__ import annotations

import base64
from pathlib import Path

from playwright.sync_api import sync_playwright

OUT_DIR = Path(__file__).resolve().parent
ROOT_DIR = OUT_DIR.parent
DOCS_DIR = ROOT_DIR / "docs"
SCREEN_DIR = DOCS_DIR / "screenshots"
QR_PATH = DOCS_DIR / "assets" / "repo_qr_code.png"
PDF_PATH = OUT_DIR / "Prohori_AI_Complete_Report_Boxed.pdf"
HTML_TEMP_PATH = OUT_DIR / "_comprehensive_report.html"


def img_data_uri(path: Path) -> str:
    if not path.exists():
        return ""
    ext = path.suffix.lower().lstrip(".") or "png"
    b64 = base64.b64encode(path.read_bytes()).decode("ascii")
    return f"data:image/{ext};base64,{b64}"


def build_html() -> str:
    qr_uri = img_data_uri(QR_PATH)
    ui_en = img_data_uri(SCREEN_DIR / "after_palette" / "dashboard_1920x1080_en.png")
    ui_bn = img_data_uri(SCREEN_DIR / "after_palette" / "dashboard_1920x1080_bn.png")
    ui_audit = img_data_uri(SCREEN_DIR / "after_palette" / "audit_1920x1080_en.png")
    ui_hitl = img_data_uri(SCREEN_DIR / "live_verification" / "05_hitl_approved_state.png")

    return rf"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<title>Prohori AI ("প্রহরী") — Comprehensive Engineering, Audit &amp; Presentation Report</title>
<style>
  @page {{
    size: A4;
    margin: 12mm 11mm 13mm 11mm;
    @bottom-left {{
      content: "Prohori AI (প্রহরী) · Team Orionids · International AI Builders Congress 2026 (26 Dec · DIU) · Release 2026-12-24";
      font-size: 7.4pt;
      color: #3b4a6b;
      font-family: "Segoe UI", Arial, sans-serif;
    }}
    @bottom-right {{
      content: "Page " counter(page) " of " counter(pages);
      font-size: 7.4pt;
      color: #14213d;
      font-weight: 700;
      font-family: "Segoe UI", Arial, sans-serif;
    }}
  }}
  * {{ box-sizing: border-box; }}
  body {{
    font-family: "Segoe UI", Arial, sans-serif;
    color: #14213d;
    background: #ffffff;
    font-size: 8.2pt;
    line-height: 1.42;
    margin: 0;
  }}
  a {{ color: #14213d; font-weight: 700; text-decoration: underline; word-break: break-word; }}
  code {{
    background: #ece2d0;
    color: #14213d;
    padding: 0.5px 3.5px;
    border-radius: 3px;
    font-family: Consolas, "Courier New", monospace;
    font-size: 7.35pt;
  }}
  pre {{
    background: #14213d;
    color: #f4ede0;
    padding: 8px 10px;
    border-radius: 6px;
    border-left: 4px solid #ff6258;
    font-family: Consolas, "Courier New", monospace;
    font-size: 7.2pt;
    line-height: 1.38;
    white-space: pre-wrap;
    margin: 5px 0 8px;
    break-inside: avoid;
  }}
  .cover-banner {{
    background: #14213d;
    color: #f4ede0;
    padding: 20px 22px;
    border-radius: 10px;
    border-left: 9px solid #ff6258;
    margin-bottom: 12px;
  }}
  .cover-tag {{
    color: #ff6258;
    font-size: 7.9pt;
    font-weight: 800;
    letter-spacing: 0.9px;
    text-transform: uppercase;
    margin-bottom: 5px;
  }}
  .cover-banner h1 {{
    margin: 0 0 6px;
    font-size: 20pt;
    line-height: 1.16;
    color: #f4ede0;
  }}
  .cover-banner .subtitle {{
    margin: 0;
    font-size: 9.2pt;
    color: #f4ede0;
    opacity: 0.92;
  }}
  .cover-meta {{
    margin-top: 11px;
    padding-top: 8px;
    border-top: 1px solid rgba(244,237,224,0.24);
    font-size: 7.9pt;
    color: #f4ede0;
    line-height: 1.5;
  }}
  .cover-meta a {{ color: #ff6258; }}
  .kpi-grid {{
    display: grid;
    grid-template-columns: repeat(5, 1fr);
    gap: 7px;
    margin-bottom: 11px;
  }}
  .kpi-card {{
    background: #f4ede0;
    border: 1.4px solid #14213d;
    border-top: 4px solid #ff6258;
    border-radius: 7px;
    padding: 7px 6px;
    text-align: center;
    break-inside: avoid;
  }}
  .kpi-val {{ font-size: 12pt; font-weight: 800; color: #14213d; }}
  .kpi-lbl {{ font-size: 6.7pt; font-weight: 700; color: #14213d; text-transform: uppercase; margin-top: 2px; }}
  h2.sec-hdr {{
    background: #14213d;
    color: #f4ede0;
    font-size: 10.6pt;
    font-weight: 800;
    padding: 6px 10px;
    border-left: 5px solid #ff6258;
    border-radius: 5px;
    margin: 12px 0 7px;
    page-break-after: avoid;
  }}
  h3.sub-hdr {{
    font-size: 8.8pt;
    font-weight: 800;
    color: #14213d;
    border-bottom: 1.8px solid #ff6258;
    padding-bottom: 2px;
    margin: 9px 0 5px;
    page-break-after: avoid;
  }}
  .grid-2 {{ display: grid; grid-template-columns: 1fr 1fr; gap: 8px; margin-bottom: 8px; }}
  .grid-3 {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 7px; margin-bottom: 8px; }}
  .grid-4 {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 6px; margin-bottom: 8px; }}
  .box {{
    background: #f4ede0;
    border: 1.3px solid #14213d;
    border-radius: 7px;
    padding: 8px 10px;
    margin-bottom: 7px;
    break-inside: avoid;
  }}
  .box.coral-left {{ border-left: 5px solid #ff6258; }}
  .box.navy-bg {{
    background: #14213d;
    color: #f4ede0;
    border: 1.3px solid #14213d;
    border-left: 5px solid #ff6258;
  }}
  .box.warn-box {{
    background: #fff4f2;
    border: 1.4px solid #ff6258;
    border-left: 5px solid #ff6258;
  }}
  .box-title {{
    font-size: 8.6pt;
    font-weight: 800;
    color: #14213d;
    border-bottom: 1px solid rgba(20,33,61,0.2);
    padding-bottom: 3px;
    margin-bottom: 4px;
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 6px;
  }}
  .box.navy-bg .box-title {{
    color: #f4ede0;
    border-bottom-color: rgba(244,237,224,0.25);
  }}
  .box-path {{
    font-family: Consolas, monospace;
    font-size: 6.95pt;
    color: #3b4a6b;
    font-weight: 700;
    margin-bottom: 3px;
  }}
  .box.navy-bg .box-path {{ color: #ece2d0; }}
  .pill {{
    display: inline-block;
    background: #ff6258;
    color: #14213d;
    font-size: 6.4pt;
    font-weight: 800;
    padding: 1px 5px;
    border-radius: 3px;
    text-transform: uppercase;
    white-space: nowrap;
  }}
  .pill-navy {{
    display: inline-block;
    background: #14213d;
    color: #f4ede0;
    font-size: 6.4pt;
    font-weight: 800;
    padding: 1px 5px;
    border-radius: 3px;
    text-transform: uppercase;
    white-space: nowrap;
  }}
  .pill-outline {{
    display: inline-block;
    background: #f4ede0;
    color: #14213d;
    border: 1.2px solid #14213d;
    font-size: 6.4pt;
    font-weight: 800;
    padding: 0.5px 4.5px;
    border-radius: 3px;
    text-transform: uppercase;
    white-space: nowrap;
  }}
  ul {{ margin: 3px 0 1px 14px; padding: 0; }}
  li {{ margin-bottom: 2px; }}
  p {{ margin: 0 0 4px; }}
  table {{
    width: 100%;
    border-collapse: collapse;
    margin: 4px 0 9px;
    font-size: 7.35pt;
  }}
  th {{
    background: #14213d;
    color: #f4ede0;
    text-align: left;
    padding: 4.5px 5.5px;
    font-weight: 700;
    border: 1px solid #14213d;
  }}
  td {{
    border: 1px solid rgba(20,33,61,0.24);
    padding: 4px 5.5px;
    vertical-align: top;
    background: #f4ede0;
  }}
  tr:nth-child(even) td {{ background: #ece2d0; }}
  tr {{ break-inside: avoid; }}
  .tool-card {{
    background: #f4ede0;
    border: 1.2px solid #14213d;
    border-top: 3.5px solid #ff6258;
    border-radius: 6px;
    padding: 6px 7.5px;
    break-inside: avoid;
    font-size: 7.3pt;
  }}
  .tool-name {{ font-weight: 800; font-size: 8.1pt; color: #14213d; }}
  .tool-ver {{ font-family: Consolas, monospace; font-size: 6.7pt; color: #f4ede0; background: #14213d; display: inline-block; padding: 0.5px 4px; border-radius: 3px; margin: 2px 0 3px; }}
  .step-box {{
    background: #f4ede0;
    border: 1.2px solid #14213d;
    border-top: 3.5px solid #14213d;
    border-radius: 6px;
    padding: 6px 7px;
    break-inside: avoid;
    font-size: 7.25pt;
  }}
  .step-num {{
    display: inline-block;
    background: #ff6258;
    color: #14213d;
    font-weight: 800;
    font-size: 7pt;
    padding: 0.5px 5px;
    border-radius: 3px;
    margin-bottom: 3px;
  }}
  .toc-grid {{
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 5px 14px;
    font-size: 7.7pt;
  }}
  .toc-item {{
    border-bottom: 1px dotted rgba(20,33,61,0.3);
    padding: 2px 0;
  }}
  .screen-img {{
    width: 100%;
    border: 1.8px solid #14213d;
    border-radius: 5px;
    display: block;
    margin-top: 3px;
  }}
  .screen-img.tight {{
    max-height: 148px;
    width: auto;
    max-width: 100%;
    margin: 3px auto 0;
  }}
  table.compact-tbl {{ font-size: 6.95pt; line-height: 1.3; margin: 3px 0 6px; }}
  table.compact-tbl th {{ padding: 3px 4.5px; }}
  table.compact-tbl td {{ padding: 2.5px 4.5px; }}
  table.audit-tbl {{ font-size: 6.75pt; line-height: 1.26; margin: 2px 0 5px; }}
  table.audit-tbl th {{ padding: 2.8px 4px; }}
  table.audit-tbl td {{ padding: 2.4px 4px; }}
  .footnote {{ font-size: 6.8pt; color: #3b4a6b; margin: -3px 0 5px; font-style: italic; }}
  .qa-box {{
    background: #f4ede0;
    border: 1.2px solid #14213d;
    border-left: 4.5px solid #ff6258;
    border-radius: 6px;
    padding: 6px 9px;
    margin-bottom: 6px;
    break-inside: avoid;
    font-size: 7.7pt;
  }}
  .qa-q {{ font-weight: 800; color: #14213d; margin-bottom: 2px; }}
  .page-break {{ page-break-before: always; }}
  .bar-wrap {{ background: #ece2d0; border: 1px solid #14213d; border-radius: 3px; height: 9px; width: 100%; overflow: hidden; }}
  .bar-fill {{ background: #ff6258; height: 100%; }}
  .bar-navy {{ background: #14213d; height: 100%; }}
</style>
</head>
<body>

<!-- ==================== PAGE 1: COVER, TOC & TEAM ==================== -->
<div class="cover-banner">
  <div class="cover-tag">Team Orionids · International AI Builders Congress 2026 (26 Dec 2026 · DIU Ashulia) · Track: InfraSphere AI &rarr; SecureAI</div>
  <h1>Prohori AI ("প্রহরী") — Comprehensive Engineering, Security Audit, Tools &amp; Presentation Report</h1>
  <p class="subtitle">Complete technical reference covering system architecture, every module and database table, all tools and pinned versions, full audit findings &amp; issue-resolution history (Judge Review, Parts 1–3, Final, Clean-PC &amp; Live Wi-Fi), open risks/caveats, real benchmarks, setup runbooks, and our 3-minute 5-member pitch script.</p>
  <div class="cover-meta">
    <strong>Event Portal:</strong> <a href="https://cloudcampbd.com/ai-builders-congress">cloudcampbd.com/ai-builders-congress</a> &nbsp;|&nbsp;
    <strong>GitHub Repository:</strong> <a href="https://github.com/rahat4528/prohori-ai">github.com/rahat4528/prohori-ai</a> &nbsp;|&nbsp;
    <strong>Live Console:</strong> <a href="https://prohori-ai.vercel.app">prohori-ai.vercel.app</a><br>
    <strong>Release Baseline:</strong> <code>2026-12-24</code> Presentation-Readiness Hardened Build &nbsp;|&nbsp;
    <strong>Design Theme:</strong> Strict 90/10 Navy (<code>#14213D</code>) · Cream (<code>#F4EDE0</code>) · Coral (<code>#FF6258</code>)
  </div>
</div>

<div class="kpi-grid">
  <div class="kpi-card"><div class="kpi-val">5 Services</div><div class="kpi-lbl">Ports 3000 · 8000 · 8081–8083</div></div>
  <div class="kpi-card"><div class="kpi-val">~32.0 ms</div><div class="kpi-lbl">Offline Median Triage</div></div>
  <div class="kpi-card"><div class="kpi-val">31 Records</div><div class="kpi-lbl">16 MITRE · 8 CVE · 7 CWE</div></div>
  <div class="kpi-card"><div class="kpi-val">123 + 9</div><div class="kpi-lbl">Pytest + Vitest Passing</div></div>
  <div class="kpi-card"><div class="kpi-val">~1.6 MB</div><div class="kpi-lbl">App Code (86 MB w/ Bloat)</div></div>
</div>

<div class="box coral-left">
  <div class="box-title">Report Table of Contents <span class="pill">12 Sections</span></div>
  <div class="toc-grid">
    <div class="toc-item"><strong>1.</strong> Problem, Solution, Target Users &amp; Rollout Hypothesis</div>
    <div class="toc-item"><strong>7.</strong> Complete Findings, Issues &amp; Fix History (All Audit Rounds)</div>
    <div class="toc-item"><strong>2.</strong> System Architecture Diagram &amp; 8-Stage Data Lifecycle</div>
    <div class="toc-item"><strong>8.</strong> Open Risks, Deferred Items &amp; Honest Technical Limits</div>
    <div class="toc-item"><strong>3.</strong> Deep Subsystem &amp; File-by-File Module Explanations</div>
    <div class="toc-item"><strong>9.</strong> Empirical Benchmarks, Load Tests, UI Captures &amp; Suite Results</div>
    <div class="toc-item"><strong>4.</strong> Database Schema (5 ORM Tables) &amp; SHA-256 Audit Chain</div>
    <div class="toc-item"><strong>10.</strong> Clean-PC Setup, Slow-Wi-Fi Clone, Docker &amp; Troubleshooting</div>
    <div class="toc-item"><strong>5.</strong> Complete REST &amp; WebSocket API Matrix</div>
    <div class="toc-item"><strong>11.</strong> Official 3-Minute (180s) 5-Member Script &amp; Demo Walkthrough</div>
    <div class="toc-item"><strong>6.</strong> Complete Tools, Dependencies, Lockfile Versions &amp; Links</div>
    <div class="toc-item"><strong>12.</strong> 10-Question Judge Q&amp;A Defense Bank &amp; Repository QR</div>
  </div>
</div>

<h2 class="sec-hdr">Team Orionids — Confirmed Roster, Roles &amp; Ownership (5 Members)</h2>
<table>
  <thead>
    <tr><th style="width:4%">#</th><th style="width:22%">Member Name</th><th style="width:22%">Confirmed Role</th><th style="width:36%">Technical &amp; Product Responsibilities</th><th style="width:16%">3-Min Pitch Slot</th></tr>
  </thead>
  <tbody>
    <tr><td><strong>01</strong></td><td><strong>Mahamudol Hasan Rahat</strong></td><td><strong>Team Lead · Full-Stack Developer</strong></td><td>System architecture, FastAPI Event Bus (<code>:8000</code>), fail-closed auth &amp; <code>HttpOnly</code> session cookies, WebSocket live sync, Wi-Fi/LAN discovery &amp; GitHub lead (<code>@rahat4528</code>).</td><td>Slides 1–3<br><code>0:00–0:48</code> (48s)</td></tr>
    <tr><td><strong>02</strong></td><td><strong>Fahim Safwan</strong></td><td><strong>Full-Stack Developer</strong></td><td>Three defensive lab sensors (Honeypot <code>:8081</code>, Abuse Guard <code>:8082</code>, Discovery <code>:8083</code>), persistent disk spools, Wi-Fi risk pipeline &amp; test harness.</td><td>Slides 4–5<br><code>0:48–1:20</code> (32s)</td></tr>
    <tr><td><strong>03</strong></td><td><strong>Adnan Sami</strong></td><td><strong>AI / ML Engineer</strong></td><td>Dual-Plane AI Core (<code>~32 ms</code> deterministic offline engine + Ollama <code>llama3.2</code> + Gemini/Groq opt-in), 31-doc KB retriever, citation filter &amp; Ask-Analyst Q&amp;A.</td><td>Slide 6<br><code>1:20–1:46</code> (26s)</td></tr>
    <tr><td><strong>04</strong></td><td><strong>AS Nehal</strong></td><td><strong>UX Designer</strong></td><td>2-column 5-second console UX, strict 90/10 Navy/Cream/Coral design system (13.72:1 WCAG AAA contrast), native EN/বাংলা toggle &amp; plain-language device risk cards.</td><td>Slides 7–8<br><code>1:46–2:18</code> (32s)</td></tr>
    <tr><td><strong>05</strong></td><td><strong>Rajimul Islam</strong></td><td><strong>Product</strong></td><td>HITL defense approval workflow, SHA-256 hash-chained audit trail, EN/BN Shift Handover Reports, product positioning, verification readiness &amp; rollout model.</td><td>Slides 9–12<br><code>2:18–3:00</code> (42s)</td></tr>
  </tbody>
</table>

<div class="page-break"></div>

<div class="box navy-bg">
  <div class="box-title"><span>Executive Verdict — Honest Readiness Snapshot (24 Dec 2026)</span> <span class="pill">Verified</span></div>
  <p><strong>What is verified working right now:</strong> All P0/P1/P2/P3 security, honesty, Clean-PC Windows portability, and presentation-readiness fixes across the Judge Review, Parts 1–3, Final Verification Report, Clean-PC Report, Live Wi-Fi audit, and 24 Dec Presentation-Readiness Audit are fixed and tested (<strong>123 passed</strong> pytest, <strong>9 passed</strong> Vitest, 0 Ruff/Mypy/Oxlint/Palette errors, clean Windows 5-service boot &amp; stop/restart cycle). <strong>What still needs human awareness:</strong> GitHub Actions CI needs manual copy into <code>.github/workflows/ci.yml</code> (token lacks <code>workflow</code> scope); the repo remains ~86 MB due to intentionally retained datasets/screenshots; Linux <code>start.sh</code>, Docker Compose runtime, Render deploy, real Postgres/<code>pgvector</code>, and native Bangla review (<code>docs/BANGLA_REVIEW.md</code>) remain unverified on this Windows host. See <strong>Section 8</strong> for the full open-items register.</p>
</div>

<!-- ==================== SECTION 1: PROBLEM & INNOVATION ==================== -->
<h2 class="sec-hdr">Section 1 · Problem Statement, Real-World Impact, Innovation &amp; Rollout Hypothesis</h2>

<div class="grid-3">
  <div class="box coral-left">
    <div class="box-title">Problem 1 · No 24/7 SOC Team <span class="pill">Pain Point</span></div>
    <p>Universities, regional clinics, RMG SMEs, and municipal offices across Bangladesh typically employ 1–2 general IT officers rather than a dedicated 24/7 Security Operations Center. Commercial SIEM licensing and staffing remain financially out of reach.</p>
  </div>
  <div class="box coral-left">
    <div class="box-title">Problem 2 · Data Sovereignty <span class="pill">Compliance</span></div>
    <p>Shipping raw internal login logs, IP maps, and vulnerability telemetry to foreign cloud SIEMs exposes sensitive institutional data across borders. Air-gapped or regulated local institutions require strict on-premises control.</p>
  </div>
  <div class="box coral-left">
    <div class="box-title">Problem 3 · Alert &amp; Language Gap <span class="pill">Usability</span></div>
    <p>Raw terminal logs arrive in dense technical English without context on which Wi-Fi devices are actually exposed, why an alert matters, or what safe fix steps to take — paralyzing junior sysadmins during off-hours incidents.</p>
  </div>
</div>

<div class="grid-2">
  <div class="box">
    <div class="box-title">What Differentiates Prohori AI from Existing Tools <span class="pill-navy">Innovation</span></div>
    <ul>
      <li><strong>Offline-First Dual-Plane Engine:</strong> Unlike cloud LLM wrappers that break when internet fails, Plane 1 triages deterministically in <strong>~32 ms</strong> with zero external API keys, while Plane 2 upgrades narratives asynchronously via local Ollama (<code>llama3.2</code>).</li>
      <li><strong>Native EN / বাংলা Parity:</strong> Triage explanations, Ask-Analyst Q&amp;A, Wi-Fi risk guidance, and morning Shift Handover Reports work natively in both English and Bengali.</li>
      <li><strong>All-in-One Starter Mesh:</strong> Bundles 3 safe defensive sensors (Honeypot, Abuse Guard, Discovery Scanner) + Layer-2 Wi-Fi risk detection + HITL console — replacing complex multi-agent enterprise installs for small teams.</li>
      <li><strong>Strict Honesty &amp; Grounding:</strong> Post-generation filter strips unindexed MITRE/CVE/CWE citations, offline demo data carries explicit <code>DEMO DATA</code> banners, and enforcement status never claims OS firewall actions it didn't execute.</li>
    </ul>
  </div>
  <div class="box">
    <div class="box-title">Target Users, Scale Path &amp; Business Model <span class="pill-outline">Hypothesis</span></div>
    <ul>
      <li><strong>Primary Target Users:</strong> University IT labs (e.g., DIU), RMG export SMEs, diagnostic clinics, fintech startups, and regional offices with 4–8 GB RAM commodity PCs.</li>
      <li><strong>Scale Path (100 &rarr; 10,000 Users):</strong> Single-host SQLite starter (<code>start_all.bat</code>) &rarr; Docker Compose + PostgreSQL 16 (<code>infra/docker-compose.yml</code>) &rarr; multi-worker deployment with shared Redis/Postgres rate-limit &amp; dedup stores (roadmap).</li>
      <li><strong>Commercial Model (Unvalidated Hypothesis):</strong>
        <ul>
          <li><em>Community Core ($0 / OSS):</em> Complete self-hostable 5-service stack, local AI, bilingual UI, SHA-256 audit log.</li>
          <li><em>Enterprise On-Prem Support (~$1,200/node/yr hypothesis):</em> Multi-node setup, SLA, custom threat feeds, compliance reporting.</li>
        </ul>
      </li>
    </ul>
  </div>
</div>

<div class="page-break"></div>

<!-- ==================== SECTION 2: ARCHITECTURE DIAGRAM & DATA FLOW ==================== -->
<h2 class="sec-hdr">Section 2 · System Architecture Diagram &amp; 8-Stage Event Lifecycle</h2>

<div class="box" style="padding:10px 10px 8px;">
  <div class="box-title"><span>End-to-End Multi-Service Defensive Topology (Loopback <code>127.0.0.1</code> Default · Opt-In <code>-Lan</code>)</span> <span class="pill">SVG Diagram</span></div>
  <svg viewBox="0 0 920 300" width="100%" xmlns="http://www.w3.org/2000/svg" style="display:block;font-family:'Segoe UI',Arial,sans-serif;">
    <rect x="0" y="0" width="920" height="300" rx="8" fill="#14213D"/>
    <!-- Column labels -->
    <text x="95" y="20" fill="#FF6258" font-size="10" font-weight="800" text-anchor="middle">1 · EDGE SENSORS &amp; LAN</text>
    <text x="345" y="20" fill="#FF6258" font-size="10" font-weight="800" text-anchor="middle">2 · CORE EVENT BUS (:8000)</text>
    <text x="605" y="20" fill="#FF6258" font-size="10" font-weight="800" text-anchor="middle">3 · AI CORE, KB &amp; STORAGE</text>
    <text x="820" y="20" fill="#FF6258" font-size="10" font-weight="800" text-anchor="middle">4 · OPERATOR UI</text>

    <!-- Sensors -->
    <rect x="16" y="34" width="158" height="54" rx="6" fill="#F4EDE0" stroke="#FF6258" stroke-width="2"/>
    <text x="95" y="53" fill="#14213D" font-size="10" font-weight="800" text-anchor="middle">Deception Honeypot (:8081)</text>
    <text x="95" y="67" fill="#14213D" font-size="8.2" text-anchor="middle">/.env · /login · /wp-login · catch-all</text>
    <text x="95" y="79" fill="#3B4A6B" font-size="7.5" text-anchor="middle">Metadata-only pw + disk spool</text>

    <rect x="16" y="99" width="158" height="54" rx="6" fill="#F4EDE0" stroke="#F4EDE0" stroke-width="1.5"/>
    <text x="95" y="118" fill="#14213D" font-size="10" font-weight="800" text-anchor="middle">API Abuse Guard (:8082)</text>
    <text x="95" y="132" fill="#14213D" font-size="8.2" text-anchor="middle">Token-bucket 429 + denylist 403</text>
    <text x="95" y="144" fill="#3B4A6B" font-size="7.5" text-anchor="middle">WS proxy + disk spool + auth exempt</text>

    <rect x="16" y="164" width="158" height="54" rx="6" fill="#F4EDE0" stroke="#F4EDE0" stroke-width="1.5"/>
    <text x="95" y="183" fill="#14213D" font-size="10" font-weight="800" text-anchor="middle">Discovery Sensor (:8083)</text>
    <text x="95" y="197" fill="#14213D" font-size="8.2" text-anchor="middle">Allowlist TCP/banner + CVE flags</text>
    <text x="95" y="209" fill="#3B4A6B" font-size="7.5" text-anchor="middle">Loopback default · anti-SSRF · 401</text>

    <rect x="16" y="229" width="158" height="52" rx="6" fill="#F4EDE0" stroke="#F4EDE0" stroke-width="1.5"/>
    <text x="95" y="248" fill="#14213D" font-size="10" font-weight="800" text-anchor="middle">Local Wi-Fi / LAN ARP</text>
    <text x="95" y="262" fill="#14213D" font-size="8.2" text-anchor="middle">OUI vendor + opt-in port scan</text>
    <text x="95" y="274" fill="#3B4A6B" font-size="7.5" text-anchor="middle">Risky · Weak · Target · Safe</text>

    <!-- Arrows to Core -->
    <line x1="174" y1="61" x2="225" y2="115" stroke="#FF6258" stroke-width="2"/>
    <line x1="174" y1="126" x2="225" y2="132" stroke="#F4EDE0" stroke-width="1.8"/>
    <line x1="174" y1="191" x2="225" y2="155" stroke="#F4EDE0" stroke-width="1.8"/>
    <line x1="174" y1="255" x2="225" y2="210" stroke="#F4EDE0" stroke-width="1.8"/>
    <polygon points="225,115 216,112 220,106" fill="#FF6258"/>
    <polygon points="225,132 217,127 217,136" fill="#F4EDE0"/>
    <polygon points="225,155 217,152 219,161" fill="#F4EDE0"/>
    <polygon points="225,210 216,210 221,217" fill="#F4EDE0"/>

    <!-- Core Event Bus -->
    <rect x="228" y="34" width="234" height="247" rx="8" fill="#1E2E52" stroke="#FF6258" stroke-width="2"/>
    <text x="345" y="55" fill="#F4EDE0" font-size="11" font-weight="800" text-anchor="middle">FastAPI Core API (:8000)</text>

    <rect x="242" y="66" width="206" height="34" rx="4" fill="#F4EDE0"/>
    <text x="345" y="81" fill="#14213D" font-size="8.8" font-weight="800" text-anchor="middle">Fail-Closed Auth &amp; Rate Guard</text>
    <text x="345" y="93" fill="#3B4A6B" font-size="7.4" text-anchor="middle">X-API-Key · HttpOnly cookie · CSRF/CORS</text>

    <rect x="242" y="108" width="206" height="34" rx="4" fill="#F4EDE0"/>
    <text x="345" y="123" fill="#14213D" font-size="8.8" font-weight="800" text-anchor="middle">Validator + Secret Redaction</text>
    <text x="345" y="135" fill="#3B4A6B" font-size="7.4" text-anchor="middle">64KB cap · ±300s skew · scrub pw/JWT/keys</text>

    <rect x="242" y="150" width="206" height="34" rx="4" fill="#F4EDE0"/>
    <text x="345" y="165" fill="#14213D" font-size="8.8" font-weight="800" text-anchor="middle">64-Shard Dedup &amp; 409 Idempotency</text>
    <text x="345" y="177" fill="#3B4A6B" font-size="7.4" text-anchor="middle">10s burst collapse · Correlation INC-*</text>

    <rect x="242" y="192" width="206" height="34" rx="4" fill="#FF6258"/>
    <text x="345" y="207" fill="#14213D" font-size="8.8" font-weight="800" text-anchor="middle">HITL Containment Gate &amp; Advisor</text>
    <text x="345" y="219" fill="#14213D" font-size="7.4" font-weight="600" text-anchor="middle">IP check (422) · denylist · anti-lockout</text>

    <rect x="242" y="234" width="206" height="34" rx="4" fill="#F4EDE0"/>
    <text x="345" y="249" fill="#14213D" font-size="8.8" font-weight="800" text-anchor="middle">WebSocket Manager (/stream)</text>
    <text x="345" y="261" fill="#3B4A6B" font-size="7.4" text-anchor="middle">new_event · enriched · device presence</text>

    <!-- Arrows Core -> AI/DB -->
    <line x1="462" y1="100" x2="498" y2="80" stroke="#FF6258" stroke-width="2"/>
    <line x1="462" y1="168" x2="498" y2="168" stroke="#F4EDE0" stroke-width="1.8"/>
    <line x1="462" y1="215" x2="498" y2="245" stroke="#F4EDE0" stroke-width="1.8"/>

    <!-- AI & KB -->
    <rect x="500" y="34" width="210" height="86" rx="6" fill="#F4EDE0" stroke="#FF6258" stroke-width="2"/>
    <text x="605" y="53" fill="#14213D" font-size="10" font-weight="800" text-anchor="middle">Dual-Plane AI SOC Core</text>
    <text x="605" y="67" fill="#14213D" font-size="8.0" text-anchor="middle">Plane 1: Offline RAG (~32 ms median)</text>
    <text x="605" y="80" fill="#14213D" font-size="8.0" text-anchor="middle">Plane 2: Ollama Llama 3.2 (30s CB)</text>
    <text x="605" y="93" fill="#3B4A6B" font-size="7.5" text-anchor="middle">Opt-in Gemini / Groq (egress killswitch)</text>
    <text x="605" y="107" fill="#14213D" font-size="7.7" font-weight="700" text-anchor="middle">+ Grounding Filter (strips fake IDs)</text>

    <rect x="500" y="132" width="210" height="58" rx="6" fill="#F4EDE0"/>
    <text x="605" y="151" fill="#14213D" font-size="9.6" font-weight="800" text-anchor="middle">Curated Offline KB (31 Docs)</text>
    <text x="605" y="165" fill="#14213D" font-size="8.1" text-anchor="middle">16 MITRE ATT&amp;CK · 8 CVE · 7 CWE</text>
    <text x="605" y="178" fill="#3B4A6B" font-size="7.4" text-anchor="middle">Token-overlap + exact ID-boost retriever</text>

    <rect x="500" y="202" width="210" height="79" rx="6" fill="#F4EDE0"/>
    <text x="605" y="221" fill="#14213D" font-size="9.6" font-weight="800" text-anchor="middle">Dual Database &amp; Audit Chain</text>
    <text x="605" y="235" fill="#14213D" font-size="8.0" text-anchor="middle">PostgreSQL 16 ↔ SQLite fallback</text>
    <text x="605" y="248" fill="#14213D" font-size="7.6" text-anchor="middle">events · incidents · blocked_ips · settings</text>
    <text x="605" y="262" fill="#14213D" font-size="7.8" font-weight="800" text-anchor="middle">audit_logs: SHA-256 prev_hash → entry_hash</text>
    <text x="605" y="274" fill="#3B4A6B" font-size="7.0" text-anchor="middle">data/prohori.db (WAL mode on SQLite)</text>

    <!-- Arrow to UI -->
    <line x1="710" y1="250" x2="736" y2="170" stroke="#FF6258" stroke-width="2" stroke-dasharray="4,3"/>
    <rect x="738" y="34" width="166" height="247" rx="8" fill="#F4EDE0" stroke="#FF6258" stroke-width="2"/>
    <text x="821" y="55" fill="#14213D" font-size="10.2" font-weight="800" text-anchor="middle">React 19 Console (:3000)</text>
    <rect x="750" y="66" width="142" height="28" rx="4" fill="#14213D"/>
    <text x="821" y="83" fill="#F4EDE0" font-size="8" font-weight="700" text-anchor="middle">Operator Sign-In (Cookie)</text>
    <rect x="750" y="101" width="142" height="28" rx="4" fill="#ECE2D0" stroke="#14213D"/>
    <text x="821" y="118" fill="#14213D" font-size="8" font-weight="700" text-anchor="middle">Live Alert Feed + Filter</text>
    <rect x="750" y="136" width="142" height="28" rx="4" fill="#ECE2D0" stroke="#14213D"/>
    <text x="821" y="153" fill="#14213D" font-size="8" font-weight="700" text-anchor="middle">EN / বাংলা Threat Dossier</text>
    <rect x="750" y="171" width="142" height="28" rx="4" fill="#ECE2D0" stroke="#14213D"/>
    <text x="821" y="188" fill="#14213D" font-size="8" font-weight="700" text-anchor="middle">Wi-Fi Safety Check Modal</text>
    <rect x="750" y="206" width="142" height="28" rx="4" fill="#FF6258"/>
    <text x="821" y="223" fill="#14213D" font-size="8" font-weight="800" text-anchor="middle">Approve Defense (HITL)</text>
    <rect x="750" y="241" width="142" height="28" rx="4" fill="#14213D"/>
    <text x="821" y="258" fill="#F4EDE0" font-size="8" font-weight="700" text-anchor="middle">Audit + Handover Report</text>
  </svg>
</div>

<h3 class="sub-hdr">8-Stage Lifecycle of a Single Security Alert (What Happens Behind the Scenes)</h3>
<div class="grid-4">
  <div class="step-box"><div class="step-num">STAGE 1</div><br><strong>Capture &amp; Spool:</strong> Honeypot/Abuse Guard/Discovery observes an event; if API is unreachable, saves JSON to an on-disk queue spool with background retry.</div>
  <div class="step-box"><div class="step-num">STAGE 2</div><br><strong>Auth &amp; Bounds:</strong> <code>POST /events</code> verifies <code>X-API-Key</code> or cookie, rejects client-supplied <code>analyst</code> verdicts, caps <code>details</code> at 64 KB (<code>413</code>), enforces <code>±300s</code> skew.</div>
  <div class="step-box"><div class="step-num">STAGE 3</div><br><strong>PII Redaction:</strong> <code>redaction.py</code> deep-copies details and scrubs emails, JWTs, Bearer/API keys, while keeping honeypot password-length/class metadata.</div>
  <div class="step-box"><div class="step-num">STAGE 4</div><br><strong>Dedup &amp; Idempotency:</strong> Checks <code>Idempotency-Key</code> (<code>409</code> on conflicting payload) and collapses burst duplicates under 64 shard locks (10s window, <code>×N</code> count).</div>
  <div class="step-box"><div class="step-num">STAGE 5</div><br><strong>Fast Triage (~32 ms):</strong> Plane 1 retrieves top-3 matching KB docs, generates bilingual EN/BN verdict + evidence-based confidence, strips invalid citations.</div>
  <div class="step-box"><div class="step-num">STAGE 6</div><br><strong>Correlate &amp; Persist:</strong> <code>CorrelationAgent</code> links events by IP/time window into <code>INC-2026-&lt;HEX6&gt;</code>; atomic commit writes event, incident &amp; SHA-256 <code>audit_logs</code> row.</div>
  <div class="step-box"><div class="step-num">STAGE 7</div><br><strong>Broadcast + Async LLM:</strong> Immediately emits <code>new_event</code> over <code>WS /stream</code>. If Ollama/cloud LLM is enabled, upgrades in background &amp; emits <code>event_enriched</code>.</div>
  <div class="step-box"><div class="step-num">STAGE 8</div><br><strong>HITL &amp; Handover:</strong> Operator reviews, asks Q&amp;A, clicks <strong>Approve Defense</strong> (updates denylist + DB + audit chain), or exports an EN/BN Shift Handover Report.</div>
</div>

<!-- ==================== SECTION 3: DEEP SUBSYSTEM GUIDE ==================== -->
<h2 class="sec-hdr">Section 3 · Detailed Subsystem &amp; Module-by-Module Explanation</h2>

<div class="grid-2">
  <div class="box">
    <div class="box-title">Core Event Bus &amp; Config <span class="pill-navy">Port 8000</span></div>
    <div class="box-path">api/app/main.py · config.py · models.py · database.py</div>
    <p><code>Settings</code> reads <code>.env</code> with safe defaults (<code>HOST="127.0.0.1"</code>, <code>DEBUG=False</code>, <code>DATABASE_URL="sqlite+aiosqlite:///prohori.db"</code>, <code>CORS_ORIGINS=["http://localhost:3000","http://127.0.0.1:3000"]</code>, <code>EVENT_RETENTION_MAX=5000</code>, <code>ALERT_DEDUP_WINDOW_SEC=10</code>, <code>INGEST_MAX_EVENTS_PER_MIN=3000</code>). On startup, <code>database.init_db()</code> attempts PostgreSQL via <code>asyncpg</code> and falls back cleanly to SQLite (<code>data/prohori.db</code> with WAL &amp; <code>busy_timeout</code>) — masking passwords in logs and keeping a shared module sessionmaker so background loops never hit dead handles.</p>
  </div>
  <div class="box">
    <div class="box-title">Fail-Closed Authentication &amp; Sessions <span class="pill">Security</span></div>
    <div class="box-path">api/app/auth.py · api/app/routes/auth.py</div>
    <p>If <code>PROHORI_API_KEY</code> is unset and <code>DEMO_MODE</code> is not explicitly <code>true</code>, startup refuses to run (fail-closed). All routes except <code>/</code> and <code>/healthz</code> require either <code>X-API-Key</code> (constant-time <code>secrets.compare_digest</code>) or the signed <code>HttpOnly</code> session cookie (<code>prohori_session</code>) issued by <code>POST /auth/login</code>. Authenticated operator requests are exempt from the API's edge rate limiter so polling during an incident never locks out the responder. WebSocket <code>/stream</code> accepts auth via header, cookie, subprotocol, or query string.</p>
  </div>
  <div class="box">
    <div class="box-title">Deception Honeypot Sensor <span class="pill-navy">Port 8081</span></div>
    <div class="box-path">sensors/deception/main.py · tracker.py · config.py</div>
    <p>Purely simulated decoy HTTP server that never executes shell commands or touches host files. Exposes credential traps (<code>/login</code>, <code>/wp-login.php</code>, <code>/api/login</code>), sensitive path traps (<code>/.env</code>, <code>/admin</code>, <code>/phpmyadmin</code>, <code>/actuator/health</code>, <code>/backup.sql</code>), plus a <strong>catch-all route</strong> that logs unknown recon probes as telemetry before returning 404. Never sends raw attacker passwords — only metadata (length, character classes, common-password flag). Failed telemetry dispatches queue to a bounded disk spool (max 200 items) flushed every 5s in the background.</p>
  </div>
  <div class="box">
    <div class="box-title">API Abuse Guard Reverse Proxy <span class="pill-navy">Port 8082</span></div>
    <div class="box-path">sensors/ratelimiter/main.py · middleware.py · limiter.py</div>
    <p>Defends upstream APIs via a sliding-window token bucket escalating progressively: <code>normal</code> &rarr; <code>warn</code> &rarr; <code>temp_block</code> (30s, HTTP <code>429</code>) &rarr; <code>extended_block</code> (180s) &rarr; persistent DB-backed <code>denylist</code> (HTTP <code>403</code>). Uses exact-path health exemptions (closing the <code>/healthz-anything</code> bypass), keeps independent offense-history TTLs, enforces request body caps, forwards <code>/stream</code> WebSockets with trusted-proxy <code>XFF</code> handling, includes anti-lockout CIDR allowlists, and writes failed events to a persistent disk spool.</p>
  </div>
  <div class="box">
    <div class="box-title">Allowlisted Discovery Sensor <span class="pill-navy">Port 8083</span></div>
    <div class="box-path">sensors/discovery/main.py · guard.py · scanner.py · cve_matcher.py</div>
    <p>Fail-closed authenticated scanner (<code>401</code> on <code>/scan</code> and <code>/allowlist</code> without key). Default allowlist is strictly loopback (<code>127.0.0.1, localhost, ::1</code>) — RFC 1918 LAN ranges require explicit env opt-in. <code>TargetAllowlistGuard</code> unwraps IPv4-mapped IPv6 (<code>::ffff:...</code>), blocks cloud metadata (<code>169.254.169.254</code>, <code>fe80::/10</code>), fails closed on DNS errors, connects directly to the validated IP (preventing DNS-rebinding TOCTOU), rejects CRLF hostnames, caps concurrency, and reports honest banners (<code>no banner observed</code>, skipping TLS port 443 banner reads).</p>
  </div>
  <div class="box">
    <div class="box-title">Dual-Plane AI Core &amp; Grounding <span class="pill">AI / ML</span></div>
    <div class="box-path">analyst/agents/{{triage,correlation,advisor}}.py · ask.py · providers/</div>
    <p><strong>Plane 1 (<code>offline.py</code>):</strong> Deterministic rules &amp; keyword retrieval — zero internet, zero hallucinations, no invented IPs/users, evidence-based confidence, semantic citation mapping (e.g., DoS &rarr; <code>T1499.002</code>, brute force &rarr; <code>T1110.001</code>, heartbeat &rarr; empty citations), zero Bangla U+FFFD mojibake.<br><strong>Plane 2 (<code>ollama.py</code>, <code>gemini.py</code>, <code>groq.py</code>):</strong> Uses <code>trust_env=False</code> (no proxy leaks), Gemini key in HTTP header (not URL), <code>keep_alive="60m"</code> on Ollama, 30s circuit breaker, and strict JSON schema failover. <code>SOVEREIGNTY_STATE</code> blocks cloud adapters until explicitly toggled.</p>
  </div>
  <div class="box">
    <div class="box-title">Curated Knowledge Base (31 Docs) <span class="pill-outline">Grounded KB</span></div>
    <div class="box-path">knowledge/data/curated_kb.py · knowledge/retriever.py</div>
    <p>Contains exactly <strong>31 curated Python records</strong>: <strong>16</strong> MITRE ATT&amp;CK Enterprise techniques (<code>MITRE_TECHNIQUES</code>), <strong>8</strong> NIST NVD CVE records (<code>CVE_DATABASE</code>), and <strong>7</strong> CWE weakness profiles (<code>CWE_DATABASE</code>). <em>Honest note:</em> Active retrieval is in-memory normalized token-overlap + exact ID/title boosting — <strong>not</strong> dense vector embeddings or STIX runtime files. PostgreSQL <code>pgvector</code> schema integration is planned roadmap.</p>
  </div>
  <div class="box">
    <div class="box-title">Layer-2 Wi-Fi/LAN Risk Monitor <span class="pill">Live Wi-Fi</span></div>
    <div class="box-path">api/app/network_discovery.py · connection_mgr.py</div>
    <p>Runs OS calls (<code>arp -a</code>, reverse DNS) off the asyncio loop via <code>asyncio.to_thread()</code>. Active port probing is opt-in via <code>ENABLE_LAN_SCAN=true</code> (default <code>false</code> in <code>.env.example</code>) or operator-triggered <code>POST /devices/scan</code>. Offline IEEE OUI lookup identifies TP-Link, Tenda, Intel, Realtek, Apple, Google, Microsoft, Raspberry Pi, Espressif, plus randomized iOS/Android MACs. Computes plain-language EN/BN risk scores (<code>critical/high/medium/low</code>), open-port vulnerabilities (e.g., SMB <code>445</code>, HTTP <code>80</code>), and likely attack targets correlated against live DB alerts.</p>
  </div>
  <div class="box">
    <div class="box-title">HITL Gate, Hash-Chained Audit &amp; Handover <span class="pill-navy">Governance</span></div>
    <div class="box-path">api/app/audit.py · api/app/routes/sovereignty.py</div>
    <p><code>POST /audit/approve</code> validates target IPs via <code>ipaddress</code> (<code>422</code> on garbage for IP actions), enforces action enums, refuses admin/self lockout, updates <code>blocked_ips</code> + limiter denylist, and returns honest enforcement status (<code>APPROVED_NOT_ENFORCED</code> when no limiter attached). Binds actor to authenticated principal (<code>X-Operator-Id</code> is advisory label only). <code>GET /audit/handover?hours=12&amp;lang=en|bn</code> builds a deterministic offline shift-handover summary strictly from DB counts.</p>
  </div>
  <div class="box">
    <div class="box-title">React 19 Operator Console <span class="pill">Port 3000</span></div>
    <div class="box-path">web/src/App.tsx · components/* · utils/* · index.css</div>
    <p>Simplified 2-column SOC workspace (lazy code-split modals: <code>ConnectedDevicesModal</code>, <code>AuditLogDrawer</code>, <code>HandoverReportModal</code>, <code>PitchDeckModal</code>, <code>EventDetailDrawer</code>, <code>ShortcutsModal</code>). Strictly enforces 90/10 Navy/Cream/Coral CSS variables with bundled offline WOFF2 fonts (<code>Hind Siliguri</code>, <code>Plus Jakarta Sans</code>, <code>JetBrains Mono</code>). Shows persistent <code>DEMO DATA</code> banner when disconnected or previewing, never fabricates <code>APPROVED</code> on HTTP errors, persists EN/বাংলা choice, and updates <code>&lt;html lang&gt;</code>.</p>
  </div>
</div>

<div class="page-break"></div>

<!-- ==================== SECTION 4: DATABASE SCHEMA ==================== -->
<h2 class="sec-hdr">Section 4 · Database Schema &amp; Hash-Chain Architecture (5 ORM Tables)</h2>

<div class="box coral-left">
  <div class="box-title"><span>Cross-Engine Portability &amp; Fallback Design (<code>api/app/db_models.py</code>, <code>database.py</code>)</span> <span class="pill-navy">SQLAlchemy 2.0</span></div>
  <p>Custom <code>TypeDecorator</code> types allow identical ORM models across both <strong>PostgreSQL 16</strong> and <strong>SQLite (WAL)</strong>: <code>GUID</code> maps to native Postgres <code>UUID</code> vs SQLite <code>CHAR(36)</code>, and <code>CompatibleJSON</code> maps to Postgres <code>JSONB</code> vs SQLite <code>JSON</code>. On startup failure against Postgres, <code>init_db()</code> falls back automatically to local SQLite at <code>data/prohori.db</code> with credentials masked in logs. <em>Note:</em> Schema creation currently uses SQLAlchemy <code>create_all()</code> (no Alembic migrations or foreign keys yet — tracked in Section 8).</p>
</div>

<table>
  <thead>
    <tr><th style="width:15%">Table (Model)</th><th style="width:14%">Primary Key</th><th style="width:43%">Key Columns &amp; Types</th><th style="width:28%">Constraints, Indexes &amp; Role</th></tr>
  </thead>
  <tbody>
    <tr>
      <td><code>events</code><br><em>(EventRecord)</em></td>
      <td><code>id</code><br><code>GUID</code></td>
      <td><code>ts</code> (UTC DateTime), <code>source</code> (str 50), <code>severity</code> (str 20), <code>type</code> (str 100), <code>details</code> (JSON/JSONB), <code>analyst</code> (nullable JSON/JSONB).</td>
      <td>CHECK <code>severity IN ('info','low','medium','high','critical')</code>; indexes <code>(source, severity)</code> &amp; <code>(ts, severity)</code>. Pruned periodically to <code>EVENT_RETENTION_MAX=5000</code>.</td>
    </tr>
    <tr>
      <td><code>incidents</code><br><em>(IncidentRecord)</em></td>
      <td><code>id</code><br><code>GUID</code></td>
      <td><code>incident_id</code> (unique <code>INC-2026-&lt;HEX6&gt;</code>), <code>created_at</code>, <code>updated_at</code>, <code>source_ip</code>, <code>severity</code>, <code>status</code>, <code>event_count</code>, <code>summary_en</code>, <code>summary_bn</code>, <code>first_seen</code>, <code>last_seen</code>, <code>event_ids</code> (list), <code>metadata_json</code>.</td>
      <td>CHECK <code>severity</code> valid; CHECK <code>status IN ('ACTIVE','CONTAINED','RESOLVED')</code>; indexes <code>(source_ip, status)</code> &amp; <code>(severity, status)</code>. Resolved incidents are never resurrected.</td>
    </tr>
    <tr>
      <td><code>blocked_ips</code><br><em>(BlockedIPRecord)</em></td>
      <td><code>ip</code><br><code>str(100)</code></td>
      <td><code>reason</code> (str 255), <code>action_id</code>, <code>operator_id</code>, <code>created_at</code> (UTC), <code>expires_at</code> (nullable UTC), <code>active</code> (bool).</td>
      <td>Indexes on <code>ip</code>, <code>expires_at</code>, <code>active</code>. Restored into limiter denylist on API startup so HITL IP blocks survive restarts.</td>
    </tr>
    <tr>
      <td><code>system_settings</code><br><em>(SystemSettingRecord)</em></td>
      <td><code>key</code><br><code>str(80)</code></td>
      <td><code>value</code> (str 255), <code>updated_at</code> (UTC DateTime).</td>
      <td>Persists operator settings such as active sovereignty mode (<code>local</code> / <code>cloud</code>) across API restarts.</td>
    </tr>
    <tr>
      <td><code>audit_logs</code><br><em>(AuditRecordModel)</em></td>
      <td><code>id</code><br><code>GUID</code></td>
      <td><code>ts</code> (UTC monotonic), <code>action_type</code>, <code>actor</code>, <code>input_event_id</code> (GUID), <code>model_used</code>, <code>citations</code> (list), <code>verdict</code> (JSON), <code>human_approved</code> (bool), <code>operator_id</code>, <code>prev_hash</code> (64-hex), <code>entry_hash</code> (64-hex).</td>
      <td>Index <code>(ts, action_type)</code> &amp; <code>entry_hash</code>. Serialized under per-loop <code>asyncio.Lock</code>. <code>GENESIS_HASH = "0"*64</code>. Retained across <code>/demo/reset</code>.</td>
    </tr>
  </tbody>
</table>

<div class="box navy-bg">
  <div class="box-title">How SHA-256 Hash Chaining Works in <code>api/app/audit.py</code> <span class="pill">Tamper-Evident</span></div>
  <p>Each new row reads the previous row's <code>entry_hash</code> (or 64 zeros for genesis), guarantees monotonic UTC timestamps (<code>+1µs</code> if needed), builds canonical sorted JSON over <code>{{prev_hash, id, ts, action_type, actor, input_event_id, model_used, citations, verdict, human_approved, operator_id}}</code>, and stores <code>SHA-256</code> as <code>entry_hash</code>. Calling <code>GET /audit/verify</code> walks the entire ordered log and detects any modified, deleted, or reordered record.</p>
</div>

<div class="page-break"></div>

<!-- ==================== SECTION 5: COMPLETE API MATRIX ==================== -->
<h2 class="sec-hdr" style="margin-top:2px;">Section 5 · Complete REST &amp; WebSocket API Matrix (All Observed Routes)</h2>

<table class="compact-tbl">
  <thead>
    <tr><th style="width:10%">Method</th><th style="width:28%">Endpoint Path</th><th style="width:13%">Source File</th><th style="width:15%">Auth Policy</th><th style="width:34%">Operational Behavior</th></tr>
  </thead>
  <tbody>
    <tr><td><code>GET</code></td><td><code>/</code></td><td><code>main.py</code></td><td>Public</td><td>API discovery metadata &amp; service pointers.</td></tr>
    <tr><td><code>GET</code></td><td><code>/healthz</code></td><td><code>main.py</code></td><td>Public</td><td>Liveness &amp; DB connection status (<code>HTTP 200</code>).</td></tr>
    <tr><td><code>GET</code></td><td><code>/auth/session</code></td><td><code>routes/auth.py</code></td><td>Public inspect</td><td>Reports authenticated/required/demo session state.</td></tr>
    <tr><td><code>POST</code></td><td><code>/auth/login</code></td><td><code>routes/auth.py</code></td><td>Rate-limited</td><td>Validates <code>PROHORI_API_KEY</code>, sets signed <code>HttpOnly</code> cookie.</td></tr>
    <tr><td><code>POST</code></td><td><code>/auth/logout</code></td><td><code>routes/auth.py</code></td><td>Exempt throttle</td><td>Clears operator session cookie.</td></tr>
    <tr><td><code>POST</code></td><td><code>/events</code></td><td><code>main.py</code></td><td>Required</td><td>Ingest alert, reject fake <code>analyst</code>, scrub, dedup, triage, correlate.</td></tr>
    <tr><td><code>GET</code></td><td><code>/events</code> &amp; <code>/events/{{id}}</code></td><td><code>main.py</code></td><td>Required</td><td>Paginated list (filters: <code>source</code>, <code>severity</code>) &amp; detail lookup.</td></tr>
    <tr><td><code>POST</code></td><td><code>/demo/reset</code></td><td><code>main.py</code></td><td>Required</td><td>Clears events, incidents, <code>blocked_ips</code>; retains audit trail honestly.</td></tr>
    <tr><td><code>GET</code></td><td><code>/devices</code></td><td><code>main.py</code></td><td>Required</td><td>Unified inventory of console sessions + LAN assets + risk summary.</td></tr>
    <tr><td><code>POST</code></td><td><code>/devices/scan</code></td><td><code>main.py</code></td><td>Required</td><td>On-demand active subnet sweep + port/banner risk inspection.</td></tr>
    <tr><td><code>POST</code></td><td><code>/devices/register</code></td><td><code>main.py</code></td><td>Required</td><td>HTTP registration/heartbeat for connected console devices.</td></tr>
    <tr><td><code>WS</code></td><td><code>/stream</code></td><td><code>main.py</code></td><td>Required</td><td>Duplex push: <code>new_event</code>, <code>event_enriched</code>, device presence.</td></tr>
    <tr><td><code>POST</code></td><td><code>/analyst/triage/{{id}}</code></td><td><code>routes/analyst.py</code></td><td>Required</td><td>Re-run grounded AI triage &amp; update stored verdict.</td></tr>
    <tr><td><code>POST</code></td><td><code>/analyst/ask</code></td><td><code>routes/analyst.py</code></td><td>Required + 20/m</td><td>EN/BN threat Q&amp;A grounded in recent context (2,000-char cap).</td></tr>
    <tr><td><code>POST</code></td><td><code>/analyst/ask/stream</code></td><td><code>routes/analyst.py</code></td><td>Required + 20/m</td><td>Simulated chunked SSE typewriter over completed answer.</td></tr>
    <tr><td><code>GET</code></td><td><code>/analyst/knowledge/{{doc_id}}</code></td><td><code>routes/analyst.py</code></td><td>Required</td><td>Fetch full entry from 31-document curated KB.</td></tr>
    <tr><td><code>GET</code></td><td><code>/analyst/incidents</code></td><td><code>routes/analyst.py</code></td><td>Required</td><td>Read-only correlated incident list (no DB mutation on GET).</td></tr>
    <tr><td><code>PATCH</code></td><td><code>/analyst/incidents/{{id}}/status</code></td><td><code>routes/analyst.py</code></td><td>Required</td><td>Transition <code>ACTIVE</code> / <code>CONTAINED</code> / <code>RESOLVED</code>; audited.</td></tr>
    <tr><td><code>GET</code></td><td><code>/audit</code></td><td><code>routes/sovereignty.py</code></td><td>Required</td><td>Paginated SHA-256 hash-chained audit entries.</td></tr>
    <tr><td><code>GET</code></td><td><code>/audit/verify</code></td><td><code>routes/sovereignty.py</code></td><td>Required</td><td>Recomputes full hash chain, returns <code>valid: true/false</code>.</td></tr>
    <tr><td><code>GET</code></td><td><code>/audit/handover</code></td><td><code>routes/sovereignty.py</code></td><td>Required</td><td>Deterministic EN/BN shift summary (<code>?hours=12&amp;lang=en|bn</code>).</td></tr>
    <tr><td><code>POST</code></td><td><code>/audit/approve</code></td><td><code>routes/sovereignty.py</code></td><td>Required</td><td>HITL IP containment (<code>422</code> invalid IP, honest enforce status).</td></tr>
    <tr><td><code>GET/DEL</code></td><td><code>/ratelimiter/denylist</code>, <code>/{{ip}}</code></td><td><code>routes/sovereignty.py</code></td><td>Required</td><td>List/remove blocked IPs; unblock logged to audit chain.</td></tr>
    <tr><td><code>GET/POST</code></td><td><code>/sovereignty/status</code>, <code>/toggle</code></td><td><code>routes/sovereignty.py</code></td><td>Required</td><td>Inspect or persist <code>local</code> vs <code>cloud</code> mode &amp; reload providers.</td></tr>
    <tr><td><code>GET</code></td><td><code>/pitchdeck</code>, <code>/architecture</code>, <code>/data</code>, <code>/security</code></td><td><code>routes/docs.py</code></td><td>HTML / CSP</td><td>Escaped HTML reference pages (aliases under <code>/docs/*</code>).</td></tr>
  </tbody>
</table>

<div class="box coral-left" style="margin-top:8px;">
  <div class="box-title"><span>Companion Sensor Microservice Routes (Ports <code>8081</code> · <code>8082</code> · <code>8083</code>)</span> <span class="pill-navy">All Loopback</span></div>
  <table class="compact-tbl" style="margin-bottom:0;">
    <thead>
      <tr><th style="width:16%">Service (Port)</th><th style="width:32%">Key Routes</th><th style="width:18%">Auth Policy</th><th style="width:34%">Key Safety Guarantee</th></tr>
    </thead>
    <tbody>
      <tr><td><strong>Honeypot</strong> (<code>:8081</code>)</td><td><code>GET /healthz</code> · <code>/login</code>, <code>/wp-login.php</code>, <code>/api/login</code> · <code>/.env</code>, <code>/admin</code>, <code>/phpmyadmin</code>, catch-all</td><td>Public decoy</td><td>Zero shell execution; metadata-only password fields; disk spool (200 max, 5s flush).</td></tr>
      <tr><td><strong>Abuse Guard</strong> (<code>:8082</code>)</td><td><code>GET /healthz</code> · <code>GET /guard/status</code> · HTTP/WS reverse proxy (<code>/stream</code>)</td><td>Exempt exact <code>/healthz</code></td><td>Sliding window <code>429</code>&rarr;<code>403</code>; body cap; XFF relay; disk spool; anti-lockout allowlist.</td></tr>
      <tr><td><strong>Discovery</strong> (<code>:8083</code>)</td><td><code>GET /healthz</code> · <code>POST /scan</code> · <code>GET/POST /allowlist</code></td><td>Fail-closed API key</td><td>Default loopback allowlist; blocks link-local/metadata IPv4/IPv6; DNS-validated connect.</td></tr>
    </tbody>
  </table>
</div>

<div class="page-break"></div>

<!-- ==================== SECTION 6: TOOLS, VERSIONS & LINKS ==================== -->
<h2 class="sec-hdr" style="margin-top:2px;">Section 6 · Complete Tools, Dependencies, Lockfile Versions &amp; Official URLs</h2>

<h3 class="sub-hdr" style="margin-top:5px;">A. Backend Runtime &amp; Dev Packages (Exact Ranges + <code>requirements.lock</code> Snapshot)</h3>
<table class="compact-tbl">
  <thead>
    <tr><th style="width:20%">Package / Tool</th><th style="width:16%">Range / Lock Ver</th><th style="width:12%">Scope</th><th style="width:36%">One-Line Purpose &amp; Where Used</th><th style="width:16%">Official Link</th></tr>
  </thead>
  <tbody>
    <tr><td><strong>Python</strong></td><td><code>3.11–3.13</code></td><td>Runtime</td><td>Core language for API, sensors, AI agents &amp; tests (<code>.python-version=3.13</code>).</td><td><a href="https://www.python.org/">python.org</a></td></tr>
    <tr><td><strong>FastAPI</strong></td><td><code>&gt;=0.115,&lt;1</code> (<code>0.162.2</code>)</td><td>Prod</td><td>Async REST API, OpenAPI <code>/docs</code>, SSE &amp; WebSockets across 4 Python services.</td><td><a href="https://fastapi.tiangolo.com/">fastapi.tiangolo.com</a></td></tr>
    <tr><td><strong>Uvicorn[standard]</strong></td><td><code>&gt;=0.32,&lt;1</code> (<code>0.54.0</code>)</td><td>Prod</td><td>ASGI server hosting ports <code>8000</code>, <code>8081</code>, <code>8082</code>, <code>8083</code>.</td><td><a href="https://www.uvicorn.org/">uvicorn.org</a></td></tr>
    <tr><td><strong>Pydantic v2</strong></td><td><code>&gt;=2.9,&lt;3</code> (<code>2.14.3</code>)</td><td>Prod</td><td>Strict schema validation (<code>extra=forbid</code>, IP/severity checks, payload caps).</td><td><a href="https://docs.pydantic.dev/">docs.pydantic.dev</a></td></tr>
    <tr><td><strong>pydantic-settings</strong></td><td><code>&gt;=2.5,&lt;3</code> (<code>2.16.2</code>)</td><td>Prod</td><td>Typed environment config loader reading <code>.env</code> / <code>infra/.env</code>.</td><td><a href="https://docs.pydantic.dev/">docs.pydantic.dev</a></td></tr>
    <tr><td><strong>SQLAlchemy[asyncio]</strong></td><td><code>&gt;=2.0.35,&lt;3</code> (<code>2.1.8</code>)</td><td>Prod</td><td>Typed async ORM powering <code>events</code>, <code>incidents</code>, <code>blocked_ips</code>, <code>audit_logs</code>.</td><td><a href="https://www.sqlalchemy.org/">sqlalchemy.org</a></td></tr>
    <tr><td><strong>greenlet</strong></td><td><code>&gt;=3.0,&lt;4</code> (<code>3.5.6</code>)</td><td>Prod</td><td>Required cooperative context layer for SQLAlchemy async sessions.</td><td><a href="https://pypi.org/project/greenlet/">pypi: greenlet</a></td></tr>
    <tr><td><strong>asyncpg</strong></td><td><code>&gt;=0.30,&lt;1</code> (<code>0.32.0</code>)</td><td>Prod</td><td>High-speed async PostgreSQL driver for Docker/cloud deployments.</td><td><a href="https://github.com/MagicStack/asyncpg">asyncpg</a></td></tr>
    <tr><td><strong>aiosqlite</strong></td><td><code>&gt;=0.20,&lt;1</code> (<code>0.22.1</code>)</td><td>Prod</td><td>Zero-config async SQLite driver (WAL fallback at <code>data/prohori.db</code>).</td><td><a href="https://aiosqlite.omnilib.dev/">aiosqlite</a></td></tr>
    <tr><td><strong>python-dotenv</strong></td><td><code>&gt;=1.0.1,&lt;2</code> (<code>1.2.4</code>)</td><td>Prod</td><td>Loads <code>.env</code> settings for auth/runtime consistency on startup.</td><td><a href="https://pypi.org/project/python-dotenv/">pypi: dotenv</a></td></tr>
    <tr><td><strong>httpx</strong></td><td><code>&gt;=0.27.2,&lt;1</code> (<code>0.28.1</code>)</td><td>Prod</td><td>Async HTTP client for sensors, Abuse Guard proxy &amp; LLM calls (<code>trust_env=False</code>).</td><td><a href="https://www.python-httpx.org/">python-httpx.org</a></td></tr>
    <tr><td><strong>websockets</strong></td><td><code>&gt;=13.1,&lt;16</code> (<code>15.0.1</code>)</td><td>Prod</td><td>WebSocket transport &amp; Abuse Guard <code>/stream</code> relay (lock aligned from 17.4).</td><td><a href="https://websockets.readthedocs.io/">websockets</a></td></tr>
    <tr><td><strong>python-multipart</strong></td><td><code>&gt;=0.0.12,&lt;1</code> (<code>0.0.33</code>)</td><td>Prod</td><td>Parses HTML form POST payloads on Deception Honeypot login traps.</td><td><a href="https://pypi.org/project/python-multipart/">multipart</a></td></tr>
    <tr><td><strong>pytest / pytest-asyncio</strong></td><td><code>&gt;=8,&lt;10</code> / <code>&gt;=0.23,&lt;2</code></td><td>Dev</td><td>Executes 123 backend, sensor, auth, concurrency &amp; launcher tests.</td><td><a href="https://pytest.org/">pytest.org</a></td></tr>
    <tr><td><strong>Ruff &amp; Mypy</strong></td><td><code>&gt;=0.8</code> / <code>&gt;=1.11</code></td><td>Dev</td><td>Linting/import hygiene &amp; static typing across 96 Python files (0 errors).</td><td><a href="https://docs.astral.sh/ruff/">astral.sh/ruff</a></td></tr>
    <tr><td><strong>pip-audit</strong></td><td><code>&gt;=2.7.0</code></td><td>Dev</td><td>Scans Python dependencies against known CVE vulnerability advisories.</td><td><a href="https://pypi.org/project/pip-audit/">pip-audit</a></td></tr>
    <tr><td><strong>Playwright</strong></td><td><code>&gt;=1.48.0</code></td><td>Dev</td><td>Browser automation for live UI QA, runtime palette audits &amp; PDF exports.</td><td><a href="https://playwright.dev/">playwright.dev</a></td></tr>
    <tr><td><strong>python-pptx / qrcode / Pillow</strong></td><td><code>&gt;=1.0 / &gt;=8.0 / &gt;=10</code></td><td>Dev</td><td>Generates pitch deck <code>.pptx</code>, QR code PNGs &amp; image aspect fitting.</td><td><a href="https://python-pptx.readthedocs.io/">python-pptx</a></td></tr>
  </tbody>
</table>

<h3 class="sub-hdr" style="margin-top:7px;">B. Frontend, AI Runtimes, Hosting &amp; Custom Engineering Scripts</h3>
<div class="grid-3" style="gap:5px;margin-bottom:0;">
  <div class="tool-card">
    <div class="tool-name">React 19 &amp; react-dom</div>
    <div class="tool-ver">^19.3.1</div>
    Component UI library driving the 2-column operator console, lazy modals &amp; EN/বাংলা state.<br><a href="https://react.dev/">react.dev</a>
  </div>
  <div class="tool-card">
    <div class="tool-name">Vite 8 &amp; @vitejs/plugin-react</div>
    <div class="tool-ver">^8.3.6 · Node ^20.19 || &gt;=22.12</div>
    Fast HMR dev server (<code>:3000</code>) &amp; code-split bundler (<code>vite build</code> in ~1.0s).<br><a href="https://vite.dev/">vite.dev</a>
  </div>
  <div class="tool-card">
    <div class="tool-name">TypeScript &amp; lucide-react</div>
    <div class="tool-ver">TS ~7.0.2 · lucide ^1.70.0</div>
    Strict static types across <code>web/src</code> + clean SVG icons (no Tailwind runtime).<br><a href="https://www.typescriptlang.org/">typescriptlang.org</a>
  </div>
  <div class="tool-card">
    <div class="tool-name">Vitest · Testing Library · jsdom</div>
    <div class="tool-ver">^5.1.2 · ^16.3.3 · ^31.3.0</div>
    Runs 9 frontend smoke tests covering DEMO banner, HITL failure, Reset confirm &amp; handover modal.<br><a href="https://vitest.dev/">vitest.dev</a>
  </div>
  <div class="tool-card">
    <div class="tool-name">Oxlint</div>
    <div class="tool-ver">^1.90.0</div>
    Ultra-fast JS/TS linter checking 25 files with 116 rules (0 warnings, 0 errors).<br><a href="https://oxc.rs/">oxc.rs</a>
  </div>
  <div class="tool-card">
    <div class="tool-name">Ollama (Llama 3.2 3B)</div>
    <div class="tool-ver">Local :11434 · Opt-in</div>
    On-premises neural LLM runtime (<code>keep_alive="60m"</code>); zero cloud bytes leave host.<br><a href="https://ollama.com/">ollama.com</a>
  </div>
  <div class="tool-card">
    <div class="tool-name">Gemini &amp; Groq Cloud APIs</div>
    <div class="tool-ver">Opt-in after Toggle</div>
    Optional cloud providers (header auth for Gemini), blocked by default Sovereignty Mode.<br><a href="https://ai.google.dev/">ai.google.dev</a> · <a href="https://groq.com/">groq.com</a>
  </div>
  <div class="tool-card">
    <div class="tool-name">Docker Compose &amp; Nginx</div>
    <div class="tool-ver">postgres:16.6-alpine</div>
    Non-root 6-container stack with CSP headers, SPA fallback &amp; internal DB network.<br><a href="https://docs.docker.com/compose/">docs.docker.com</a>
  </div>
  <div class="tool-card">
    <div class="tool-name">GitHub · Vercel · Render</div>
    <div class="tool-ver">Hosting &amp; Blueprints</div>
    Source repo on GitHub, static UI on Vercel, API &amp; 3 sensors declared in <code>render.yaml</code>.<br><a href="https://github.com/rahat4528/prohori-ai">GitHub Repo</a>
  </div>
</div>

<div class="page-break"></div>

<!-- ==================== SECTION 7: COMPLETE FINDINGS & FIX HISTORY ==================== -->
<h2 class="sec-hdr" style="margin-top:2px;">Section 7 · Complete Findings, Issues &amp; Remediation History (All Audit Rounds)</h2>

<div class="box coral-left">
  <div class="box-title">How This Project Was Hardened — Audit Evolution Summary <span class="pill">5 Audit Rounds</span></div>
  <p>Across six consecutive engineering and security audit rounds, Prohori AI progressed from an early <strong>38–50 test</strong> hackathon prototype to a <strong>123 pytest + 9 Vitest</strong> hardened system verified live on Windows. <strong>Judge Review Scorecard Jump:</strong> Security <strong>4/10 &rarr; 9/10</strong> · Code Quality <strong>5/10 &rarr; 9/10</strong> · Reliability <strong>5/10 &rarr; 9/10</strong> · Functionality <strong>6/10 &rarr; 9/10</strong> · UI/UX <strong>7/10 &rarr; 9/10</strong> · Testing <strong>6/10 &rarr; 9/10</strong>.</p>
</div>

<h3 class="sub-hdr">7A. Round 1 — Judge Review Audit (<code>F-01</code> to <code>F-16</code> · <code>docs/JUDGE_REVIEW.md</code>)</h3>
<table>
  <thead>
    <tr><th style="width:7%">ID</th><th style="width:7%">Prio</th><th style="width:21%">Area &amp; Files</th><th style="width:30%">Issue / Vulnerability Found</th><th style="width:27%">Fix Applied</th><th style="width:8%">Status</th></tr>
  </thead>
  <tbody>
    <tr><td><strong>F-01</strong></td><td>P0</td><td>Docker / Compose</td><td><code>api/Dockerfile</code> missed <code>analyst/</code> &amp; <code>knowledge/</code>; sensor imports broke; compose mount overwrote knowledge.</td><td>Root build context, copied <code>sensors/ip_utils.py</code>, fixed uvicorn targets &amp; mounts.</td><td>Fixed*</td></tr>
    <tr><td><strong>F-02</strong></td><td>P0</td><td>Auth / Write Routes</td><td>Reset, scan, register, triage, PATCH incident, unblock, WS skipped <code>PROHORI_API_KEY</code>.</td><td>Applied auth deps across all write/scan/control routes + WS.</td><td>Fixed</td></tr>
    <tr><td><strong>F-03</strong></td><td>P0</td><td>Proxy IP Spoofing</td><td>Blind trust of <code>X-Forwarded-For</code>/<code>X-Client-IP</code> let attackers spoof rate-limit IPs.</td><td><code>extract_client_ip()</code> parses XFF right-to-left only for <code>TRUSTED_PROXY_IPS</code>.</td><td>Fixed</td></tr>
    <tr><td><strong>F-04</strong></td><td>P0</td><td>SSRF / CRLF Scan</td><td><code>::ffff:169.254.169.254</code> bypassed guard; raw host written into HTTP <code>HEAD</code>.</td><td>Unwrapped IPv6-mapped IPs, blocked metadata/link-local, strict regex.</td><td>Fixed</td></tr>
    <tr><td><strong>F-05</strong></td><td>P0</td><td>XSS / CORS / CSP</td><td><code>DEBUG=True</code>, <code>CORS=["*"]</code> w/ creds, no CSP, unescaped HTML in <code>docs.py</code>.</td><td>Safe defaults, CSP headers, escaped HTML in <code>routes/docs.py</code>.</td><td>Fixed</td></tr>
    <tr><td><strong>F-06</strong></td><td>P0</td><td>Redaction Leak</td><td><code>API_KEY_REGEX</code> unused; <code>/analyst/ask</code> passed unredacted <code>event_context</code>.</td><td>Enabled key regexes + <code>sanitize_for_analyst()</code> inside <code>answer_question()</code>.</td><td>Fixed</td></tr>
    <tr><td><strong>F-07</strong></td><td>P0</td><td>Sovereignty Egress</td><td>Toggle didn't reload live agents or block Gemini/Groq; hung on missing Ollama.</td><td>Central <code>SOVEREIGNTY_STATE</code>, live reload, offline default, 30s CB.</td><td>Fixed</td></tr>
    <tr><td><strong>F-08</strong></td><td>P0</td><td>Incident 500 Crash</td><td>Sequential <code>INC-2026-000x</code> IDs collided; <code>.scalar_one_or_none()</code> crashed.</td><td>Hash-addressed <code>INC-2026-&lt;HEX6&gt;</code> &amp; <code>.scalars().all()</code>.</td><td>Fixed</td></tr>
    <tr><td><strong>F-09</strong></td><td>P0</td><td>Sensor Liveness</td><td>Abuse Guard proxied <code>/healthz</code> (<code>502</code>) &amp; leaked raw exception strings.</td><td>Standalone <code>/healthz</code>, safe JSON errors, <code>BackgroundTask</code> cleanup.</td><td>Fixed</td></tr>
    <tr><td><strong>F-10</strong></td><td>P1</td><td>Event Loop Freeze</td><td>Sync <code>arp -a</code> &amp; <code>gethostbyaddr()</code> stalled API ~25s on startup/scan.</td><td>Moved off-loop via <code>asyncio.to_thread()</code> (suite 62.8s &rarr; 14.56s).</td><td>Fixed</td></tr>
    <tr><td><strong>F-11</strong></td><td>P1</td><td>Alert Storm / Race</td><td>No dedup/idempotency; mid-request commits; <code>:memory:</code> SQLite races.</td><td>64-shard locks, UUID idempotency, atomic commit, WAL SQLite.</td><td>Fixed</td></tr>
    <tr><td><strong>F-12</strong></td><td>P1</td><td>Block Persistence</td><td>In-memory denylist lost on restart; no TTL or owner anti-lockout.</td><td><code>BlockedIPRecord</code> table, TTL expiry, CIDR allowlist, self-block refusal.</td><td>Fixed</td></tr>
    <tr><td><strong>F-13</strong></td><td>P1</td><td>Memory &amp; Sockets</td><td>Unbounded dicts in limiter/tracker; dead WS sessions stuck online.</td><td>Periodic pruning, caps, TTL eviction, dead socket disconnect.</td><td>Fixed</td></tr>
    <tr><td><strong>F-14..16</strong></td><td>P1–P2</td><td>UI, UTC &amp; Lint</td><td>Wrong <code>/audit/log</code> pointer, naive timestamps, stale panel state, 94 mypy / 4 ruff errors.</td><td>UTC validator, keyed React panel, SQLAlchemy 2.0 typing, 0 lint errors.</td><td>Fixed</td></tr>
  </tbody>
</table>
<p class="footnote">*F-01 Docker Compose files and non-root Dockerfiles were fixed and verified statically; live Docker daemon build/up remains unverified on this Windows host (see Section 8).</p>

<div class="page-break"></div>

<h3 class="sub-hdr" style="margin-top:2px;">7B. Round 2 — Deep Security &amp; Live-Test Audit (Parts 1 &amp; 2 · Commits <code>15b48e7..7652b4b</code>)</h3>
<table class="audit-tbl">
  <thead>
    <tr><th style="width:10%">Ref</th><th style="width:24%">Finding (Live Evidence)</th><th style="width:16%">Severity</th><th style="width:40%">Concrete Fix Applied</th><th style="width:10%">Commit</th></tr>
  </thead>
  <tbody>
    <tr><td><strong>P0-1 / P0-2</strong></td><td>Opt-in auth open by default; ALL read routes (<code>/events</code>, <code>/audit</code>, <code>/devices</code>, <code>/incidents</code>, <code>/denylist</code>) returned <code>200</code> w/o key.</td><td>Critical</td><td>Fail-closed startup unless <code>DEMO_MODE=true</code>; auth dep on all routes except <code>/</code> &amp; <code>/healthz</code>; auth-matrix test added.</td><td><code>15b48e7</code></td></tr>
    <tr><td><strong>P0-3 / 1.6</strong></td><td><code>POST /analyst/ask</code> open &amp; un-rate-limited (30/30 unauth requests succeeded in 9.09s).</td><td>Critical</td><td>Added auth + 20/min/IP rate limiter + 2,000-char cap (<code>422</code>) + <code>Retry-After</code>.</td><td><code>15b48e7</code></td></tr>
    <tr><td><strong>P0-4 / 6.2</strong></td><td>Console booted w/ canned Log4Shell alerts, simulated approvals on failure, unlabelled offline mode.</td><td>Critical</td><td>Persistent <code>DEMO DATA</code> banner (incl. pre-probe state), per-event <code>DEMO</code> badge, honest failure on <code>!resp.ok</code>, removed SW/cache wipe.</td><td><code>15b48e7</code></td></tr>
    <tr><td><strong>P0-5 / 2.3</strong></td><td>Discovery scanner open on <code>:8083</code> w/ full RFC 1918 default allowlist &amp; unauth <code>/allowlist</code>.</td><td>Critical</td><td>Fail-closed API key on <code>/scan</code> &amp; <code>/allowlist</code>; default loopback-only allowlist; concurrency/rate caps.</td><td><code>a2514b0</code></td></tr>
    <tr><td><strong>P0-6 / 2.2</strong></td><td>Honeypot sent plaintext <code>password_tried</code>. <em>(Corrected in Part 2: API redacted before DB, plaintext only in transit.)</em></td><td>P2 (downgraded)</td><td>Honeypot sends metadata only (length, classes, common-pw bool); server whitelists metadata keys &amp; keeps redaction.</td><td><code>ad0b0a3</code></td></tr>
    <tr><td><strong>P0-7 / 1.2</strong></td><td>Client injected fake <code>analyst</code> verdict (<code>provider:"attacker"</code>), stored verbatim &amp; misattributed in audit.</td><td>Critical</td><td>Server ignores client <code>analyst</code>, always runs server triage, server timestamps (<code>±300s</code>), 64 KB cap (<code>413</code>).</td><td><code>15b48e7</code></td></tr>
    <tr><td><strong>P1-1</strong></td><td><code>render.yaml</code> bare hostname <code>EVENT_API_URL</code> dropped honeypot events silently; CORS <code>*</code>.</td><td>High</td><td>HTTPS URL normalization, all 4 backend services in <code>render.yaml</code>, generated API key, pinned CORS origins.</td><td><code>a2514b0</code></td></tr>
    <tr><td><strong>P1-2 / 7.1</strong></td><td>By-value <code>AsyncSessionLocal</code> import broke SQLite fallback; fallback logged DB password.</td><td>High</td><td>Module-level <code>database.AsyncSessionLocal()</code> everywhere; masked DB URL creds; removed credential defaults.</td><td><code>180d057</code></td></tr>
    <tr><td><strong>P1-3 / 1.3</strong></td><td>Bogus LLM severity (<code>"banana"</code>) caused <code>GET /events</code> <code>500</code> &amp; dropped connection.</td><td>High</td><td>Validated/coerced enum before persist + tolerant read path + SQLite/Postgres <code>CHECK</code> constraints.</td><td><code>a2514b0</code></td></tr>
    <tr><td><strong>P1-4 / 1.4</strong></td><td><code>GET /analyst/incidents</code> mutated DB (created 3 rows unauthenticated); burst merged distinct events.</td><td>High</td><td>Correlation moved to ingest; GET strictly read-only + auth; resolved never resurrected; richer dedup key.</td><td><code>a2514b0</code></td></tr>
    <tr><td><strong>P1-5 / 1.7</strong></td><td>HITL approved <code>"999.999.999.999"</code>, <code>"hello"</code>, self-asserted <code>operator_id:"mallory"</code>.</td><td>High</td><td><code>ipaddress</code> validation, action enum, honest <code>APPROVED_NOT_ENFORCED</code> status, actor bound to principal.</td><td><code>a2514b0</code></td></tr>
    <tr><td><strong>P1-7..P1-12</strong></td><td>Broad <code>172.16/12</code> trusted proxy; DNS TOCTOU; fabricated <code>unknown_active</code> banners; <code>/healthz-anything</code> bypass; always-on LAN scan; Docker exposure.</td><td>High</td><td>Loopback default proxy; direct validated-IP connect; honest banners; exact-path exempt; <code>ENABLE_LAN_SCAN=false</code> default; non-root Docker + <code>.dockerignore</code> + nginx CSP.</td><td><code>a2514b0</code></td></tr>
    <tr><td><strong>P1-7.2 (New)</strong></td><td>Ollama/cloud <code>httpx.AsyncClient</code> honored proxy env (<code>trust_env=True</code>), routing local calls via proxy.</td><td>High</td><td><code>trust_env=False</code> on all providers &amp; sensors; catch <code>httpx.HTTPError</code> broadly; invalid <code>LLM_PROVIDER</code> warns.</td><td><code>cca1598</code></td></tr>
    <tr><td><strong>P2-1..P2-12</strong></td><td>RAG/pgvector &amp; immutable audit overclaims, constant <code>0.94</code> confidence, invented <code>192.168.1.189</code>, ungrounded <code>CWE-78</code>/<code>T1078</code>, Bangla U+FFFD mojibake, frontend bugs, fake SSE claim, duplicate route, unsourced stats.</td><td>Medium</td><td>Reworded claims honestly; hash-chained audit; dynamic evidence confidence; grounding on all paths; 0 U+FFFD test; fixed <code>Shift+S/D</code>, language persist &amp; <code>&lt;html lang&gt;</code>; removed duplicate route.</td><td><code>68001ae</code></td></tr>
    <tr><td><strong>P3-2..P3-7</strong></td><td>~1,050 lines dead UI code, unsplit requirements, loose <code>.gitignore</code>, zero frontend tests, no CI template.</td><td>Low</td><td>Pruned dead components, split <code>requirements.txt</code> / <code>requirements-dev.txt</code>, tightened <code>.gitignore</code>, added Vitest + <code>infra/ci.github-actions.yml</code>.</td><td><code>f6cbd2e</code></td></tr>
  </tbody>
</table>

<div class="page-break"></div>

<h3 class="sub-hdr" style="margin-top:2px;">7C. Round 3 — Part 3 Re-Check &amp; Final Verification Report Fixes (<code>b9a19f0..f7b51e0</code>)</h3>
<table class="audit-tbl">
  <thead>
    <tr><th style="width:12%">Commit</th><th style="width:32%">Issue Caught in Re-Check</th><th style="width:56%">Resolution Verified</th></tr>
  </thead>
  <tbody>
    <tr><td><code>b9a19f0</code> / <code>748e802</code></td><td>Over-redacted password metadata, duplicate <code>429</code> flood rows, WS proxy client IP, nginx CSP inheritance, duplicate Bangla screenshot.</td><td>Whitelisted metadata keys (<code>password_length</code>/classes/<code>is_common</code>); limiter dedup; XFF relay on WS proxy; tightened nginx CSP headers; recaptured genuine Bangla screenshot.</td></tr>
    <tr><td><code>6ccf474</code></td><td>Launcher didn't export key; HITL still approved bad IP targets; global limiter locked out operator polling; spool waited for next event; idempotency mismatch returned <code>201</code>; DB wrote to repo root; mismatched citations (DoS&rarr;<code>T1110.001</code>).</td><td>Exported <code>PROHORI_API_KEY</code> to children; HTTP <code>422</code> on invalid IP targets; authenticated operator exempted from edge throttle; periodic background spool flush; HTTP <code>409</code> on conflicting <code>Idempotency-Key</code>; fallback DB moved to <code>data/prohori.db</code>; semantic offline citations fixed (DoS&rarr;<code>T1499.002</code>, heartbeat&rarr;<code>[]</code>).</td></tr>
    <tr><td><code>08fcf58</code></td><td>Generated API key printed in full in terminal.</td><td>Masked printed key preview (<code>abcd...</code>) in launchers while writing full key to <code>.env</code>.</td></tr>
    <tr><td><code>cf7e059</code></td><td>High-value morning briefing missing for SME IT staff.</td><td>Added authenticated offline <code>GET /audit/handover?hours=12&amp;lang=en|bn</code> endpoint, printable copy-to-clipboard modal, Bangla cleanliness &amp; Vitest coverage.</td></tr>
    <tr><td><code>57b3b6f</code> / <code>a2c804a</code></td><td>Abuse Guard queue was memory-only; no Python lockfiles.</td><td>Added persistent disk spool + background flush to Abuse Guard; added <code>requirements.lock</code> &amp; <code>requirements-dev.lock</code>.</td></tr>
    <tr><td><code>6cc83b4</code> / <code>f7b51e0</code></td><td>Absolute "100% air-gapped" badge overstated; 481 kB single JS chunk; <code>PERIMETER_FIREWALL_DROP</code> mismatch.</td><td>Qualified badge to <em>"100% air-gapped in Sovereign Mode (default)"</em>; lazy code-split modals (main chunk 416.5 kB); fixed action type + added frontend Vitest tests (now 6/6).</td></tr>
  </tbody>
</table>

<h3 class="sub-hdr" style="margin-top:7px;">7D. Round 4 — Clean-PC Portability, Linux Stop Bug &amp; Live Wi-Fi Debugging (<code>9e91a0c..31cfb2b</code>)</h3>
<table class="audit-tbl">
  <thead>
    <tr><th style="width:12%">Commit</th><th style="width:32%">Issue Found on Clean-PC / Live Tests</th><th style="width:56%">Resolution Verified</th></tr>
  </thead>
  <tbody>
    <tr><td><code>9e91a0c</code></td><td><code>.python-version=3.13.1</code> too rigid; <code>HOST=0.0.0.0</code> default; lockfile <code>websockets==17.4</code> conflicted with <code>&lt;16</code>; <code>demo_traffic.py</code> missed <code>X-API-Key</code>.</td><td>Updated <code>.python-version</code> to <code>3.13</code>, default <code>HOST="127.0.0.1"</code>, added <code>engines</code> in <code>web/package.json</code>, aligned lockfiles to <code>websockets==15.0.1</code>, added key header in <code>demo_traffic.py</code>.</td></tr>
    <tr><td><code>4ab4293</code></td><td>Placeholder <code>.env</code> trap broke cold start; MS Store Python stub; PS 5.1 stderr <code>NativeCommandError</code>; <code>start.sh</code> was <code>100644</code> (not executable); no readiness checks or PID cleanup.</td><td>Hardened <code>run.ps1</code>, <code>start_all.bat</code>, and <code>start.sh</code> (<code>100755</code>): Python <code>3.11–3.13</code> &amp; MS Store stub skip, placeholder <code>.env</code> auto-healing (respecting <code>DEMO_MODE=true</code>), import checks, busy-port checks, 60s readiness polling, PID-scoped <code>-Stop</code>, PS 5.1 AST test.</td></tr>
    <tr><td><code>41e30ae</code></td><td>20+ docs had stale <code>copy .env.example</code>, <code>Node 18+</code>, <code>4 services</code>, <code>STIX/Tailwind</code>, hardcoded <code>C:\diu\</code> paths, and old test counts.</td><td>Rewrote Windows-first setup guides &amp; swept claims across 21 markdown docs; zero hardcoded <code>C:\diu</code> paths left.</td></tr>
    <tr><td><code>9a13b8c</code></td><td><strong>Linux bug:</strong> <code>start.sh --stop</code> orphaned Vite on port <code>3000</code> (3/3 times); Node gate allowed <code>21.x</code> &amp; <code>22.0–22.11</code>; doc nits (<code>C:\Users\Rahat</code>, bare <code>npm</code>/<code>&amp;&amp;</code>).</td><td>Replaced subshell <code>npm run dev</code> with direct <code>exec ./node_modules/.bin/vite</code> + recursive <code>kill_tree()</code> in <code>start.sh</code>; tightened Node gate in <code>run.ps1</code>/<code>start.sh</code>/<code>package.json</code> to Vite 8's exact <code>^20.19.0 || &gt;=22.12.0</code>; verified Windows start&rarr;stop&rarr;restart (<code>8.6s</code>).</td></tr>
    <tr><td><code>31cfb2b</code></td><td>Live Wi-Fi check showed duplicate <code>"Router / Default Gateway (Wi-Fi Router / Default Gateway)"</code>, missing Tenda OUIs (<code>50:0F:F5</code>, <code>D8:32:14</code>), passive mode looked "Safe" without cue, manual key hunting, orphaned port listener when terminal closed manually.</td><td>Fixed OUI lookup precedence + added 5 Tenda prefixes; added passive-list banner in <code>ConnectedDevicesModal.tsx</code>; auto-copied <code>PROHORI_API_KEY</code> to clipboard in <code>run.ps1</code>; added port-owner cleanup in <code>Stop-TrackedProcesses</code>; bumped readiness timeout to <code>5s</code>; enabled <code>ENABLE_LAN_SCAN=true</code> in local gitignored <code>c:\diu\.env</code> only.</td></tr>
    <tr><td><code>24 Dec</code></td><td>Loopback XFF spoofing via uvicorn proxy headers; regex/non-IPv6 firewall gaps; weak placeholder keys; rate-limiter <code>/auth/login</code> flood lockout; gateway/special-IP block allowed; UI offline fallback masking HTTP errors &amp; missing Reset confirm.</td><td>Added <code>--no-proxy-headers</code> to launchers/Dockerfiles; IPv4/IPv6 validation, scoped triage &amp; out-of-scope abstention; weak-key rejection; <code>/auth/login</code> exemption; special/gateway IP refusal; Reset confirm, honest Ask error &amp; <code>0</code> Oxlint warnings (<code>123</code> Pytest + <code>9</code> Vitest).</td></tr>
  </tbody>
</table>

<div class="box" style="margin-top:8px;">
  <div class="box-title"><span>7E. Repository Size Breakdown (386 Tracked Files — Why Direct GitHub Clone Is Slow on Low Bandwidth)</span> <span class="pill-outline">84.9 MiB Total</span></div>
  <table class="audit-tbl" style="margin-bottom:0;">
    <thead>
      <tr><th style="width:36%">Path</th><th style="width:10%">Files</th><th style="width:14%">Size</th><th style="width:40%">Share &amp; Reason Retained / Impact</th></tr>
    </thead>
    <tbody>
      <tr><td><code>scania_aps_failure_prediction/</code></td><td>9</td><td><strong>56,664 KB (55.3 MB)</strong></td><td>Separate ML project CSVs, notebook &amp; <code>rf_scania_pipeline.joblib</code> pickle — kept per team decision.</td></tr>
      <tr><td><code>docs/</code> (mostly archival PNG screenshots)</td><td>176</td><td><strong>22,278 KB (21.8 MB)</strong></td><td>Verification captures, before/after palette audits &amp; pitch artifacts.</td></tr>
      <tr><td><code>Project_Study_And_Pitch_Pack/</code></td><td>33</td><td><strong>5,301 KB (5.2 MB)</strong></td><td>Earlier study PDFs/PPTXs (duplicates Scania model artifact).</td></tr>
      <tr><td><code>Prohori AI Logo.html</code></td><td>1</td><td><strong>1,067 KB (1.0 MB)</strong></td><td>Embedded base64 standalone logo asset.</td></tr>
      <tr><td><strong>Prohori AI App Code</strong> (<code>web/ api/ sensors/ analyst/ knowledge/ scripts/ infra/</code> + configs)</td><td>167</td><td><strong>1,647 KB (1.6 MB)</strong></td><td>Entire running 5-service SOC app! Downloads in <strong>38.8s</strong> via sparse clone even at low speed.</td></tr>
    </tbody>
  </table>
</div>

<div class="page-break"></div>

<!-- ==================== SECTION 8: OPEN RISKS & MANUAL ACTIONS ==================== -->
<h2 class="sec-hdr">Section 8 · Open Risks, Deferred Items &amp; Honest Technical Limitations</h2>

<div class="box warn-box">
  <div class="box-title">Transparency Register — What Is NOT Fixed, Deferred, or Unverified on This Host <span class="pill">Read Before Judging</span></div>
  <table>
    <thead>
      <tr><th style="width:22%">Item</th><th style="width:12%">Category</th><th style="width:66%">Exact Current State &amp; Recommended Action</th></tr>
    </thead>
    <tbody>
      <tr><td><strong>GitHub Actions CI Inactive</strong></td><td>Manual Action</td><td>Template exists at <code>infra/ci.github-actions.yml</code>; not placed in <code>.github/workflows/ci.yml</code> because OAuth token lacked <code>workflow</code> scope. Copy via GitHub web UI to activate green badge.</td></tr>
      <tr><td><strong>~86 MB Repo Bloat</strong></td><td>First Impression</td><td>Scania CSVs + pickle model (<code>.joblib</code>) + 22 MB screenshots remain tracked per user choice. Observed GitHub download on slow ISP: <strong>~2–25 KiB/s</strong> (~1 hr full clone). <strong>Mitigation:</strong> pre-install on USB or use the 39s sparse clone (Section 10).</td></tr>
      <tr><td><strong>Untested Environments (Here)</strong></td><td>Verification Gap</td><td>On this Windows PC, the following were checked statically only (not run live): Linux <code>start.sh</code> runtime, Docker Compose build/up, Render cloud redeploy, real PostgreSQL/<code>pgvector</code> daemon, and <code>npm audit</code> (previously returned 403 on restricted proxy).</td></tr>
      <tr><td><strong>Render Sensor Key Mirroring</strong></td><td>Deployment</td><td>In <code>render.yaml</code>, <code>prohori-api</code> auto-generates <code>PROHORI_API_KEY</code>, while the 3 sensors use <code>sync: false</code> for <code>EVENT_API_URL</code>/<code>UPSTREAM_URL</code>/<code>PROHORI_API_KEY</code> — requires one-time manual copy in Render dashboard.</td></tr>
      <tr><td><strong>Bangla Native-Speaker Review</strong></td><td>Linguistic</td><td>Automated tests guarantee zero <code>U+FFFD</code> mojibake, but human native-speaker sign-off in <code>docs/BANGLA_REVIEW.md</code> is still pending — especially for 3B CPU Ollama outputs (which show noticeable phrasing errors).</td></tr>
      <tr><td><strong>Scale / Single-Process Limits</strong></td><td>Architecture</td><td>Sliding-window rate limiter, 10s dedup cache, and honeypot trackers live in per-process memory. Event pruning (<code>5,000</code> max) runs on ~250s loop cadence. Horizontal multi-replica scaling needs Redis/Postgres shared state.</td></tr>
      <tr><td><strong>Enforcement &amp; Threat Model</strong></td><td>Security Scope</td><td><strong>Approve Defense</strong> updates Prohori's software denylist + <code>blocked_ips</code>; it never edits host OS <code>iptables</code>/<code>UFW</code> silently. <code>X-Operator-Id</code> is an advisory label, not cryptographic identity. WS query-string keys can appear in proxy logs (header/cookie preferred). Host OS compromise or leaked <code>PROHORI_API_KEY</code> requires rotation + restart.</td></tr>
      <tr><td><strong>Architecture / Hygiene Debt</strong></td><td>Maintainability</td><td><code>api/app/main.py</code> (~1,128 lines) and <code>network_discovery.py</code> (~1,165 lines) remain large; Alembic migrations &amp; FKs absent (<code>create_all</code> only); <code>analyst</code> payload typed as <code>dict[str, Any]</code>; 113+ earlier commits used generic author <code>"Prohori Builder"</code> (now set to <code>rahat4528</code>).</td></tr>
      <tr><td><strong>Minor Local / Form Items</strong></td><td>Presentation</td><td>Two local clones exist on dev PC (<code>C:\diu</code> updated to the 24 Dec 2026 release + <code>ENABLE_LAN_SCAN=true</code>; earlier <code>C:\prohori-ai</code> test copy may hold an older revision if not pulled). Older docs still have minor <code>[FILL]</code> placeholders.</td></tr>
    </tbody>
  </table>
</div>

<!-- ==================== SECTION 9: BENCHMARKS, TESTS & SCREENSHOTS ==================== -->
<h2 class="sec-hdr">Section 9 · Empirical Benchmarks, Verified Test Results &amp; Live Console Captures</h2>

<div class="grid-3">
  <div class="box">
    <div class="box-title">Deterministic Engine (20 Alerts) <span class="pill-navy">Plane 1</span></div>
    <p><em>Source: <code>scripts/benchmark_latency.py</code></em></p>
    <ul>
      <li><strong>Cold Start (Alert 1):</strong> <code>2,111.45&nbsp;ms</code></li>
      <li><strong>Steady-State Median:</strong> <strong><code>32.03&nbsp;ms</code></strong></li>
      <li><strong>Steady-State Range:</strong> <code>30.82–35.61&nbsp;ms</code></li>
      <li><strong>Cloud Egress:</strong> <code>0&nbsp;bytes</code></li>
    </ul>
  </div>
  <div class="box">
    <div class="box-title">Ollama Llama 3.2 CPU (20 Alerts) <span class="pill">Plane 2</span></div>
    <p><em>AMD Ryzen 7 PRO 4750U · 32 GB · No GPU</em></p>
    <ul>
      <li><strong>Direct LLM Success:</strong> <strong>17 / 20 (85%)</strong></li>
      <li><strong>JSON Fallback (Safe):</strong> <strong>3 / 20 (15%)</strong></li>
      <li><strong>Cold Start:</strong> <code>77.28&nbsp;s</code> · <strong>Median:</strong> <code>69.91&nbsp;s</code></li>
      <li><strong>Citations Verified:</strong> <strong>59 / 60</strong> (<code>T1490.001</code> stripped!)</li>
    </ul>
  </div>
  <div class="box">
    <div class="box-title">Failover &amp; Load Caveats <span class="pill-outline">Honest</span></div>
    <p><em>Failure Injection + In-Process SQLite</em></p>
    <ul>
      <li><strong>Daemon Down:</strong> Fallback in <code>2,461&nbsp;ms</code></li>
      <li><strong>Forced Timeout:</strong> Fallback in <code>441.6&nbsp;ms</code></li>
      <li><strong>Bad JSON:</strong> Fallback in <code>1.87&nbsp;ms</code></li>
      <li><strong>Load Test (SQLite):</strong> 1,000/1,000 OK @ <code>85.5&nbsp;rps</code>, <strong>p95 <code>1,385&nbsp;ms</code> / p99 <code>2,962&nbsp;ms</code></strong> (retest Postgres!)</li>
    </ul>
  </div>
</div>

<div class="page-break"></div>

<h3 class="sub-hdr" style="margin-top:2px;">Latest Verification Suite Results (Executed After Final Edit — 24 Dec 2026)</h3>
<table class="compact-tbl">
  <thead>
    <tr><th style="width:27%">Check / Command</th><th style="width:22%">Result</th><th style="width:51%">Observed Evidence &amp; Notes</th></tr>
  </thead>
  <tbody>
    <tr><td><code>pytest -p asyncio -v</code></td><td><strong>123 passed</strong> (0 failed)</td><td><code>27.11s</code> · API, Auth Matrix, Devices, OUI, Handover, Sensors, PS 5.1 AST, Vite 8 Node gate, Offline Abstention &amp; Semantic Citations. <em>(1 pre-existing Pydantic/async warning.)</em></td></tr>
    <tr><td><code>ruff check .</code></td><td><strong>All checks passed!</strong></td><td>0 lint or import-ordering issues across repository (incl. <code>Last-09/</code> generator).</td></tr>
    <tr><td><code>mypy .</code></td><td><strong>Success (96 files)</strong></td><td>0 static typing errors across 96 Python source files.</td></tr>
    <tr><td><code>scripts/check_palette.py</code></td><td><strong>PASS (27 files)</strong></td><td>100% Navy/Cream/Coral compliance — zero unauthorized hex colors.</td></tr>
    <tr><td><code>npm.cmd --prefix web run lint</code></td><td><strong>0 warnings, 0 errors</strong></td><td>Oxlint checked 25 files with 116 rules in 227 ms.</td></tr>
    <tr><td><code>npm.cmd --prefix web test</code></td><td><strong>9 passed (9)</strong></td><td>Vitest smoke tests: DEMO banner, HITL honest failure, Reset confirm, Ask error &amp; Handover EN/BN modal.</td></tr>
    <tr><td><code>npm.cmd --prefix web run build</code></td><td><strong>Built in 1.42s</strong></td><td>Clean <code>tsc -b</code> + Vite 8.3.8 code-split production build (main chunk 421.40 kB).</td></tr>
    <tr><td><strong>Windows Live Start &rarr; Stop &rarr; Restart</strong></td><td><strong>PASS (8.6s warm boot)</strong></td><td>All 5 ports (<code>8000/8081/8082/8083/3000</code>) returned HTTP <code>200</code> &amp; freed cleanly both stops.</td></tr>
    <tr><td><strong>Clean Cold-Start Install (41e30ae)</strong></td><td><strong>PASS (430.1s slow ISP)</strong></td><td>Fresh tracked clone (no <code>.env</code>/<code>.venv</code>/<code>node_modules</code>): generated key, installed pip + <code>npm ci</code> (24s), E2E auth/ingest/approve/verify/handover all passed.</td></tr>
    <tr><td><strong>Real Local Wi-Fi Scan (<code>192.168.0.x</code>)</strong></td><td><strong>PASS (5 real devices)</strong></td><td><code>.103</code> DESKTOP-A8KSKSG (<strong>high 65</strong>, ports <code>445/135/139</code>); <code>.1</code> Tenda Router (<strong>medium 27</strong>, HTTP <code>80</code>); <code>.100</code> Tenda Device; <code>.101/.102</code> randomized phones (low).</td></tr>
  </tbody>
</table>

<div class="grid-2" style="gap:6px;margin-bottom:6px;">
  <div class="box" style="padding:6px 8px;margin-bottom:0;">
    <div class="box-title"><span>Live UI — Threat Dossier (EN, KB-Grounded)</span> <span class="pill-navy">90/10 UI</span></div>
    <img class="screen-img tight" src="{ui_en}" alt="English Threat Dossier" />
  </div>
  <div class="box" style="padding:6px 8px;margin-bottom:0;">
    <div class="box-title"><span>Live UI — Native Bengali Parity (বাংলা)</span> <span class="pill">Live BN</span></div>
    <img class="screen-img tight" src="{ui_bn}" alt="Bengali Operator Console" />
  </div>
  <div class="box" style="padding:6px 8px;margin-bottom:0;">
    <div class="box-title"><span>Live UI — Human-in-the-Loop Approved State</span> <span class="pill">HITL</span></div>
    <img class="screen-img tight" src="{ui_hitl}" alt="HITL Approved State" />
  </div>
  <div class="box" style="padding:6px 8px;margin-bottom:0;">
    <div class="box-title"><span>Live UI — Audit Log Drawer <em>(palette-pass)</em></span> <span class="pill-navy">Audit</span></div>
    <img class="screen-img tight" src="{ui_audit}" alt="Audit Trail Drawer" />
  </div>
</div>

<div class="box" style="padding:6px 9px;">
  <div class="box-title"><span>Strict 90/10 Design System — Verified Contrast &amp; Pixel Share (<code>docs/DESIGN_SYSTEM.md</code>)</span> <span class="pill">WCAG AAA</span></div>
  <div class="grid-2" style="margin-bottom:0;">
    <div>
      <ul>
        <li><strong>Navy (<code>#14213D</code>) on Cream (<code>#F4EDE0</code>):</strong> <strong>13.72:1</strong> (WCAG AAA &ge; 7:1)</li>
        <li><strong>Navy (<code>#14213D</code>) on Coral (<code>#FF6258</code>):</strong> <strong>5.43:1</strong> (WCAG AA &ge; 4.5:1)</li>
        <li><strong>Prohibited:</strong> Coral text on Cream (2.53:1 FAIL) — never used.</li>
        <li><strong>Typography:</strong> Bundled offline WOFF2 (<code>Hind Siliguri</code>, <code>Plus Jakarta Sans</code>, <code>JetBrains Mono</code>).</li>
      </ul>
    </div>
    <div>
      <p style="margin-bottom:3px;"><strong>1920×1080 Dominant (Navy+Cream): 96.71%</strong> vs <strong>Coral: 3.29%</strong></p>
      <div class="bar-wrap"><div class="bar-navy" style="width:96.71%;display:inline-block;"></div><div class="bar-fill" style="width:3.29%;display:inline-block;"></div></div>
      <p style="margin:5px 0 3px;"><strong>1366×768 Dominant: 95.48%</strong> vs <strong>Coral: 4.52%</strong></p>
      <div class="bar-wrap"><div class="bar-navy" style="width:95.48%;display:inline-block;"></div><div class="bar-fill" style="width:4.52%;display:inline-block;"></div></div>
      <p style="margin:5px 0 3px;"><strong>390×844 Mobile Dominant: 95.77%</strong> vs <strong>Coral: 4.23%</strong></p>
      <div class="bar-wrap"><div class="bar-navy" style="width:95.77%;display:inline-block;"></div><div class="bar-fill" style="width:4.23%;display:inline-block;"></div></div>
    </div>
  </div>
</div>

<div class="page-break"></div>

<!-- ==================== SECTION 10: SETUP, CLONE & TROUBLESHOOTING ==================== -->
<h2 class="sec-hdr">Section 10 · Clean-PC Installation, GitHub Cloning &amp; Troubleshooting Runbook</h2>

<div class="grid-2">
  <div class="box coral-left">
    <div class="box-title">Method A · Windows One-Click Launcher (Primary) <span class="pill">Recommended</span></div>
    <pre>cd C:\
git clone https://github.com/rahat4528/prohori-ai.git C:\prohori-ai
cd C:\prohori-ai
.\start_all.bat</pre>
    <ul>
      <li><strong>Prerequisites:</strong> Python <strong>3.12 or 3.13</strong> (tick <em>"Add python.exe to PATH"</em>; disable Windows Store <code>python.exe</code> alias if triggered), Node.js <strong>22 LTS (&ge;22.12)</strong>, Git.</li>
      <li><strong>Do NOT copy <code>.env.example</code>!</strong> Launcher creates/heals <code>.env</code> automatically, builds <code>.venv</code> + <code>npm ci</code>, verifies all 5 ports, and auto-copies <code>PROHORI_API_KEY</code> to clipboard (press <strong>Ctrl+V</strong> into Sign-In).</li>
      <li><strong>Stop cleanly:</strong> <code>.\run.ps1 -Stop</code>. Optional trusted-LAN mode: <code>.\run.ps1 -Lan</code>.</li>
    </ul>
  </div>
  <div class="box coral-left">
    <div class="box-title">Method B · Slow Wi-Fi Sparse Clone (~39s Tested) <span class="pill-navy">Venue Backup</span></div>
    <pre>cd C:\
git clone --depth 1 --filter=blob:none --sparse https://github.com/rahat4528/prohori-ai.git C:\prohori-ai
cd C:\prohori-ai
git sparse-checkout set api analyst knowledge sensors web scripts infra
.\start_all.bat</pre>
    <ul>
      <li>Skips the ~84 MB dataset/screenshots/study-pack bloat; downloads only the ~1.6 MB running app code (<strong>38.8s</strong> measured even on low bandwidth).</li>
      <li><strong>USB Copy Tip:</strong> If copying folder between PCs, delete stale <code>.venv</code> and <code>web\node_modules</code> first so the launcher rebuilds clean local binaries.</li>
    </ul>
  </div>
  <div class="box">
    <div class="box-title">Method C · Linux / macOS Launcher &amp; Docker Compose <span class="pill-navy">Cross-OS</span></div>
    <pre># Linux / macOS (mode 100755 executable):
./start.sh          # Stop: ./start.sh --stop   |  LAN: ./start.sh --lan

# Docker Compose (always pass root .env file!):
docker compose -f infra/docker-compose.yml --env-file .env up --build -d</pre>
    <p style="font-size:7.35pt;"><code>start.sh</code> uses direct <code>exec ./node_modules/.bin/vite</code> + recursive <code>kill_tree()</code> to avoid orphaned Vite processes on port <code>3000</code>. <em>(Verify live on your Linux host — tested statically here.)</em></p>
  </div>
  <div class="box">
    <div class="box-title">Check GitHub Sync Status (1 Command or Browser) <span class="pill-outline">Git</span></div>
    <pre>git status</pre>
    <p style="font-size:7.4pt;">Healthy output reads: <strong><code>Your branch is up to date with 'origin/...'</code></strong> and <strong><code>nothing to commit, working tree clean</code></strong>. Or open <a href="https://github.com/rahat4528/prohori-ai">github.com/rahat4528/prohori-ai</a> and confirm the latest commit on <code>main</code> is synced.</p>
  </div>
</div>

<h3 class="sub-hdr">Common Errors &amp; Exact Fixes (Troubleshooting Table)</h3>
<table>
  <thead>
    <tr><th style="width:28%">Symptom / Error</th><th style="width:28%">Root Cause</th><th style="width:44%">Exact Fix</th></tr>
  </thead>
  <tbody>
    <tr><td><code>git clone</code> stuck at <code>10–25 KiB/s</code></td><td>~86 MB repo over slow ISP/Wi-Fi.</td><td>Stop with <code>Ctrl+C</code> and use the <strong>Sparse Clone</strong> command above (~39s) or USB copy.</td></tr>
    <tr><td><code>Invalid operator API key</code></td><td>Pasted key from wrong folder's <code>.env</code>, or included <code>DEMO_MODE=...</code> line.</td><td>Use the exact single-line value from the <strong>running folder's</strong> <code>.env</code> (<code>C:\diu</code> vs <code>C:\prohori-ai</code>).</td></tr>
    <tr><td><code>PositionalParameterNotFound</code> on <code>start_all.bat</code></td><td>Pasted API key onto the end of <code>.\start_all.bat</code>.</td><td>Run <code>.\start_all.bat</code> alone; paste key into the <strong>browser popup</strong>, not PowerShell.</td></tr>
    <tr><td><code>Port 3000 / 8000 already in use</code></td><td>Previous stack or orphaned <code>node.exe</code>/<code>python.exe</code> still running.</td><td>Run <code>.\run.ps1 -Stop</code> (or close leftover processes from that folder in Task Manager).</td></tr>
    <tr><td><code>python</code> opens Microsoft Store</td><td>Store App Execution Alias intercepts <code>python</code>.</td><td>Install Python 3.12/3.13 from <code>python.org</code> (Add to PATH) &amp; turn off Store aliases in Settings.</td></tr>
    <tr><td><code>0 Need Attention / 5 Safe Devices</code></td><td>Passive ARP mode (<code>ENABLE_LAN_SCAN=false</code>) hasn't probed ports.</td><td>Click <strong>Check All Devices</strong> inside the Wi-Fi modal (or set <code>ENABLE_LAN_SCAN=true</code> in local <code>.env</code>).</td></tr>
    <tr><td><code>Only 1 Device (127.0.0.1)</code></td><td>API (<code>:8000</code>) is stopped — UI is in preview fallback mode.</td><td>Start the full 5-service stack with <code>.\start_all.bat</code> and sign in.</td></tr>
    <tr><td><code>SECURITY FAILURE: PROHORI_API_KEY</code></td><td>Manual Uvicorn launch without exporting key or copied <code>.env.example</code>.</td><td>Use <code>.\start_all.bat</code> / <code>./start.sh</code> (auto-heals placeholder <code>.env</code> &amp; exports key).</td></tr>
  </tbody>
</table>

<!-- ==================== SECTION 11: 3-MIN 5-MEMBER SCRIPT ==================== -->
<h2 class="sec-hdr">Section 11 · Official 3-Minute (180s) 5-Member Stage Script &amp; Demo Flow</h2>

<table>
  <thead>
    <tr><th style="width:6%">Slide</th><th style="width:10%">Time</th><th style="width:23%">Speaker (Confirmed Role)</th><th style="width:61%">Word-for-Word Spoken Script (Total: 180s)</th></tr>
  </thead>
  <tbody>
    <tr><td><strong>1</strong></td><td><code>0:00–0:15</code></td><td><strong>Mahamudol Hasan Rahat</strong><br><em>Team Lead · Full-Stack Dev</em></td><td>"Assalamu Alaikum judges. We are Team Orionids in SecureAI. We built <strong>Prohori AI (প্রহরী)</strong> — Bangladesh's sovereign, bilingual AI Security Operations Center that never leaks internal logs abroad."</td></tr>
    <tr><td><strong>2</strong></td><td><code>0:15–0:30</code></td><td><strong>Mahamudol Hasan Rahat</strong></td><td>"Universities, clinics, and SMEs rely on one or two IT staff—not a 24/7 SOC. Commercial SIEMs cost too much, and cryptic English alerts leave teams blind at 2 AM."</td></tr>
    <tr><td><strong>3</strong></td><td><code>0:30–0:48</code></td><td><strong>Mahamudol Hasan Rahat</strong></td><td>"I engineered our 5-service FastAPI core on port 8000. Every endpoint fails closed via API keys and HttpOnly cookies, scrubs secrets before storage, falls back cleanly to SQLite, and streams live alerts. Next, Fahim covers sensors."</td></tr>
    <tr><td><strong>4</strong></td><td><code>0:48–1:04</code></td><td><strong>Fahim Safwan</strong><br><em>Full-Stack Developer</em></td><td>"Thanks Rahat. I built three defensive sensors: our Deception Honeypot on 8081 storing metadata without plaintext passwords, Abuse Guard proxy on 8082 blocking bursts, and Discovery Scanner on 8083 locked against SSRF."</td></tr>
    <tr><td><strong>5</strong></td><td><code>1:04–1:20</code></td><td><strong>Fahim Safwan</strong></td><td>"Prohori also maps connected Wi-Fi devices—routers, laptops, and phones—flagging risky open ports like SMB 445 or router HTTP 80 while streaming scrubbed, correlated alerts in real time. Now Adnan covers AI."</td></tr>
    <tr><td><strong>6</strong></td><td><code>1:20–1:46</code></td><td><strong>Adnan Sami</strong><br><em>AI / ML Engineer</em></td><td>"Thanks Fahim. Cloud LLM wrappers fail offline or hallucinate. Our Dual-Plane AI Core triages in ~32 milliseconds offline with zero keys, drives EN/BN handover reports, grounds every verdict in 31 curated MITRE, CVE, and CWE records, and optionally adds local Ollama Llama 3.2."</td></tr>
    <tr><td><strong>7</strong></td><td><code>1:46–2:03</code></td><td><strong>AS Nehal</strong><br><em>UX Designer</em></td><td>"Thanks Adnan. Good detection fails if the interface causes panic. I designed a calm two-column console for 5-second clarity—plus one-click Bangla switching across alerts, Q&amp;A, Wi-Fi checks, and handover reports."</td></tr>
    <tr><td><strong>8</strong></td><td><code>2:03–2:18</code></td><td><strong>AS Nehal</strong></td><td>"Every view enforces our 90/10 design system: Navy and Cream deliver 13.7-to-1 WCAG AAA contrast, Coral highlights critical actions, and local fonts eliminate external CDNs in default Sovereign Mode. Next, Rajimul."</td></tr>
    <tr><td><strong>9</strong></td><td><code>2:18–2:34</code></td><td><strong>Rajimul Islam</strong><br><em>Product</em></td><td>"Thanks Nehal. Prohori enforces Human-in-the-Loop governance—it never blocks silently. Clicking Approve Defense updates our software denylist, verifies target IPs, and commits a SHA-256 hash-chained audit entry verified via <code>/audit/verify</code>."</td></tr>
    <tr><td><strong>10</strong></td><td><code>2:34–2:45</code></td><td><strong>Rajimul Islam</strong></td><td>"Our build passes 123 pytest tests, 9 Vitest UI tests, Ruff, Mypy across 96 files, and 100% palette checks—with one-click Windows and Linux launchers."</td></tr>
    <tr><td><strong>11</strong></td><td><code>2:45–2:55</code></td><td><strong>Rajimul Islam</strong></td><td>"We target universities, SMEs, and clinics on standard PCs—launching with a $0 open-source core plus an enterprise on-premises support hypothesis."</td></tr>
    <tr><td><strong>12</strong></td><td><code>2:55–3:00</code></td><td><strong>Rajimul Islam</strong> (All 5)</td><td>"<strong>Prohori AI</strong> brings sovereign cyber defense to our mother tongue. Scan the QR code to explore. We're ready for Q&amp;A!"</td></tr>
  </tbody>
</table>

<div class="box navy-bg">
  <div class="box-title">Live Presentation Pre-Flight Checklist (26 Dec 2026) <span class="pill">Stage Ready</span></div>
  <p><strong>Pronunciations:</strong> <em>SIEM</em> = "Sim" · <em>SOC</em> = "Sock" · <em>T1110.001</em> = "T-eleven-ten" · <em>ARP</em> = "A-R-P" · <em>RAG</em> = "Rag". &nbsp;|&nbsp; <strong>Keep running:</strong> Pre-warm <code>start_all.bat</code> from ONE folder (<code>C:\diu</code>) before walking up — do <strong>not</strong> stop/restart mid-pitch. Keep USB backup folder + offline video + <code>Prohori_AI_26Dec_Pitch_Deck.pptx</code> ready in case venue Wi-Fi drops.</p>
</div>

<div class="page-break"></div>

<!-- ==================== SECTION 12: JUDGE Q&A BANK ==================== -->
<h2 class="sec-hdr">Section 12 · 10-Question Judge Q&amp;A Defense Bank &amp; Repository Access</h2>

<div class="grid-2">
  <div>
    <div class="qa-box">
      <div class="qa-q">1. "Is your default AI engine actually AI, or just rules?"</div>
      Prohori uses a <strong>tiered Dual-Plane design</strong> by choice. Plane 1 is a deterministic expert + token-overlap retrieval engine (~32 ms offline, zero API keys, zero downtime), while Plane 2 runs local neural Ollama <code>llama3.2</code> asynchronously (17/20 JSON success, 3/20 safe failover).
    </div>
    <div class="qa-box">
      <div class="qa-q">2. "How is this different from Wazuh or Splunk?"</div>
      Wazuh and Splunk require specialist setup, English-only triage, and heavy resources. Prohori targets 1-person SME/university IT teams with 1-click setup, built-in deception/rate-limit/discovery sensors, Wi-Fi risk labels, and native EN/বাংলা triage on a 4–8 GB PC.
    </div>
    <div class="qa-box">
      <div class="qa-q">3. "Does Approve Defense modify my OS firewall automatically?"</div>
      No — for safety, approving adds the IP to Prohori's persistent <code>blocked_ips</code> DB and active software rate-limiter denylist (<code>403</code>/<code>429</code>), while displaying audited copy-ready <code>iptables</code> / <code>UFW</code> / PowerShell commands for ops to apply deliberately.
    </div>
    <div class="qa-box">
      <div class="qa-q">4. "Is pgvector generating live embeddings right now?"</div>
      Honestly, no. Postgres is configured schema-ready for <code>pgvector</code> as a future upgrade; active retrieval uses in-memory normalized token-overlap + exact MITRE/CVE/CWE ID boosting over our 31 curated records.
    </div>
    <div class="qa-box">
      <div class="qa-q">5. "How do you prevent LLM hallucinations and bad Bangla?"</div>
      Every triage output (offline and LLM) passes through the same citation grounding filter stripping any unindexed ID (caught &amp; stripped <code>T1490.001</code> in our 20-alert Ollama run). Automated tests ban <code>U+FFFD</code> mojibake, and we explicitly track native Bangla human review in <code>docs/BANGLA_REVIEW.md</code>.
    </div>
  </div>
  <div>
    <div class="qa-box">
      <div class="qa-q">6. "What stops someone from abusing your API or Honeypot?"</div>
      Auth fails closed unless <code>DEMO_MODE=true</code>; all read/write/scan/WS routes require <code>PROHORI_API_KEY</code> or signed <code>HttpOnly</code> cookies. The honeypot runs zero shell commands and stores password <strong>metadata only</strong> (no plaintext credentials).
    </div>
    <div class="qa-box">
      <div class="qa-q">7. "Can attackers spoof X-Forwarded-For or SSRF your scanner?"</div>
      No. <code>sensors/ip_utils.py</code> ignores forwarded headers unless the peer is in <code>TRUSTED_PROXY_IPS</code> (loopback default) and parses right-to-left. The Discovery scanner defaults to loopback allowlist, blocks cloud metadata &amp; IPv4-mapped IPv6, fails closed on DNS errors, and connects directly to the validated IP.
    </div>
    <div class="qa-box">
      <div class="qa-q">8. "Why do phones show as 'Private / Randomized MAC' on Wi-Fi?"</div>
      Modern iOS and Android deliberately randomize MAC addresses for privacy, so no offline scanner can invent their brand name without an agent or MDM. Prohori labels them honestly as randomized mobile devices and still probes exposed risky ports when scanned.
    </div>
    <div class="qa-box">
      <div class="qa-q">9. "How does Prohori scale from 100 to 10,000 users?"</div>
      Currently single-instance SQLite/memory limiter handles ~85.5 rps burst (SQLite in-process). Scaling horizontally moves storage to PostgreSQL 16 (<code>infra/docker-compose.yml</code>), shares rate-limit/dedup state via Redis/Postgres, and splits ingestion workers behind a reverse proxy.
    </div>
    <div class="qa-box">
      <div class="qa-q">10. "What is your honest cost &amp; next-phase roadmap?"</div>
      Community Core is <code>$0</code> open-source running on existing hardware. Commercial enterprise support (<code>~$1,200/node/yr</code> hypothesis) funds signed USB threat-intel packs for air-gapped sites, Syslog/WEF ingestion, Alembic DB migrations, active CI, and fine-tuned bilingual models.
    </div>
  </div>
</div>

<div class="box navy-bg" style="display:grid;grid-template-columns:1fr 145px;gap:16px;align-items:center;margin-top:8px;">
  <div>
    <div class="box-title">Official Links, Deliverables &amp; Sign-Off <span class="pill">Team Orionids</span></div>
    <p style="margin-bottom:4px;"><strong>Competition:</strong> International AI Builders Congress 2026 — <strong>26 December 2026</strong>, Daffodil International University (DIU), Ashulia Campus, Dhaka, Bangladesh</p>
    <p style="margin-bottom:4px;"><strong>Event Portal:</strong> <a href="https://cloudcampbd.com/ai-builders-congress" style="color:#ff6258;">https://cloudcampbd.com/ai-builders-congress</a></p>
    <p style="margin-bottom:4px;"><strong>GitHub Repository:</strong> <a href="https://github.com/rahat4528/prohori-ai" style="color:#ff6258;">https://github.com/rahat4528/prohori-ai</a> &nbsp; (24 Dec 2026 Release)</p>
    <p style="margin-bottom:4px;"><strong>Live Operator Console:</strong> <a href="https://prohori-ai.vercel.app" style="color:#ff6258;">https://prohori-ai.vercel.app</a></p>
    <p style="margin-bottom:0;"><strong>Companion Files in <code>Last-09/</code>:</strong> <code>Prohori_AI_26Dec_Pitch_Deck.pptx</code> (12 slides · 3 min) · <code>Three_Minute_5_Member_Script.md</code> · <code>generate_last09_deliverables.py</code> · <code>generate_comprehensive_report.py</code></p>
  </div>
  <div style="text-align:center;background:#f4ede0;padding:7px;border-radius:7px;">
    <img src="{qr_uri}" alt="GitHub QR Code" style="width:118px;height:118px;display:block;margin:0 auto;" />
    <div style="font-size:6.8pt;font-weight:800;color:#14213d;margin-top:3px;">SCAN GITHUB REPO</div>
  </div>
</div>

</body>
</html>
"""


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    html = build_html()
    HTML_TEMP_PATH.write_text(html, encoding="utf-8")
    try:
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
    finally:
        HTML_TEMP_PATH.unlink(missing_ok=True)
    print(f"Comprehensive PDF written: {PDF_PATH} ({PDF_PATH.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
