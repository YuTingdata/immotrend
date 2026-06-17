"""
Feature Engineering — encodage, normalisation, préparation pour le modèle.
Sauvegarde les encoders pour les réutiliser à l'inférence (API).
"""

from __future__ import annotations

import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.preprocessing import LabelEncoder

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from config.logging_config import logger
from config.settings import FEATURE_COLUMNS, MODELS_DIR, TARGET_COLUMN


def encode_categoricals(df: pd.DataFrame, fit: bool = True, encoders: dict | None = None) -> tuple[pd.DataFrame, dict]:
    """
    Encode les variables catégorielles avec LabelEncoder.

    Args:
        df: DataFrame avec les données brutes.
        fit: Si True, entraîne de nouveaux encoders. Si False, utilise ceux fournis.
        encoders: Encoders existants (requis si fit=False).

    Returns:
        (DataFrame encodé, dict des encoders {nom: LabelEncoder})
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
        else:
            if col not in encoders:
                raise ValueError(f"Encoder manquant pour '{col}'. Re-entraîne le modèle.")
            le = encoders[col]
            # Gérer les valeurs inconnues
            known = set(le.classes_)
            df[col] = df[col].astype(str).apply(lambda x: x if x in known else le.classes_[0])
            df[encoded_col] = le.transform(df[col])

    return df, encoders


def select_features(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.Series]:
    """
    Sélectionne les features et la target.

    Returns:
        (X, y) — features et target.
    """
    available_features = [f for f in FEATURE_COLUMNS if f in df.columns]
    missing = [f for f in FEATURE_COLUMNS if f not in df.columns]

    if missing:
        logger.warning(f"Features absentes du DataFrame : {missing}")

    X = df[available_features]
    y = df[TARGET_COLUMN]

    logger.info(f"Features sélectionnées : {len(available_features)} — Target : {TARGET_COLUMN}")
    return X, y


def save_encoders(encoders: dict, path: Path | None = None) -> Path:
    """Sauvegarde les encoders pour l'inférence."""
    path = path or (MODELS_DIR / "encoders.joblib")
    joblib.dump(encoders, path)
    logger.success(f"Encoders sauvegardés → {path}")
    return path


def load_encoders(path: Path | None = None) -> dict:
    """Charge les encoders depuis le disque."""
    path = path or (MODELS_DIR / "encoders.joblib")
    if not path.exists():
        raise FileNotFoundError(f"Encoders introuvables : {path}")
    encoders = joblib.load(path)
    logger.info(f"Encoders chargés depuis {path}")
    return encoders


def prepare_inference_input(data: dict, encoders: dict) -> pd.DataFrame:
    """
    Prépare un dictionnaire de données brutes pour l'inférence.
    Utilisé par l'API pour transformer la requête entrante.

    Args:
        data: Dictionnaire avec les champs de la requête.
        encoders: Encoders chargés depuis le disque.

    Returns:
        DataFrame prêt pour model.predict()
    """
    df = pd.DataFrame([data])

    # Encodage catégoriels
    df, _ = encode_categoricals(df, fit=False, encoders=encoders)

    # Sélectionner les features disponibles
    available = [f for f in FEATURE_COLUMNS if f in df.columns]
    return df[available]
