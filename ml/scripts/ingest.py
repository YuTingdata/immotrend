#!/usr/bin/env python3
"""
Script d'ingestion des données.
Usage : python scripts/ingest.py [--years 2021 2022 2023] [--force]
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from config.logging_config import logger
from src.data.ingestion import download_dvf, download_population, download_schools


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Téléchargement des données DVF et externes")
    parser.add_argument(
        "--years", nargs="+", type=int,
        help="Années DVF à télécharger (ex: 2021 2022 2023). Par défaut : toutes."
    )
    parser.add_argument(
        "--force", action="store_true",
        help="Re-télécharger même si les fichiers existent déjà"
    )
    parser.add_argument(
        "--skip-dvf", action="store_true",
        help="Ne pas télécharger les DVF (seulement les données externes)"
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()

    logger.info("=== Ingestion des données ===")

    if not args.skip_dvf:
        dvf_paths = download_dvf(years=args.years, force=args.force)
        logger.info(f"DVF téléchargés : {len(dvf_paths)} fichiers")

    download_population(force=args.force)
    download_schools(force=args.force)

    logger.success("=== Ingestion terminée ===")


if __name__ == "__main__":
    main()
