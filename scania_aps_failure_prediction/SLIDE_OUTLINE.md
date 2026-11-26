# Hackathon Slide Deck Outline (6 Slides) — Scania APS Failure Prediction

*(Aligned slide-by-slide with `PITCH_SCRIPT.md`; all figures come directly from verified `scania_aps_failure_prediction.ipynb` outputs.)*

---

### Slide 1 — Title & The 50:1 Breakdown Cost Problem
- **Headline:** *Catching 94.7% of Truck Air Pressure System Failures Before Roadside Breakdown*
- **Key Points:**
  - Heavy Scania trucks depend on the Air Pressure System (APS) for braking and gear changes.
  - Benchmark scale: `60,000` training trucks, `16,000` test trucks, `170` anonymised sensor channels (`8.333%` missingness, `1.67%` failure rate).
  - Why accuracy lies: naive all-healthy predictions hit `98.33%` training accuracy while incurring `500,000` train cost (`187,500` on test).
  - Core business metric: **`Total Cost = 10 × False Positives + 500 × False Negatives`** (`50:1` error asymmetry).
- **Visual to Show:** Section 4.1 dual chart (`Training Class Distribution` & `Asymmetric Business Cost: 10 vs 500`).

---

### Slide 2 — Leakage-Free Pipeline & Cleaning Strategy
- **Headline:** *Zero Test-Set Peeking from Ingestion to Threshold Selection*
- **Key Points:**
  - Auto-detected 20-line GPL header; confirmed exact 170 numeric feature parity; test set quarantined until Section 10.
  - Leakage-safe `scikit-learn` `Pipeline` transformers fit solely on training folds (`random_state=42`):
    - Drop `7` sensors `>70%` missing (up to `82.11%` on `br_000`).
    - Drop `1` constant sensor (`cd_000`).
    - Prune `21` collinear duplicates (`|r| > 0.95`) -> **`141` surviving features**.
    - Median imputation (`0` NaNs left); `StandardScaler` used only for Logistic Regression.
  - Stratified `80/20` split (`48k / 12k`, `1.667%` pos) + 5-fold `StratifiedKFold` CV; class weights default (optional SMOTE/XGBoost/LightGBM guarded with `try/except`).
- **Visual to Show:** Section 4.2 missingness bar chart (`Top 20 Most Incomplete Sensors`) + Section 5 cleaning reduction summary table.

---

### Slide 3 — Cost-Driven Threshold Calibration (Validation Only)
- **Headline:** *Lowering the Decision Bar from 50% to 13.5% Cuts Validation Cost by 80%*
- **Key Points:**
  - Compared 3 core models via `RandomizedSearchCV` (`scoring="average_precision"`): Logistic Regression, Random Forest, and HistGradientBoosting.
  - On the `12,000`-truck validation split, Random Forest achieved the top PR-AUC (`0.8439`) and lowest tuned cost (`5,860` vs. `5,940` HGB, `9,110` LR).
  - Moving Random Forest's threshold from `0.500` to `0.135` boosted validation recall from `71.0%` to `97.0%`, slashing validation cost from `29,370` to **`5,860`** (`23,510` saved).
- **Visual to Show:** Section 9 dual chart (`Validation Precision–Recall Curve` + `Validation Total Cost vs. Threshold`).

---

### Slide 4 — Final Test Performance & Confusion Matrix Proof
- **Headline:** *13,190 Test Cost: 93.0% Cheaper Than No Screening, 76.6% Cheaper Than Default 0.50*
- **Key Points:**
  - First & only test evaluation (`16,000` trucks, `375` APS failures, reactive baseline cost = `187,500`):
    - **Random Forest (Validation Winner, `t=0.135`):** **`13,190` cost** | `97.88%` Acc | `52.67%` Prec | **`94.67%` Rec** | `0.6768` F1 (`355 TP, 20 FN, 319 FP, 15,306 TN`).
    - vs. Random Forest Default (`t=0.500`): `56,370` cost (`112 FN`) -> **`43,180` saved**.
    - HistGradientBoosting (`t=0.165`, runner-up): `12,340` cost (`360 TP, 15 FN, 484 FP`, `96.00%` Rec).
    - Logistic Regression (`t=0.510`): `16,580` cost (`349 TP, 26 FN, 358 FP`, `93.07%` Rec).
- **Visual to Show:** Section 10.1 labelled confusion matrix grid + Section 11 Cost & F1 comparison chart.

---

### Slide 5 — Operational Impact & Live Triage Demo
- **Headline:** *Actionable Workshop Triage: Inspect High-Risk Trucks, Keep 95.7% on the Road*
- **Key Points:**
  - Clear operational rule: trigger `INSPECT APS` if predicted failure probability >= `13.5%`; otherwise `IGNORE / NORMAL SERVICE`.
  - Top predictive channels in Random Forest: `ck_000` (`0.0867`), `aq_000` (`0.0766`), `aa_000` (`0.0728`), `ap_000` (`0.0638`), `ah_000` (`0.0596`).
  - Live Demo (`random_state=42`, 10 real test trucks): flagged all `5` true failures (`42.63%`–`78.19%` risk) and cleared all `5` healthy trucks (`0.00%`–`3.88%` risk).
- **Visual to Show:** Section 12 Top-15 Feature Importance bar chart + Section 13.1 Live Triage Demo table.

---

### Slide 6 — Limitations, Responsible Use & Next Steps
- **Headline:** *Decision-Support Prototype Built with Honest Engineering Guardrails*
- **Key Points:**
  - **Decision-support only:** Assists workshop prioritization; never replaces certified mechanical diagnostics or safety inspections.
  - **Known boundaries:** Sensors are anonymised by Scania CV AB; no timestamps/odometer IDs exist to verify temporal drift; test failure rate shifts (`1.67%` train -> `2.34%` test); optional `imbalanced-learn` (`SMOTE`), `xgboost` (`XGBClassifier`), and `lightgbm` (`LGBMClassifier`) were skipped in the core 5-library environment and **not tested live**.
  - **Next steps:** Time-ordered fleet validation, probability calibration, local shop cost recalibration, and read-only shadow deployment with Scania CV AB maintenance teams.
- **Visual to Show:** Section 13 Highlighted Best-Model Summary card + UCI/IDA 2016 GPLv3 attribution.
