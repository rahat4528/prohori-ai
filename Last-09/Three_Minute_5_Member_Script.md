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
| **1** | `0:00–0:15` | **Mahamudol Hasan Rahat** *(Team Lead · Full-Stack Developer)* | "Assalamu Alaikum judges. We are Team Orionids in SecureAI. We built **Prohori AI (প্রহরী)** — Bangladesh's sovereign, bilingual AI Security Operations Center that never leaks internal logs abroad." |
| **2** | `0:15–0:30` | **Mahamudol Hasan Rahat** | "Universities, clinics, and SMEs rely on one or two IT staff—not a 24/7 SOC. Commercial SIEMs cost too much, and cryptic English alerts leave teams blind at 2 AM." |
| **3** | `0:30–0:48` | **Mahamudol Hasan Rahat** | "I engineered our 5-service FastAPI core on port 8000. Every endpoint fails closed via API keys and HttpOnly cookies, scrubs secrets before storage, falls back cleanly to SQLite, and streams live alerts. Next, Fahim covers sensors." |
| **4** | `0:48–1:04` | **Fahim Safwan** *(Full-Stack Developer)* | "Thanks Rahat. I built three defensive sensors: our Deception Honeypot on 8081 storing metadata without plaintext passwords, Abuse Guard proxy on 8082 blocking bursts, and Discovery Scanner on 8083 locked against SSRF." |
| **5** | `1:04–1:20` | **Fahim Safwan** | "Prohori also maps connected Wi-Fi devices—routers, laptops, and phones—flagging risky open ports like SMB 445 or router HTTP 80 while streaming scrubbed, correlated alerts in real time. Now Adnan covers AI." |
| **6** | `1:20–1:46` | **Adnan Sami** *(AI / ML Engineer)* | "Thanks Fahim. Cloud LLM wrappers fail offline or hallucinate. Our Dual-Plane AI Core triages in ~32 milliseconds offline with zero keys, drives EN/BN handover reports, grounds every verdict in 31 curated MITRE, CVE, and CWE records, and optionally adds local Ollama Llama 3.2." |
| **7** | `1:46–2:03` | **AS Nehal** *(UX Designer)* | "Thanks Adnan. Good detection fails if the interface causes panic. I designed a calm two-column console for 5-second clarity—plus one-click Bangla switching across alerts, Q&A, Wi-Fi checks, and handover reports." |
| **8** | `2:03–2:18` | **AS Nehal** | "Every view enforces our 90/10 design system: Navy and Cream deliver 13.7-to-1 WCAG AAA contrast, Coral highlights critical actions, and local fonts eliminate external CDNs in default Sovereign Mode. Next, Rajimul." |
| **9** | `2:18–2:34` | **Rajimul Islam** *(Product)* | "Thanks Nehal. Prohori enforces Human-in-the-Loop governance—it never blocks silently. Clicking Approve Defense updates our software denylist, verifies target IPs, and commits a SHA-256 hash-chained audit entry verified via `/audit/verify`." |
| **10** | `2:34–2:45` | **Rajimul Islam** | "Our build passes 123 pytest tests, 9 Vitest UI tests, Ruff, Mypy across 96 files, and 100% palette checks—with one-click Windows and Linux launchers." |
| **11** | `2:45–2:55` | **Rajimul Islam** | "We target universities, SMEs, and clinics on standard PCs—launching with a $0 open-source core plus an enterprise on-premises support hypothesis." |
| **12** | `2:55–3:00` | **Rajimul Islam** *(All 5 on stage)* | "**Prohori AI** brings sovereign cyber defense to our mother tongue. Scan the QR code to explore. We're ready for Q&A!" |
