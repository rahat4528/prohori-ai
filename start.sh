#!/usr/bin/env bash
# Prohori AI - Cross-Platform Linux / macOS Stack Launcher
# Usage:
#   ./start.sh         Start services bound to 127.0.0.1 (tracks PIDs in .prohori.pids)
#   ./start.sh --stop  Stop only services launched by this script
#   ./start.sh --lan   Bind 0.0.0.0 (trusted LAN only)

set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT_DIR"

PID_FILE="$ROOT_DIR/.prohori.pids"
BIND_HOST="127.0.0.1"
STOP_ONLY=0

for arg in "$@"; do
  case "$arg" in
    --stop) STOP_ONLY=1 ;;
    --lan) BIND_HOST="0.0.0.0" ;;
  esac
done

stop_tracked() {
  if [[ -f "$PID_FILE" ]]; then
    while read -r pid; do
      if [[ -n "$pid" ]] && kill -0 "$pid" 2>/dev/null; then
        kill "$pid" 2>/dev/null || true
      fi
    done < "$PID_FILE"
    rm -f "$PID_FILE"
    echo "[+] Stopped tracked Prohori processes."
  fi
}

if [[ "$STOP_ONLY" -eq 1 ]]; then
  stop_tracked
  exit 0
fi

command -v python3 >/dev/null 2>&1 || { echo "[ERROR] python3 3.11+ is required"; exit 1; }
command -v npm >/dev/null 2>&1 || { echo "[ERROR] Node.js / npm is required"; exit 1; }

if [[ ! -f "$ROOT_DIR/.env" ]]; then
  API_KEY="$(python3 -c 'import secrets; print(secrets.token_hex(24))')"
  PG_PASS="$(python3 -c 'import secrets; print(secrets.token_hex(16))')"
  python3 - "$ROOT_DIR/.env.example" "$ROOT_DIR/.env" "$API_KEY" "$PG_PASS" <<'PY'
import pathlib, sys
src, dst, api_key, pg_pass = sys.argv[1:]
txt = pathlib.Path(src).read_text(encoding="utf-8")
txt = txt.replace("PROHORI_API_KEY=CHANGE_ME_GENERATE_RANDOM_KEY", f"PROHORI_API_KEY={api_key}")
txt = txt.replace("POSTGRES_PASSWORD=CHANGE_ME_BEFORE_DOCKER_UP", f"POSTGRES_PASSWORD={pg_pass}")
pathlib.Path(dst).write_text(txt, encoding="utf-8")
PY
  echo "[+] Created .env with PROHORI_API_KEY=${API_KEY:0:4}… (saved to .env)"
fi

if [[ ! -x "$ROOT_DIR/.venv/bin/python" ]]; then
  echo "[*] Creating virtual environment .venv..."
  python3 -m venv "$ROOT_DIR/.venv"
fi

if [[ ! -x "$ROOT_DIR/.venv/bin/uvicorn" ]]; then
  echo "[*] Installing production Python dependencies..."
  "$ROOT_DIR/.venv/bin/python" -m pip install -r "$ROOT_DIR/requirements.txt"
fi

if [[ ! -d "$ROOT_DIR/web/node_modules/vite" ]]; then
  echo "[*] Installing frontend dependencies..."
  if [[ -f "$ROOT_DIR/web/package-lock.json" ]]; then
    npm --prefix "$ROOT_DIR/web" ci
  else
    npm --prefix "$ROOT_DIR/web" install
  fi
fi

stop_tracked
export PYTHONPATH="$ROOT_DIR/api:$ROOT_DIR"

# Export auth/scan settings from .env into child service environments safely (without executing arbitrary shell)
if [[ -f "$ROOT_DIR/.env" ]]; then
  while IFS='=' read -r k v; do
    case "$k" in
      PROHORI_API_KEY|DEMO_MODE|ENABLE_LAN_SCAN|PROHORI_DATA_DIR|API_RATE_LIMIT_MAX_REQUESTS|API_RATE_LIMIT_WINDOW_SECONDS)
        clean_v="${v%$'\r'}"
        clean_v="${clean_v#\"}"
        clean_v="${clean_v%\"}"
        clean_v="${clean_v#\'}"
        clean_v="${clean_v%\'}"
        if [[ -n "$clean_v" && "$clean_v" != "CHANGE_ME_GENERATE_RANDOM_KEY" ]]; then
          export "$k=$clean_v"
        fi
        ;;
    esac
  done < "$ROOT_DIR/.env"
fi

"$ROOT_DIR/.venv/bin/python" -m uvicorn app.main:app --host "$BIND_HOST" --port 8000 > /tmp/prohori_api.log 2>&1 &
echo $! >> "$PID_FILE"
EVENT_API_URL="http://127.0.0.1:8000" "$ROOT_DIR/.venv/bin/python" -m uvicorn sensors.deception.main:app --host "$BIND_HOST" --port 8081 > /tmp/prohori_deception.log 2>&1 &
echo $! >> "$PID_FILE"
UPSTREAM_URL="http://127.0.0.1:8000" EVENT_API_URL="http://127.0.0.1:8000" "$ROOT_DIR/.venv/bin/python" -m uvicorn sensors.ratelimiter.main:app --host "$BIND_HOST" --port 8082 > /tmp/prohori_ratelimiter.log 2>&1 &
echo $! >> "$PID_FILE"
EVENT_API_URL="http://127.0.0.1:8000" "$ROOT_DIR/.venv/bin/python" -m uvicorn sensors.discovery.main:app --host "$BIND_HOST" --port 8083 > /tmp/prohori_discovery.log 2>&1 &
echo $! >> "$PID_FILE"
VITE_HOST="$BIND_HOST" npm --prefix "$ROOT_DIR/web" run dev > /tmp/prohori_web.log 2>&1 &
echo $! >> "$PID_FILE"

echo "[+] Launched 5 Prohori services bound to $BIND_HOST."
echo "    Console: http://127.0.0.1:3000 | API Docs: http://127.0.0.1:8000/docs"
echo "    Stop cleanly with: ./start.sh --stop"
