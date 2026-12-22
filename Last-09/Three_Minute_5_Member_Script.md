# Prohori AI ("প্রহরী") — 3-Minute (180s) 5-Member Presentation Script

- **Competition:** International AI Builders Congress 2026 (`26 Dec 2026`, DIU Ashulia)
- **Link:** https://cloudcampbd.com/ai-builders-congress
- **Track:** InfraSphere AI -> SecureAI
- **Team Orionids (5 Members):**
  1. **Mahamudol Hasan Rahat** — *Team Lead · Full-Stack Developer* (Slides 1–3 · `0:00–0:48`)
  2. **Fahim Safwan** — *Full-Stack Developer* (Slides 4–5 · `0:48–1:20`)
  3. **Adnan Sami** — *AI / ML Engineer* (Slide 6 · `1:20–1:46`)
  4. **AS Nehal** — *UX Designer* (Slides 7–8 · `1:46–2:18`)
  5. **Rajimul Islam** — *Product* (Slides 9–12 · `2:18–3:00`)

---

| Slide | Time | Speaker (Exact Role) | Spoken Script |
|:---:|---|---|---|
| **1** | `0:00–0:15` | **Mahamudol Hasan Rahat** *(Team Lead · Full-Stack Developer)* | "Assalamu Alaikum judges. We are Team Orionids competing in SecureAI. We built **Prohori AI (প্রহরী)** — Bangladesh's self-hostable, bilingual AI Security Operations Center that protects organizations without sending internal security logs to foreign clouds." |
| **2** | `0:15–0:30` | **Mahamudol Hasan Rahat** | "Universities, regional clinics, and SMEs have one or two IT staff—never a 24/7 SOC team. Commercial SIEMs cost too much, cloud tools risk national data sovereignty, and cryptic English alerts leave local admins guessing during 2 AM attacks." |
| **3** | `0:30–0:48` | **Mahamudol Hasan Rahat** | "I engineered our core 5-service architecture around FastAPI on port 8000. All routes fail closed with API keys and HttpOnly cookies, scrub secrets before storage, fall back seamlessly from Postgres to SQLite, and stream updates live over WebSockets. Next, Fahim will cover our sensors." |
| **4** | `0:48–1:04` | **Fahim Safwan** *(Full-Stack Developer)* | "Thanks Rahat. I built three defensive sensors: our isolated Deception Honeypot on port 8081 that logs password metadata without ever storing plaintext credentials; our API Abuse Guard proxy on 8082 blocking flood bursts; and our allowlisted Discovery Scanner on 8083 with strict SSRF protection." |
| **5** | `1:04–1:20` | **Fahim Safwan** | "Prohori also maps connected Wi-Fi devices—routers, laptops, and phones—identifying risky open ports like Windows SMB 445 or unencrypted router HTTP 80 and highlighting likely targets. Every alert flows cleanly from sensors through scrubbing, 32-millisecond triage, and campaign correlation to the console." |
| **6** | `1:20–1:46` | **Adnan Sami** *(AI / ML Engineer)* | "Thank you Fahim. Commercial LLM wrappers break offline or hallucinate. I designed a Dual-Plane AI Core: Plane 1 triages offline in ~32 milliseconds with zero API keys and generates deterministic EN/BN Shift Handover Reports. Every verdict is grounded against 31 curated MITRE ATT&CK, CVE, and CWE records with a strict citation filter. Optional Plane 2 adds local Ollama Llama 3.2 enrichment asynchronously." |
| **7** | `1:46–2:03` | **AS Nehal** *(UX Designer)* | "Thanks Adnan. Even smart detection fails if an interface causes panic. I designed a two-column console for 5-second clarity: live alerts on the left, plain-language What/Why/Fix guidance on the right—and a single click switches the entire triage, Q&A, Wi-Fi safety check, and handover report into native Bengali." |
| **8** | `2:03–2:18` | **AS Nehal** | "Every screen follows our strict 90/10 design system: calm Navy and Cream surfaces deliver 13.7-to-1 WCAG AAA contrast, while Coral highlights only critical action buttons. Fonts are bundled locally so the interface makes zero external CDN calls. Rajimul will now close with governance and product impact." |
| **9** | `2:18–2:34` | **Rajimul Islam** *(Product)* | "Thanks Nehal. From a product safety perspective, Prohori enforces strict Human-in-the-Loop control. It never executes destructive firewall cuts silently—an operator clicks **Approve Defense**, which enforces the block on our software denylist and records a SHA-256 hash-chained audit entry verified via `/audit/verify`." |
| **10** | `2:34–2:45` | **Rajimul Islam** | "Our build is verified end-to-end: 112 backend pytest tests, 6 frontend Vitest smoke tests, clean Ruff linting, Mypy type checks across 94 files, and 100% 90/10 palette compliance, with one-click Windows and Linux launchers." |
| **11** | `2:45–2:55` | **Rajimul Islam** | "Target adopters are universities, SMEs, and regional hospitals running standard PCs. We launch with a $0 open-source Community Core alongside an enterprise on-premises support hypothesis for custom feeds and SLA." |
| **12** | `2:55–3:00` | **Rajimul Islam** *(All 5 on stage)* | "**Prohori AI** delivers sovereign cyber defense in our mother tongue. Scan the QR code to explore our repository and live demo. Thank you—we're ready for Q&A!" |
