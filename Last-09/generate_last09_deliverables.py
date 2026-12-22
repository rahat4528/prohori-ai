r"""Generate the Last-09 Hackathon Presentation Package for Prohori AI ("প্রহরী").

Outputs inside c:\diu\Last-09\:
  1. Prohori_AI_26Dec_Pitch_Deck.pptx     — 12 clean, role-assigned slides for 3-minute (180s) 5-speaker pitch
  2. Prohori_AI_Complete_Report_Boxed.pdf — Comprehensive boxed reference report (Project, Tools, Architecture, Runbook, Script, Q&A)
  3. Three_Minute_5_Member_Script.md      — Standalone printable word-for-word script for all 5 team members

Theme: Strict 90/10 Palette matching https://prohori-ai.vercel.app
  - Navy:  #14213D (RGB 20, 33, 61)
  - Cream: #F4EDE0 (RGB 244, 237, 224)
  - Coral: #FF6258 (RGB 255, 98, 88)
"""

from __future__ import annotations

import base64
from pathlib import Path

from PIL import Image
from playwright.sync_api import sync_playwright
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

OUT_DIR = Path(__file__).resolve().parent
ROOT_DIR = OUT_DIR.parent
DOCS_DIR = ROOT_DIR / "docs"
SCREEN_DIR = DOCS_DIR / "screenshots"
QR_PATH = DOCS_DIR / "assets" / "repo_qr_code.png"

PPTX_PATH = OUT_DIR / "Prohori_AI_26Dec_Pitch_Deck.pptx"
PDF_PATH = OUT_DIR / "Prohori_AI_Complete_Report_Boxed.pdf"
SCRIPT_MD_PATH = OUT_DIR / "Three_Minute_5_Member_Script.md"
PREVIEW_HTML_PATH = OUT_DIR / "_report_source.html"

NAVY = RGBColor(0x14, 0x21, 0x3D)
NAVY_SOFT = RGBColor(0x1E, 0x2E, 0x52)
NAVY_MUTED = RGBColor(0x3B, 0x4A, 0x6B)
CREAM = RGBColor(0xF4, 0xED, 0xE0)
CREAM_SOFT = RGBColor(0xEC, 0xE2, 0xD0)
CORAL = RGBColor(0xFF, 0x62, 0x58)


# ---------------------------------------------------------------------------
# Helpers for PPTX
# ---------------------------------------------------------------------------


def add_picture_fit(slide, img_path: Path, left: float, top: float, max_w: float, max_h: float) -> None:
    """Place an image centered inside (left, top, max_w, max_h) preserving aspect ratio."""
    if not img_path.exists():
        return
    with Image.open(img_path) as im:
        iw, ih = im.size
    ratio = min(max_w / iw, max_h / ih)
    w = iw * ratio
    h = ih * ratio
    x = left + (max_w - w) / 2.0
    y = top + (max_h - h) / 2.0
    slide.shapes.add_picture(str(img_path), Inches(x), Inches(y), width=Inches(w), height=Inches(h))


def set_navy_bg(slide) -> None:
    bg = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, Inches(13.333), Inches(7.5))
    bg.fill.solid()
    bg.fill.fore_color.rgb = NAVY
    bg.line.fill.background()


def add_slide_chrome(
    slide,
    slide_num: int,
    total_slides: int,
    kicker: str,
    title: str,
    speaker: str,
    time_slot: str,
) -> None:
    """Add uniform top header, speaker badge, coral divider line, and clean footer."""
    # Kicker
    kb = slide.shapes.add_textbox(Inches(0.65), Inches(0.32), Inches(7.7), Inches(0.28))
    tf = kb.text_frame
    tf.margin_left = tf.margin_top = tf.margin_right = tf.margin_bottom = 0
    p = tf.paragraphs[0]
    p.text = kicker.upper()
    p.font.name = "Arial"
    p.font.size = Pt(10.5)
    p.font.bold = True
    p.font.color.rgb = CORAL

    # Speaker & timing pill top-right
    pill = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(8.45), Inches(0.28), Inches(4.23), Inches(0.38))
    pill.fill.solid()
    pill.fill.fore_color.rgb = NAVY_SOFT
    pill.line.color.rgb = CORAL
    pill.line.width = Pt(1.25)
    ptf = pill.text_frame
    ptf.word_wrap = False
    ptf.vertical_anchor = MSO_ANCHOR.MIDDLE
    ptf.margin_left = Inches(0.1)
    ptf.margin_right = Inches(0.1)
    pp = ptf.paragraphs[0]
    pp.alignment = PP_ALIGN.CENTER
    pp.text = f"{speaker}  |  {time_slot}"
    pp.font.name = "Arial"
    pp.font.size = Pt(10)
    pp.font.bold = True
    pp.font.color.rgb = CREAM

    # Main Title
    tb = slide.shapes.add_textbox(Inches(0.65), Inches(0.66), Inches(12.0), Inches(0.6))
    ttf = tb.text_frame
    ttf.word_wrap = True
    ttf.margin_left = ttf.margin_top = ttf.margin_right = ttf.margin_bottom = 0
    tp = ttf.paragraphs[0]
    tp.text = title
    tp.font.name = "Arial"
    tp.font.size = Pt(25)
    tp.font.bold = True
    tp.font.color.rgb = CREAM

    # Thin Coral accent rule
    rule = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.65), Inches(1.28), Inches(12.03), Inches(0.03))
    rule.fill.solid()
    rule.fill.fore_color.rgb = CORAL
    rule.line.fill.background()

    # Footer
    fb = slide.shapes.add_textbox(Inches(0.65), Inches(7.05), Inches(9.5), Inches(0.3))
    ftf = fb.text_frame
    ftf.margin_left = ftf.margin_top = ftf.margin_right = ftf.margin_bottom = 0
    fp = ftf.paragraphs[0]
    fp.text = "Prohori AI (প্রহরী)  ·  Team Orionids  ·  International AI Builders Congress 2026 (26 Dec · DIU)"
    fp.font.name = "Arial"
    fp.font.size = Pt(9.5)
    fp.font.color.rgb = CREAM_SOFT

    nb = slide.shapes.add_textbox(Inches(11.3), Inches(7.05), Inches(1.38), Inches(0.3))
    ntf = nb.text_frame
    ntf.margin_left = ntf.margin_top = ntf.margin_right = ntf.margin_bottom = 0
    np_ = ntf.paragraphs[0]
    np_.alignment = PP_ALIGN.RIGHT
    np_.text = f"{slide_num} / {total_slides}"
    np_.font.name = "Arial"
    np_.font.size = Pt(10)
    np_.font.bold = True
    np_.font.color.rgb = CORAL


def add_cream_card(
    slide,
    left: float,
    top: float,
    width: float,
    height: float,
    border_color: RGBColor | None = None,
    fill_color: RGBColor = CREAM,
):
    card = slide.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE,
        Inches(left),
        Inches(top),
        Inches(width),
        Inches(height),
    )
    card.adjustments[0] = 0.04
    card.fill.solid()
    card.fill.fore_color.rgb = fill_color
    card.line.color.rgb = border_color if border_color else fill_color
    card.line.width = Pt(2.0 if border_color else 1.0)
    return card


def add_card_text(
    slide,
    left: float,
    top: float,
    width: float,
    height: float,
    heading: str,
    bullets: list[str],
    heading_size: float = 13.5,
    bullet_size: float = 14.0,
    dark_card: bool = False,
    space_after: float = 10.0,
) -> None:
    box = slide.shapes.add_textbox(
        Inches(left + 0.22),
        Inches(top + 0.18),
        Inches(width - 0.44),
        Inches(height - 0.34),
    )
    tf = box.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_top = tf.margin_right = tf.margin_bottom = 0

    p0 = tf.paragraphs[0]
    p0.text = heading.upper()
    p0.font.name = "Arial"
    p0.font.size = Pt(heading_size)
    p0.font.bold = True
    p0.font.color.rgb = CORAL if dark_card else NAVY
    p0.space_after = Pt(10)

    for b in bullets:
        p = tf.add_paragraph()
        p.text = f"▸  {b}"
        p.font.name = "Arial"
        p.font.size = Pt(bullet_size)
        p.font.bold = False
        p.font.color.rgb = CREAM if dark_card else NAVY
        p.space_after = Pt(space_after)


def add_notes(slide, text: str) -> None:
    slide.notes_slide.notes_text_frame.text = text


# ---------------------------------------------------------------------------
# 12-Slide Presentation Builder (Exact 3:00 / 180s across 5 Members)
# ---------------------------------------------------------------------------


def build_pptx() -> None:
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]
    total = 12

    # ── SLIDE 1: Title, Competition Identity & Team Orionids (0:00–0:15 · Rahat)
    s1 = prs.slides.add_slide(blank)
    set_navy_bg(s1)
    add_slide_chrome(
        s1, 1, total,
        "International AI Builders Congress 2026  ·  InfraSphere AI -> SecureAI",
        'Prohori AI ("প্রহরী"): Bilingual Sovereign AI SOC Analyst',
        "Mahamudol Hasan Rahat (Team Lead)", "0:00–0:15",
    )

    # Left Hero Cream Card
    add_cream_card(s1, 0.65, 1.52, 6.2, 5.3, border_color=CORAL)
    box_hero = s1.shapes.add_textbox(Inches(0.95), Inches(1.75), Inches(5.6), Inches(4.8))
    tf = box_hero.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.text = "PROHORI AI (প্রহরী)"
    p.font.name = "Arial"
    p.font.size = Pt(34)
    p.font.bold = True
    p.font.color.rgb = NAVY
    p.space_after = Pt(8)

    p2 = tf.add_paragraph()
    p2.text = "Autonomous, self-hostable cyber defense built in Bangla & English for institutions without 24/7 security teams."
    p2.font.name = "Arial"
    p2.font.size = Pt(15.5)
    p2.font.color.rgb = NAVY
    p2.space_after = Pt(16)

    for line in [
        "100% On-Premises Sovereign Mode (Zero cloud log leaks)",
        "~32 ms instant offline triage + local Llama 3.2 option",
        "Human-in-the-Loop containment + SHA-256 audit chain",
        "Event Date: 26 Dec 2026  ·  DIU Ashulia, Dhaka",
    ]:
        pb = tf.add_paragraph()
        pb.text = f"●  {line}"
        pb.font.name = "Arial"
        pb.font.size = Pt(13.5)
        pb.font.bold = True
        pb.font.color.rgb = NAVY
        pb.space_after = Pt(8)

    # Right Team Roster Card
    add_cream_card(s1, 7.1, 1.52, 5.58, 5.3, fill_color=NAVY_SOFT, border_color=CREAM)
    add_card_text(
        s1, 7.1, 1.52, 5.58, 5.3,
        "Team Orionids · 5 Builders",
        [
            "Mahamudol Hasan Rahat — Team Lead · Full-Stack Developer",
            "Fahim Safwan — Full-Stack Developer",
            "Adnan Sami — AI / ML Engineer",
            "AS Nehal — UX Designer",
            "Rajimul Islam — Product",
        ],
        heading_size=14,
        bullet_size=13.5,
        dark_card=True,
        space_after=14,
    )
    add_notes(
        s1,
        "[0:00–0:15 | Mahamudol Hasan Rahat — Team Lead · Full-Stack Developer]\n"
        "Assalamu Alaikum judges. We are Team Orionids from the International AI Builders Congress 2026 at DIU. "
        "We built Prohori AI — Bangladesh's self-hostable, bilingual AI Security Operations Center that protects local institutions "
        "without sending sensitive security logs to foreign clouds.",
    )

    # ── SLIDE 2: Problem Statement (0:15–0:30 · Rahat)
    s2 = prs.slides.add_slide(blank)
    set_navy_bg(s2)
    add_slide_chrome(
        s2, 2, total,
        "01  ·  The Real-World Problem",
        "Small Institutions Fight 2 AM Cyberattacks Alone",
        "Mahamudol Hasan Rahat (Team Lead)", "0:15–0:30",
    )
    problems = [
        ("ZERO 24/7 SOC STAFF", [
            "Universities, clinics & SMEs have 1–2 general IT admins.",
            "Commercial SIEMs cost tens of thousands per year.",
            "Attacks happen overnight when no analyst watches.",
        ]),
        ("SOVEREIGNTY RISK", [
            "Sending raw network logs abroad leaks private data.",
            "Bangladesh Cyber Security Act & local rules demand control.",
            "Air-gapped or local networks need zero cloud dependency.",
        ]),
        ("ENGLISH ALERT FATIGUE", [
            "Cryptic English terminal logs overwhelm junior staff.",
            "Unclear Wi-Fi device inventory hides vulnerable targets.",
            "No plain-Bangla explanation or safe fix steps exist.",
        ]),
    ]
    for idx, (hdr, pts) in enumerate(problems):
        x = 0.65 + idx * 4.1
        add_cream_card(s2, x, 1.62, 3.83, 5.1, border_color=CORAL if idx == 1 else None)
        add_card_text(s2, x, 1.62, 3.83, 5.1, hdr, pts, bullet_size=14.5, space_after=14)
    add_notes(
        s2,
        "[0:15–0:30 | Mahamudol Hasan Rahat]\n"
        "Local hospitals, universities, and SMEs have one or two IT officers—not a 24/7 security team. "
        "Enterprise tools are too expensive, cloud SIEMs expose internal network logs outside the country, "
        "and cryptic English alerts leave local admins unsure what is actually under attack.",
    )

    # ── SLIDE 3: Architecture & Core Backend (0:30–0:48 · Rahat)
    s3 = prs.slides.add_slide(blank)
    set_navy_bg(s3)
    add_slide_chrome(
        s3, 3, total,
        "02  ·  Backend Architecture (Built by Rahat)",
        "5-Service Architecture & Fail-Closed Core Bus",
        "Mahamudol Hasan Rahat (Team Lead)", "0:30–0:48",
    )
    add_cream_card(s3, 0.65, 1.6, 5.85, 5.15, border_color=CORAL)
    add_card_text(
        s3, 0.65, 1.6, 5.85, 5.15,
        "Core FastAPI Bus (:8000) & Security",
        [
            "Fail-closed API key + signed HttpOnly cookie auth",
            "Mandatory secret scrubbing before storage or AI calls",
            "Live WebSocket /stream pushing alerts & device state",
            "PostgreSQL 16 + automatic zero-config SQLite fallback",
            "10-sec burst deduplication + correlated INC campaigns",
        ],
        bullet_size=14,
        space_after=12,
    )
    add_cream_card(s3, 6.8, 1.6, 5.88, 5.15, fill_color=NAVY_SOFT, border_color=CREAM)
    add_card_text(
        s3, 6.8, 1.6, 5.88, 5.15,
        "5 Local Ports (1-Click Windows & Linux)",
        [
            "Port 3000 — React 19 + Vite 8 Operator Console",
            "Port 8000 — Event API, AI Core & WebSocket Bus",
            "Port 8081 — Deception Honeypot Sensor",
            "Port 8082 — API Abuse Guard Reverse Proxy",
            "Port 8083 — Allowlisted Discovery Port Scanner",
        ],
        bullet_size=14,
        dark_card=True,
        space_after=12,
    )
    add_notes(
        s3,
        "[0:30–0:48 | Mahamudol Hasan Rahat]\n"
        "I designed the core FastAPI event bus on port 8000 and multi-port topology. "
        "Every endpoint is fail-closed with API key and HttpOnly session cookies. Telemetry is scrubbed of passwords "
        "and tokens immediately, persisted across Postgres with automatic SQLite fallback, and pushed live over WebSockets. "
        "Now Fahim will explain our three defensive sensors.",
    )

    # ── SLIDE 4: Three Defensive Sensors (0:48–1:04 · Fahim)
    s4 = prs.slides.add_slide(blank)
    set_navy_bg(s4)
    add_slide_chrome(
        s4, 4, total,
        "03  ·  Defensive Lab Sensors (Built by Fahim)",
        "Three Lightweight Sensors Catch Attacks Early",
        "Fahim Safwan (Full-Stack Developer)", "0:48–1:04",
    )
    sensors = [
        ("HONEYPOT (:8081)", CORAL, [
            "Decoy traps: /.env, /wp-login.php, /admin, /login",
            "Zero command execution — purely static decoys",
            "Stores password metadata only (no plaintext)",
            "Offline disk spool retries if API restarts",
        ]),
        ("ABUSE GUARD (:8082)", None, [
            "Reverse proxy with sliding-window rate limits",
            "Auto escalates: Warn -> HTTP 429 -> Denylist",
            "Proxies /stream WebSocket & enforces blocks",
            "Authenticated operators never get locked out",
        ]),
        ("DISCOVERY (:8083)", None, [
            "Checks open ports & service banners on lab IPs",
            "Default loopback allowlist — HTTP 403 off-list",
            "Blocks cloud metadata & DNS-rebinding SSRF",
            "Authenticated /scan & /allowlist routes",
        ]),
    ]
    for i, (sh, brd, sb) in enumerate(sensors):
        x = 0.65 + i * 4.1
        add_cream_card(s4, x, 1.62, 3.83, 5.1, border_color=brd)
        add_card_text(s4, x, 1.62, 3.83, 5.1, sh, sb, bullet_size=13.5, space_after=12)
    add_notes(
        s4,
        "[0:48–1:04 | Fahim Safwan — Full-Stack Developer]\n"
        "Thank you Rahat. I built the three defensive sensors feeding Prohori. "
        "Port 8081 runs our safe deception honeypot—never storing plaintext passwords or running shell commands. "
        "Port 8082 is our sliding-window API Abuse Guard that blocks flood bursts with HTTP 429. "
        "And port 8083 is our fail-closed Discovery Scanner locked to allowlisted lab IPs.",
    )

    # ── SLIDE 5: Real-Time Wi-Fi Discovery & Ingestion Pipeline (1:04–1:20 · Fahim)
    s5 = prs.slides.add_slide(blank)
    set_navy_bg(s5)
    add_slide_chrome(
        s5, 5, total,
        "04  ·  Wi-Fi Risk Visibility & Telemetry Pipeline",
        "Know Every Wi-Fi Device & Every Attack Step",
        "Fahim Safwan (Full-Stack Developer)", "1:04–1:20",
    )
    add_cream_card(s5, 0.65, 1.6, 5.85, 5.15, border_color=CORAL)
    add_card_text(
        s5, 0.65, 1.6, 5.85, 5.15,
        "Wi-Fi & LAN Device Risk Detection",
        [
            "Lists laptop, router, and mobile phones via ARP + scan",
            "Identifies Tenda, TP-Link, Apple, Intel & randomized MACs",
            "Scores risky ports (e.g., Windows SMB 445, HTTP 80)",
            "Groups devices: Need Attention, Weaknesses, Targets, Safe",
            "Passive list labels clearly until active Check runs",
        ],
        bullet_size=13.5,
        space_after=11,
    )
    add_cream_card(s5, 6.8, 1.6, 5.88, 5.15, fill_color=NAVY_SOFT, border_color=CREAM)
    add_card_text(
        s5, 6.8, 1.6, 5.88, 5.15,
        "Telemetry Pipeline (Sensor -> UI)",
        [
            "1. Sensor captures event + queues to disk if offline",
            "2. Redactor strips emails, JWTs & secrets before save",
            "3. Offline engine scores threat in ~32 ms (median)",
            "4. Correlator groups multi-stage IP campaigns (INC-*)",
            "5. WebSocket broadcasts alert straight to console",
        ],
        bullet_size=13.5,
        dark_card=True,
        space_after=11,
    )
    add_notes(
        s5,
        "[1:04–1:20 | Fahim Safwan]\n"
        "On the local Wi-Fi, Prohori also discovers connected routers, laptops, and phones, spotting risky open ports like Windows SMB 445 "
        "or unencrypted router port 80 and marking likely attack targets. Every alert passes through secret scrubbing, 32-millisecond triage, "
        "and campaign correlation in real time. Now Adnan will explain the AI intelligence core.",
    )

    # ── SLIDE 6: Dual-Plane AI Core & Grounded RAG (1:20–1:46 · Adnan)
    s6 = prs.slides.add_slide(blank)
    set_navy_bg(s6)
    add_slide_chrome(
        s6, 6, total,
        "05  ·  AI Core & Grounded Retrieval (Built by Adnan)",
        "Dual-Plane AI Core: Fast Offline First + Local LLM",
        "Adnan Sami (AI / ML Engineer)", "1:20–1:46",
    )
    add_cream_card(s6, 0.65, 1.6, 4.0, 5.15, border_color=CORAL)
    add_card_text(
        s6, 0.65, 1.6, 4.0, 5.15,
        "Plane 1: Deterministic Engine",
        [
            "Runs 100% offline — zero internet needed",
            "~32 ms median triage per alert",
            "Deterministic rules + evidence confidence",
            "Never invents fake IPs or attempts",
            "Powers instant EN/BN Shift Handover",
        ],
        bullet_size=13.5,
        space_after=11,
    )
    add_cream_card(s6, 4.9, 1.6, 3.9, 5.15)
    add_card_text(
        s6, 4.9, 1.6, 3.9, 5.15,
        "Curated KB + Grounding",
        [
            "31 curated security records",
            "16 MITRE ATT&CK + 8 CVE + 7 CWE",
            "Keyword overlap + ID-boost retriever",
            "Grounding filter strips fake citations",
            "Same filter on offline & LLM paths",
        ],
        bullet_size=13.5,
        space_after=11,
    )
    add_cream_card(s6, 9.05, 1.6, 3.63, 5.15, fill_color=NAVY_SOFT, border_color=CREAM)
    add_card_text(
        s6, 9.05, 1.6, 3.63, 5.15,
        "Plane 2: Neural + Q&A",
        [
            "Local Ollama (Llama 3.2, keep_alive 60m)",
            "Background async enrichment (no wait)",
            "Optional Gemini / Groq after toggle",
            "Interactive Threat Chat + firewall rules",
            "30s circuit breaker protects stability",
        ],
        bullet_size=13.0,
        dark_card=True,
        space_after=11,
    )
    add_notes(
        s6,
        "[1:20–1:46 | Adnan Sami — AI / ML Engineer]\n"
        "Thank you Fahim. Commercial AI wrappers fail when internet drops or models hallucinate. I engineered a dual-plane AI core. "
        "Plane 1 is our deterministic offline engine: it triages alerts in roughly 32 milliseconds with zero external API keys and generates "
        "our English and Bangla shift handover reports. Every verdict retrieves from our 31 curated MITRE, CVE, and CWE records, and a strict "
        "grounding filter strips any unindexed citation IDs. When deeper reasoning is enabled, Plane 2 runs Ollama Llama 3.2 locally in the background. "
        "Next, Nehal will show our user experience design.",
    )

    # ── SLIDE 7: 5-Second UX & Native Bilingual Console (1:46–2:03 · Nehal)
    s7 = prs.slides.add_slide(blank)
    set_navy_bg(s7)
    add_slide_chrome(
        s7, 7, total,
        "06  ·  Console UX & Native Bangla (Built by Nehal)",
        "Designed for 5-Second Clarity in English & বাংলা",
        "AS Nehal (UX Designer)", "1:46–2:03",
    )
    # Left real UI screenshot
    add_cream_card(s7, 0.65, 1.6, 7.1, 5.15, border_color=CORAL)
    img_ui = SCREEN_DIR / "after_palette" / "dashboard_1920x1080_bn.png"
    if not img_ui.exists():
        img_ui = SCREEN_DIR / "live_verification" / "03_incident_dossier.png"
    add_picture_fit(s7, img_ui, 0.8, 1.72, 6.8, 4.9)

    add_cream_card(s7, 8.0, 1.6, 4.68, 5.15, fill_color=NAVY_SOFT, border_color=CREAM)
    add_card_text(
        s7, 8.0, 1.6, 4.68, 5.15,
        "Beginner-Friendly UX Flow",
        [
            "2-column layout: Live Feed + Threat Dossier",
            "1-click English <-> বাংলা toggle across UI",
            "Plain answers: What happened, Why, Fix steps",
            "Ask AI chips: Firewall commands & Insider check",
            "Clear DEMO DATA & Wi-Fi Safety Check modals",
        ],
        bullet_size=13.5,
        dark_card=True,
        space_after=12,
    )
    add_notes(
        s7,
        "[1:46–2:03 | AS Nehal — UX Designer]\n"
        "Thank you Adnan. Even accurate alerts are useless if an IT officer panics. I designed a calm two-column workspace for five-second "
        "comprehension: alerts on the left, plain-language explanation and remediation steps on the right. "
        "With one click, the entire console—narratives, Q&A, Wi-Fi safety check, and handover report—switches to natural Bengali.",
    )

    # ── SLIDE 8: Strict 90/10 Design System (2:03–2:18 · Nehal)
    s8 = prs.slides.add_slide(blank)
    set_navy_bg(s8)
    add_slide_chrome(
        s8, 8, total,
        "07  ·  Strict 90/10 Visual System (Designed by Nehal)",
        "Strict 90/10 Navy, Cream & Coral Color Discipline",
        "AS Nehal (UX Designer)", "2:03–2:18",
    )
    swatches = [
        ("NAVY  #14213D", "~60% Dominant Frame", NAVY_SOFT, CREAM, [
            "Calm dark frame for headers & code blocks",
            "13.72:1 WCAG AAA contrast with Cream",
            "Eliminates harsh multi-color alert noise",
        ]),
        ("CREAM  #F4EDE0", "~30% Reading Surface", CREAM, NAVY, [
            "Warm paper-like cards reduce eye strain",
            "Bundled local fonts (Hind Siliguri + Mono)",
            "Zero Google Fonts or external CDN requests",
        ]),
        ("CORAL  #FF6258", "~4–10% Action Pull", CORAL, NAVY, [
            "Reserved strictly for critical CTAs & status",
            "Navy-on-Coral passes WCAG AA (5.43:1)",
            "Enforced by automated check_palette.py linter",
        ]),
    ]
    for i, (name, role, fill_c, text_c, pts) in enumerate(swatches):
        x = 0.65 + i * 4.1
        add_cream_card(s8, x, 1.62, 3.83, 5.1, border_color=CREAM if fill_c == NAVY_SOFT else fill_c, fill_color=fill_c)
        box = s8.shapes.add_textbox(Inches(x + 0.25), Inches(1.85), Inches(3.33), Inches(4.6))
        tf = box.text_frame
        tf.word_wrap = True
        p0 = tf.paragraphs[0]
        p0.text = name
        p0.font.name = "Arial"
        p0.font.size = Pt(18)
        p0.font.bold = True
        p0.font.color.rgb = text_c
        p0.space_after = Pt(4)
        p1 = tf.add_paragraph()
        p1.text = role
        p1.font.name = "Arial"
        p1.font.size = Pt(12)
        p1.font.bold = True
        p1.font.color.rgb = text_c
        p1.space_after = Pt(16)
        for pt_text in pts:
            pb = tf.add_paragraph()
            pb.text = f"▸  {pt_text}"
            pb.font.name = "Arial"
            pb.font.size = Pt(13.5)
            pb.font.color.rgb = text_c
            pb.space_after = Pt(12)
    add_notes(
        s8,
        "[2:03–2:18 | AS Nehal]\n"
        "Every screen strictly uses three colors: Navy and Cream for 96 percent calm readability with 13.7-to-1 WCAG AAA contrast, "
        "and Coral strictly on action buttons like Approve Defense. All fonts are bundled locally so the UI stays 100% air-gapped. "
        "Now Rajimul will present our Human-in-the-Loop workflow, product verification, and rollout.",
    )

    # ── SLIDE 9: Human-in-the-Loop Safety & Hash-Chained Audit (2:18–2:34 · Rajimul)
    s9 = prs.slides.add_slide(blank)
    set_navy_bg(s9)
    add_slide_chrome(
        s9, 9, total,
        "08  ·  Product Governance (Presented by Rajimul)",
        "Human-in-the-Loop Defense & Hash-Chained Audit",
        "Rajimul Islam (Product)", "2:18–2:34",
    )
    add_cream_card(s9, 0.65, 1.6, 5.2, 5.15, border_color=CORAL)
    add_card_text(
        s9, 0.65, 1.6, 5.2, 5.15,
        "Safe Containment + Accountability",
        [
            "AI recommends blocks; humans must click Approve",
            "Validates target IPs (HTTP 422 on invalid input)",
            "Updates software rate-limiter denylist & incident state",
            "Commits SHA-256 hash-chained row (/audit/verify)",
            "Generates 1-click EN/BN Morning Handover Report",
        ],
        bullet_size=13.5,
        space_after=11,
    )
    add_cream_card(s9, 6.1, 1.6, 6.58, 5.15)
    img_hitl = SCREEN_DIR / "after_palette" / "audit_1920x1080_en.png"
    if not img_hitl.exists():
        img_hitl = SCREEN_DIR / "live_verification" / "05_hitl_approved_state.png"
    add_picture_fit(s9, img_hitl, 6.24, 1.72, 6.3, 4.9)
    add_notes(
        s9,
        "[2:18–2:34 | Rajimul Islam — Product]\n"
        "Thank you Nehal. From a product safety standpoint, Prohori never blocks traffic autonomously. The operator reviews the recommended "
        "firewall command and clicks Approve Defense. That enforces the block on our software denylist, updates the incident status, "
        "writes a SHA-256 hash-chained audit entry, and feeds our morning EN/BN handover report.",
    )

    # ── SLIDE 10: Verified Engineering & Security Quality (2:34–2:45 · Rajimul)
    s10 = prs.slides.add_slide(blank)
    set_navy_bg(s10)
    add_slide_chrome(
        s10, 10, total,
        "09  ·  Verified Production Readiness",
        "Tested End-to-End: 118 Automated Checks Passing",
        "Rajimul Islam (Product)", "2:34–2:45",
    )
    metrics = [
        ("112", "PYTEST TESTS PASS\n(API, Auth, AI, Sensors)"),
        ("6", "VITEST UI TESTS\n(Banner, HITL, Handover)"),
        ("94", "MYPY SOURCE FILES\n(0 Type Errors · Ruff Clean)"),
        ("100%", "90/10 PALETTE\n(27 Files · Vite Clean)"),
    ]
    for i, (val, lbl) in enumerate(metrics):
        x = 0.65 + i * 3.07
        add_cream_card(s10, x, 1.62, 2.82, 2.0, border_color=CORAL if i == 0 else None)
        b = s10.shapes.add_textbox(Inches(x + 0.15), Inches(1.8), Inches(2.52), Inches(1.65))
        btf = b.text_frame
        btf.word_wrap = True
        p0 = btf.paragraphs[0]
        p0.alignment = PP_ALIGN.CENTER
        p0.text = val
        p0.font.name = "Arial"
        p0.font.size = Pt(34)
        p0.font.bold = True
        p0.font.color.rgb = CORAL if i == 0 else NAVY
        p1 = btf.add_paragraph()
        p1.alignment = PP_ALIGN.CENTER
        p1.text = lbl
        p1.font.name = "Arial"
        p1.font.size = Pt(11)
        p1.font.bold = True
        p1.font.color.rgb = NAVY

    add_cream_card(s10, 0.65, 3.85, 12.03, 2.9, fill_color=NAVY_SOFT, border_color=CREAM)
    add_card_text(
        s10, 0.65, 3.85, 12.03, 2.9,
        "Hardening Highlights Verified Live",
        [
            "Fail-closed startup & auth across all telemetry, device, incident & audit routes",
            "Honeypot password metadata only (no plaintext credentials logged); anti-SSRF scanner guardrails",
            "One-click start_all.bat (Windows) & start.sh (Linux) auto-provision .env, .venv & 5 services cleanly",
        ],
        bullet_size=14,
        dark_card=True,
        space_after=10,
    )
    add_notes(
        s10,
        "[2:34–2:45 | Rajimul Islam]\n"
        "Every claim is backed by verification: 112 backend pytest tests, 6 frontend Vitest smoke tests, clean Ruff, Mypy across 94 files, "
        "100% palette compliance, fail-closed authentication, and one-click local deployment on Windows and Linux.",
    )

    # ── SLIDE 11: Target Users, Feasibility & Business Hypothesis (2:45–2:55 · Rajimul)
    s11 = prs.slides.add_slide(blank)
    set_navy_bg(s11)
    add_slide_chrome(
        s11, 11, total,
        "10  ·  Product Impact & Rollout",
        "Target Users, Low Cost & Sustainable Rollout",
        "Rajimul Islam (Product)", "2:45–2:55",
    )
    add_cream_card(s11, 0.65, 1.62, 5.85, 5.1)
    add_card_text(
        s11, 0.65, 1.62, 5.85, 5.1,
        "Target Users & Real Impact",
        [
            "Universities (like DIU labs), RMG SMEs & clinics",
            "Runs on existing 4 GB–8 GB RAM Windows/Linux PCs",
            "Cuts triage noise from cryptic logs to Bangla steps",
            "100 -> 10,000 scale path via Docker + Postgres",
        ],
        bullet_size=14.5,
        space_after=14,
    )
    add_cream_card(s11, 6.8, 1.62, 5.88, 5.1, border_color=CORAL)
    add_card_text(
        s11, 6.8, 1.62, 5.88, 5.1,
        "Sustainability Model (Hypothesis)",
        [
            "Community Core ($0 / Open Source): full local 5-service stack",
            "Enterprise Support ($1,200/node/yr hypothesis): SLA & feeds",
            "Vercel Console + Render Blueprint ready for cloud trials",
            "Roadmap: signed USB KB packs, syslog/WEF, pgvector",
        ],
        bullet_size=14.5,
        space_after=14,
    )
    add_notes(
        s11,
        "[2:45–2:55 | Rajimul Islam]\n"
        "Our product targets universities, SMEs, and regional clinics running on standard PCs. We offer an open-source Community Edition at zero "
        "software cost, alongside an enterprise on-premises support tier for compliance, syslog forwarding, and multi-node scaling.",
    )

    # ── SLIDE 12: Closing, QR Code & Team Summary (2:55–3:00 · All / Rahat)
    s12 = prs.slides.add_slide(blank)
    set_navy_bg(s12)
    add_slide_chrome(
        s12, 12, total,
        "11  ·  Thank You  ·  Q&A Ready",
        "Prohori AI: Sovereign Cyber Defense in Our Mother Tongue",
        "Team Orionids (All 5 Members)", "2:55–3:00",
    )
    add_cream_card(s12, 0.65, 1.62, 8.0, 5.1, fill_color=NAVY_SOFT, border_color=CREAM)
    add_card_text(
        s12, 0.65, 1.62, 8.0, 5.1,
        "Team Orionids · 26 Dec 2026 · DIU",
        [
            "Mahamudol Hasan Rahat — Team Lead · Full-Stack Developer",
            "Fahim Safwan — Full-Stack Developer",
            "Adnan Sami — AI / ML Engineer",
            "AS Nehal — UX Designer   |   Rajimul Islam — Product",
            "Repo: https://github.com/rahat4528/prohori-ai",
            "Live UI: https://prohori-ai.vercel.app",
        ],
        bullet_size=13.5,
        dark_card=True,
        space_after=11,
    )
    add_cream_card(s12, 8.95, 1.62, 3.73, 5.1, border_color=CORAL)
    tbox = s12.shapes.add_textbox(Inches(9.1), Inches(1.85), Inches(3.43), Inches(0.45))
    ttf = tbox.text_frame
    tp = ttf.paragraphs[0]
    tp.alignment = PP_ALIGN.CENTER
    tp.text = "SCAN REPOSITORY"
    tp.font.name = "Arial"
    tp.font.size = Pt(14)
    tp.font.bold = True
    tp.font.color.rgb = CORAL

    add_picture_fit(s12, QR_PATH, 9.25, 2.38, 3.13, 3.13)

    qfoot = s12.shapes.add_textbox(Inches(9.05), Inches(5.68), Inches(3.53), Inches(0.9))
    qtf = qfoot.text_frame
    qtf.word_wrap = True
    qp = qtf.paragraphs[0]
    qp.alignment = PP_ALIGN.CENTER
    qp.text = "cloudcampbd.com/ai-builders-congress\n112 Pytest + 6 Vitest · Ready for Q&A"
    qp.font.name = "Arial"
    qp.font.size = Pt(11)
    qp.font.bold = True
    qp.font.color.rgb = NAVY

    add_notes(
        s12,
        "[2:55–3:00 | Rajimul / Rahat]\n"
        "Prohori AI makes resilient, sovereign cyber defense accessible in Bengali and English for every local institution. "
        "Scan the QR code to inspect our repository. Thank you — we welcome your questions!",
    )

    prs.save(str(PPTX_PATH))
    print(f"PPTX written: {PPTX_PATH} ({PPTX_PATH.stat().st_size:,} bytes, {len(prs.slides)} slides)")


# ---------------------------------------------------------------------------
# 3-Minute 5-Member Speaking Script Markdown
# ---------------------------------------------------------------------------


SCRIPT_MD = """# Prohori AI ("প্রহরী") — 3-Minute (180s) 5-Member Presentation Script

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
"""


# ---------------------------------------------------------------------------
# Boxed Comprehensive PDF Report Builder (via Edge Headless)
# ---------------------------------------------------------------------------


def img_data_uri(path: Path) -> str:
    if not path.exists():
        return ""
    ext = path.suffix.lower().lstrip(".") or "png"
    b64 = base64.b64encode(path.read_bytes()).decode("ascii")
    return f"data:image/{ext};base64,{b64}"


def build_boxed_pdf() -> None:
    qr_uri = img_data_uri(QR_PATH)
    ui_en = img_data_uri(SCREEN_DIR / "live_verification" / "03_incident_dossier.png")
    ui_bn = img_data_uri(SCREEN_DIR / "after_palette" / "dashboard_1920x1080_bn.png")

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<title>Prohori AI — Complete Project Report (Boxed Edition)</title>
<style>
  @page {{
    size: A4;
    margin: 13mm 12mm 14mm 12mm;
    @bottom-left {{
      content: "Prohori AI (প্রহরী) · Team Orionids · International AI Builders Congress 2026 (26 Dec · DIU)";
      font-size: 7.8pt;
      color: #3b4a6b;
      font-family: "Segoe UI", Arial, sans-serif;
    }}
    @bottom-right {{
      content: "Page " counter(page) " of " counter(pages);
      font-size: 7.8pt;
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
    font-size: 9pt;
    line-height: 1.45;
    margin: 0;
  }}
  a {{ color: #14213d; font-weight: 700; text-decoration: underline; word-break: break-word; }}
  code {{
    background: #ece2d0;
    color: #14213d;
    padding: 1px 4px;
    border-radius: 3px;
    font-family: Consolas, monospace;
    font-size: 8pt;
  }}
  pre {{
    background: #14213d;
    color: #f4ede0;
    padding: 9px 11px;
    border-radius: 7px;
    border-left: 4px solid #ff6258;
    font-family: Consolas, monospace;
    font-size: 7.8pt;
    line-height: 1.4;
    white-space: pre-wrap;
    margin: 6px 0 10px;
  }}
  .hero-box {{
    background: #14213d;
    color: #f4ede0;
    padding: 18px 20px;
    border-radius: 10px;
    border-left: 8px solid #ff6258;
    margin-bottom: 12px;
  }}
  .hero-tag {{
    color: #ff6258;
    font-size: 8.2pt;
    font-weight: 800;
    letter-spacing: 0.9px;
    text-transform: uppercase;
    margin-bottom: 5px;
  }}
  .hero-box h1 {{
    margin: 0 0 6px;
    font-size: 19.5pt;
    color: #f4ede0;
    line-height: 1.18;
  }}
  .hero-box p {{
    margin: 0;
    color: #f4ede0;
    font-size: 9.3pt;
  }}
  .hero-meta {{
    margin-top: 10px;
    padding-top: 8px;
    border-top: 1px solid rgba(244,237,224,0.22);
    font-size: 8.3pt;
    color: #f4ede0;
  }}
  .hero-meta a {{ color: #ff6258; }}
  .kpi-grid {{
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: 8px;
    margin-bottom: 12px;
  }}
  .kpi-box {{
    background: #f4ede0;
    border: 1.5px solid #14213d;
    border-top: 4px solid #ff6258;
    border-radius: 7px;
    padding: 8px 9px;
    text-align: center;
    break-inside: avoid;
  }}
  .kpi-val {{ font-size: 13pt; font-weight: 800; color: #14213d; }}
  .kpi-lbl {{ font-size: 7.2pt; font-weight: 700; color: #14213d; text-transform: uppercase; margin-top: 2px; }}
  h2.section-title {{
    background: #14213d;
    color: #f4ede0;
    font-size: 11pt;
    font-weight: 800;
    padding: 6px 11px;
    border-left: 5px solid #ff6258;
    border-radius: 5px;
    margin: 14px 0 8px;
    page-break-after: avoid;
  }}
  .box-grid-2 {{
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 9px;
    margin-bottom: 10px;
  }}
  .box-grid-3 {{
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: 8px;
    margin-bottom: 10px;
  }}
  .info-box {{
    background: #f4ede0;
    border: 1.4px solid #14213d;
    border-radius: 8px;
    padding: 9px 11px;
    margin-bottom: 8px;
    break-inside: avoid;
  }}
  .info-box.accent {{
    border-left: 5px solid #ff6258;
  }}
  .info-box.dark {{
    background: #14213d;
    color: #f4ede0;
    border: 1.4px solid #14213d;
    border-left: 5px solid #ff6258;
  }}
  .box-hdr {{
    font-size: 9.2pt;
    font-weight: 800;
    color: #14213d;
    border-bottom: 1px solid rgba(20,33,61,0.22);
    padding-bottom: 3px;
    margin-bottom: 5px;
    display: flex;
    justify-content: space-between;
    align-items: center;
  }}
  .info-box.dark .box-hdr {{
    color: #f4ede0;
    border-bottom-color: rgba(244,237,224,0.22);
  }}
  .box-path {{
    font-family: Consolas, monospace;
    font-size: 7.4pt;
    color: #3b4a6b;
    margin-bottom: 4px;
    font-weight: 600;
  }}
  .badge {{
    display: inline-block;
    background: #ff6258;
    color: #14213d;
    font-size: 7pt;
    font-weight: 800;
    padding: 1px 6px;
    border-radius: 4px;
    text-transform: uppercase;
  }}
  .badge-navy {{
    display: inline-block;
    background: #14213d;
    color: #f4ede0;
    font-size: 7pt;
    font-weight: 800;
    padding: 1px 6px;
    border-radius: 4px;
  }}
  ul {{ margin: 4px 0 2px 15px; padding: 0; }}
  li {{ margin-bottom: 2.5px; }}
  table {{
    width: 100%;
    border-collapse: collapse;
    margin: 5px 0 11px;
    font-size: 7.9pt;
  }}
  th {{
    background: #14213d;
    color: #f4ede0;
    text-align: left;
    padding: 5.5px 7px;
    font-weight: 700;
    border: 1px solid #14213d;
  }}
  td {{
    border: 1px solid rgba(20,33,61,0.25);
    padding: 5px 7px;
    vertical-align: top;
    background: #f4ede0;
  }}
  tr:nth-child(even) td {{ background: #ece2d0; }}
  tr {{ break-inside: avoid; }}
  .tool-card {{
    background: #f4ede0;
    border: 1.3px solid #14213d;
    border-top: 3.5px solid #ff6258;
    border-radius: 7px;
    padding: 7px 9px;
    break-inside: avoid;
  }}
  .tool-name {{ font-weight: 800; font-size: 8.8pt; color: #14213d; }}
  .tool-role {{ font-size: 7.3pt; font-weight: 700; color: #ff6258; background: #14213d; display: inline-block; padding: 1px 5px; border-radius: 3px; margin: 2px 0 4px; }}
  .tool-desc {{ font-size: 7.9pt; color: #14213d; }}
  .screen-img {{
    width: 100%;
    border: 2px solid #14213d;
    border-radius: 6px;
    display: block;
    margin-top: 4px;
  }}
  .page-break {{ page-break-before: always; }}
</style>
</head>
<body>

<div class="hero-box">
  <div class="hero-tag">Team Orionids · International AI Builders Congress 2026 (26 Dec 2026 · DIU Ashulia) · Track: InfraSphere AI -&gt; SecureAI</div>
  <h1>Prohori AI ("প্রহরী") — Complete Project &amp; Tools Report</h1>
  <p>A plain-English, boxed reference explaining <strong>what Prohori AI is</strong>, <strong>what every subsystem and screen does</strong>, <strong>all tools &amp; packages used</strong>, <strong>how to run it cleanly</strong>, and our <strong>3-minute 5-member presentation script</strong>.</p>
  <div class="hero-meta">
    <strong>Event Portal:</strong> <a href="https://cloudcampbd.com/ai-builders-congress">cloudcampbd.com/ai-builders-congress</a> &nbsp;|&nbsp;
    <strong>GitHub:</strong> <a href="https://github.com/rahat4528/prohori-ai">github.com/rahat4528/prohori-ai</a> &nbsp;|&nbsp;
    <strong>Live UI:</strong> <a href="https://prohori-ai.vercel.app">prohori-ai.vercel.app</a> &nbsp;|&nbsp;
    <strong>Color Theme:</strong> 90/10 Navy (#14213D) / Cream (#F4EDE0) / Coral (#FF6258)
  </div>
</div>

<div class="kpi-grid">
  <div class="kpi-box"><div class="kpi-val">5 Services</div><div class="kpi-lbl">Ports 3000 · 8000 · 8081–8083</div></div>
  <div class="kpi-box"><div class="kpi-val">~32 ms</div><div class="kpi-lbl">Offline Median Triage</div></div>
  <div class="kpi-box"><div class="kpi-val">31 Docs</div><div class="kpi-lbl">16 MITRE + 8 CVE + 7 CWE</div></div>
  <div class="kpi-box"><div class="kpi-val">112 + 6</div><div class="kpi-lbl">Pytest + Vitest Passing</div></div>
</div>

<h2 class="section-title">Section 1 · What Prohori AI Is &amp; Who Built What (Team Orionids)</h2>

<div class="box-grid-2">
  <div class="info-box accent">
    <div class="box-hdr">The Problem It Solves <span class="badge">Why It Matters</span></div>
    <ul>
      <li><strong>No 24/7 SOC Team:</strong> Bangladeshi universities, RMG SMEs, and regional clinics usually rely on 1–2 general IT admins, not dedicated cybersecurity analysts.</li>
      <li><strong>Data Sovereignty Risk:</strong> Sending internal network &amp; login telemetry to foreign cloud SIEMs leaks sensitive institutional data abroad.</li>
      <li><strong>Alert Confusion:</strong> Traditional tools fire cryptic English logs without telling junior admins what happened, which Wi-Fi devices are vulnerable, or how to respond safely in Bangla.</li>
    </ul>
  </div>
  <div class="info-box accent">
    <div class="box-hdr">What Prohori AI Does <span class="badge-navy">End-to-End</span></div>
    <ul>
      <li><strong>Monitors &amp; Traps:</strong> Three defensive sensors capture honeypot probes, API flood bursts, and allowlisted vulnerability scans, while LAN discovery inspects Wi-Fi devices.</li>
      <li><strong>Scrubs &amp; Explains Offline:</strong> Strips passwords/JWTs before storage, triages in ~32 ms offline (plus optional local Llama 3.2), and cites verified MITRE/CVE/CWE IDs.</li>
      <li><strong>Protects Safely:</strong> Translates everything into native <strong>বাংলা</strong>, requires human approval before blocking IPs, writes a SHA-256 hash-chained audit log, and exports EN/BN handover reports.</li>
    </ul>
  </div>
</div>

<table>
  <thead>
    <tr><th style="width:24%">Team Member</th><th style="width:22%">Official Role</th><th style="width:39%">What They Own &amp; Built</th><th style="width:15%">3-Min Pitch Slot</th></tr>
  </thead>
  <tbody>
    <tr><td><strong>Mahamudol Hasan Rahat</strong></td><td><strong>Team Lead · Full-Stack Developer</strong></td><td>System architecture, FastAPI Event Bus (<code>:8000</code>), fail-closed auth &amp; HttpOnly cookies, WebSocket live sync, Wi-Fi/LAN discovery &amp; GitHub lead (<code>@rahat4528</code>).</td><td>Slides 1–3<br>(<code>0:00–0:48</code>)</td></tr>
    <tr><td><strong>Fahim Safwan</strong></td><td><strong>Full-Stack Developer</strong></td><td>Three defensive lab sensors (Honeypot <code>:8081</code>, Abuse Guard <code>:8082</code>, Discovery <code>:8083</code>), telemetry spooling, per-device Wi-Fi risk pipeline &amp; testing.</td><td>Slides 4–5<br>(<code>0:48–1:20</code>)</td></tr>
    <tr><td><strong>Adnan Sami</strong></td><td><strong>AI / ML Engineer</strong></td><td>Dual-Plane AI Core (<code>~32 ms</code> deterministic offline provider + Ollama <code>llama3.2</code> + Gemini/Groq opt-in), 31-doc KB retriever, citation validator &amp; Ask-Analyst Q&amp;A.</td><td>Slide 6<br>(<code>1:20–1:46</code>)</td></tr>
    <tr><td><strong>AS Nehal</strong></td><td><strong>UX Designer</strong></td><td>2-column 5-second console UX, strict 90/10 Navy/Cream/Coral design system (13.72:1 WCAG AAA contrast), native EN/বাংলা toggle &amp; beginner-friendly device risk cards.</td><td>Slides 7–8<br>(<code>1:46–2:18</code>)</td></tr>
    <tr><td><strong>Rajimul Islam</strong></td><td><strong>Product</strong></td><td>HITL approval safety flow, SHA-256 hash-chained audit log &amp; EN/BN Shift Handover Reports, product positioning, verification readiness &amp; rollout model.</td><td>Slides 9–12<br>(<code>2:18–3:00</code>)</td></tr>
  </tbody>
</table>

<h2 class="section-title">Section 2 · How Every Subsystem &amp; Console View Works (Boxed Guide)</h2>

<div class="box-grid-2">
  <div class="info-box">
    <div class="box-hdr">1. Core Event Bus &amp; Authentication <span class="badge-navy">Port 8000</span></div>
    <div class="box-path">api/app/main.py · api/app/auth.py</div>
    <p style="margin:0">Ingests alerts via <code>POST /events</code>, rejects unauthenticated callers with HTTP <code>401</code> unless <code>DEMO_MODE=true</code>, verifies <code>X-API-Key</code> or signed <code>HttpOnly</code> cookie (<code>prohori_session</code>), deduplicates floods within a 10s window, enforces 64 KB payload caps &amp; <code>±300s</code> timestamp skew, and broadcasts updates over <code>WS /stream</code>.</p>
  </div>
  <div class="info-box">
    <div class="box-hdr">2. Secret Redaction &amp; Dual Database <span class="badge-navy">Safety</span></div>
    <div class="box-path">analyst/redaction.py · api/app/database.py</div>
    <p style="margin:0">Deep-copies telemetry and masks emails, JWTs, Bearer tokens, and secret keys (<code>sk-</code>, <code>ghp_</code>, <code>AKIA</code>) while preserving honeypot password-metadata flags (<code>password_length</code>, classes, <code>is_common</code>). Uses PostgreSQL 16 via <code>asyncpg</code> and automatically falls back to local <code>data/prohori.db</code> (SQLite) if Postgres is offline.</p>
  </div>
  <div class="info-box">
    <div class="box-hdr">3. Deception Honeypot Sensor <span class="badge-navy">Port 8081</span></div>
    <div class="box-path">sensors/deception/main.py</div>
    <p style="margin:0">Exposes safe static decoy routes (<code>/.env</code>, <code>/login</code>, <code>/wp-login.php</code>, <code>/admin</code>, <code>/phpmyadmin</code>, plus a catch-all trap). Never executes OS commands and never stores raw attacker passwords—only metadata—with an on-disk queue spool + background flush if the API restarts.</p>
  </div>
  <div class="info-box">
    <div class="box-hdr">4. API Abuse Guard &amp; Discovery Sensor <span class="badge-navy">Ports 8082 &amp; 8083</span></div>
    <div class="box-path">sensors/ratelimiter/ · sensors/discovery/</div>
    <p style="margin:0"><strong>Abuse Guard (:8082):</strong> Sliding-window token-bucket proxy escalating Warn -&gt; HTTP <code>429</code> -&gt; DB-backed denylist (HTTP <code>403</code>), proxying <code>/stream</code> WebSockets while exempting authenticated operators.<br><strong>Discovery (:8083):</strong> Authenticated TCP/banner check locked to loopback allowlist by default, blocking cloud metadata &amp; DNS-rebinding SSRF.</p>
  </div>
  <div class="info-box">
    <div class="box-hdr">5. Dual-Plane AI Core &amp; 31-Doc KB <span class="badge">AI Core</span></div>
    <div class="box-path">analyst/providers/ · analyst/agents/ · knowledge/</div>
    <p style="margin:0"><strong>Plane 1 (Default Sovereign):</strong> Deterministic offline rules match patterns without internet (~32 ms median) and power Ask-Analyst Q&amp;A + offline EN/BN Shift Handover Reports.<br><strong>Plane 2 (Neural):</strong> Optional Ollama (<code>llama3.2</code>) runs async in background; Gemini/Groq stay blocked until toggled off Sovereign Mode. Grounding validator strips any unindexed citations outside the 31 KB docs (16 MITRE, 8 CVE, 7 CWE).</p>
  </div>
  <div class="info-box">
    <div class="box-hdr">6. Wi-Fi &amp; LAN Risk Monitor <span class="badge">Live Wi-Fi</span></div>
    <div class="box-path">api/app/network_discovery.py · ConnectedDevicesModal.tsx</div>
    <p style="margin:0">Combines passive OS ARP listing + IEEE OUI vendor lookup (Tenda, TP-Link, Apple, Intel, Realtek, Espressif + randomized iOS/Android MAC detection) + optional/on-demand port probing. Computes a clear risk score &amp; labels (<code>Critical / High / Medium / Safe</code>), flags SMB <code>445</code> / HTTP <code>80</code> weaknesses, correlates DB alerts, and identifies likely attack targets.</p>
  </div>
  <div class="info-box">
    <div class="box-hdr">7. HITL Approval &amp; Hash-Chained Audit <span class="badge-navy">Accountability</span></div>
    <div class="box-path">api/app/routes/sovereignty.py · api/app/audit.py</div>
    <p style="margin:0">AI generates copy-ready <code>iptables</code>/<code>UFW</code>/PowerShell rules and waits. Clicking <strong>Approve Defense</strong> validates IP targets (<code>422</code> on invalid IPs), enforces the IP block on the software limiter denylist, marks incidents <code>CONTAINED</code>, and appends a SHA-256 hash-chained row (<code>prev_hash</code> -&gt; <code>row_hash</code>, checked via <code>GET /audit/verify</code>).</p>
  </div>
  <div class="info-box">
    <div class="box-hdr">8. Bilingual Operator Console <span class="badge">Port 3000</span></div>
    <div class="box-path">web/src/App.tsx · AuthDialog · HandoverReportModal</div>
    <p style="margin:0">React 19 + TypeScript + Vite 8 console styled with 90/10 Navy/Cream/Coral CSS variables and offline local fonts (<code>Hind Siliguri</code>, <code>Plus Jakarta Sans</code>, <code>JetBrains Mono</code>). Features explicit <code>DEMO DATA</code> banners when previewing offline, Operator Sign-In dialog, <code>EN / বাংলা</code> toggle, Wi-Fi Safety Check modal, Audit Log drawer, and Handover Report export.</p>
  </div>
</div>

<div class="page-break"></div>

<h2 class="section-title">Section 3 · Complete Tools, Frameworks &amp; Services Used (Boxed Inventory)</h2>

<div class="box-grid-3">
  <div class="tool-card">
    <div class="tool-name">Python 3.11–3.13 + venv</div>
    <div class="tool-role">Backend Runtime</div>
    <div class="tool-desc">Runs FastAPI API, AI agents, and all 3 microservice sensors isolated inside <code>.venv</code>.<br><a href="https://www.python.org/">python.org</a></div>
  </div>
  <div class="tool-card">
    <div class="tool-name">FastAPI (0.115+) &amp; Uvicorn</div>
    <div class="tool-role">REST + WebSocket ASGI</div>
    <div class="tool-desc">High-speed async HTTP API, Swagger <code>/docs</code>, SSE &amp; WebSocket push across ports 8000–8083.<br><a href="https://fastapi.tiangolo.com/">fastapi.tiangolo.com</a></div>
  </div>
  <div class="tool-card">
    <div class="tool-name">Pydantic v2 &amp; pydantic-settings</div>
    <div class="tool-role">Strict Schema Validation</div>
    <div class="tool-desc">Enforces <code>extra=forbid</code> payload schemas, IP/severity checks, and typed <code>.env</code> loading.<br><a href="https://docs.pydantic.dev/">docs.pydantic.dev</a></div>
  </div>
  <div class="tool-card">
    <div class="tool-name">SQLAlchemy 2.0 (Async)</div>
    <div class="tool-role">ORM &amp; Schema</div>
    <div class="tool-desc">Async ORM persisting <code>EventRecord</code>, <code>IncidentRecord</code>, <code>AuditRecordModel</code> &amp; <code>BlockedIPRecord</code>.<br><a href="https://www.sqlalchemy.org/">sqlalchemy.org</a></div>
  </div>
  <div class="tool-card">
    <div class="tool-name">aiosqlite &amp; asyncpg (PostgreSQL)</div>
    <div class="tool-role">Dual Database Drivers</div>
    <div class="tool-desc">Zero-setup local SQLite fallback (<code>data/prohori.db</code>) plus production PostgreSQL 16 support.<br><a href="https://www.postgresql.org/">postgresql.org</a></div>
  </div>
  <div class="tool-card">
    <div class="tool-name">httpx &amp; websockets</div>
    <div class="tool-role">Async Client &amp; Proxy</div>
    <div class="tool-desc">Sensor-to-API telemetry emission, reverse-proxy forwarding, and live <code>WS /stream</code> duplex updates.<br><a href="https://www.python-httpx.org/">python-httpx.org</a></div>
  </div>
  <div class="tool-card">
    <div class="tool-name">Ollama (Llama 3.2 3B)</div>
    <div class="tool-role">Local Sovereign LLM</div>
    <div class="tool-desc">Optional on-prem neural reasoning with <code>keep_alive="60m"</code> and 30s circuit breaker.<br><a href="https://ollama.com/">ollama.com</a></div>
  </div>
  <div class="tool-card">
    <div class="tool-name">Google Gemini &amp; Groq APIs</div>
    <div class="tool-role">Opt-In Cloud LLMs</div>
    <div class="tool-desc">Strictly gated behind explicit Sovereignty Mode toggle (<code>cloud_egress_blocked=True</code> default).<br><a href="https://ai.google.dev/">ai.google.dev</a></div>
  </div>
  <div class="tool-card">
    <div class="tool-name">MITRE ATT&amp;CK, CVE, CWE KB</div>
    <div class="tool-role">31 Curated Grounding Docs</div>
    <div class="tool-desc">In-memory <code>KnowledgeRetriever</code> token-overlap + ID boosting; zero hallucinations pass validator.<br><a href="https://attack.mitre.org/">attack.mitre.org</a></div>
  </div>
  <div class="tool-card">
    <div class="tool-name">React 19 + TypeScript + Vite 8</div>
    <div class="tool-role">Operator Console Frontend</div>
    <div class="tool-desc">Fast code-split SPA with <code>lucide-react</code> icons, 90/10 CSS tokens, and local WOFF2 fonts.<br><a href="https://react.dev/">react.dev</a> · <a href="https://vite.dev/">vite.dev</a></div>
  </div>
  <div class="tool-card">
    <div class="tool-name">Pytest · Vitest · Testing Library</div>
    <div class="tool-role">Automated Test Suites</div>
    <div class="tool-desc">Verifies 112 backend/sensor/auth tests and 6 React smoke tests (DEMO banner, HITL, handover).<br><a href="https://pytest.org/">pytest.org</a> · <a href="https://vitest.dev/">vitest.dev</a></div>
  </div>
  <div class="tool-card">
    <div class="tool-name">Ruff · Mypy · Oxlint · Palette Lint</div>
    <div class="tool-role">Static Analysis &amp; WCAG</div>
    <div class="tool-desc">Enforces code quality across 94 Python files, zero JS lint errors, and strict Navy/Cream/Coral hexes.<br><a href="https://docs.astral.sh/ruff/">docs.astral.sh/ruff</a></div>
  </div>
  <div class="tool-card">
    <div class="tool-name">Playwright &amp; python-pptx</div>
    <div class="tool-role">Browser QA &amp; Deliverables</div>
    <div class="tool-desc">Drives Chromium/Edge E2E UI verification, runtime palette checks, and generates PDF/PPTX assets.<br><a href="https://playwright.dev/">playwright.dev</a></div>
  </div>
  <div class="tool-card">
    <div class="tool-name">Docker Compose &amp; Nginx</div>
    <div class="tool-role">Containerized Packaging</div>
    <div class="tool-desc">Non-root multi-service stack (<code>infra/docker-compose.yml</code>) with CSP &amp; SPA routing.<br><a href="https://docs.docker.com/compose/">docs.docker.com</a></div>
  </div>
  <div class="tool-card">
    <div class="tool-name">GitHub · Vercel · Render</div>
    <div class="tool-role">Hosting &amp; Cloud Blueprints</div>
    <div class="tool-desc">Source hosting on GitHub, live UI on Vercel, and API/sensor IaC via <code>render.yaml</code>.<br><a href="https://github.com/rahat4528/prohori-ai">GitHub Repo</a></div>
  </div>
</div>

<div class="box-grid-2">
  <div class="info-box">
    <div class="box-hdr">Console View — Threat Dossier &amp; Controls (EN) <span class="badge-navy">90/10 UI</span></div>
    <img class="screen-img" src="{ui_en}" alt="Prohori AI English Threat Dossier" />
  </div>
  <div class="info-box">
    <div class="box-hdr">Console View — Native Bengali Parity (বাংলা) <span class="badge">Live UI</span></div>
    <img class="screen-img" src="{ui_bn}" alt="Prohori AI Bengali Console" />
  </div>
</div>

<h2 class="section-title">Section 4 · Verified API Surface &amp; Clean-PC Runbook</h2>

<table>
  <thead>
    <tr><th style="width:10%">Method</th><th style="width:27%">Endpoint</th><th style="width:18%">Auth</th><th style="width:45%">Purpose</th></tr>
  </thead>
  <tbody>
    <tr><td><code>GET</code></td><td><code>/</code> &amp; <code>/healthz</code></td><td>Public</td><td>Service discovery &amp; DB health probe (HTTP <code>200</code>).</td></tr>
    <tr><td><code>POST/GET</code></td><td><code>/auth/login</code>, <code>/session</code>, <code>/logout</code></td><td>Session / Public check</td><td>Exchange <code>PROHORI_API_KEY</code> for signed <code>HttpOnly</code> cookie.</td></tr>
    <tr><td><code>POST/GET</code></td><td><code>/events</code>, <code>/events/{{id}}</code></td><td>Required</td><td>Ingest telemetry (secret scrub + 32 ms triage) &amp; paginated queries.</td></tr>
    <tr><td><code>GET/POST</code></td><td><code>/devices</code>, <code>/devices/scan</code>, <code>/register</code></td><td>Required</td><td>Wi-Fi/LAN inventory, on-demand port/risk scan &amp; session presence.</td></tr>
    <tr><td><code>POST/GET</code></td><td><code>/analyst/triage/{{id}}</code>, <code>/ask</code>, <code>/ask/stream</code></td><td>Required + Rate-Limited</td><td>On-demand re-triage &amp; bilingual threat Q&amp;A (2,000-char cap).</td></tr>
    <tr><td><code>GET/PATCH</code></td><td><code>/analyst/incidents</code>, <code>.../status</code>, <code>/knowledge/{{id}}</code></td><td>Required</td><td>Read-only correlated campaigns, status updates &amp; KB card lookup.</td></tr>
    <tr><td><code>POST/GET</code></td><td><code>/audit/approve</code>, <code>/audit</code>, <code>/audit/verify</code>, <code>/audit/handover</code></td><td>Required</td><td>HITL IP containment, SHA-256 chain check &amp; EN/BN handover report.</td></tr>
    <tr><td><code>GET/POST</code></td><td><code>/sovereignty/status</code>, <code>/toggle</code>, <code>/ratelimiter/denylist</code></td><td>Required</td><td>Persist Sovereign vs Cloud toggle, manage blocks &amp; <code>/demo/reset</code>.</td></tr>
    <tr><td><code>WS</code></td><td><code>/stream</code></td><td>Required</td><td>Real-time WebSocket pushing events, enrichment &amp; device changes.</td></tr>
  </tbody>
</table>

<div class="box-grid-2">
  <div class="info-box accent">
    <div class="box-hdr">Clean Windows PC Quick Start <span class="badge">5 Services</span></div>
    <pre>cd C:\\
git clone https://github.com/rahat4528/prohori-ai.git C:\\prohori-ai
cd C:\\prohori-ai
.\\start_all.bat</pre>
    <p style="margin:0;font-size:8pt;">Requires <strong>Python 3.11–3.13</strong> (Add to PATH) &amp; <strong>Node.js 22 LTS (&ge;22.12)</strong>. Never copy <code>.env.example</code> manually. On launch, <code>PROHORI_API_KEY</code> is auto-copied to your clipboard — press <strong>Ctrl+V</strong> into Operator Sign-In at <code>http://127.0.0.1:3000</code>. Stop cleanly with <code>.\\run.ps1 -Stop</code>.</p>
  </div>
  <div class="info-box accent">
    <div class="box-hdr">Slow Wi-Fi Fast-Clone Fallback &amp; Links <span class="badge-navy">~39s Clone</span></div>
    <pre>git clone --depth 1 --filter=blob:none --sparse https://github.com/rahat4528/prohori-ai.git C:\\prohori-ai
cd C:\\prohori-ai
git sparse-checkout set api analyst knowledge sensors web scripts infra</pre>
    <p style="margin:0;font-size:8pt;">Skips the 56 MB Scania archive &amp; 23 MB screenshot dump when cloning over slow venue Wi-Fi (~1.6 MB app code). If copying via USB, delete stale <code>.venv</code> and <code>web\\node_modules</code> first.</p>
  </div>
</div>

<div class="page-break"></div>

<h2 class="section-title">Section 5 · 3-Minute (180s) 5-Member Stage Script &amp; Judge Q&amp;A Boxes</h2>

<table>
  <thead>
    <tr><th style="width:7%">Slide</th><th style="width:11%">Time</th><th style="width:24%">Presenter &amp; Role</th><th style="width:58%">Word-for-Word Spoken Line</th></tr>
  </thead>
  <tbody>
    <tr><td><strong>1</strong></td><td><code>0:00–0:15</code></td><td><strong>Mahamudol Hasan Rahat</strong><br><em>Team Lead · Full-Stack Dev</em></td><td>"Assalamu Alaikum judges. We are Team Orionids competing in SecureAI. We built <strong>Prohori AI (প্রহরী)</strong> — Bangladesh's self-hostable, bilingual AI Security Operations Center that protects institutions without sending internal security logs to foreign clouds."</td></tr>
    <tr><td><strong>2</strong></td><td><code>0:15–0:30</code></td><td><strong>Mahamudol Hasan Rahat</strong></td><td>"Universities, regional clinics, and SMEs have 1–2 IT staff—never a 24/7 SOC team. Commercial SIEMs cost too much, cloud tools risk national data sovereignty, and cryptic English alerts leave local admins guessing during 2 AM attacks."</td></tr>
    <tr><td><strong>3</strong></td><td><code>0:30–0:48</code></td><td><strong>Mahamudol Hasan Rahat</strong></td><td>"I engineered our 5-service architecture around FastAPI on port 8000. All routes fail closed with API keys and HttpOnly cookies, scrub secrets before storage, fall back cleanly from Postgres to SQLite, and broadcast over WebSockets. Next, Fahim covers our sensors."</td></tr>
    <tr><td><strong>4</strong></td><td><code>0:48–1:04</code></td><td><strong>Fahim Safwan</strong><br><em>Full-Stack Developer</em></td><td>"Thanks Rahat. I built three defensive sensors: Deception Honeypot (8081) logging password metadata with zero plaintext storage; API Abuse Guard (8082) blocking flood bursts; and Discovery Scanner (8083) locked to allowlisted IPs against SSRF."</td></tr>
    <tr><td><strong>5</strong></td><td><code>1:04–1:20</code></td><td><strong>Fahim Safwan</strong></td><td>"Prohori also maps connected Wi-Fi devices—routers, laptops, and phones—flagging risky open ports like Windows SMB 445 or router HTTP 80 and marking likely attack targets as telemetry flows through scrubbing and correlation."</td></tr>
    <tr><td><strong>6</strong></td><td><code>1:20–1:46</code></td><td><strong>Adnan Sami</strong><br><em>AI / ML Engineer</em></td><td>"Thanks Fahim. Commercial LLM wrappers fail offline or hallucinate. Our Dual-Plane AI Core runs Plane 1 offline in ~32 ms with zero API keys and powers our EN/BN Shift Handover Reports, retrieving from 31 curated MITRE, CVE, and CWE docs with a strict citation filter. Optional Plane 2 adds local Ollama Llama 3.2 asynchronously."</td></tr>
    <tr><td><strong>7</strong></td><td><code>1:46–2:03</code></td><td><strong>AS Nehal</strong><br><em>UX Designer</em></td><td>"Thanks Adnan. Good detection fails if the UI overwhelms staff. I designed a 2-column workspace for 5-second clarity—live alerts on the left, plain-language What/Why/Fix on the right—plus 1-click English-to-Bangla translation across every card, chat, Wi-Fi check, and handover view."</td></tr>
    <tr><td><strong>8</strong></td><td><code>2:03–2:18</code></td><td><strong>AS Nehal</strong></td><td>"Every view enforces our 90/10 design system: calm Navy and Cream surfaces give 13.7-to-1 WCAG AAA contrast, Coral marks only critical actions, and bundled fonts eliminate external CDNs. Rajimul will cover governance and impact."</td></tr>
    <tr><td><strong>9</strong></td><td><code>2:18–2:34</code></td><td><strong>Rajimul Islam</strong><br><em>Product</em></td><td>"Thanks Nehal. Prohori enforces Human-in-the-Loop governance—it never cuts traffic silently. When an operator clicks Approve Defense, it blocks the IP on our software denylist and appends a SHA-256 hash-chained entry verified via <code>/audit/verify</code>."</td></tr>
    <tr><td><strong>10</strong></td><td><code>2:34–2:45</code></td><td><strong>Rajimul Islam</strong></td><td>"Our build passes 112 backend pytest tests, 6 Vitest smoke tests, Ruff lint, Mypy across 94 files, and 100% 90/10 palette audits, with 1-click Windows and Linux launchers."</td></tr>
    <tr><td><strong>11</strong></td><td><code>2:45–2:55</code></td><td><strong>Rajimul Islam</strong></td><td>"Target adopters are universities, SMEs, and clinics on standard PCs—launching with a $0 open-source Community Core alongside an enterprise on-premises support hypothesis for compliance and multi-node scale."</td></tr>
    <tr><td><strong>12</strong></td><td><code>2:55–3:00</code></td><td><strong>Rajimul Islam</strong> (All 5)</td><td>"<strong>Prohori AI</strong> brings sovereign cyber defense to our mother tongue. Scan the QR code to explore our repository and live demo. Thank you!"</td></tr>
  </tbody>
</table>

<h2 class="section-title">Section 6 · Live Demo Walkthrough, Security Posture &amp; Judge Q&amp;A</h2>

<div class="box-grid-2">
  <div class="info-box accent">
    <div class="box-hdr">Live 6-Step Operator Demo Checklist <span class="badge">Stage Flow</span></div>
    <ul>
      <li><strong>1. Sign In:</strong> Open <code>http://127.0.0.1:3000</code>, paste clipboard <code>PROHORI_API_KEY</code> into Operator Sign-In.</li>
      <li><strong>2. Check Wi-Fi Devices:</strong> Open <strong>Devices</strong> &rarr; run <strong>Check All Devices</strong> to inspect open ports &amp; risks.</li>
      <li><strong>3. Trigger Demo Attack:</strong> Click <strong>Run demo</strong> (or <code>Shift+D</code>) to stream simulated honeypot &amp; flood alerts.</li>
      <li><strong>4. Toggle বাংলা:</strong> Click <strong>বাংলা</strong> in the header to show native Bengali narrative &amp; Q&amp;A parity.</li>
      <li><strong>5. Approve Defense:</strong> Click <strong>Approve Defense Countermeasure</strong> to enforce IP block on denylist.</li>
      <li><strong>6. Verify Audit &amp; Handover:</strong> Open <strong>Audit Log</strong> (<code>Shift+A</code>) + <strong>Handover Report</strong> (EN / বাংলা).</li>
    </ul>
  </div>
  <div class="info-box accent">
    <div class="box-hdr">Security Controls &amp; Honest Boundaries <span class="badge-navy">Verified</span></div>
    <ul>
      <li><strong>Auth &amp; Validation:</strong> Fail-closed API key + signed <code>HttpOnly</code> cookie; <code>extra=forbid</code> &amp; IP checks.</li>
      <li><strong>Telemetry Privacy:</strong> Scrubs passwords/JWTs pre-storage; honeypot logs password metadata only.</li>
      <li><strong>Sensor Guardrails:</strong> Loopback-default scanner allowlist, SSRF metadata blocking, non-root Docker.</li>
      <li><strong>QA Verification:</strong> <code>112</code> Pytest + <code>6</code> Vitest pass; Ruff, Mypy (<code>94</code> files), Oxlint &amp; 90/10 palette clean.</li>
      <li><strong>Explicit Limits:</strong> Single-process rate-limiter/dedup state; software denylist enforcement (no auto host <code>iptables</code>).</li>
    </ul>
  </div>
</div>

<div class="box-grid-2">
  <div class="info-box dark">
    <div class="box-hdr">Top Judge Q&amp;A Cheat Sheet <span class="badge">Honest &amp; Grounded</span></div>
    <ul>
      <li><strong>"Is default Plane 1 an LLM or rules?"</strong> Deterministic expert system + token-overlap retrieval over 31 KB docs (~32 ms offline); Llama 3.2 (Ollama) runs optionally on Plane 2 so internet failure never stops triage.</li>
      <li><strong>"Does Approve Defense edit host iptables?"</strong> No—for safety it enforces blocks inside Prohori's software rate-limiter denylist &amp; DB, while printing audited OS firewall commands for ops.</li>
      <li><strong>"Does pgvector run live embeddings?"</strong> No—Postgres schema initializes pgvector-ready for future dense vectors; active retrieval uses keyword/ID-boosted scoring over 31 curated records.</li>
      <li><strong>"What makes this different from Wazuh/Splunk?"</strong> Zero-config bilingual Bangla + English triage, built-in deception &amp; abuse sensors, and beginner-friendly Wi-Fi risk clarity on a 4 GB PC.</li>
    </ul>
  </div>
  <div class="info-box" style="text-align:center;">
    <div class="box-hdr">Repository &amp; Event Quick Access <span class="badge">26 Dec 2026</span></div>
    <img src="{qr_uri}" alt="GitHub QR Code" style="width:128px;height:128px;margin:8px auto;display:block;border:2px solid #14213d;border-radius:6px;" />
    <p style="margin:6px 0 0;font-size:8.2pt;"><strong>GitHub:</strong> <a href="https://github.com/rahat4528/prohori-ai">rahat4528/prohori-ai</a><br><strong>Live UI:</strong> <a href="https://prohori-ai.vercel.app">prohori-ai.vercel.app</a><br><strong>Event:</strong> <a href="https://cloudcampbd.com/ai-builders-congress">cloudcampbd.com/ai-builders-congress</a></p>
  </div>
</div>

</body>
</html>
"""

    PREVIEW_HTML_PATH.write_text(html, encoding="utf-8")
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
    print(f"PDF written: {PDF_PATH} ({PDF_PATH.stat().st_size:,} bytes)")


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    SCRIPT_MD_PATH.write_text(SCRIPT_MD.strip() + "\n", encoding="utf-8")
    print(f"Script written: {SCRIPT_MD_PATH}")
    build_pptx()
    build_boxed_pdf()


if __name__ == "__main__":
    main()
