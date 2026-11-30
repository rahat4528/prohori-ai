# URL Links & One-Line Tool Answers — Scania APS Failure Prediction

---

## 1. All Relevant Project & Documentation URLs

| Resource / Tool | Verified URL |
| --- | --- |
| **GitHub Repository** | [https://github.com/rahat4528/prohori-ai](https://github.com/rahat4528/prohori-ai) |
| **Scania APS Branch** | [https://github.com/rahat4528/prohori-ai/tree/scania-aps-prediction](https://github.com/rahat4528/prohori-ai/tree/scania-aps-prediction) |
| **Project Subfolder on GitHub** | [https://github.com/rahat4528/prohori-ai/tree/scania-aps-prediction/scania_aps_failure_prediction](https://github.com/rahat4528/prohori-ai/tree/scania-aps-prediction/scania_aps_failure_prediction) |
| **Create / Review Pull Request** | [https://github.com/rahat4528/prohori-ai/pull/new/scania-aps-prediction](https://github.com/rahat4528/prohori-ai/pull/new/scania-aps-prediction) |
| **Official UCI Scania APS Dataset (ID 421)** | [https://archive.ics.uci.edu/dataset/421/aps+failure+at+scania+trucks](https://archive.ics.uci.edu/dataset/421/aps+failure+at+scania+trucks) |
| **Git Download** | [https://git-scm.com/downloads](https://git-scm.com/downloads) |
| **Python Official Site** | [https://www.python.org/downloads/](https://www.python.org/downloads/) |
| **NumPy Documentation** | [https://numpy.org/doc/](https://numpy.org/doc/) |
| **pandas Documentation** | [https://pandas.pydata.org/docs/](https://pandas.pydata.org/docs/) |
| **Matplotlib Documentation** | [https://matplotlib.org/stable/](https://matplotlib.org/stable/) |
| **Seaborn Documentation** | [https://seaborn.pydata.org/](https://seaborn.pydata.org/) |
| **scikit-learn Documentation** | [https://scikit-learn.org/stable/](https://scikit-learn.org/stable/) |
| **Jupyter / nbconvert Docs** | [https://nbconvert.readthedocs.io/](https://nbconvert.readthedocs.io/) |
| **Ruff Linter Docs** | [https://docs.astral.sh/ruff/](https://docs.astral.sh/ruff/) |
| **imbalanced-learn (Optional)** | [https://imbalanced-learn.org/stable/](https://imbalanced-learn.org/stable/) |
| **XGBoost (Optional)** | [https://xgboost.readthedocs.io/](https://xgboost.readthedocs.io/) |
| **LightGBM (Optional)** | [https://lightgbm.readthedocs.io/](https://lightgbm.readthedocs.io/) |

---

## 2. One-Line Tool Answers (What It Does / Why Used / Why In Project)

1. **Git:** Distributed version-control tool used to track file changes, isolate work on branch `scania-aps-prediction`, and verify clean reproducible clones.
2. **GitHub:** Cloud Git hosting platform storing the `rahat4528/prohori-ai` repository (`scania-aps-prediction` branch) so evaluators can clone datasets, code, and docs in one command.
3. **Python 3.13:** Core programming language chosen because its scientific ecosystem (`numpy`, `pandas`, `scikit-learn`) powers the entire data-cleaning, modeling, and evaluation pipeline.
4. **venv (Virtual Environment):** Built-in Python environment isolator used to keep project dependencies inside `.venv/` so package versions never conflict with system-wide Python installs.
5. **pip:** Standard Python package installer used to install exact dependencies from `requirements.txt` and `ipykernel`/`nbconvert` cleanly into `.venv`.
6. **NumPy:** High-speed numerical array engine used for `log1p` transforms, NaN masking, seeded sampling (`default_rng(42)`), and vectorized `M.T @ M` correlation (~5× faster than `pandas.corr()`).
7. **pandas:** Tabular DataFrame library used to load UCI Scania CSVs (skipping the 20-line GPL header, converting `"na"` strings to `NaN`) and build inspection/metric summary tables.
8. **Matplotlib:** Core Python plotting library used to render high-DPI projector-ready EDA distributions, PR/cost curves, model comparison bars, and feature-importance charts.
9. **Seaborn:** Statistical visualization layer built on Matplotlib used cleanly for class-separated boxplots, Pearson correlation heatmaps, and multi-panel confusion matrices.
10. **scikit-learn (`Pipeline`):** ML workflow wrapper used to encapsulate missingness, variance, correlation, imputation, scaling, and classifiers strictly inside training folds so zero test leakage can occur.
11. **HighMissingDropper & `VarianceThreshold`:** Custom and built-in transformers used to prune 7 ultra-sparse sensors (`>70%` missing) and 1 constant sensor (`cd_000`) learned solely from training rows.
12. **HighCorrelationDropper (Vectorized BLAS):** Custom greedy collinearity filter used to remove 21 duplicate sensors above `|r| > 0.95` five times faster than pandas with identical masks.
13. **`SimpleImputer(strategy="median")`:** Missing-value filler chosen over mean imputation because right-skewed truck counters have extreme outliers (`0` NaNs remain).
14. **`StandardScaler`:** Z-score feature normalizer applied exclusively inside the Logistic Regression pipeline so linear regularization converges cleanly while tree models stay unscaled.
15. **`StratifiedKFold` & `train_test_split`:** Stratified splitters used to create an 80/20 train/validation holdout and 5-fold CV while preserving the rare `1.667%` failure ratio in every split.
16. **`LogisticRegression(class_weight="balanced")`:** Interpretable linear baseline used with balanced class penalties (`59:1` imbalance) to establish a lower-bound benchmark (`16,580` test cost).
17. **`RandomForestClassifier(class_weight="balanced_subsample")`:** Bagged decision-tree ensemble that achieved the top validation PR-AUC (`0.8439`) and lowest validation cost (`5,860`), winning final selection (`13,190` test cost, `94.67%` recall).
18. **`HistGradientBoostingClassifier(class_weight="balanced")`:** Fast histogram-based gradient boosting ensemble used as our high-capacity nonlinear comparator (`12,340` test cost, `96.00%` recall).
19. **`RandomizedSearchCV`:** Bounded cross-validated hyperparameter searcher (`scoring="average_precision"`) used to tune all models cleanly without peeking at validation or test sets.
20. **`confusion_matrix` & Cost Function (`10*FP + 500*FN`):** Custom asymmetric evaluator used to sweep validation thresholds and select `t = 0.135`, saving `93.0%` cost over reactive maintenance.
21. **Jupyter Notebook (`.ipynb`) + `ipykernel` + `nbconvert`:** Reproducible interactive report and headless CLI executor (`python -m nbconvert --execute`) that runs all 17 code cells top-to-bottom on a portable `python3` kernel.
22. **Ruff:** Ultra-fast Python linter run across the repo (`ruff check .`) to keep imports sorted and cell code clean with zero lint errors.
23. **`imbalanced-learn` (`SMOTE`), `xgboost`, `lightgbm` (Optional):** Guarded via `try/except` imports for fair resampling/boosting comparison when installed; cleanly skipped and **not tested live** in this core 5-library environment.
