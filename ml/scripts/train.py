#!/usr/bin/env python3
"""
Script d'entrainement du modele.
Usage : python scripts/train.py [--algorithm random_forest|xgboost] [--no-cv]
"""

import argparse
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from config.logging_config import logger
from config.settings import PROCESSED_DIR
from src.data.cleaning import run_cleaning_pipeline
from src.data.ingestion import load_dvf_raw
from src.features.engineering import encode_categoricals, save_encoders, select_features
from src.models.trainer import run_training_pipeline


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Entrainement du modele de prediction immobiliere")
    parser.add_argument(
        "--algorithm",
        choices=["random_forest", "xgboost"],
        default="random_forest",
        help="Algorithme a utiliser (defaut : random_forest)",
    )
    parser.add_argument(
        "--no-cv",
        action="store_true",
        help="Desactiver la cross-validation (plus rapide)",
    )
    parser.add_argument(
        "--years",
        nargs="+",
        type=int,
        help="Annees DVF a utiliser (ex: 2021 2022 2023)",
    )
    parser.add_argument(
        "--use-cached",
        action="store_true",
        help="Utiliser les donnees nettoyees deja sauvegardees si disponibles",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    logger.info("=== Lancement du pipeline d'entrainement ===")

    cached_path = PROCESSED_DIR / "projet_immo_cleaned.csv"

    if args.use_cached and cached_path.exists():
        logger.info(f"Chargement des donnees nettoyees depuis {cached_path}")
        df = pd.read_csv(cached_path)
    else:
        logger.info("Chargement des donnees brutes DVF...")
        df_raw = load_dvf_raw(years=args.years)
        df = run_cleaning_pipeline(df_raw, save=True)

    logger.info(f"Dataset pret : {len(df):,} lignes")

    df, encoders = encode_categoricals(df, fit=True)
    save_encoders(encoders)

    X, y = select_features(df)
    logger.info(f"Features : {list(X.columns)}")
    logger.info(
        f"Target - min: {y.min():,.0f} EUR | max: {y.max():,.0f} EUR "
        f"| mediane: {y.median():,.0f} EUR"
    )

    results = run_training_pipeline(
        X,
        y,
        algorithm=args.algorithm,
        run_cv=not args.no_cv,
    )

    metrics = results["metadata"]["test_metrics"]
    logger.success("=== Entrainement termine ===")
    logger.success(
        f"RMSE : {metrics['rmse']:,.0f} EUR | R2 : {metrics['r2']:.4f} "
        f"| MAPE : {metrics['mape_pct']:.1f}%"
    )

    if not results["feature_importance"].empty:
        fi = results["feature_importance"]
        logger.info(f"\nTop 5 features :\n{fi.head(5).to_string(index=False)}")


if __name__ == "__main__":
    main()
