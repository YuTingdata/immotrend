#!/usr/bin/env python3
"""
Script d'entraînement du modèle.
Usage : python scripts/train.py [--algorithm random_forest|xgboost] [--no-cv]
"""

import argparse
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from config.logging_config import logger
from config.settings import PROCESSED_DIR
from src.data.ingestion import load_dvf_raw
from src.data.cleaning import run_cleaning_pipeline
from src.features.engineering import encode_categoricals, save_encoders, select_features
from src.models.trainer import run_training_pipeline


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Entraînement du modèle de prédiction immobilière")
    parser.add_argument(
        "--algorithm", choices=["random_forest", "xgboost"], default="random_forest",
        help="Algorithme à utiliser (défaut : random_forest)"
    )
    parser.add_argument(
        "--no-cv", action="store_true",
        help="Désactiver la cross-validation (plus rapide)"
    )
    parser.add_argument(
        "--years", nargs="+", type=int,
        help="Années DVF à utiliser (ex: 2021 2022 2023)"
    )
    parser.add_argument(
        "--use-cached", action="store_true",
        help="Utiliser les données nettoyées déjà sauvegardées si disponibles"
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    logger.info("=== Lancement du pipeline d'entraînement ===")

    # ── 1. Charger ou nettoyer les données ──────────────────────────────────
    cached_path = PROCESSED_DIR / "projet_immo_cleaned.csv"

    if args.use_cached and cached_path.exists():
        logger.info(f"Chargement des données nettoyées depuis {cached_path}")
        df = pd.read_csv(cached_path)
    else:
        logger.info("Chargement des données brutes DVF…")
        df_raw = load_dvf_raw(years=args.years)
        df = run_cleaning_pipeline(df_raw, save=True)

    logger.info(f"Dataset prêt : {len(df):,} lignes")

    # ── 2. Feature engineering ───────────────────────────────────────────────
    df, encoders = encode_categoricals(df, fit=True)
    save_encoders(encoders)

    X, y = select_features(df)
    logger.info(f"Features : {list(X.columns)}")
    logger.info(f"Target — min: {y.min():,.0f} € | max: {y.max():,.0f} € | médiane: {y.median():,.0f} €")

    # ── 3. Entraînement ──────────────────────────────────────────────────────
    results = run_training_pipeline(
        X, y,
        algorithm=args.algorithm,
        run_cv=not args.no_cv,
    )

    # ── 4. Résumé final ──────────────────────────────────────────────────────
    metrics = results["metadata"]["test_metrics"]
    logger.success("=== Entraînement terminé ===")
    logger.success(f"RMSE : {metrics['rmse']:,.0f} €  |  R² : {metrics['r2']:.4f}  |  MAPE : {metrics['mape_pct']:.1f}%")

    if not results["feature_importance"].empty:
        fi = results["feature_importance"]
        logger.info(f"\nTop 5 features :\n{fi.head(5).to_string(index=False)}")


if __name__ == "__main__":
    main()
