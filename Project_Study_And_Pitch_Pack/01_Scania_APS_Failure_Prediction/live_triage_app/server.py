"""Live Scania APS Fleet Triage prototype server using SQLite and the exported Random Forest pipeline."""

from __future__ import annotations

import argparse
import html
import io
import json
import sqlite3
import sys
import threading
import time
import uuid
from datetime import UTC, datetime
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import joblib
import numpy as np
import pandas as pd

APP_DIR = Path(__file__).resolve().parent
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))

STATIC_DIR = APP_DIR / "static"
MODEL_DIR = APP_DIR / "model"
DB_PATH = APP_DIR / "scania_triage.db"
MAX_BODY_BYTES = 5 * 1024 * 1024
MAX_BATCH_ROWS = 250


def ensure_artifacts() -> tuple[Any, dict[str, Any], dict[str, dict[str, Any]]]:
    """Load the trained joblib pipeline, metadata, and preset fleet trucks (training if absent)."""
    bundle_path = MODEL_DIR / "rf_scania_pipeline.joblib"
    meta_path = MODEL_DIR / "model_metadata.json"
    fleet_path = MODEL_DIR / "demo_fleet.json"

    if not (bundle_path.exists() and meta_path.exists() and fleet_path.exists()):
        import train_and_export

        train_and_export.main()

    pipeline = joblib.load(bundle_path)
    metadata = json.loads(meta_path.read_text(encoding="utf-8"))
    fleet_list = json.loads(fleet_path.read_text(encoding="utf-8"))
    fleet_by_id = {row["truck_id"]: row for row in fleet_list}
    return pipeline, metadata, fleet_by_id


class TriageService:
    """Thread-safe prediction + SQLite ledger service for the Scania workshop console."""

    def __init__(self) -> None:
        self.pipeline, self.metadata, self.fleet_by_id = ensure_artifacts()
        self.feature_cols: list[str] = self.metadata["feature_columns"]
        self.top_sensors: list[str] = [item["sensor"] for item in self.metadata["top_features"][:8]]
        self.train_medians: dict[str, float] = self.metadata["train_medians"]
        self.default_threshold: float = float(self.metadata["calibrated_threshold"])
        self.db_lock = threading.Lock()
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(DB_PATH, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self) -> None:
        with self.db_lock, self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS triage_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    batch_id TEXT NOT NULL,
                    truck_id TEXT NOT NULL,
                    failure_prob REAL NOT NULL,
                    threshold_used REAL NOT NULL,
                    recommended_action TEXT NOT NULL,
                    operator_decision TEXT NOT NULL,
                    estimated_savings REAL NOT NULL,
                    fp_cost INTEGER NOT NULL,
                    fn_cost INTEGER NOT NULL,
                    top_driver_summary TEXT NOT NULL,
                    actual_label TEXT,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
                """
            )
            conn.commit()

    def get_kpis(self) -> dict[str, Any]:
        with self.db_lock, self._connect() as conn:
            row = conn.execute(
                """
                SELECT
                    COUNT(*) AS total_scored,
                    SUM(CASE WHEN recommended_action = 'INSPECT APS' THEN 1 ELSE 0 END) AS flagged_count,
                    SUM(CASE WHEN operator_decision != 'PENDING' THEN 1 ELSE 0 END) AS decisions_logged,
                    COALESCE(SUM(estimated_savings), 0.0) AS projected_savings
                FROM triage_logs
                """
            ).fetchone()
        return {
            "total_scored": int(row["total_scored"] or 0),
            "flagged_count": int(row["flagged_count"] or 0),
            "decisions_logged": int(row["decisions_logged"] or 0),
            "projected_savings": round(float(row["projected_savings"] or 0.0), 1),
        }

    def get_ledger(self, limit: int = 40) -> list[dict[str, Any]]:
        with self.db_lock, self._connect() as conn:
            rows = conn.execute(
                """
                SELECT id, batch_id, truck_id, failure_prob, threshold_used,
                       recommended_action, operator_decision, estimated_savings,
                       fp_cost, fn_cost, top_driver_summary, actual_label, created_at, updated_at
                FROM triage_logs
                ORDER BY id DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()
        return [dict(r) for r in rows]

    def reset_ledger(self) -> dict[str, Any]:
        with self.db_lock, self._connect() as conn:
            conn.execute("DELETE FROM triage_logs")
            conn.commit()
        return {"cleared": True, "kpis": self.get_kpis(), "ledger": []}

    def _summarize_drivers(self, row_series: pd.Series) -> list[dict[str, Any]]:
        drivers: list[dict[str, Any]] = []
        for sensor in self.top_sensors[:6]:
            raw_val = row_series.get(sensor)
            median_val = float(self.train_medians.get(sensor) or 0.0)
            if pd.isna(raw_val):
                drivers.append({
                    "sensor": sensor,
                    "value": None,
                    "baseline_median": median_val,
                    "ratio_text": "Missing (median-imputed)",
                })
            else:
                val = float(raw_val)
                if median_val > 0:
                    ratio = val / median_val
                    ratio_text = f"{ratio:.1f}x train median"
                else:
                    ratio_text = "Above zero baseline" if val > 0 else "At baseline"
                drivers.append({
                    "sensor": sensor,
                    "value": round(val, 2),
                    "baseline_median": median_val,
                    "ratio_text": ratio_text,
                })
        return drivers

    def _score_dataframe(
        self,
        df: pd.DataFrame,
        truck_ids: list[str],
        actual_labels: list[str | None],
        threshold: float,
        fp_cost: int,
        fn_cost: int,
    ) -> dict[str, Any]:
        t_start = time.perf_counter()
        aligned = df.reindex(columns=self.feature_cols)
        probs = self.pipeline.predict_proba(aligned)[:, 1]
        latency_ms = round((time.perf_counter() - t_start) * 1000.0, 2)

        batch_id = f"BATCH-{uuid.uuid4().hex[:6].upper()}"
        now_iso = datetime.now(UTC).isoformat()
        results: list[dict[str, Any]] = []

        with self.db_lock, self._connect() as conn:
            for idx, prob_raw in enumerate(probs):
                prob = float(prob_raw)
                action = "INSPECT APS" if prob >= threshold else "IGNORE / NORMAL SERVICE"
                expected_no_screen_cost = prob * fn_cost
                expected_screen_cost = float(fp_cost) if action == "INSPECT APS" else prob * fn_cost
                est_savings = round(max(0.0, expected_no_screen_cost - expected_screen_cost), 1)
                drivers = self._summarize_drivers(aligned.iloc[idx])
                driver_str = "; ".join(
                    f"{d['sensor']}={'na' if d['value'] is None else d['value']} ({d['ratio_text']})"
                    for d in drivers[:3]
                )
                cur = conn.execute(
                    """
                    INSERT INTO triage_logs (
                        batch_id, truck_id, failure_prob, threshold_used, recommended_action,
                        operator_decision, estimated_savings, fp_cost, fn_cost,
                        top_driver_summary, actual_label, created_at, updated_at
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        batch_id,
                        truck_ids[idx],
                        round(prob, 4),
                        round(threshold, 4),
                        action,
                        "PENDING",
                        est_savings,
                        fp_cost,
                        fn_cost,
                        driver_str,
                        actual_labels[idx],
                        now_iso,
                        now_iso,
                    ),
                )
                results.append({
                    "log_id": int(cur.lastrowid or 0),
                    "batch_id": batch_id,
                    "truck_id": truck_ids[idx],
                    "failure_prob": round(prob, 4),
                    "risk_pct": round(prob * 100.0, 2),
                    "threshold_pct": round(threshold * 100.0, 2),
                    "recommended_action": action,
                    "operator_decision": "PENDING",
                    "estimated_savings": est_savings,
                    "actual_label": actual_labels[idx],
                    "drivers": drivers,
                })
            conn.commit()

        results.sort(key=lambda r: r["failure_prob"], reverse=True)
        return {
            "batch_id": batch_id,
            "latency_ms": latency_ms,
            "count": len(results),
            "results": results,
            "kpis": self.get_kpis(),
            "ledger": self.get_ledger(),
        }

    def predict_preset(self, truck_id: str, threshold: float, fp_cost: int, fn_cost: int) -> dict[str, Any]:
        if truck_id not in self.fleet_by_id:
            raise KeyError(f"Unknown preset truck_id: {truck_id}")
        item = self.fleet_by_id[truck_id]
        row_df = pd.DataFrame([{k: (np.nan if v is None else v) for k, v in item["features"].items()}])
        return self._score_dataframe(
            row_df,
            [truck_id],
            [item["actual_label"]],
            threshold=threshold,
            fp_cost=fp_cost,
            fn_cost=fn_cost,
        )

    def predict_preset_batch(self, threshold: float, fp_cost: int, fn_cost: int) -> dict[str, Any]:
        items = list(self.fleet_by_id.values())
        rows = [{k: (np.nan if v is None else v) for k, v in item["features"].items()} for item in items]
        return self._score_dataframe(
            pd.DataFrame(rows),
            [item["truck_id"] for item in items],
            [item["actual_label"] for item in items],
            threshold=threshold,
            fp_cost=fp_cost,
            fn_cost=fn_cost,
        )

    def predict_manual(self, overrides: dict[str, Any], truck_id: str, threshold: float, fp_cost: int, fn_cost: int) -> dict[str, Any]:
        row: dict[str, float] = {
            c: float(self.train_medians[c] if self.train_medians[c] is not None else 0.0)
            for c in self.feature_cols
        }
        for key, raw_val in overrides.items():
            if key in row and raw_val not in ("", None):
                row[key] = float(raw_val)
        safe_id = (truck_id or "MANUAL-SIM").strip()[:32]
        return self._score_dataframe(
            pd.DataFrame([row]),
            [safe_id],
            ["Manual Top-Sensor Simulation (remaining channels at training median)"],
            threshold=threshold,
            fp_cost=fp_cost,
            fn_cost=fn_cost,
        )

    def predict_csv(self, csv_text: str, threshold: float, fp_cost: int, fn_cost: int) -> dict[str, Any]:
        lines = csv_text.splitlines()
        if not lines:
            raise ValueError("Uploaded CSV content is empty.")

        start_idx = 0
        for idx, line in enumerate(lines[:50]):
            clean = line.lstrip().lstrip("\ufeff")
            if clean.startswith("class,") or clean.startswith('"class",') or clean.startswith("aa_000,"):
                start_idx = idx
                break

        cleaned_csv = "\n".join(lines[start_idx:])
        df = pd.read_csv(io.StringIO(cleaned_csv), na_values="na", low_memory=False)
        if df.empty:
            raise ValueError("No data rows parsed from uploaded CSV.")
        if len(df) > MAX_BATCH_ROWS:
            df = df.head(MAX_BATCH_ROWS).copy()

        actual_labels: list[str | None] = []
        if "class" in df.columns:
            for val in df["class"]:
                if str(val).strip() == "pos" or val == 1:
                    actual_labels.append("APS Failure")
                elif str(val).strip() == "neg" or val == 0:
                    actual_labels.append("Healthy")
                else:
                    actual_labels.append(None)
        else:
            actual_labels = [None] * len(df)

        missing_required = [c for c in self.feature_cols if c not in df.columns]
        if len(missing_required) > len(self.feature_cols) // 2:
            raise ValueError(
                f"CSV schema mismatch: missing {len(missing_required)} of {len(self.feature_cols)} expected Scania sensors."
            )

        for col in self.feature_cols:
            if col in df.columns:
                df[col] = pd.to_numeric(df[col], errors="coerce")

        truck_ids = [f"CSV-ROW-{i + 1:03d}" for i in range(len(df))]
        return self._score_dataframe(
            df,
            truck_ids,
            actual_labels,
            threshold=threshold,
            fp_cost=fp_cost,
            fn_cost=fn_cost,
        )

    def update_decision(self, log_id: int, decision: str) -> dict[str, Any]:
        allowed = {"APPROVED_INSPECTION", "CLEARED_SERVICE"}
        if decision not in allowed:
            raise ValueError(f"Unsupported decision '{decision}'. Allowed: {sorted(allowed)}")
        now_iso = datetime.now(UTC).isoformat()
        with self.db_lock, self._connect() as conn:
            cur = conn.execute(
                "UPDATE triage_logs SET operator_decision = ?, updated_at = ? WHERE id = ?",
                (decision, now_iso, log_id),
            )
            conn.commit()
            if cur.rowcount == 0:
                raise KeyError(f"Triage log #{log_id} not found.")
        return {"updated": True, "log_id": log_id, "decision": decision, "kpis": self.get_kpis(), "ledger": self.get_ledger()}


def make_handler(service: TriageService):
    """Create HTTP request handler bound to a single initialized TriageService."""

    class ScaniaRequestHandler(BaseHTTPRequestHandler):
        server_version = "ScaniaWorkshopTriage/1.0"

        def log_message(self, format: str, *args: Any) -> None:
            return

        def _send_security_headers(self) -> None:
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("X-Frame-Options", "DENY")
            self.send_header(
                "Content-Security-Policy",
                "default-src 'self'; style-src 'self'; script-src 'self'; img-src 'self' data:;",
            )

        def _send_json(self, payload: dict[str, Any], status: int = HTTPStatus.OK) -> None:
            body = json.dumps(payload).encode("utf-8")
            self.send_response(status)
            self._send_security_headers()
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def _send_file(self, path: Path, content_type: str) -> None:
            if not path.exists():
                self._send_json({"error": "File not found"}, status=HTTPStatus.NOT_FOUND)
                return
            data = path.read_bytes()
            self.send_response(HTTPStatus.OK)
            self._send_security_headers()
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def _read_json(self) -> dict[str, Any]:
            length_raw = self.headers.get("Content-Length", "0")
            try:
                length = int(length_raw)
            except ValueError as exc:
                raise ValueError("Invalid Content-Length header") from exc
            if length < 0 or length > MAX_BODY_BYTES:
                raise ValueError(f"Payload exceeds maximum allowed size ({MAX_BODY_BYTES} bytes).")
            raw = self.rfile.read(length) if length > 0 else b"{}"
            try:
                parsed = json.loads(raw.decode("utf-8"))
            except json.JSONDecodeError as exc:
                raise ValueError("Invalid JSON body") from exc
            if not isinstance(parsed, dict):
                raise ValueError("JSON payload must be an object")
            return parsed

        def do_GET(self) -> None:
            path = urlparse(self.path).path
            if path == "/" or path == "/index.html":
                self._send_file(STATIC_DIR / "index.html", "text/html; charset=utf-8")
                return
            if path == "/styles.css":
                self._send_file(STATIC_DIR / "styles.css", "text/css; charset=utf-8")
                return
            if path == "/app.js":
                self._send_file(STATIC_DIR / "app.js", "application/javascript; charset=utf-8")
                return
            if path == "/favicon.ico":
                self.send_response(HTTPStatus.NO_CONTENT)
                self._send_security_headers()
                self.end_headers()
                return
            if path == "/healthz":
                self._send_json({
                    "status": "ok",
                    "model": service.metadata["model_name"],
                    "calibrated_threshold": service.default_threshold,
                    "db_kpis": service.get_kpis(),
                })
                return
            if path == "/api/overview":
                presets = [
                    {
                        "truck_id": item["truck_id"],
                        "test_row_id": item["test_row_id"],
                        "actual_label": item["actual_label"],
                        "missing_sensors": item["missing_sensors"],
                        "verified_prob": item["verified_prob"],
                        "top_sensor_snapshot": item["top_sensor_snapshot"],
                    }
                    for item in service.fleet_by_id.values()
                ]
                self._send_json({
                    "metadata": {
                        k: v
                        for k, v in service.metadata.items()
                        if k not in ("feature_columns", "surviving_features", "train_medians")
                    },
                    "top_sensor_baselines": [
                        {
                            "sensor": s,
                            "median": service.train_medians[s],
                            "importance": next(
                                (it["importance"] for it in service.metadata["top_features"] if it["sensor"] == s),
                                0.0,
                            ),
                        }
                        for s in service.top_sensors
                    ],
                    "presets": presets,
                    "kpis": service.get_kpis(),
                    "ledger": service.get_ledger(),
                })
                return
            if path == "/api/ledger":
                self._send_json({"kpis": service.get_kpis(), "ledger": service.get_ledger()})
                return
            self._send_json({"error": f"Unknown endpoint: {html.escape(path)}"}, status=HTTPStatus.NOT_FOUND)

        def do_POST(self) -> None:
            path = urlparse(self.path).path
            try:
                body = self._read_json()
                threshold = float(body.get("threshold", service.default_threshold))
                threshold = min(0.99, max(0.01, threshold))
                fp_cost = max(1, int(body.get("fp_cost", 10)))
                fn_cost = max(1, int(body.get("fn_cost", 500)))

                if path == "/api/predict/preset":
                    truck_id = str(body.get("truck_id", ""))
                    res = service.predict_preset(truck_id, threshold, fp_cost, fn_cost)
                    self._send_json(res, status=HTTPStatus.OK)
                    return

                if path == "/api/predict/preset_batch":
                    res = service.predict_preset_batch(threshold, fp_cost, fn_cost)
                    self._send_json(res, status=HTTPStatus.OK)
                    return

                if path == "/api/predict/manual":
                    overrides = body.get("sensors", {})
                    if not isinstance(overrides, dict):
                        raise ValueError("'sensors' must be an object mapping sensor names to numbers.")
                    res = service.predict_manual(
                        overrides,
                        str(body.get("truck_id", "MANUAL-TRK")),
                        threshold,
                        fp_cost,
                        fn_cost,
                    )
                    self._send_json(res, status=HTTPStatus.OK)
                    return

                if path == "/api/predict/csv":
                    csv_text = str(body.get("csv_text", ""))
                    res = service.predict_csv(csv_text, threshold, fp_cost, fn_cost)
                    self._send_json(res, status=HTTPStatus.OK)
                    return

                if path == "/api/decisions":
                    log_id = int(body.get("log_id", 0))
                    decision = str(body.get("decision", ""))
                    res = service.update_decision(log_id, decision)
                    self._send_json(res, status=HTTPStatus.OK)
                    return

                if path == "/api/ledger/reset":
                    res = service.reset_ledger()
                    self._send_json(res, status=HTTPStatus.OK)
                    return

                self._send_json({"error": f"Unknown endpoint: {html.escape(path)}"}, status=HTTPStatus.NOT_FOUND)
            except KeyError as exc:
                self._send_json({"error": str(exc)}, status=HTTPStatus.NOT_FOUND)
            except ValueError as exc:
                self._send_json({"error": str(exc)}, status=HTTPStatus.BAD_REQUEST)
            except Exception as exc:  # pragma: no cover - defensive runtime boundary
                self._send_json({"error": f"Server error: {type(exc).__name__}: {exc}"}, status=HTTPStatus.INTERNAL_SERVER_ERROR)

    return ScaniaRequestHandler


def main() -> None:
    """Start the local Scania APS Workshop Triage web server."""
    parser = argparse.ArgumentParser(description="Scania APS Live Workshop Triage Server")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8090)
    args = parser.parse_args()

    service = TriageService()
    server = ThreadingHTTPServer((args.host, args.port), make_handler(service))
    print(f"Scania Workshop Triage UI running at http://{args.host}:{args.port} (t={service.default_threshold})")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
