# Scania APS Failure Prediction — Cost-Sensitive Preventive Maintenance

> **One-Line Pitch:** A leakage-free, cost-calibrated decision-support pipeline that catches **94.7% of truck Air Pressure System (APS) failures early** while cutting projected fleet breakdown and inspection cost by **93.0%** compared to reactive maintenance.

---

## Problem

Heavy Scania trucks rely on the **Air Pressure System (APS)** to power critical safety and drivetrain systems including braking and gear shifting. On the official UCI **APS Failure at Scania Trucks** dataset (IDA 2016 Industrial Challenge), APS failures are rare (`1,000` positive cases out of `60,000` training trucks, `1.67%`), making raw classification accuracy deeply misleading: predicting every truck healthy yields `98.33%` accuracy while missing 100% of failures.

In real fleet maintenance, error costs are sharply asymmetric:
- **False Positive (`Cost_FP = 10`):** Flagging a healthy truck triggers a precautionary workshop check (`10` cost units).
- **False Negative (`Cost_FN = 500`):** Missing an actual APS failure risks an unplanned roadside breakdown (`500` cost units — **50× more expensive** than a false alarm).

Maintenance teams need a decision-support triage tool that minimizes `Total Cost = 10 × FP + 500 × FN` rather than optimizing accuracy at an arbitrary `0.50` probability cutoff.

---

## Approach

1. **Strict Zero-Leakage Isolation:** The official test set (`aps_failure_test_set.csv`, `16,000` trucks) is verified for schema parity at load time (`na_values="na"`, auto-detected header skipping the 20-line GPL preamble) and kept quarantined until Section 10.
2. **Leakage-Safe Preprocessing Inside Pipelines:** All feature filters (`>70%` missingness removal pruning `7` columns, `1e-5` variance filter removing constant `cd_000`, greedy `|r| > 0.95` collinearity filter pruning `21` redundant columns, and median imputation leaving `141` features with `0` NaNs) fit strictly on training folds inside `scikit-learn` `Pipeline` objects. `StandardScaler` is applied solely inside the Logistic Regression pipeline.
3. **Stratified Validation & Class Imbalance Handling:** Uses a stratified `80/20` split (`48,000` train / `12,000` validation) plus 5-fold `StratifiedKFold` CV (`random_state=42`). Class weighting (`balanced` / `balanced_subsample`) is used by default; optional `SMOTE`, `XGBoost`, and `LightGBM` comparisons run inside `try/except` guards and skip gracefully when not installed.
4. **Cost-Driven Threshold Tuning (Validation Only):** Light `RandomizedSearchCV` (`scoring="average_precision"`, 3-fold CV inside `X_train`) tunes candidate models (`Logistic Regression`, `Random Forest`, `HistGradientBoosting`), after which decision thresholds are tuned strictly on validation probabilities (`X_val`) to minimize `10 × FP + 500 × FN`.
5. **Decision-Support Triage Demo:** Section 13.1 scores sampled test trucks through the calibrated pipeline to output clear `INSPECT APS` vs. `IGNORE / NORMAL SERVICE` maintenance recommendations.

---

## Key Results (Verified from Executed Notebook)

Evaluated on the held-out official test set (`16,000` trucks: `15,625` healthy, `375` failures; reactive no-screening cost = `187,500`):

| Model | Operating Threshold | Accuracy | Precision | Recall | F1 Score | TN | FP | FN | TP | Total Test Cost (`10×FP + 500×FN`) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **Random Forest (Validation Winner)** | **0.135** (Tuned) | **97.88%** | **52.67%** | **94.67%** | **0.6768** | 15,306 | 319 | 20 | 355 | **13,190** |
| Random Forest (Default Cutoff) | 0.500 (Default) | 99.07% | 87.67% | 70.13% | 0.7793 | 15,588 | 37 | 112 | 263 | 56,370 |
| HistGradientBoosting | 0.165 (Tuned) | 96.88% | 42.65% | 96.00% | 0.5906 | 15,141 | 484 | 15 | 360 | 12,340 |
| HistGradientBoosting (Default Cutoff) | 0.500 (Default) | 98.34% | 59.42% | 92.53% | 0.7237 | 15,388 | 237 | 28 | 347 | 16,370 |
| Logistic Regression | 0.510 (Tuned) | 97.60% | 49.36% | 93.07% | 0.6451 | 15,267 | 358 | 26 | 349 | 16,580 |
| Logistic Regression (Default Cutoff) | 0.500 (Default) | 97.56% | 48.88% | 93.07% | 0.6410 | 15,260 | 365 | 26 | 349 | 16,650 |

**Highlights:**
- **Model Selection Discipline:** `Random Forest` (`t = 0.135`) won validation selection (`5,860` validation cost vs. `5,940` for `HistGradientBoosting`, and highest validation PR-AUC `0.8439` vs. `0.8360`). Without peeking at test labels, it cuts Random Forest test cost by **`43,180` units (`76.6%`)** compared to default `0.50` (`56,370` -> `13,190`) and by **`174,310` units (`93.0%`)** compared to no predictive screening (`187,500`).
- **Runner-Up Consistency:** `HistGradientBoosting` (`t = 0.165`) also performed strongly (`12,340` test cost, `15 FN`, `484 FP`), confirming robust signal across tree-based ensembles.
- **Top Anonymised Predictors (Random Forest):** `ck_000` (`0.0867`), `aq_000` (`0.0766`), `aa_000` (`0.0728`), `ap_000` (`0.0638`), and `ah_000` (`0.0596`).
- **Live Triage Demo (Section 13.1):** On 10 sampled test trucks (`5` failures, `5` healthy), the calibrated model caught all `5` failures (`42.6%`–`78.2%` risk > `13.5%` threshold -> `INSPECT APS`) and cleared all `5` healthy trucks (`0.0%`–`3.9%` risk -> `IGNORE / NORMAL SERVICE`).

---

## Project Files

```text
C:\diu\scania_aps_failure_prediction\
├── scania_aps_failure_prediction.ipynb   # Executed end-to-end ML notebook (Sections 1-15)
├── aps_failure_training_set.csv          # Official UCI training set (60,000 rows, 171 cols)
├── aps_failure_test_set.csv              # Official UCI test set (16,000 rows, 171 cols)
├── aps_failure_description.txt           # Official UCI dataset description & GPLv3 license
├── requirements.txt                      # Core required Python dependencies
├── README.md                             # Project documentation (this file)
├── PITCH_SCRIPT.md                       # 3-minute hackathon pitch script
└── SLIDE_OUTLINE.md                      # 6-slide presentation deck outline
```

---

## How to Run

### 1. Required Files
Ensure `aps_failure_training_set.csv` and `aps_failure_test_set.csv` sit in the same folder as `scania_aps_failure_prediction.ipynb` (already present in this folder), or edit `TRAIN_PATH` / `TEST_PATH` in Section 2's single configuration block.

### 2. Install Dependencies
Only the five core libraries (`numpy`, `pandas`, `matplotlib`, `seaborn`, `scikit-learn`) are required; optional packages (`imbalanced-learn`, `xgboost`, `lightgbm`) are gracefully skipped if missing.

```powershell
cd C:\diu\scania_aps_failure_prediction
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
# If not running inside an existing Jupyter/VS Code kernel environment:
.\.venv\Scripts\python.exe -m pip install jupyter ipykernel nbconvert
```

### 3. Execute the Notebook (Top-to-Bottom)
- **In Jupyter / VS Code:** Open `scania_aps_failure_prediction.ipynb`, select the Python environment, and click **Restart & Run All**.
- **From Command Line:**
```powershell
.\.venv\Scripts\jupyter-nbconvert.exe --to notebook --execute --inplace --ExecutePreprocessor.timeout=600 scania_aps_failure_prediction.ipynb
```
- **Expected Runtime:** Approximately **3.5 to 5 minutes** on a modern laptop (`3.86 minutes` / `231.6s` verified in clean end-to-end execution).

---

## Limitations & Responsible Use

- **Decision-Support Only:** This system is a maintenance scheduling and triage **decision-support prototype**, not an autonomous safety controller or a guarantee against mechanical breakdown.
- **Anonymised Features:** All 170 sensor names (`aa_000`, `ck_000`, etc.) are anonymised by Scania CV AB, preventing direct physical component diagnosis without OEM signal mappings.
- **Single Historical Benchmark:** Results are verified only on the historical UCI IDA 2016 benchmark (note the positive-rate shift from `1.67%` in training to `2.34%` in test), with no timestamps or truck IDs to test live telemetry latency or temporal drift.
- **Optional Packages Not Tested Live:** In this core-dependency environment (`requirements.txt` contains only `numpy`, `pandas`, `matplotlib`, `seaborn`, and `scikit-learn`), three optional libraries — **`imbalanced-learn` (`SMOTE`)**, **`xgboost` (`XGBClassifier`)**, and **`lightgbm` (`LGBMClassifier`)** — were not installed; their `try/except` fallback skips were verified live, while their optional model training branches remain **untested live**.

---

## Credits & License

- **Dataset:** UCI Machine Learning Repository — *APS Failure at Scania Trucks* (Dataset ID 421, IDA 2016 Industrial Challenge), donated by Tony Lindgren and Jonas Biteus, created by **Scania CV AB** (September 2016). Provided under **GNU GPL v3** (see `aps_failure_description.txt`).
- **Tooling:** Built with Python 3.13, `numpy`, `pandas`, `matplotlib`, `seaborn`, and `scikit-learn`.
