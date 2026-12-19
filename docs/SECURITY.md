# Prohori AI — Security Architecture & Defensive Scope

**Strict Lab-Scoped Operations & Responsible AI Governance**

Prohori AI is engineered strictly for **defensive security monitoring** inside an organization's or university lab's own network boundary. It adheres strictly to ethical guidelines, input sanitization, network isolation, and responsible AI governance.

---

## 1. Non-Negotiable Defensive Guardrails

### A. Strict Target Allowlist Boundary & SSRF/CRLF Guard
- The **Asset Discovery Sensor** (`sensors/discovery/`) CANNOT scan any host or subnet not explicitly present on the configured **`DISCOVERY_ALLOWLIST`** (defaults to **loopback only**: `127.0.0.1`, `localhost`, `::1`; private LAN CIDRs require explicit env opt-in).
- **Enforcement in Code (`sensors/discovery/guard.py` & `sensors/discovery/scanner.py`):**
  - Evaluates all targets against allowlisted hostnames and IPv4/IPv6 CIDR masks, unwrapping IPv4-mapped IPv6 addresses (`::ffff:...`).
  - Unconditionally blocks cloud metadata endpoints (`169.254.169.254`, `metadata.google.internal`, `metadata.goog`, `metadata`, `fd00:ec2::254`) and link-local ranges (`169.254.0.0/16`, `fe80::/10`), including DNS-resolved target checks to stop DNS rebinding or RFC-1918/IPv6-mapped SSRF bypasses.
  - Enforces `SAFE_HOST_PATTERN` (`^[A-Za-z0-9._:\[\]-]+$`, max length `255`) before opening TCP connections or constructing `HEAD` probes to prevent CRLF / header injection.
  - Any request targeting an off-list host or blocked metadata destination (e.g., `8.8.8.8` or external domains) is **immediately rejected with HTTP `403` Forbidden** and logged as a security boundary violation.
  - Verified by `sensors/discovery/tests/test_discovery.py` and `api/tests/test_hardening_and_e2e.py`.

### B. Honeypot Deception Sensor Isolation
- The **Deception Sensor** (`sensors/deception/`) is a **completely simulated decoy surface**:
  - Contains NO shell execution capabilities (zero `subprocess`, `os.system`, or `exec`).
  - Does NOT have access to host storage or arbitrary backend networks.
  - Does NOT authenticate against real identity providers.
  - Uses trusted-proxy-safe `extract_client_ip()` (`sensors/ip_utils.py`) and bounded `InteractionTracker` state, returning static synthetic HTTP `401`/`404` responses.

### C. Rate Limiter Abuse Guard Defense-in-Depth
- The **API Abuse Guard** (`sensors/ratelimiter/`) protects upstream services against volumetric flooding, brute-force attacks, and resource exhaustion:
  - Evaluates traffic using a sliding-window algorithm (`SlidingWindowRateLimiter`), escalating progressively from `normal` -> `warn` -> `temp_block` (`30s`) -> `extended_block` (`180s`) returning **HTTP `429`**, while operator-denylisted IPs return **HTTP `403`**.
  - Supports CIDR owner anti-lockout (`ADMIN_ALLOWLIST_IPS`), shared NAT headroom (`SHARED_NAT_IPS`, default `3x` multiplier), TTL-based denylist auto-expiry (`ttl_seconds`), and bounded tracked-IP eviction (`max_tracked_ips=10000`).

---

## 2. Human-in-the-Loop (HITL) Defense Controls & Enforcement Reality

Under NO circumstances does Prohori AI execute destructive counter-attacks or autonomous network changes:
1. Countermeasure recommendations (e.g., `FIREWALL_BLOCK_IP`, `ROTATE_DECEPTION_DECOY`, `THROTTLE_RATE_LIMIT`) require explicit operator confirmation (`human_approved=False` until reviewed).
2. Enforcement occurs ONLY when an authorized human operator submits **"Approve Defense"** (`POST /audit/approve`).
3. Every approval and unblock action (`COUNTERMEASURE_APPROVED`, `DENYLIST_UNBLOCKED`) is committed atomically to the append-only `audit_logs` table alongside operator identity and timestamp.
4. **Enforcement Scope (`api/app/routes/sovereignty.py`, `api/app/main.py`):**
   - **Live + Persistent API Edge Enforcement:** Approving an IP block persists a `BlockedIPRecord` in SQLite/PostgreSQL (restored automatically on server restart via `_restore_persisted_denylist()`), adds the IP to `default_limiter.add_to_denylist` (blocking subsequent requests with **HTTP `403`** until optional `ttl_seconds` expiry or explicit `DELETE /ratelimiter/denylist/{ip}` removal), and transitions matching `ACTIVE` incidents for that IP to `CONTAINED`.
   - **Owner Anti-Lockout Guard:** Refuses (**HTTP `400`**) to block any IP/CIDR in `ADMIN_ALLOWLIST_IPS` or the caller's own resolved IP (`ALLOW_SELF_BLOCK=false` by default).
   - **Simulated Perimeter Firewall Enforcement:** Host OS firewall commands (`iptables`/`nftables`/UFW/Cisco ACL) remain copy-ready payloads (`enforcement_policy: "PERIMETER_FIREWALL_DROP"`) for operator/SIEM execution rather than directly mutating host kernel routing tables. Unparseable IP targets for IP-targeted actions are rejected with **HTTP `422`**.

---

## 3. Data Sovereignty & Telemetry Handling

- **Sovereign Offline Mode (Default / Local Ollama):**
  - Default mode enforces `SOVEREIGNTY_STATE["local_mode"] = True` and **`cloud_egress_blocked = True`**.
  - Defaults to deterministic local RAG (`LOCAL_LLM_BACKEND=offline`), or uses a local `OllamaProvider` when `LOCAL_LLM_BACKEND=ollama` is configured (protected by a `1s` connect timeout and `30s` circuit breaker on unreachable hosts).
  - `GeminiProvider` and `GroqProvider` explicitly verify `cloud_egress_blocked` before making any outbound request, raising `PermissionError` if cloud egress is blocked. Toggling via `POST /sovereignty/toggle` hot-reloads live agent providers via `refresh_provider()`.
- **Cloud LLM Mode (Optional Gemini / Groq):**
  - When cloud mode is explicitly toggled ON and API keys are supplied, only scrubbed event payloads/prompts leave the host over HTTPS.
- **PII & Secret Redaction (`analyst/redaction.py`):**
  - Enforced across ingestion (`POST /events`), rate-limit block callbacks (`on_rate_limit_block`), and analyst Q&A (`sanitize_for_analyst()` in `analyst/ask.py`) prior to DB persistence or LLM invocation.
  - Scrubs sensitive dictionary keys (`password`, `secret`, `api_key`, `token`, `authorization`, etc.), JWTs, `Bearer` tokens, `key=value` credential assignments (`API_KEY_REGEX`), platform/vendor keys (`GENERIC_SECRET_REGEX`: GitHub `ghp_`/`github_pat_`, AWS `AKIA`, Anthropic `sk-ant-`, OpenAI `sk-`, Groq `gsk_`, Gemini `AIza`), and email addresses. Non-secret honeypot password metadata keys (`password_length`, `password_classes`, `password_is_common`, `password_fingerprint`) are allowlisted for triage without storing plaintext passwords.

---

## 4. API Authentication, Proxy Anti-Spoofing & HTTP Hardening

### A. Fail-Closed API Key & Session Cookie Authentication (`api/app/auth.py` & `sensors/discovery/main.py`)
Prohori enforces **fail-closed authentication** via `PROHORI_API_KEY` (constant-time `secrets.compare_digest`) and HMAC-SHA256 signed `HttpOnly` session cookies (`prohori_session`):

- **Public Endpoints:** Only `/` and `/healthz` (plus `/auth/login`, `/auth/logout`, `/auth/session`).
- **Protected HTTP & WebSocket Endpoints (all require auth):**
  - `GET /events`, `GET /events/{id}`, `POST /events`
  - `GET /devices`, `POST /devices/scan`, `POST /devices/register`
  - `POST /analyst/triage/{event_id}`, `POST /analyst/ask`, `POST /analyst/ask/stream`, `GET /analyst/incidents`, `PATCH /analyst/incidents/{incident_id}/status`, `GET /analyst/knowledge/{doc_id}`
  - `GET /audit`, `GET /audit/verify`, `GET /audit/handover`, `POST /audit/approve`
  - `GET /ratelimiter/denylist`, `DELETE /ratelimiter/denylist/{ip}`
  - `GET /sovereignty/status`, `POST /sovereignty/toggle`, `POST /demo/reset`
  - `WS /stream` (validated via `X-API-Key`, session cookie, `Sec-WebSocket-Protocol`, or `?api_key=` / `?token=`; closes with code `1008` on failure)
  - `POST /scan` and `GET /allowlist` on `sensors/discovery/`
- **Key provisioning:** Launchers generate `.env` with a random `PROHORI_API_KEY` on first run (and replace any `CHANGE_ME...` placeholder unless `DEMO_MODE=true`). **Never copy `.env.example` to `.env`** — its `CHANGE_ME...` placeholders are public. Operators sign in by pasting the key from `.env` into **Operator Sign-In** (exchanged for the session cookie). Services bind `127.0.0.1` by default; LAN bind (`-Lan` / `--lan`) is opt-in for trusted networks only.
- **Behavior & Default State:**
  - **If `PROHORI_API_KEY` is UNSET and `DEMO_MODE` is not `true`:** Event API and Discovery Sensor **refuse to start** (fail-closed).
  - **If `DEMO_MODE=true` is explicitly set:** Unauthenticated local demo access is allowed with a loud startup warning and visible UI banner.
  - **Operator Anti-Lockout:** Verified `X-API-Key`/cookie sessions, `/auth/session`, and `/auth/logout` are exempt from the API edge rate limiter so polling during an incident cannot lock out the legitimate operator.

### B. Trusted-Proxy Anti-Spoofing (`sensors/ip_utils.py`)
- `TRUSTED_PROXY_IPS` is empty and `ALLOW_CLIENT_IP_HEADER=false` by default, so untrusted peers cannot spoof `X-Forwarded-For` or `X-Client-IP`.
- When direct peer IPs match `TRUSTED_PROXY_IPS`, `extract_client_ip()` walks `X-Forwarded-For` **right-to-left**, returning the rightmost valid non-trusted client IP.

### C. Transport Headers, CORS & Safe Error Responses (`api/app/main.py`)
- Defaults to `DEBUG=False` and localhost-scoped `CORS_ORIGINS` (`http://localhost:3000`, `http://127.0.0.1:3000`); never pairs wildcard `["*"]` origins with `allow_credentials=True`.
- `SecurityHeadersMiddleware` injects `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `X-XSS-Protection: 1; mode=block`, `Referrer-Policy: strict-origin-when-cross-origin`, `Permissions-Policy`, route-scoped `Content-Security-Policy` headers, and conditional `Strict-Transport-Security` over trusted HTTPS.
- `api/app/routes/docs.py` HTML-escapes rendered documentation (`html.escape`), and the global exception handler returns sanitized `INTERNAL_SERVER_ERROR` JSON without stack-trace leaks.

---

## 5. Threat Modeling & Residual Risk Disclosures

- **Prompt Injection:** Secrets and personal data are redacted before prompting and returned MITRE/CVE identifiers are validated against local knowledge docs; however, prompt injection cannot be 100% eliminated for arbitrary adversarial free-text logs.
- **Audit Log Integrity:** Audit records live in an append-only `audit_logs` relational table with **SHA-256 hash chaining** across ordered rows (`prev_hash` → `entry_hash`), verifiable via `GET /audit/verify`. External WORM storage/anchoring remains a future production enhancement.
- **OS-Level Firewall Execution:** Host `iptables`/`nftables` enforcement requires explicit external agent/webhook wiring outside the Python API process.

---

## 6. Dependency Vulnerability Audit & Verification (Nov 27, 2026)

All project dependency manifests were re-audited live on **Nov 27, 2026**:

- **Backend Python (`pip-audit -r requirements.txt`):**
  - Result: **`No known vulnerabilities found`** (`0` vulnerabilities; `pip check`: no broken requirements).
- **Scania APS Subproject (`pip-audit -r scania_aps_failure_prediction/requirements.txt`):**
  - Result: **`No known vulnerabilities found`** (`0` vulnerabilities across core data/ML dependencies).
- **Frontend Node.js / React (`npm --prefix web audit --json`):**
  - Result: **`0` vulnerabilities found** (`info: 0`, `low: 0`, `moderate: 0`, `high: 0`, `critical: 0` across all `98` dependencies: `7` prod, `92` dev, `73` optional).
  - *(Resolution note: The earlier Nov 18, 2026 dev-only `picomatch` advisory under `vite` is now resolved in the current dependency tree.)*
