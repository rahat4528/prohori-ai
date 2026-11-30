# 10-Minute Hackathon Judging Playbook — Scania APS Failure Prediction

**Format Covered:** 6–7 Minute Presentation + Live Demo | 3–4 Minute Tough Judge Q&A  
**Live Prototype:** [`live_triage_app/server.py`](live_triage_app/server.py) (`http://127.0.0.1:8090`)  
**Stage Backup Recording:** [`live_triage_app/backup/scania_demo_backup.webm`](live_triage_app/backup/scania_demo_backup.webm)

---

## 1. Problem Statement & Real-World Impact (Criterion 1)

- **Is this a real painful problem?** Yes — unplanned heavy-truck Air Pressure System (APS) failures disable pneumatically assisted braking and gear shifting on active highways, triggering dangerous roadside breakdowns, tow fees, cargo delays, and emergency workshop repairs.
- **Target Users:**
  1. Commercial fleet maintenance managers (`100–10,000+` trucks) scheduling preventive workshop bays.
  2. Heavy-vehicle service workshops & Scania-class diagnostic technicians triaging incoming vehicles.
- **Why Standard ML Fails & Quantified Impact:**
  - Across the official UCI Scania dataset (`60,000` training trucks, `16,000` held-out test trucks, `170` sensors), only `1.67%` (`1,000 / 60,000`) of training trucks fail.
  - Because `Total Cost = 10 × FP + 500 × FN` (`50:1` asymmetry: missed breakdown = `500` units vs. precautionary check = `10` units), a naive "predict all healthy" model hits `98.33%` training accuracy while costing **`500,000`** in training breakdowns (`187,500` on test).
  - Our cost-calibrated **Random Forest (`t = 0.135`)** catches **`355 / 375` failures (`94.67%` recall)** on the `16,000`-truck held-out test fleet at **`13,190` total cost** — a **`93.0%` cost reduction** (`174,310` units saved) over reactive maintenance and **`76.6%` (`43,180` units) cheaper** than default `t = 0.50` (`56,370` cost).

---

## 2. Working Prototype & Live Demo Plan (Criterion 2 — Heaviest Weight)

We solved the notebook-only gap by packaging the **exact verified model (`rf_scania_pipeline.joblib`, `2.54 MB`, reproduced `13,190` test cost identically)** into a live, fast-loading local web application:

- **One Rock-Solid Core Workflow (3 Clicks, `<50 ms` inference):**
  1. Launch `.\scania_aps_failure_prediction\.venv\Scripts\python.exe Project_Study_And_Pitch_Pack\01_Scania_APS_Failure_Prediction\live_triage_app\server.py` → open **`http://127.0.0.1:8090`**.
  2. Click a real held-out test truck (`TRK-10316`) → live pipeline runs all 170 raw sensors through custom missingness, variance, collinearity, and median-imputation steps in `<30 ms`, displaying **`INSPECT APS (78.19% failure risk)`** vs. healthy `TRK-08425` (**`0.00% -> NORMAL SERVICE`**). Enable **Blind Stage Demo** toggle to hide ground-truth labels during judge testing!
  3. Click **Approve APS Inspection** → commits the operator sign-off into **SQLite (`scania_triage.db`)** (`APPROVED_INSPECTION`), updating workshop KPIs and the persistent audit ledger live.
  4. Switch to **Batch CSV Upload** → click **Load Built-In 12-Truck Benchmark Batch** (or upload any `.csv`) to rank an entire morning workshop queue highest-risk first.
- **Stage Insurance Backup Video:** If the laptop/server drops on stage, play [`live_triage_app/backup/scania_demo_backup.webm`](live_triage_app/backup/scania_demo_backup.webm) directly in Edge/Chrome/VLC.

---

## 3. Innovation & Uniqueness (Criterion 3)

1. **Decision-Centric Cost Calibration vs. Naive Accuracy:** Most off-the-shelf Kaggle/academic solutions stop at `predict()` (`t = 0.50`), incurring `56,370` test cost (`112` highway breakdowns). Locking `t = 0.135` purely on the `12,000`-truck validation sweep slashes misses from `112 -> 20` (`5.3×` fewer breakdowns) with zero test-set peeking.
2. **Custom Vectorized BLAS Pipeline Inside CV Folds (`~5×` Faster):** `HighCorrelationDropper` computes exact pairwise Pearson correlation via `M.T @ M` matrix multiplication inside `scikit-learn` `Pipeline` folds, eliminating train/val/test distribution leakage and cutting runtime cleanly below 8 minutes.
3. **Interactive Operational Cost Simulator:** Workshops in Dhaka, Gothenburg, or regional depots can shift `Cost_FP` / `Cost_FN` and inspection thresholds dynamically in UI without retraining trees.

---

## 4. Technical Complexity, Architecture & Database Design (Criterion 4)

```text
[Truck Telemetry CSV / Live JSON Row (170 channels)]
                        │
                        ▼
  ┌──────────────────────────────────────────────┐
  │  Scikit-Learn Pipeline (Fit Train-Only)      │
  │  1. HighMissingDropper (>70% -> drops 7)     │
  │  2. VarianceThreshold  (<=1e-5 -> drops cd)  │
  │  3. HighCorrelationDropper (|r|>0.95 -> -21) │
  │  4. SimpleImputer (median -> 0 NaNs, 141 ch) │
  │  5. RandomForestClassifier (150 trees)       │
  └─────────────────────┬────────────────────────┘
                        │  predict_proba()[:, 1]
                        ▼
  [Threshold Gate (prob >= t=0.135) + Top Driver Ratio Computation]
                        │
                        ▼
  [SQLite Ledger: scania_triage.db -> Table: triage_logs]
```

- **SQLite Operational Schema (`triage_logs` in `scania_triage.db`):**
  - `id` (PK), `batch_id`, `truck_id`, `failure_prob`, `threshold_used`, `recommended_action` (`INSPECT APS` vs `IGNORE / NORMAL SERVICE`), `operator_decision` (`PENDING`, `APPROVED_INSPECTION`, `CLEARED_SERVICE`), `estimated_savings`, `fp_cost`, `fn_cost`, `top_driver_summary`, `actual_label`, `created_at`, `updated_at`.
- **Module-by-Module Explanation Guide (for Solo or Multi-Member Teams):**
  - *Data & Leakage Engineering (`scania_aps_failure_prediction.ipynb`, Section 5):* Auto-detecting 20-line GPL headers, converting `"na"` tokens, quarantining the 16k test split, writing `HighMissingDropper` & BLAS `HighCorrelationDropper`.
  - *Modeling & Cost Optimization (`train_and_export.py`, Sections 6–10):* `StratifiedKFold` CV (`1.667%` pos lock), `RandomizedSearchCV` (`PR-AUC = 0.8439`), validation-only threshold sweep (`5,860` val cost -> `t = 0.135`), one-time test evaluation (`13,190`).
  - *Full-Stack Serving & Persistence (`live_triage_app/server.py`, `static/*`):* Stdlib `ThreadingHTTPServer`, strict CSP static UI, responsive accessible tables, SQLite HITL sign-off ledger.

---

## 5. UI/UX & Usability Highlights (Criterion 5)

- **3-Second Workshop Clarity:** High-contrast verdict banner (`INSPECT APS` in crimson vs. `NORMAL SERVICE` in teal), progress risk bar (`0–100%`), clear threshold line (`13.5%`), and top sensor drivers expressed relative to training baseline (`e.g. 12.4x train median`) so non-data-scientist mechanics understand *why* a truck is flagged.
- **Built-In Accessibility & Zero-Bloat Layout:** Semantic HTML landmarks, keyboard focus indicators (`3px`), responsive stacked tables for mobile/tablet bays, strict Content Security Policy (zero inline JS), and `0` console/page errors verified by automated Playwright QA.

---

## 6. Feasibility, Scalability & Sustainability Model (Criterion 6)

*(Note: Infrastructure costs and pricing below are transparent architectural planning estimates, not yet live billing receipts.)*

| Fleet / Workshop Scale | Compute & Architecture Tier | Latency / Throughput | Est. Monthly Infra Cost (Planning) |
|---|---|---|---|
| **Pilot (`100` trucks / 1–2 depots)** | Single laptop / `$6–$12` VPS running Python HTTP + `joblib` (`2.5 MB`) + SQLite WAL (`scania_triage.db`) | `<25 ms`/truck (`~250` trucks in `<0.5s`) | **\$0** (existing workshop PC) or **\$12/mo** (`~1,450 BDT/mo`) |
| **Growth (`1,000` trucks / regional fleet)** | FastAPI worker (`2 vCPU / 4 GB RAM`) + Managed PostgreSQL (`triage_logs`) + nightly CSV/CAN-bus ingest | `~100–250` req/s | **\$35–\$65/mo** (`~4,200–7,800 BDT/mo`) |
| **Enterprise (`10,000+` trucks / multi-depot)** | Containerized stateless scoring replicas + message queue (Redis/Kafka telemetry) + partitioned Postgres + monthly drift retraining cron | `>2,000` trucks/min batch + streaming alerts | **\$180–\$340/mo** (`~22k–41k BDT/mo`, **< \$0.035/truck/mo**) |

- **Practical Business & Sustainability Model:**
  1. **Open-Core Benchmark & Local Workshop Tool (Free):** Research code, reproducible notebook, and single-depot SQLite tool remain free for academic/maintenance validation.
  2. **Fleet SaaS / On-Prem Connector (Target Revenue Hypothesis):** `~$3–$5/truck/month` (or flat `~$299/workshop/year` local connector) covering automated CAN-bus/OBD-II ingestion, depot-specific `(Cost_FP, Cost_FN)` calibration, and drift alerts — one prevented highway APS breakdown pays for years of licensing.

---

## 7. 10-Minute Presentation Script & Q&A Pacing (`6:30 Pitch + 3:30 Q&A`)

### Exact Timeboxed Agenda (Stop Talking at `6:30`!)

| Window | Duration | Section | Screen / Live Action | Key Talking Points |
|---|---|---|---|---|
| **0:00 – 1:00** | `60s` | **1. Hook & Problem** | Slide 2 (`50:1` Cost Chart) | 1 breakdown = `500` cost vs `10` workshop check; `98.33%` naive accuracy fails completely (`500k` train / `187.5k` test loss). |
| **1:00 – 2:10** | `70s` | **2. Leakage-Free Solution** | Slide 3 (`170 -> 141` Pipeline) | Strict test quarantine; custom BLAS pipeline filters inside CV folds; validation-only threshold shift `0.50 -> 0.135`. |
| **2:10 – 4:40** | `150s` | **3. Live Prototype Demo** | Live UI (`127.0.0.1:8090`) | Toggle **Blind Stage Demo** -> score `TRK-10316` (`INSPECT APS`) -> click **Approve APS Inspection** (show SQLite ledger) -> score healthy `TRK-08425` -> show **12-Truck Batch Sort** + **Benchmark Proof** tab. |
| **4:40 – 5:50** | `70s` | **4. Tech Stack, DB & Scaling** | Show `triage_logs` ledger + architecture slide | `RandomForest` (`2.54 MB` joblib), `<30 ms` scoring, SQLite -> Postgres `100 -> 10,000` trucks (`< $0.04/truck/mo`). |
| **5:50 – 6:30** | `40s` | **5. Limits & Close** | Slide 7 (Next Steps) | Honest boundaries (`ck_000` anonymised IDs, no timestamps/odometer drift check, optional SMOTE/XGBoost untested live), close strong and open for Q&A. |
| **6:30 – 10:00** | `210s` | **6. Confident Judge Q&A** | Stay on Console / Proof Tab | Answer concisely in 15–25s per question; cite verified numbers; frame gaps as next-phase shadow validation. |

### Word-for-Word 6.5-Minute Guided Script

- **0:00 – 1:00 (Problem):** *"Every heavy truck depends on its Air Pressure System for braking and gear shifts. If the APS fails on a highway, it risks an unplanned breakdown costing 500 business penalty units, while a quick workshop inspection costs only 10 units—a 50-to-1 asymmetry. Because only 1.67% of trucks fail, predicting 'every truck healthy' scores 98.3% accuracy while incurring 187,500 cost on the 16,000-truck test fleet."*
- **1:00 – 2:10 (Solution):** *"To solve this without data leakage, we locked the 16,000-truck test set in a vault and wrapped all four cleaning steps inside training-only scikit-learn pipelines: pruning 7 ultra-sparse sensors, constant `cd_000`, and 21 collinear channels via vectorized BLAS correlation, retaining 141 features. Tuning exclusively on the 12,000-truck validation split selected Random Forest (`0.8439` PR-AUC) at an inspection threshold of `13.5%` instead of `50%`."*
- **2:10 – 4:40 (Live Demo):** *"Let's switch to our live workshop console running the exported 2.5-megabyte Random Forest pipeline over SQLite. I'll turn on Blind Stage Demo mode so labels aren't visible in advance. First, we pull incoming truck `TRK-10316` from our held-out fleet: in milliseconds, the model flags `78.19%` risk—triggering **`INSPECT APS`** and highlighting abnormal signals on sensors `ck_000` and `aq_000` vs. training medians. As the workshop supervisor, I click **Approve APS Inspection**, committing Log #1 atomically to SQLite. Next, truck `TRK-08425` scores `0.00%`—we clear it for normal service so bays aren't wasted. Finally, under **Batch CSV Upload**, scoring 12 trucks sorts the critical inspections right to the top."*
- **4:40 – 5:50 (Tech, Test Proof & Scaling):** *"When unsealed once against all 16,000 held-out test trucks, our `t = 0.135` Random Forest caught 355 of 375 failures (`94.67%` recall) at `13,190` cost—saving `93.0%` over reactive maintenance and `76.6%` over scikit-learn's default `0.50` cutoff. Because the entire pipeline is a compact `2.54 MB` CPU model with SQLite/PostgreSQL persistence, one `\$12` node scales across hundreds of trucks and stateless worker replicas reach 10,000+ trucks for under 4 cents per truck per month."*
- **5:50 – 6:30 (Honest Boundaries & Close):** *"We position this strictly as workshop decision support, not an autonomous safety controller. Three transparent boundaries: Scania anonymised sensor names (`ck_000`), the benchmark lacks timestamps or odometer IDs for drift testing, and optional `SMOTE`, `XGBoost`, and `LightGBM` libraries were skipped rather than tested live. Our next step is shadow deployment against live fleet telematics. Thank you—we welcome your questions."*

### Tough Edge-Case Judge Q&A (Ready 20-Second Answers)

**Q1: Notice `HistGradientBoosting` scored `12,340` on test vs your `Random Forest` at `13,190` — why didn't you pick HistGradientBoosting?**  
*A:* *"Because choosing a winner after seeing test labels is data leakage. On our strictly quarantined validation split, Random Forest won both lowest validation cost (`5,860` vs `5,940`) and highest PR-AUC (`0.8439` vs `0.8360`), plus achieved higher precision (`52.67%` vs `42.65%`) with 165 fewer unnecessary bay inspections on test. Reporting both honestly proves zero post-hoc cherry-picking."*

**Q2: Why did the test failure rate jump from `1.67%` in training to `2.34%` (`375/16,000`) in test, and how would your threshold handle concept drift?**  
*A:* *"Prior shift is real across seasonal fleet batches, and UCI does not include timestamps or truck IDs to track drift. In production, our SQLite/PostgreSQL `triage_logs` ledger records actual mechanic inspection outcomes vs predicted probabilities so operators recalibrate the threshold monthly using recent depot base rates."*

**Q3: Can this predict failures using manual single-sensor sliders if 166 sensors are missing?**  
*A:* *"Our Manual Top-4 Sensor simulator clearly labels itself as a demonstration where untouched sensors fall back to training medians. Real production scoring uses full 170-channel ECU/telematics rows (`INSPECT APS` vs `NORMAL SERVICE` handles up to `70%` natural missingness cleanly via training-median imputation)."*

**Q4: Why aren't `XGBoost` or `LightGBM` benchmarked live?**  
*A:* *"To guarantee reproducible offline execution from our lean 5-package `requirements.txt` (`numpy`, `pandas`, `matplotlib`, `seaborn`, `scikit-learn`), we kept `XGBoost`, `LightGBM`, and `SMOTE` behind clean `try/except` guards and documented them as untested live—our native `HistGradientBoostingClassifier` already serves as a direct LightGBM-style histogram gradient booster."*
