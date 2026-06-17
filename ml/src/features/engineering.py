"""
Feature engineering: encoding and input preparation for the model.
"""

from __future__ import annotations

import sys
from pathlib import Path

import joblib
import pandas as pd
from sklearn.preprocessing import LabelEncoder

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from config.logging_config import logger
from config.settings import FEATURE_COLUMNS, MODELS_DIR, TARGET_COLUMN


def encode_categoricals(
    df: pd.DataFrame,
    fit: bool = True,
    encoders: dict | None = None,
) -> tuple[pd.DataFrame, dict]:
    """
    Encode categorical variables with LabelEncoder.
    """
    df = df.copy()
    encoders = encoders or {}

    categorical_cols = {
        "type_local": "type_local_encoded",
        "code_postal": "code_postal_encoded",
        "nom_commune": "nom_commune_encoded",
    }

    for col, encoded_col in categorical_cols.items():
        if col not in df.columns:
            continue

        if fit:
            le = LabelEncoder()
            df[encoded_col] = le.fit_transform(df[col].astype(str))
            encoders[col] = le
            logger.debug(f"Encoder '{col}' : {len(le.classes_)} classes")
            continue

        if col not in encoders:
            raise ValueError(f"Encoder manquant pour '{col}'. Re-entraine le modele.")

        le = encoders[col]
        known = set(le.classes_)
        fallback_value = le.classes_[0]
        df[col] = df[col].astype(str).apply(
            lambda x, known=known, fallback=fallback_value: x if x in known else fallback
        )
        df[encoded_col] = le.transform(df[col])

    return df, encoders


def select_features(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.Series]:
    """Select model features and target."""
    available_features = [feature for feature in FEATURE_COLUMNS if feature in df.columns]
    missing = [feature for feature in FEATURE_COLUMNS if feature not in df.columns]

    if missing:
        logger.warning(f"Features absentes du DataFrame : {missing}")

    X = df[available_features]
    y = df[TARGET_COLUMN]

    logger.info(f"Features selectionnees : {len(available_features)} - Target : {TARGET_COLUMN}")
    return X, y


def save_encoders(encoders: dict, path: Path | None = None) -> Path:
    """Save encoders for inference."""
    path = path or (MODELS_DIR / "encoders.joblib")
    joblib.dump(encoders, path)
    logger.success(f"Encoders sauvegardes -> {path}")
    return path


def load_encoders(path: Path | None = None) -> dict:
    """Load encoders from disk."""
    path = path or (MODELS_DIR / "encoders.joblib")
    if not path.exists():
        raise FileNotFoundError(f"Encoders introuvables : {path}")
    encoders = joblib.load(path)
    logger.info(f"Encoders charges depuis {path}")
    return encoders


def prepare_inference_input(data: dict, encoders: dict) -> pd.DataFrame:
    """Prepare a request payload for model inference."""
    df = pd.DataFrame([data])
    df, _ = encode_categoricals(df, fit=False, encoders=encoders)
    available = [feature for feature in FEATURE_COLUMNS if feature in df.columns]
    return df[available]
