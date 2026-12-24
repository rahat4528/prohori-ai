#!/usr/bin/env bash
# Prohori AI - Cross-Platform Linux / macOS Stack Launcher
# Usage:
#   ./start.sh         Start all 5 services bound to 127.0.0.1 (tracks PIDs in .prohori.pids)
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

kill_tree() {
  local pid="$1"
  local child=""
  if command -v pgrep >/dev/null 2>&1; then
    while read -r child; do
      [[ -n "$child" ]] && kill_tree "$child"
    done < <(pgrep -P "$pid" 2>/dev/null || true)
  elif command -v ps >/dev/null 2>&1; then
    while read -r child; do
      [[ -n "$child" ]] && kill_tree "$child"
    done < <(ps -eo pid=,ppid= 2>/dev/null | awk -v p="$pid" '$2==p {print $1}')
  fi
  if kill -0 "$pid" 2>/dev/null; then
    kill -TERM "$pid" 2>/dev/null || true
    for _ in 1 2 3 4 5 6 7 8 9 10; do
      kill -0 "$pid" 2>/dev/null || break
      sleep 0.2
    done
    if kill -0 "$pid" 2>/dev/null; then
      kill -KILL "$pid" 2>/dev/null || true
    fi
  fi
}

stop_tracked() {
  if [[ -f "$PID_FILE" ]]; then
    while read -r pid; do
      if [[ -n "$pid" ]]; then
        kill_tree "$pid"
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

# 1. Verify Python 3.11-3.13 & Node.js >= 20.19
PYTHON_BIN=""
for candidate in python3.13 python3.12 python3.11 python3; do
  if command -v "$candidate" >/dev/null 2>&1; then
    if "$candidate" -c 'import sys; assert (3, 11) <= sys.version_info[:2] <= (3, 13)' 2>/dev/null; then
      PYTHON_BIN="$candidate"
      break
    fi
  fi
done
if [[ -z "$PYTHON_BIN" ]]; then
  echo "[ERROR] Python 3.11-3.13 is required (Python 3.10 or older and 3.14+ are unsupported)." >&2
  exit 1
fi

if ! command -v node >/dev/null 2>&1 || ! command -v npm >/dev/null 2>&1; then
  echo "[ERROR] Node.js 22 LTS (>=22.12) or ^20.19 and npm are required." >&2
  exit 1
fi
if ! node -e 'const [M,m]=process.versions.node.split(".").map(Number); if (!((M===20 && m>=19) || (M===22 && m>=12) || M>=23)) process.exit(1)'; then
  echo "[ERROR] Node.js 22 LTS (>=22.12) or ^20.19 is required for Vite 8. Found: $(node --version)" >&2
  exit 1
fi

# 2. Initialize or heal placeholder .env without weakening DEMO_MODE=true
ENV_PATH="$ROOT_DIR/.env"
"$PYTHON_BIN" - "$ROOT_DIR/.env.example" "$ENV_PATH" <<'PY'
import pathlib, re, secrets, sys

example_path, env_path = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])

def is_placeholder(val: str) -> bool:
    v = val.strip().strip('"').strip("'")
    return not v or v.upper().startswith("CHANGE_ME") or (v.startswith("<") and v.endswith(">"))

if not env_path.exists():
    api_key = secrets.token_hex(24)
    pg_pass = secrets.token_hex(16)
    txt = example_path.read_text(encoding="utf-8")
    txt = txt.replace("PROHORI_API_KEY=CHANGE_ME_GENERATE_RANDOM_KEY", f"PROHORI_API_KEY={api_key}")
    txt = txt.replace("POSTGRES_PASSWORD=CHANGE_ME_BEFORE_DOCKER_UP", f"POSTGRES_PASSWORD={pg_pass}")
    env_path.write_text(txt, encoding="utf-8")
    print(f"[+] Created .env with PROHORI_API_KEY={api_key[:4]}... (saved to .env)")
else:
    lines = env_path.read_text(encoding="utf-8").splitlines()
    demo_mode = any(re.match(r"^DEMO_MODE\s*=\s*['\"]?(1|true|yes)['\"]?$", ln.strip(), re.I) for ln in lines)
    if not demo_mode:
        changed = False
        new_key = secrets.token_hex(24)
        new_pg = secrets.token_hex(16)
        has_key = False
        out = []
        for ln in lines:
            if ln.startswith("PROHORI_API_KEY="):
                has_key = True
                val = ln.split("=", 1)[1]
                if is_placeholder(val):
                    out.append(f"PROHORI_API_KEY={new_key}")
                    changed = True
                    print(f"[+] Replaced placeholder PROHORI_API_KEY with {new_key[:4]}... (saved to .env)")
                else:
                    out.append(ln)
            elif ln.startswith("POSTGRES_PASSWORD=") and is_placeholder(ln.split("=", 1)[1]):
                out.append(f"POSTGRES_PASSWORD={new_pg}")
                changed = True
            else:
                out.append(ln)
        if not has_key:
            out.append(f"PROHORI_API_KEY={new_key}")
            changed = True
            print(f"[+] Added missing PROHORI_API_KEY={new_key[:4]}... (saved to .env)")
        if changed:
            env_path.write_text("\n".join(out) + "\n", encoding="utf-8")
PY

# 3. Ensure Python .venv & verify imports cleanly
VENV_PY="$ROOT_DIR/.venv/bin/python"
if [[ ! -x "$VENV_PY" ]]; then
  echo "[*] Creating virtual environment .venv..."
  "$PYTHON_BIN" -m venv "$ROOT_DIR/.venv"
fi

if ! "$VENV_PY" -c "import fastapi, uvicorn, sqlalchemy, aiosqlite, httpx, websockets, pydantic_settings, dotenv" 2>/dev/null; then
  echo "[*] Installing production Python dependencies..."
  "$VENV_PY" -m pip install -r "$ROOT_DIR/requirements.txt"
fi

# 4. Install frontend dependencies via lockfile when missing
if [[ ! -x "$ROOT_DIR/web/node_modules/.bin/vite" ]]; then
  echo "[*] Installing frontend dependencies..."
  (
    cd "$ROOT_DIR/web"
    if [[ -f "package-lock.json" ]]; then
      npm ci
    else
      npm install
    fi
  )
fi

stop_tracked

# 5. Pre-launch busy-port check across all 5 ports
for pinfo in "8000:Event API" "8081:Deception Honeypot" "8082:API Abuse Guard" "8083:Discovery Sensor" "3000:Web Console"; do
  port="${pinfo%%:*}"
  svc="${pinfo#*:}"
  if "$VENV_PY" -c "import socket, sys; s=socket.socket(); s.settimeout(0.4); rc=s.connect_ex(('127.0.0.1', int(sys.argv[1]))); s.close(); sys.exit(0 if rc==0 else 1)" "$port" 2>/dev/null; then
    echo "[ERROR] Port $port ($svc) is already in use. Stop the existing process or run ./start.sh --stop." >&2
    exit 1
  fi
done

export PYTHONPATH="$ROOT_DIR/api:$ROOT_DIR"

# Safely export selected .env keys (never exporting placeholders)
eval "$("$PYTHON_BIN" - "$ENV_PATH" <<'PY'
import pathlib, shlex, sys
env_path = pathlib.Path(sys.argv[1])
allowed = {
    "PROHORI_API_KEY",
    "DEMO_MODE",
    "ENABLE_LAN_SCAN",
    "PROHORI_DATA_DIR",
    "API_RATE_LIMIT_MAX_REQUESTS",
    "API_RATE_LIMIT_WINDOW_SECONDS",
}
if env_path.exists():
    for raw in env_path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        k = k.strip()
        v = v.strip().strip('"').strip("'")
        if k in allowed and v and not v.upper().startswith("CHANGE_ME"):
            print("export %s=%s" % (k, shlex.quote(v)))
PY
)"

"$VENV_PY" -m uvicorn app.main:app --host "$BIND_HOST" --port 8000 --no-proxy-headers > /tmp/prohori_api.log 2>&1 &
echo $! >> "$PID_FILE"
EVENT_API_URL="http://127.0.0.1:8000" "$VENV_PY" -m uvicorn sensors.deception.main:app --host "$BIND_HOST" --port 8081 --no-proxy-headers > /tmp/prohori_deception.log 2>&1 &
echo $! >> "$PID_FILE"
UPSTREAM_URL="http://127.0.0.1:8000" EVENT_API_URL="http://127.0.0.1:8000" "$VENV_PY" -m uvicorn sensors.ratelimiter.main:app --host "$BIND_HOST" --port 8082 --no-proxy-headers > /tmp/prohori_ratelimiter.log 2>&1 &
echo $! >> "$PID_FILE"
EVENT_API_URL="http://127.0.0.1:8000" "$VENV_PY" -m uvicorn sensors.discovery.main:app --host "$BIND_HOST" --port 8083 --no-proxy-headers > /tmp/prohori_discovery.log 2>&1 &
echo $! >> "$PID_FILE"
VITE_HOST="$BIND_HOST" bash -c 'cd "$1" && exec ./node_modules/.bin/vite' _ "$ROOT_DIR/web" > /tmp/prohori_web.log 2>&1 &
echo $! >> "$PID_FILE"

# 6. Wait for all 5 services (60s) or tear down with log tail on failure
if ! "$VENV_PY" - <<'PY'
import sys, time, urllib.request

checks = [
    ("Event API", "http://127.0.0.1:8000/healthz", "/tmp/prohori_api.log"),
    ("Deception Honeypot", "http://127.0.0.1:8081/healthz", "/tmp/prohori_deception.log"),
    ("API Abuse Guard", "http://127.0.0.1:8082/healthz", "/tmp/prohori_ratelimiter.log"),
    ("Discovery Sensor", "http://127.0.0.1:8083/healthz", "/tmp/prohori_discovery.log"),
    ("Web Console", "http://127.0.0.1:3000/", "/tmp/prohori_web.log"),
]
deadline = time.time() + 60.0
ready = {}
while time.time() < deadline and len(ready) < len(checks):
    for name, url, _ in checks:
        if name in ready:
            continue
        try:
            with urllib.request.urlopen(url, timeout=1.5) as resp:
                if resp.status == 200:
                    ready[name] = True
        except Exception:
            pass
    if len(ready) < len(checks):
        time.sleep(0.5)

if len(ready) < len(checks):
    for name, url, log_path in checks:
        if name not in ready:
            print(f"[ERROR] {name} failed readiness check ({url}). Tail of {log_path}:", file=sys.stderr)
            try:
                lines = open(log_path, encoding="utf-8", errors="replace").read().splitlines()[-20:]
                for ln in lines:
                    print("  " + ln, file=sys.stderr)
            except Exception as exc:
                print(f"  (unable to read log: {exc})", file=sys.stderr)
    sys.exit(1)
PY
then
  stop_tracked
  exit 1
fi

echo "[+] Launched and verified all 5 Prohori services bound to $BIND_HOST."
echo "    Console: http://127.0.0.1:3000 | API Docs: http://127.0.0.1:8000/docs"
echo "    Sign in: copy PROHORI_API_KEY from .env -> Operator Sign-In in the browser."
echo "    Stop cleanly with: ./start.sh --stop"
