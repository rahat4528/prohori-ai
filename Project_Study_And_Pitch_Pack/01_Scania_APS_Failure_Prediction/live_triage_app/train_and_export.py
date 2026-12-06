"""Train, verify, and export the Scania APS Random Forest triage pipeline for fast live UI inference."""

from __future__ import annotations

import json
import math
import time
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.feature_selection import VarianceThreshold
from sklearn.impute import SimpleImputer
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from transformers import HighCorrelationDropper, HighMissingDropper

APP_DIR = Path(__file__).resolve().parent
PACK_DIR = APP_DIR.parent
REPO_ROOT = PACK_DIR.parent.parent
SCANIA_DATA_DIR = REPO_ROOT / "scania_aps_failure_prediction"
MODEL_DIR = APP_DIR / "model"

RANDOM_STATE = 42
COST_FP = 10
COST_FN = 500
MISSING_THRESHOLD = 0.70
VARIANCE_THRESHOLD = 1e-5
CORR_THRESHOLD = 0.95


def detect_header_and_load_csv(path: Path) -> pd.DataFrame:
    """Detect CSV header line (skipping GPL preamble) and load with na_values='na'."""
    header_row = None
    with path.open("r", encoding="utf-8", errors="replace") as handle:
        for idx, line in enumerate(handle):
            stripped = line.lstrip().lstrip("\ufeff")
            if stripped.startswith("class,") or stripped.startswith('"class",'):
                header_row = idx
                break
    if header_row is None:
        raise ValueError(f"Could not locate 'class,' CSV header in {path}")
    return pd.read_csv(path, skiprows=header_row, na_values="na", low_memory=False)


def compute_cost_metrics(y_true: np.ndarray, probs: np.ndarray, threshold: float, fp_cost: int = COST_FP, fn_cost: int = COST_FN) -> dict:
    """Return classification metrics and asymmetric maintenance cost."""
    preds = (probs >= threshold).astype(int)
    tn, fp, fn, tp = [int(x) for x in confusion_matrix(y_true, preds, labels=[0, 1]).ravel()]
    return {
        "threshold": round(float(threshold), 4),
        "accuracy": round(float(accuracy_score(y_true, preds)), 4),
        "precision": round(float(precision_score(y_true, preds, zero_division=0)), 4),
        "recall": round(float(recall_score(y_true, preds, zero_division=0)), 4),
        "f1": round(float(f1_score(y_true, preds, zero_division=0)), 4),
        "tn": tn,
        "fp": fp,
        "fn": fn,
        "tp": tp,
        "total_cost": fp_cost * fp + fn_cost * fn,
    }


def main() -> None:
    """Fit exact validation-winning Random Forest pipeline and export demo artifacts."""
    t0 = time.perf_counter()
    train_csv = SCANIA_DATA_DIR / "aps_failure_training_set.csv"
    test_csv = SCANIA_DATA_DIR / "aps_failure_test_set.csv"
    if not train_csv.exists() or not test_csv.exists():
        raise FileNotFoundError(f"Scania CSV datasets not found in {SCANIA_DATA_DIR}")

    print(f"Loading Scania datasets from {SCANIA_DATA_DIR}...")
    train_df = detect_header_and_load_csv(train_csv)
    test_df = detect_header_and_load_csv(test_csv)

    feature_cols = [c for c in train_df.columns if c != "class"]
    X_train_full = train_df[feature_cols].copy()
    y_train_full = train_df["class"].map({"neg": 0, "pos": 1}).to_numpy()
    X_test = test_df[feature_cols].copy()
    y_test = test_df["class"].map({"neg": 0, "pos": 1}).to_numpy()

    X_train, X_val, y_train, y_val = train_test_split(
        X_train_full,
        y_train_full,
        test_size=0.20,
        stratify=y_train_full,
        random_state=RANDOM_STATE,
    )

    pipeline = Pipeline([
        ("missing", HighMissingDropper(max_missing=MISSING_THRESHOLD)),
        ("variance", VarianceThreshold(threshold=VARIANCE_THRESHOLD)),
        ("corr", HighCorrelationDropper(max_corr=CORR_THRESHOLD)),
        ("imputer", SimpleImputer(strategy="median")),
        (
            "clf",
            RandomForestClassifier(
                n_estimators=150,
                max_depth=None,
                min_samples_leaf=3,
                max_features="sqrt",
                class_weight="balanced_subsample",
                random_state=RANDOM_STATE,
                n_jobs=-1,
            ),
        ),
    ])

    print("Fitting leakage-free Random Forest pipeline on 48,000 training trucks...")
    pipeline.fit(X_train, y_train)

    val_probs = pipeline.predict_proba(X_val)[:, 1]
    val_pr_auc = float(average_precision_score(y_val, val_probs))
    threshold_grid = np.round(np.linspace(0.01, 0.99, 197), 4)
    val_costs = [
        compute_cost_metrics(y_val, val_probs, float(t))["total_cost"]
        for t in threshold_grid
    ]
    best_t = float(threshold_grid[int(np.argmin(val_costs))])
    val_metrics = compute_cost_metrics(y_val, val_probs, best_t)

    test_probs = pipeline.predict_proba(X_test)[:, 1]
    test_metrics_tuned = compute_cost_metrics(y_test, test_probs, best_t)
    test_metrics_default = compute_cost_metrics(y_test, test_probs, 0.50)

    assert test_metrics_tuned["total_cost"] == 13190, f"Expected 13190 test cost, got {test_metrics_tuned}"
    assert test_metrics_tuned["tp"] == 355 and test_metrics_tuned["fn"] == 20
    assert test_metrics_tuned["fp"] == 319 and test_metrics_tuned["tn"] == 15306

    surviving_features = list(pipeline[:-1].get_feature_names_out(feature_cols))
    importances = pipeline.named_steps["clf"].feature_importances_
    ranked_features = sorted(
        ((str(s), round(float(v), 5)) for s, v in zip(surviving_features, importances)),
        key=lambda item: item[1],
        reverse=True,
    )[:15]
    top_features = [{"sensor": s, "importance": imp} for s, imp in ranked_features]

    train_medians = {
        str(col): (None if math.isnan(val := float(X_train[col].median())) else round(val, 4))
        for col in feature_cols
    }

    rng = np.random.default_rng(RANDOM_STATE)
    pos_idx = np.where(y_test == 1)[0]
    neg_idx = np.where(y_test == 0)[0]
    demo_indices = np.concatenate([rng.choice(pos_idx, size=5, replace=False), rng.choice(neg_idx, size=5, replace=False)])
    rng.shuffle(demo_indices)

    borderline_neg = int(neg_idx[np.argmax(test_probs[neg_idx])])
    high_risk_pos = int(pos_idx[np.argmax(test_probs[pos_idx])])
    extra_idx = [borderline_neg, high_risk_pos]
    all_demo_indices = [int(i) for i in demo_indices] + [i for i in extra_idx if i not in set(demo_indices)]

    demo_trucks = []
    for row_idx in all_demo_indices:
        row = X_test.iloc[row_idx]
        raw_values = {
            str(col): (None if pd.isna(row[col]) else float(row[col]))
            for col in feature_cols
        }
        missing_count = int(row.isna().sum())
        top_sensor_snapshot = {
            s: raw_values[s]
            for s, _ in ranked_features[:8]
        }
        demo_trucks.append({
            "truck_id": f"TRK-{row_idx:05d}",
            "test_row_id": int(row_idx),
            "actual_label": "APS Failure" if int(y_test[row_idx]) == 1 else "Healthy",
            "actual_class": int(y_test[row_idx]),
            "missing_sensors": missing_count,
            "verified_prob": round(float(test_probs[row_idx]), 4),
            "top_sensor_snapshot": top_sensor_snapshot,
            "features": raw_values,
        })

    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    bundle_path = MODEL_DIR / "rf_scania_pipeline.joblib"
    joblib.dump(pipeline, bundle_path, compress=3)

    metadata = {
        "model_name": "Random Forest (balanced_subsample)",
        "calibrated_threshold": best_t,
        "cost_fp": COST_FP,
        "cost_fn": COST_FN,
        "reactive_test_cost": int((y_test == 1).sum()) * COST_FN,
        "feature_count_raw": len(feature_cols),
        "feature_count_retained": len(surviving_features),
        "feature_columns": [str(c) for c in feature_cols],
        "surviving_features": surviving_features,
        "val_pr_auc": round(val_pr_auc, 4),
        "val_metrics": val_metrics,
        "test_metrics_tuned": test_metrics_tuned,
        "test_metrics_default": test_metrics_default,
        "top_features": top_features,
        "train_medians": train_medians,
        "val_curve": [
            {
                "threshold": float(t),
                "total_cost": int(c),
            }
            for t, c in zip(threshold_grid[::4], val_costs[::4])
        ],
    }
    (MODEL_DIR / "model_metadata.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    (MODEL_DIR / "demo_fleet.json").write_text(json.dumps(demo_trucks, indent=2), encoding="utf-8")

    elapsed = time.perf_counter() - t0
    print(f"Saved pipeline -> {bundle_path} ({bundle_path.stat().st_size:,} bytes) in {elapsed:.2f}s")
    print(f"Verified test metrics @ t={best_t}: {test_metrics_tuned}")


if __name__ == "__main__":
    main()
