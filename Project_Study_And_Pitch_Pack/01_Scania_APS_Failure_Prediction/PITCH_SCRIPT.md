# 3-Minute Hackathon Pitch Script — Scania APS Failure Prediction

*(Target pacing: ~125 words/min | Total duration: ~3 minutes | Copied verbatim from `scania_aps_failure_prediction/PITCH_SCRIPT.md`)*

---

## 1. Hook & Problem (0:00 – 0:40)

Heavy commercial trucks rely on the Air Pressure System (APS) for braking and gear shifts. On the official UCI Scania dataset (`60,000` training trucks, `16,000` test trucks), missing an APS failure costs **500 units**, while a precautionary workshop check costs just **10 units**—a 50-to-1 asymmetry. Yet only **1.67%** of training trucks fail, so predicting all trucks healthy hits **98.33% accuracy** while costing **500,000** in training breakdowns and **187,500** on the test fleet.

---

## 2. Leakage-Free Approach (0:40 – 1:30)

We built a leakage-free, cost-calibrated triage pipeline using only five required Python libraries (`numpy`, `pandas`, `matplotlib`, `seaborn`, and `scikit-learn`). We quarantined the `16,000`-truck test set until final evaluation and embedded all cleaning inside training-only pipelines (`random_state=42`): dropping 7 sensors above 70% missingness, removing constant `cd_000`, pruning 21 collinear sensors above `0.95` correlation, and median-imputing the **141** remaining sensors. Using stratified `80/20` validation (`12,000` trucks) and 5-fold CV, we compared class-weighted Logistic Regression, Random Forest, and HistGradientBoosting via `RandomizedSearchCV`, tuning probability cutoffs strictly on validation predictions to minimize `Total Cost = 10 × FP + 500 × FN`.

---

## 3. Verified Results & Impact (1:30 – 2:25)

On validation data, **Random Forest** won with **5,860** cost and **0.8439** PR-AUC, locking an inspection threshold at **13.5%**. When unsealed on the `16,000`-truck test set:
- Default `0.50` Random Forest missed **112** failures (`56,370` cost).
- Calibrated `13.5%` Random Forest caught **355 of 375 failures (`94.67%` recall)** with **`97.88%` accuracy**, **`52.67%` precision**, and **`0.6768` F1** (`20` missed failures, `319` false alarms), cutting total test cost to **13,190**—a **93.0% reduction** vs. reactive maintenance.
- Validation runner-up **HistGradientBoosting** (`t=0.165`) scored **12,340** (`96.00%` recall), and **Logistic Regression** scored **16,580**.

In our 10-truck live demo, the winner flagged all 5 true failures (`42.6%–78.2%` risk) while clearing all 5 healthy trucks (`0.0%–3.9%` risk).

---

## 4. Honest Limitations & Next Steps (2:25 – 3:00)

We present this strictly as a **maintenance decision-support prototype**, not an autonomous safety guarantee. Scania sensor identifiers such as `ck_000`, `aq_000`, and `aa_000` remain anonymised, the benchmark lacks timestamps or odometer metadata for drift testing, and optional `imbalanced-learn` (`SMOTE`), `xgboost` (`XGBClassifier`), and `lightgbm` (`LGBMClassifier`) libraries were gracefully skipped and **not tested live** in this core environment. Next, we recommend time-ordered fleet validation, local depot cost calibration, and shadow trials alongside experienced maintenance teams. Thank you!
