"""
Module d'ingestion des données DVF et données externes.
Télécharge, décompresse et sauvegarde les fichiers bruts.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import requests

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from config.logging_config import logger
from config.settings import (
    DVF_URLS,
    EXTERNAL_DIR,
    POPULATION_URL,
    RAW_DIR,
    SCHOOLS_URL,
)


def download_dvf(years: list[int] | None = None, force: bool = False) -> dict[int, Path]:
    """
    Télécharge les fichiers DVF pour le département 34.

    Args:
        years: Liste des années à télécharger. Si None, toutes les années disponibles.
        force: Forcer le re-téléchargement même si le fichier existe.

    Returns:
        Dictionnaire {année: chemin_fichier}.
    """
    years = years or list(DVF_URLS.keys())
    results: dict[int, Path] = {}

    for year in years:
        url = DVF_URLS.get(year)
        if not url:
            logger.warning(f"Pas d'URL DVF pour l'année {year}")
            continue

        out_path = RAW_DIR / f"dvf_{year}_34.csv.gz"

        if out_path.exists() and not force:
            logger.info(f"DVF {year} déjà téléchargé → {out_path.name}")
            results[year] = out_path
            continue

        logger.info(f"Téléchargement DVF {year}…")
        try:
            response = requests.get(url, timeout=120, stream=True)
            response.raise_for_status()

            with open(out_path, "wb") as f:
                for chunk in response.iter_content(chunk_size=8192):
                    f.write(chunk)

            logger.success(f"DVF {year} sauvegardé → {out_path.name}")
            results[year] = out_path

        except requests.RequestException as e:
            logger.error(f"Erreur téléchargement DVF {year} : {e}")

    return results


def download_population(force: bool = False) -> Path | None:
    """Télécharge les données de population par commune."""
    out_path = EXTERNAL_DIR / "population_herault.csv"

    if out_path.exists() and not force:
        logger.info(f"Population déjà téléchargée → {out_path.name}")
        return out_path

    logger.info("Téléchargement données population…")
    try:
        df = pd.read_csv(POPULATION_URL, sep=";")
        df.to_csv(out_path, index=False)
        logger.success(f"Population sauvegardée → {out_path.name} ({len(df)} lignes)")
        return out_path
    except Exception as e:
        logger.error(f"Erreur téléchargement population : {e}")
        return None


def download_schools(force: bool = False) -> Path | None:
    """Télécharge la localisation des collèges publics de l'Hérault."""
    out_path = EXTERNAL_DIR / "colleges_herault.csv"

    if out_path.exists() and not force:
        logger.info(f"Collèges déjà téléchargés → {out_path.name}")
        return out_path

    logger.info("Téléchargement données collèges…")
    try:
        df = pd.read_csv(SCHOOLS_URL, sep=";")
        df.to_csv(out_path, index=False)
        logger.success(f"Collèges sauvegardés → {out_path.name} ({len(df)} lignes)")
        return out_path
    except Exception as e:
        logger.error(f"Erreur téléchargement collèges : {e}")
        return None


def load_dvf_raw(years: list[int] | None = None) -> pd.DataFrame:
    """
    Charge et concatène les fichiers DVF bruts.

    Returns:
        DataFrame combiné de toutes les années disponibles.
    """
    years = years or list(DVF_URLS.keys())
    dfs: list[pd.DataFrame] = []

    for year in years:
        path = RAW_DIR / f"dvf_{year}_34.csv.gz"
        if not path.exists():
            logger.warning(f"Fichier DVF {year} absent — lance d'abord download_dvf()")
            continue

        logger.info(f"Chargement DVF {year}…")
        df = pd.read_csv(path, compression="gzip", low_memory=False)
        df["year"] = year
        dfs.append(df)
        logger.debug(f"DVF {year} : {len(df):,} lignes")

    if not dfs:
        raise FileNotFoundError("Aucun fichier DVF trouvé. Lance d'abord download_dvf().")

    combined = pd.concat(dfs, ignore_index=True)
    logger.info(f"DVF combiné : {len(combined):,} lignes — {combined['year'].nunique()} années")
    return combined
