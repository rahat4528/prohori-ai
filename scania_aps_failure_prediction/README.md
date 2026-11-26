# Scania APS Failure Prediction — Cost-Sensitive Preventive Maintenance

> **One-Line Pitch:** A leakage-free, cost-calibrated decision-support pipeline that catches **94.7% of truck Air Pressure System (APS) failures early** while cutting projected fleet breakdown and inspection cost by **93.0%** compared to reactive maintenance.

---

## Repository & Branch Location

This project lives inside the `scania_aps_failure_prediction/` directory on the **`scania-aps-prediction`** branch of **`prohori-ai`**:

- **Repository URL:** `https://github.com/rahat4528/prohori-ai.git`
- **Required Branch:** `scania-aps-prediction` *(Note: the `main` branch contains only the separate Prohori AI security platform; `scania_aps_failure_prediction/` exists on `scania-aps-prediction`.)*
- **Subproject Root:** `scania_aps_failure_prediction/`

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
scania_aps_failure_prediction/
├── scania_aps_failure_prediction.ipynb   # Executed end-to-end ML notebook (Sections 1-15)
├── aps_failure_training_set.csv          # Official UCI training set (60,000 rows, 171 cols)
├── aps_failure_test_set.csv              # Official UCI test set (16,000 rows, 171 cols)
├── aps_failure_description.txt           # Official UCI dataset description & GPLv3 license
├── requirements.txt                      # Core required Python dependencies
├── .gitignore                            # Keeps .venv/, __pycache__/, checkpoints untracked
├── README.md                             # Project setup, config, and maintenance guide
├── PITCH_SCRIPT.md                       # 3-minute hackathon pitch script (~366 spoken words)
└── SLIDE_OUTLINE.md                      # 6-slide presentation deck outline
```

---

## Setup & How to Run (From a Fresh Clone)

### 1. Prerequisites
- **Git** (`2.40+`)
- **Python** (`3.11+`, verified on **Python 3.13**)
- **Disk Space:** ~200 MB free (for repository CSVs and `.venv`)

### 2. Clone the Repository & Enter the Project Folder
Both datasets (`aps_failure_training_set.csv` and `aps_failure_test_set.csv`) are pre-bundled in the `scania-aps-prediction` branch:

```powershell
git clone -b scania-aps-prediction https://github.com/rahat4528/prohori-ai.git
cd prohori-ai/scania_aps_failure_prediction
```

### 3. Create `.venv` & Install Dependencies
Only the five core libraries (`numpy`, `pandas`, `matplotlib`, `seaborn`, `scikit-learn`) are required by `requirements.txt`. Add `ipykernel` and `nbconvert` to execute the notebook from the CLI (or add `jupyter` too if launching JupyterLab/Notebook in a browser):

**Windows (PowerShell):**
```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip install ipykernel nbconvert
# Optional: also install 'jupyter' if you want browser-based JupyterLab/Notebook UI:
# .\.venv\Scripts\python.exe -m pip install jupyter
```

**macOS / Linux (`bash` / `zsh`):**
```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
pip install ipykernel nbconvert
```

### 4. Execute the Notebook (Top-to-Bottom)
- **Headless CLI Execution (Recommended & Verified):**
  The notebook uses the portable `python3` kernelspec. Invoke `-m nbconvert` directly through the virtual environment Python so global `PATH` Jupyter installations are never picked up accidentally:

  **Windows (PowerShell):**
  ```powershell
  .\.venv\Scripts\python.exe -m nbconvert --to notebook --execute --inplace --ExecutePreprocessor.timeout=600 scania_aps_failure_prediction.ipynb
  ```

  **macOS / Linux (`bash` / `zsh`, with `.venv` activated):**
  ```bash
  .venv/bin/python -m nbconvert --to notebook --execute --inplace --ExecutePreprocessor.timeout=600 scania_aps_failure_prediction.ipynb
  ```

- **Interactive Execution (VS Code / JupyterLab):**
  1. Open `scania_aps_failure_prediction.ipynb`.
  2. Select the local `.venv` Python interpreter (**Select Kernel -> Python Environments -> `.venv`**).
  3. Run **Restart & Run All**.

- **Expected Runtime:** Typically **~4 to 8 minutes** depending on CPU core count and background load (`231.6s` / `3.86 min` baseline, up to `472.5s` / `7.87 min` under load — verified well within the 600s timeout on Windows 16-thread CPU).

---

## Environment Variables & Configuration

### Environment Variables
- **Required Environment Variables:** **None.** Unlike the separate Prohori AI SOC web platform at the repository root (whose `.env.example` does **not** apply here), `scania_aps_failure_prediction` runs 100% standalone offline with zero `.env` files, API keys, or cloud credentials.
- **Optional Runtime Variables (Troubleshooting / CI only):**
  - `PYTHONUTF8=1` — Forces UTF-8 stdout/file I/O on older Windows consoles.
  - `MPLBACKEND=Agg` — Explicitly selects non-GUI Matplotlib rendering on headless Linux servers without a display.
  - `OMP_NUM_THREADS=4` — Optional OpenMP thread cap if running alongside heavy background workloads.

### Notebook Configuration Constants (Section 2)
All tunable pipeline settings live in the single configuration block in **Cell 2** of `scania_aps_failure_prediction.ipynb`:

| Constant | Default Value | Purpose |
| --- | --- | --- |
| `TRAIN_PATH` | `Path("aps_failure_training_set.csv")` | Training CSV path (auto-resolves from `scania_aps_failure_prediction/` or repo root) |
| `TEST_PATH` | `Path("aps_failure_test_set.csv")` | Held-out test CSV path (quarantined until Section 10) |
| `RANDOM_STATE` | `42` | Global seed for NumPy, `train_test_split`, CV folds, Random Forest, HGB, and sampling |
| `COST_FP` | `10` | Cost penalty for one unnecessary workshop inspection (False Positive) |
| `COST_FN` | `500` | Cost penalty for one missed roadside APS failure (False Negative) |
| `MISSING_THRESHOLD` | `0.70` | Drop sensors missing strictly more than 70% of training rows |
| `VARIANCE_THRESHOLD` | `1e-5` | Drop near-constant training sensors (removes constant `cd_000`) |
| `CORR_THRESHOLD` | `0.95` | Greedily drop redundant sensors with pairwise `\|Pearson r\| > 0.95` |

---

## Maintenance & Verification Guide

1. **Customizing Costs or Paths Safely:**
   Edit `COST_FP`, `COST_FN`, `TRAIN_PATH`, or `TEST_PATH` only in Section 2 of `scania_aps_failure_prediction.ipynb`, then restart and execute all cells top-to-bottom. Never use `X_test`/`y_test` in Sections 4–9 (model selection and threshold tuning must stay strictly inside `X_train`/`X_val`).
2. **Optional ML Libraries (`imbalanced-learn`, `xgboost`, `lightgbm`):**
   To benchmark `SMOTE`, `XGBClassifier`, or `LGBMClassifier` live instead of skipping them via `try/except`, install them inside `.venv`:
   ```powershell
   .\.venv\Scripts\python.exe -m pip install imbalanced-learn xgboost lightgbm
   ```
3. **Post-Edit Quality Checks:**
   - Execute the full notebook cleanly and confirm sequential `execution_count` `1..17` with `0` errors.
   - If maintaining within the parent `prohori-ai` repository, run `ruff check .` from the repo root to verify notebook import formatting and lint compliance (`0` errors expected).

---

## Troubleshooting

| Symptom / Error | Cause | Fix |
| --- | --- | --- |
| `NoSuchKernel: No such kernel named ...` | Notebook metadata points to a custom kernel absent on clean machines | Resolved: notebook uses portable `python3` kernel; run via `.venv` Python `-m nbconvert` (or pass `--ExecutePreprocessor.kernel_name=python3`). |
| `ModuleNotFoundError: No module named 'sklearn'` during `nbconvert` | Running `python -m jupyter nbconvert` unactivated can invoke another global `jupyter` on `PATH` | Run `.\.venv\Scripts\python.exe -m nbconvert ...` (Windows) or activate `.venv` first (`source .venv/bin/activate`). |
| `Activate.ps1 cannot be loaded because running scripts is disabled` | Windows PowerShell default `ExecutionPolicy` blocks activation scripts | Either invoke `.\.venv\Scripts\python.exe` directly (no activation needed) or run `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass`. |
| `FileNotFoundError` for CSV files | Running outside repo root or missing CSV files | Ensure you `cd prohori-ai/scania_aps_failure_prediction` (or keep `aps_failure_*.csv` in that folder). |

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
