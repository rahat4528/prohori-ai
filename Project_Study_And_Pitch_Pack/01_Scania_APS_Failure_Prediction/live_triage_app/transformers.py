"""Leakage-safe custom scikit-learn transformers shared by training export and live inference."""

import numpy as np
from sklearn.base import BaseEstimator, TransformerMixin


class HighMissingDropper(BaseEstimator, TransformerMixin):
    """Drop sensor columns whose missing fraction in training data exceeds max_missing."""

    def __init__(self, max_missing: float = 0.70):
        self.max_missing = max_missing

    def fit(self, X, y=None):
        if hasattr(X, "columns"):
            self.feature_names_in_ = np.asarray(X.columns, dtype=object)
        X_arr = np.asarray(X, dtype=np.float64)
        self.n_features_in_ = X_arr.shape[1]
        self.missing_frac_ = np.mean(np.isnan(X_arr), axis=0)
        self.keep_mask_ = self.missing_frac_ <= self.max_missing
        return self

    def transform(self, X):
        X_arr = np.asarray(X, dtype=np.float64)
        return X_arr[:, self.keep_mask_]

    def get_feature_names_out(self, input_features=None):
        if input_features is not None:
            names = np.asarray(input_features, dtype=object)
        elif hasattr(self, "feature_names_in_"):
            names = self.feature_names_in_
        else:
            names = np.asarray([f"x{i}" for i in range(self.n_features_in_)], dtype=object)
        return names[self.keep_mask_]


class HighCorrelationDropper(BaseEstimator, TransformerMixin):
    """Greedily drop redundant columns when pairwise |Pearson r| exceeds max_corr."""

    def __init__(self, max_corr: float = 0.95):
        self.max_corr = max_corr

    def fit(self, X, y=None):
        if hasattr(X, "columns"):
            self.feature_names_in_ = np.asarray(X.columns, dtype=object)
        X_arr = np.asarray(X, dtype=np.float64)
        self.n_features_in_ = X_arr.shape[1]

        valid = ~np.isnan(X_arr)
        M = valid.astype(np.float64)
        Z = np.where(valid, X_arr, 0.0)
        n_ij = M.T @ M
        sum_x = Z.T @ M
        sum_x2 = (Z * Z).T @ M
        sum_xy = Z.T @ Z
        num = n_ij * sum_xy - sum_x * sum_x.T
        var_i = n_ij * sum_x2 - sum_x * sum_x
        den = np.sqrt(np.maximum(var_i, 0.0) * np.maximum(var_i.T, 0.0))
        corr_matrix = np.zeros_like(num)
        ok = (n_ij >= 2) & (den > 0)
        corr_matrix[ok] = np.abs(num[ok] / den[ok])
        np.fill_diagonal(corr_matrix, 1.0)

        keep = np.ones(self.n_features_in_, dtype=bool)
        for j in range(1, self.n_features_in_):
            if np.any(corr_matrix[:j, j][keep[:j]] > self.max_corr):
                keep[j] = False
        self.keep_mask_ = keep
        return self

    def transform(self, X):
        X_arr = np.asarray(X, dtype=np.float64)
        return X_arr[:, self.keep_mask_]

    def get_feature_names_out(self, input_features=None):
        if input_features is not None:
            names = np.asarray(input_features, dtype=object)
        elif hasattr(self, "feature_names_in_"):
            names = self.feature_names_in_
        else:
            names = np.asarray([f"x{i}" for i in range(self.n_features_in_)], dtype=object)
        return names[self.keep_mask_]
