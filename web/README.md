# Prohori AI — Operator Web Console

React 19 + TypeScript + Vite web interface for the **Prohori AI ("প্রহরী")** SOC Analyst platform.

## Design & Architecture
- **Strict 90/10 Palette**: Navy (`#14213D`), Cream (`#F4EDE0`), and Coral (`#FF6258`) enforced via CSS tokens (`src/index.css`) and `scripts/check_palette.py`.
- **Session Cookie Authentication**: Uses `credentials: "include"` with an `HttpOnly` signed session cookie (`POST /auth/login`) and never embeds API keys in the browser bundle.
- **Explicit Demo / Offline Labelling**: Clearly labels static cloud previews (`STATIC DEMO PREVIEW`), backend disconnects (`DEMO DATA`), and sample events (`DEMO SAMPLE`).
- **Bilingual Parity**: Full English (`en`) and Bangla (`বাংলা` / `bn`) UI toggle persisted in `localStorage` and synced with `<html lang>`.

## Scripts

```bash
npm install      # Install dependencies cleanly
npm run dev      # Start Vite dev server (127.0.0.1:3000 by default)
npm run lint     # Run oxlint static analysis
npm test         # Run Vitest + Testing Library smoke tests
npm run build    # Type-check with tsc -b and build production bundle into dist/
```
