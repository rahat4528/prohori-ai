"""Generate styled PDFs for both 10-Minute Hackathon Judge Playbooks via headless Edge."""

from __future__ import annotations

import html
import re
from pathlib import Path

from playwright.sync_api import sync_playwright

PACK_DIR = Path(__file__).resolve().parent


def md_inline(text: str) -> str:
    """Convert basic inline Markdown (**bold**, *italic*, `code`, links) safely to HTML."""
    code_tokens: list[str] = []

    def stash_code(match: re.Match[str]) -> str:
        code_tokens.append(f"<code>{html.escape(match.group(1))}</code>")
        return f"\x00CODE{len(code_tokens) - 1}\x00"

    stashed = re.sub(r"`([^`]+)`", stash_code, text)
    escaped = html.escape(stashed)
    escaped = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", escaped)
    escaped = re.sub(r"\*([^*]+)\*", r"<em>\1</em>", escaped)
    escaped = re.sub(
        r"\[([^\]]+)\]\(([^)]+)\)",
        lambda m: f'<a href="{m.group(2)}">{m.group(1)}</a>' if m.group(2).startswith("http") else m.group(1),
        escaped,
    )
    for idx, tok in enumerate(code_tokens):
        escaped = escaped.replace(f"\x00CODE{idx}\x00", tok)
    return escaped.replace("\\$", "$")


def md_to_html(md_text: str) -> str:
    """Convert structured Markdown tables, code blocks, lists, and headings into HTML."""
    lines = md_text.splitlines()
    out: list[str] = []
    i = 0
    in_list: str | None = None
    in_code = False
    code_lines: list[str] = []

    def close_list() -> None:
        nonlocal in_list
        if in_list:
            out.append(f"</{in_list}>")
            in_list = None

    while i < len(lines):
        line = lines[i]
        stripped = line.strip()

        if stripped.startswith("```"):
            close_list()
            if not in_code:
                in_code = True
                code_lines = []
            else:
                out.append(f"<pre><code>{html.escape(chr(10).join(code_lines))}</code></pre>")
                in_code = False
            i += 1
            continue

        if in_code:
            code_lines.append(line)
            i += 1
            continue

        if not stripped:
            close_list()
            i += 1
            continue

        if stripped == "---":
            close_list()
            i += 1
            continue

        if stripped.startswith("# "):
            close_list()
            out.append(f"<div class='hero-title'>{md_inline(stripped[2:])}</div>")
            i += 1
            continue

        if stripped.startswith("## "):
            close_list()
            out.append(f"<h2>{md_inline(stripped[3:])}</h2>")
            i += 1
            continue

        if stripped.startswith("### "):
            close_list()
            out.append(f"<h3>{md_inline(stripped[4:])}</h3>")
            i += 1
            continue

        if stripped.startswith("|") and i + 1 < len(lines) and "|" in lines[i + 1] and "---" in lines[i + 1]:
            close_list()
            headers = [c.strip() for c in stripped.strip("|").split("|")]
            out.append("<table><thead><tr>" + "".join(f"<th>{md_inline(h)}</th>" for h in headers) + "</tr></thead><tbody>")
            i += 2
            while i < len(lines) and lines[i].strip().startswith("|"):
                cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                out.append("<tr>" + "".join(f"<td>{md_inline(c)}</td>" for c in cells) + "</tr>")
                i += 1
            out.append("</tbody></table>")
            continue

        if re.match(r"^\d+\.\s+", stripped):
            if in_list != "ol":
                close_list()
                in_list = "ol"
                out.append("<ol>")
            content = re.sub(r"^\d+\.\s+", "", stripped)
            out.append(f"<li>{md_inline(content)}</li>")
            i += 1
            continue

        if stripped.startswith("- "):
            if in_list != "ul":
                close_list()
                in_list = "ul"
                out.append("<ul>")
            out.append(f"<li>{md_inline(stripped[2:])}</li>")
            i += 1
            continue

        close_list()
        if stripped.startswith("*(") and stripped.endswith(")*"):
            out.append(f"<p class='note-line'>{md_inline(stripped)}</p>")
        else:
            out.append(f"<p>{md_inline(stripped)}</p>")
        i += 1

    close_list()
    return "\n".join(out)


def render_pdf(md_path: Path, pdf_path: Path, accent_hex: str, badge: str) -> None:
    """Render Markdown playbook to a styled A4 PDF via Edge Playwright."""
    body_html = md_to_html(md_path.read_text(encoding="utf-8"))
    doc_html = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<style>
  @page {{ size: A4; margin: 11mm 13mm 12mm 13mm; }}
  body {{
    font-family: "Segoe UI", system-ui, sans-serif;
    color: #0f172a;
    font-size: 9pt;
    line-height: 1.38;
    margin: 0;
  }}
  .banner {{
    background: #14213d;
    color: #ffffff;
    padding: 14px 18px;
    border-radius: 8px;
    border-bottom: 4px solid {accent_hex};
    margin-bottom: 12px;
  }}
  .banner-tag {{
    font-size: 7.5pt;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    font-weight: 700;
    color: #fbbf24;
    margin-bottom: 4px;
  }}
  .hero-title {{
    font-size: 16pt;
    font-weight: 800;
    color: #ffffff;
    margin: 0;
  }}
  h2 {{
    font-size: 11.4pt;
    color: #14213d;
    border-bottom: 2px solid {accent_hex};
    padding-bottom: 3px;
    margin: 13px 0 6px;
    break-after: avoid;
  }}
  h3 {{
    font-size: 9.8pt;
    color: #14213d;
    margin: 9px 0 4px;
    break-after: avoid;
  }}
  p {{ margin: 4px 0 6px; }}
  .note-line {{ font-size: 8.5pt; color: #475569; font-style: italic; }}
  ul, ol {{ margin: 4px 0 8px; padding-left: 18px; }}
  li {{ margin: 3px 0; }}
  code {{
    font-family: Consolas, monospace;
    font-size: 8.4pt;
    background: #e2e8f0;
    padding: 1px 4px;
    border-radius: 3px;
    color: #0f172a;
  }}
  pre {{
    background: #14213d;
    color: #f8fafc;
    padding: 9px 12px;
    border-radius: 6px;
    font-size: 8pt;
    line-height: 1.35;
    overflow-x: auto;
    break-inside: avoid;
  }}
  pre code {{
    background: transparent;
    color: #f8fafc;
    padding: 0;
  }}
  table {{
    width: 100%;
    border-collapse: collapse;
    margin: 7px 0 10px;
    font-size: 8.3pt;
    break-inside: avoid;
  }}
  th {{
    background: #14213d;
    color: #ffffff;
    text-align: left;
    padding: 5px 7px;
    font-weight: 700;
  }}
  td {{
    border: 1px solid #cbd5e1;
    padding: 4.5px 7px;
    vertical-align: top;
  }}
  tr:nth-child(even) td {{ background: #f8fafc; }}
  a {{ color: #1d4ed8; text-decoration: underline; }}
</style>
</head>
<body>
  <div class="banner">
    <div class="banner-tag">{html.escape(badge)}</div>
    {body_html.splitlines()[0]}
  </div>
  {chr(10).join(body_html.splitlines()[1:])}
</body>
</html>
"""
    tmp_html = md_path.with_suffix(".tmp_print.html")
    tmp_html.write_text(doc_html, encoding="utf-8")
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(channel="msedge", headless=True)
            page = browser.new_page()
            page.goto(tmp_html.as_uri(), wait_until="load")
            page.pdf(
                path=str(pdf_path),
                format="A4",
                print_background=True,
                display_header_footer=True,
                header_template="<span></span>",
                footer_template="<div style='font-size:8px;color:#64748b;width:100%;text-align:right;padding-right:14mm;'>Page <span class='pageNumber'></span> of <span class='totalPages'></span></div>",
            )
            browser.close()
    finally:
        if tmp_html.exists():
            tmp_html.unlink()
    print(f"Generated PDF -> {pdf_path} ({pdf_path.stat().st_size:,} bytes)")


def main() -> None:
    """Export both 10-minute judging playbooks and the final verification report to crisp PDFs."""
    render_pdf(
        PACK_DIR / "01_Scania_APS_Failure_Prediction" / "HACKATHON_10MIN_JUDGE_PLAYBOOK.md",
        PACK_DIR / "01_Scania_APS_Failure_Prediction" / "HACKATHON_10MIN_JUDGE_PLAYBOOK.pdf",
        accent_hex="#d97706",
        badge="10-MINUTE HACKATHON RUBRIC & DEFENSE PLAYBOOK · SCANIA APS",
    )
    render_pdf(
        PACK_DIR / "02_Prohori_AI_Platform" / "HACKATHON_10MIN_JUDGE_PLAYBOOK.md",
        PACK_DIR / "02_Prohori_AI_Platform" / "HACKATHON_10MIN_JUDGE_PLAYBOOK.pdf",
        accent_hex="#ff6258",
        badge="10-MINUTE HACKATHON RUBRIC & DEFENSE PLAYBOOK · PROHORI AI",
    )
    render_pdf(
        PACK_DIR / "FINAL_VERIFICATION_REPORT.md",
        PACK_DIR / "FINAL_VERIFICATION_REPORT.pdf",
        accent_hex="#0f766e",
        badge="INDEPENDENT FINAL VERIFICATION AUDIT · DECEMBER 7, 2026",
    )


if __name__ == "__main__":
    main()
