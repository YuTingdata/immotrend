"""
Entraînement, évaluation et sauvegarde du modèle de prédiction.
Supporte Random Forest et XGBoost avec cross-validation.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import KFold, cross_validate, train_test_split

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from config.logging_config import logger
from config.settings import MODELS_DIR, RANDOM_STATE, RF_PARAMS, TEST_SIZE

try:
    from xgboost import XGBRegressor
    HAS_XGB = True
except ImportError:
    HAS_XGB = False
    logger.warning("XGBoost non installé — seulement RandomForest disponible")


# ── Métriques ───────────────────────────────────────────────────────────────

def compute_metrics(y_true: np.ndarray, y_pred: np.ndarray) -> dict:
    """Calcule les métriques d'évaluation standard."""
    rmse = float(np.sqrt(mean_squared_error(y_true, y_pred)))
    mae = float(mean_absolute_error(y_true, y_pred))
    r2 = float(r2_score(y_true, y_pred))
    mape = float(np.mean(np.abs((y_true - y_pred) / (y_true + 1e-8))) * 100)

    return {
        "rmse": round(rmse, 2),
        "mae": round(mae, 2),
        "r2": round(r2, 4),
        "mape_pct": round(mape, 2),
    }


# ── Entraînement ─────────────────────────────────────────────────────────────

def train_random_forest(X_train: pd.DataFrame, y_train: pd.Series) -> RandomForestRegressor:
    """Entraîne un RandomForestRegressor."""
    logger.info(f"Entraînement Random Forest — {X_train.shape[0]:,} samples, {X_train.shape[1]} features")
    model = RandomForestRegressor(**RF_PARAMS)
    model.fit(X_train, y_train)
    logger.success("Random Forest entraîné")
    return model


def train_xgboost(X_train: pd.DataFrame, y_train: pd.Series):
    """Entraîne un XGBRegressor si disponible."""
    if not HAS_XGB:
        raise ImportError("XGBoost non installé : pip install xgboost")

    from config.settings import XGB_PARAMS
    logger.info(f"Entraînement XGBoost — {X_train.shape[0]:,} samples")
    model = XGBRegressor(**XGB_PARAMS)
    model.fit(X_train, y_train, eval_set=[(X_train, y_train)], verbose=False)
    logger.success("XGBoost entraîné")
    return model


# ── Évaluation ───────────────────────────────────────────────────────────────

def evaluate_model(model, X_test: pd.DataFrame, y_test: pd.Series) -> dict:
    """Évalue le modèle sur le jeu de test."""
    y_pred = model.predict(X_test)
    metrics = compute_metrics(y_test.values, y_pred)

    logger.info("─── Métriques sur le jeu de test ───")
    logger.info(f"  RMSE  : {metrics['rmse']:>12,.0f} €")
    logger.info(f"  MAE   : {metrics['mae']:>12,.0f} €")
    logger.info(f"  R²    : {metrics['r2']:>12.4f}")
    logger.info(f"  MAPE  : {metrics['mape_pct']:>11.2f} %")

    return metrics


def cross_validate_model(model, X: pd.DataFrame, y: pd.Series, n_splits: int = 5) -> dict:
    """Cross-validation k-fold."""
    logger.info(f"Cross-validation {n_splits}-fold…")
    cv = KFold(n_splits=n_splits, shuffle=True, random_state=RANDOM_STATE)

    scoring = ["neg_root_mean_squared_error", "neg_mean_absolute_error", "r2"]
    cv_results = cross_validate(model, X, y, cv=cv, scoring=scoring, n_jobs=-1)

    results = {
        "cv_rmse_mean": round(-cv_results["test_neg_root_mean_squared_error"].mean(), 2),
        "cv_rmse_std": round(cv_results["test_neg_root_mean_squared_error"].std(), 2),
        "cv_mae_mean": round(-cv_results["test_neg_mean_absolute_error"].mean(), 2),
        "cv_r2_mean": round(cv_results["test_r2"].mean(), 4),
        "cv_r2_std": round(cv_results["test_r2"].std(), 4),
    }

    logger.info(f"  CV RMSE : {results['cv_rmse_mean']:,.0f} ± {results['cv_rmse_std']:,.0f} €")
    logger.info(f"  CV MAE  : {results['cv_mae_mean']:,.0f} €")
    logger.info(f"  CV R²   : {results['cv_r2_mean']:.4f} ± {results['cv_r2_std']:.4f}")

    return results


def get_feature_importance(model, feature_names: list[str], top_n: int = 15) -> pd.DataFrame:
    """Retourne le tableau d'importance des features."""
    if not hasattr(model, "feature_importances_"):
        return pd.DataFrame()

    importance_df = pd.DataFrame({
        "feature": feature_names,
        "importance": model.feature_importances_,
    }).sort_values("importance", ascending=False).head(top_n)

    logger.info("Top features :")
    for _, row in importance_df.iterrows():
        logger.info(f"  {row['feature']:<35} {row['importance']:.4f}")

    return importance_df


# ── Sauvegarde / Chargement ──────────────────────────────────────────────────

def save_model(model, metadata: dict, path: Path | None = None) -> Path:
    """Sauvegarde le modèle et ses métadonnées."""
    path = path or (MODELS_DIR / "model.joblib")
    joblib.dump(model, path)
    logger.success(f"Modèle sauvegardé → {path}")

    # Métadonnées JSON
    meta_path = path.with_suffix(".json")
    with open(meta_path, "w") as f:
        json.dump(metadata, f, indent=2, ensure_ascii=False)
    logger.info(f"Métadonnées → {meta_path}")

    return path


def load_model(path: Path | None = None):
    """Charge le modèle depuis le disque."""
    path = path or (MODELS_DIR / "model.joblib")
    if not path.exists():
        raise FileNotFoundError(f"Modèle introuvable : {path}")
    model = joblib.load(path)
    logger.info(f"Modèle chargé depuis {path}")
    return model


# ── Pipeline d'entraînement complet ─────────────────────────────────────────

def run_training_pipeline(
    X: pd.DataFrame,
    y: pd.Series,
    algorithm: str = "random_forest",
    run_cv: bool = True,
) -> dict:
    """
    Pipeline d'entraînement complet.

    Args:
        X: Features.
        y: Target (valeur_fonciere).
        algorithm: "random_forest" ou "xgboost".
        run_cv: Lancer la cross-validation (plus lent).

    Returns:
        Dictionnaire avec modèle, métriques, et feature importance.
    """
    logger.info(f"=== Pipeline entraînement ({algorithm}) ===")
    logger.info(f"Dataset : {len(X):,} samples — {X.shape[1]} features")

    # Split train/test
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=TEST_SIZE, random_state=RANDOM_STATE
    )
    logger.info(f"Train : {len(X_train):,} — Test : {len(X_test):,}")

    # Entraînement
    if algorithm == "xgboost":
        model = train_xgboost(X_train, y_train)
    else:
        model = train_random_forest(X_train, y_train)

    # Évaluation
    test_metrics = evaluate_model(model, X_test, y_test)
    cv_metrics = cross_validate_model(model, X, y) if run_cv else {}

    # Feature importance
    fi_df = get_feature_importance(model, list(X.columns))

    # Métadonnées complètes
    metadata = {
        "algorithm": algorithm,
        "n_samples": len(X),
        "n_features": X.shape[1],
        "feature_names": list(X.columns),
        "test_metrics": test_metrics,
        "cv_metrics": cv_metrics,
        "params": RF_PARAMS if algorithm == "random_forest" else {},
    }

    # Sauvegarde
    save_model(model, metadata)

    logger.success("=== Pipeline entraînement terminé ===")
    return {
        "model": model,
        "metadata": metadata,
        "feature_importance": fi_df,
    }
