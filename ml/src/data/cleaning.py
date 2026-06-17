"""
Pipeline de nettoyage des données DVF.
Remplace les notebooks nettoyage_1.ipynb et nettoyage_complet.ipynb.

Chaque étape est une fonction pure, testable indépendamment.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.spatial import KDTree

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from config.logging_config import logger
from config.settings import (
    BUS_RADIUS_KM,
    DVF_COLUMNS,
    EARTH_RADIUS_KM,
    EXTERNAL_DIR,
    NATURES_MUTATION_VALIDES,
    PROCESSED_DIR,
    SCHOOL_RADIUS_KM,
    TYPES_LOCAUX_VALIDES,
)


# ── 1. Nettoyage DVF de base ────────────────────────────────────────────────

def clean_dvf(df: pd.DataFrame) -> pd.DataFrame:
    """
    Nettoyage initial du DataFrame DVF brut.
    - Suppression colonnes entièrement vides
    - Normalisation code postal
    - Parsing date
    - Filtrage type_local et nature_mutation
    - Suppression lignes sans valeur foncière ni surface
    """
    logger.info("Nettoyage DVF — début")
    initial_len = len(df)

    # Supprimer colonnes vides
    df = df.dropna(axis=1, how="all")

    # Normaliser code postal
    df = df.dropna(subset=["code_postal"])
    df["code_postal"] = df["code_postal"].astype(int).astype(str)

    # Parser date
    df["date_mutation"] = pd.to_datetime(df["date_mutation"], format="%Y-%m-%d", errors="coerce")
    if "year" not in df.columns:
        df["year"] = df["date_mutation"].dt.year

    # Filtrer types locaux
    df = df[df["type_local"].isin(TYPES_LOCAUX_VALIDES)]

    # Filtrer natures de mutation
    df = df[df["nature_mutation"].isin(NATURES_MUTATION_VALIDES)]

    # Garder seulement les colonnes utiles (intersection avec ce qui existe)
    cols_available = [c for c in DVF_COLUMNS if c in df.columns]
    df = df[cols_available]

    # Supprimer sans valeur foncière ni surface
    df = df.dropna(subset=["valeur_fonciere", "surface_reelle_bati"])

    # Types numériques
    df["valeur_fonciere"] = df["valeur_fonciere"].astype(float)
    df["surface_reelle_bati"] = df["surface_reelle_bati"].astype(float)
    df["surface_terrain"] = df["surface_terrain"].fillna(0).astype(float)
    df["nombre_pieces_principales"] = df["nombre_pieces_principales"].fillna(0).astype(int)

    # Filtrer valeurs aberrantes (prix < 1000€ ou surface < 5m²)
    df = df[(df["valeur_fonciere"] >= 1_000) & (df["surface_reelle_bati"] >= 5)]

    logger.info(f"DVF nettoyé : {initial_len:,} → {len(df):,} lignes ({initial_len - len(df):,} supprimées)")
    return df.reset_index(drop=True)


def add_prix_m2(df: pd.DataFrame) -> pd.DataFrame:
    """Calcule le prix au m² et filtre les valeurs aberrantes."""
    df = df.copy()
    df["prix_m2"] = (df["valeur_fonciere"] / df["surface_reelle_bati"]).round(1)

    # Filtrer outliers extrêmes (< 200 €/m² ou > 30 000 €/m²)
    before = len(df)
    df = df[(df["prix_m2"] >= 200) & (df["prix_m2"] <= 30_000)]
    logger.debug(f"Filtrage prix_m2 : {before - len(df)} lignes supprimées")
    return df


# ── 2. Enrichissement population ────────────────────────────────────────────

def merge_population(df: pd.DataFrame) -> pd.DataFrame:
    """Enrichit le DataFrame avec les données de population."""
    pop_path = EXTERNAL_DIR / "population_herault.csv"
    if not pop_path.exists():
        logger.warning("Fichier population absent — skipping merge")
        df = df.copy()
        df["population"] = 0.0
        return df

    df_pop = pd.read_csv(pop_path)

    # Normalisation colonnes
    rename_map = {}
    for col in df_pop.columns:
        col_lower = col.lower()
        if "code" in col_lower and "géo" in col_lower:
            rename_map[col] = "code_commune"
        elif "annee" in col_lower or "année" in col_lower:
            rename_map[col] = "year"
        elif "population" in col_lower:
            rename_map[col] = "population"
    df_pop = df_pop.rename(columns=rename_map)

    # Décalage temporel : données année N représentent N+5
    if "year" in df_pop.columns:
        df_pop["year"] = df_pop["year"] + 5
        df_pop = df_pop[df_pop["year"].between(2019, 2025)]

    df_pop = df_pop[["code_commune", "year", "population"]].drop_duplicates()

    # Assurer types compatibles
    df["code_commune"] = df["code_commune"].astype(str)
    df_pop["code_commune"] = df_pop["code_commune"].astype(str)

    merged = pd.merge(df, df_pop, on=["code_commune", "year"], how="left")
    merged["population"] = pd.to_numeric(merged["population"], errors="coerce")

    # Impute les trous de jointure pour garder une feature exploitable par le modèle.
    merged["population"] = merged.groupby("code_commune")["population"].transform(
        lambda x: x.fillna(x.median())
    )
    population_median = merged["population"].median()
    if pd.isna(population_median):
        population_median = 0.0
    merged["population"] = merged["population"].fillna(population_median).astype(float)

    logger.info(f"Population fusionnée — {merged['population'].isna().sum()} valeurs manquantes")
    return merged


def add_population_growth(df: pd.DataFrame) -> pd.DataFrame:
    """Calcule le taux de croissance de population par commune."""
    df = df.copy()
    if "population" not in df.columns:
        logger.warning("Colonne population absente — croissance population initialisée à 0")
        df["population"] = 0.0

    df = df.sort_values(["code_commune", "year"])
    df["popu_croissance"] = (
        df.groupby("code_commune")["population"]
        .pct_change()
        .mul(100)
        .round(2)
    )
    # Remplir la première année par la valeur suivante
    df["popu_croissance"] = df.groupby("code_commune")["popu_croissance"].transform(
        lambda x: x.bfill()
    )
    df["popu_croissance"] = df["popu_croissance"].fillna(0)
    return df


# ── 3. Enrichissement revenus ───────────────────────────────────────────────

def merge_revenus(df: pd.DataFrame) -> pd.DataFrame:
    """Fusionne les revenus fiscaux moyens par commune."""
    rev_path = EXTERNAL_DIR / "revenus_herault.csv"
    if not rev_path.exists():
        logger.warning("Fichier revenus absent — skipping merge")
        df["rev_fisc_moyen_reference"] = np.nan
        return df

    df_rev = pd.read_csv(rev_path)
    df_rev["code_commune"] = df_rev["code_commune"].astype(str)
    df["code_commune"] = df["code_commune"].astype(str)

    merged = pd.merge(
        df,
        df_rev[["code_commune", "rev_fisc_moyen_reference"]],
        on="code_commune",
        how="left",
    )

    # Imputation par la moyenne globale
    mean_rev = merged["rev_fisc_moyen_reference"].mean()
    merged["rev_fisc_moyen_reference"] = (
        merged["rev_fisc_moyen_reference"].fillna(mean_rev).round(2)
    )
    logger.info("Revenus fiscaux fusionnés")
    return merged


# ── 4. Enrichissement chômage ───────────────────────────────────────────────

def merge_chomage(df: pd.DataFrame) -> pd.DataFrame:
    """Fusionne le taux de chômage par commune."""
    cho_path = EXTERNAL_DIR / "taux_chomage.csv"
    if not cho_path.exists():
        logger.warning("Fichier chômage absent — skipping merge")
        df["unemployment_rate"] = np.nan
        return df

    df_cho = pd.read_csv(cho_path)
    df_cho["code_commune"] = df_cho["code_commune"].astype(str)
    df["code_commune"] = df["code_commune"].astype(str)

    merged = pd.merge(
        df,
        df_cho[["code_commune", "unemployment_rate"]],
        on="code_commune",
        how="left",
    )
    # Communes sans chômage recensé → 0
    merged["unemployment_rate"] = merged["unemployment_rate"].fillna(0)
    logger.info("Taux de chômage fusionné")
    return merged


# ── 5. Enrichissement géographique (KDTree) ──────────────────────────────────

def _to_radians(lat: np.ndarray, lon: np.ndarray) -> np.ndarray:
    return np.radians(np.column_stack([lat, lon]))


def add_school_proximity(df: pd.DataFrame) -> pd.DataFrame:
    """
    Calcule pour chaque bien :
    - nombre de collèges dans un rayon de 1 km
    - distance minimale au collège le plus proche
    """
    schools_path = EXTERNAL_DIR / "colleges_herault.csv"
    if not schools_path.exists():
        logger.warning("Fichier collèges absent — skipping proximity")
        df["schools_within_1km"] = 0
        df["min_distance_km_school"] = np.nan
        return df

    df_schools = pd.read_csv(schools_path, sep=",")

    # Extraire lat/lon depuis colonne geo_point_2d si nécessaire
    if "geo_point_2d" in df_schools.columns:
        coords = df_schools["geo_point_2d"].str.split(",", expand=True).astype(float)
        df_schools["lat"] = coords[0]
        df_schools["lon"] = coords[1]
    else:
        lat_col = next((c for c in df_schools.columns if "lat" in c.lower()), None)
        lon_col = next((c for c in df_schools.columns if "lon" in c.lower()), None)
        if not lat_col or not lon_col:
            logger.error("Colonnes lat/lon introuvables dans le fichier collèges")
            df["schools_within_1km"] = 0
            df["min_distance_km_school"] = np.nan
            return df
        df_schools = df_schools.rename(columns={lat_col: "lat", lon_col: "lon"})

    df_schools = df_schools.dropna(subset=["lat", "lon"])

    # Filtrer les biens avec coordonnées valides
    mask_valid = df["latitude"].notna() & df["longitude"].notna()
    df = df.copy()

    immo_coords = _to_radians(
        df.loc[mask_valid, "latitude"].values,
        df.loc[mask_valid, "longitude"].values,
    )
    school_coords = _to_radians(df_schools["lat"].values, df_schools["lon"].values)

    tree = KDTree(school_coords)
    counts, min_dists = [], []

    for coord in immo_coords:
        indices = tree.query_ball_point(coord, r=SCHOOL_RADIUS_KM / EARTH_RADIUS_KM)
        dist, _ = tree.query(coord, k=1)
        counts.append(len(indices))
        min_dists.append(round(dist * EARTH_RADIUS_KM, 3))

    df.loc[mask_valid, "schools_within_1km"] = counts
    df.loc[mask_valid, "min_distance_km_school"] = min_dists
    df["schools_within_1km"] = df["schools_within_1km"].fillna(0).astype(int)
    df["min_distance_km_school"] = df["min_distance_km_school"].fillna(99.0)

    logger.info("Proximité collèges calculée")
    return df


def add_bus_proximity(df: pd.DataFrame) -> pd.DataFrame:
    """
    Calcule pour chaque bien :
    - nombre d'arrêts de bus dans un rayon de 500 m
    - distance minimale à l'arrêt de bus le plus proche
    """
    bus_path = EXTERNAL_DIR / "gtfs_herault_stops.csv"
    if not bus_path.exists():
        logger.warning("Fichier arrêts bus absent — skipping proximity")
        df["bus_500m"] = 0
        df["min_km_bus"] = np.nan
        return df

    df_bus = pd.read_csv(bus_path, sep=";")

    # Extraire coordonnées
    if "Coordinates" in df_bus.columns:
        coords = df_bus["Coordinates"].str.split(",", expand=True).astype(float)
        df_bus["lat"] = coords[0]
        df_bus["lon"] = coords[1]
    else:
        lat_col = next((c for c in df_bus.columns if "lat" in c.lower()), None)
        lon_col = next((c for c in df_bus.columns if "lon" in c.lower()), None)
        if not lat_col or not lon_col:
            logger.error("Colonnes lat/lon introuvables dans le fichier bus")
            df["bus_500m"] = 0
            df["min_km_bus"] = np.nan
            return df
        df_bus = df_bus.rename(columns={lat_col: "lat", lon_col: "lon"})

    df_bus = df_bus.dropna(subset=["lat", "lon"])

    mask_valid = df["latitude"].notna() & df["longitude"].notna()
    df = df.copy()

    immo_coords = _to_radians(
        df.loc[mask_valid, "latitude"].values,
        df.loc[mask_valid, "longitude"].values,
    )
    bus_coords = _to_radians(df_bus["lat"].values, df_bus["lon"].values)

    tree = KDTree(bus_coords)
    counts, min_dists = [], []

    for coord in immo_coords:
        indices = tree.query_ball_point(coord, r=BUS_RADIUS_KM / EARTH_RADIUS_KM)
        dist, _ = tree.query(coord, k=1)
        counts.append(len(indices))
        min_dists.append(round(dist * EARTH_RADIUS_KM, 3))

    df.loc[mask_valid, "bus_500m"] = counts
    df.loc[mask_valid, "min_km_bus"] = min_dists
    df["bus_500m"] = df["bus_500m"].fillna(0).astype(int)
    df["min_km_bus"] = df["min_km_bus"].fillna(99.0)

    logger.info("Proximité arrêts bus calculée")
    return df


# ── 6. Imputation coordonnées manquantes ────────────────────────────────────

def impute_coordinates(df: pd.DataFrame) -> pd.DataFrame:
    """Impute les lat/lon manquantes par la moyenne de la commune."""
    df = df.copy()
    df["longitude"] = df.groupby("code_commune")["longitude"].transform(
        lambda x: x.fillna(x.mean())
    )
    df["latitude"] = df.groupby("code_commune")["latitude"].transform(
        lambda x: x.fillna(x.mean())
    )
    missing = df[["latitude", "longitude"]].isna().sum().sum()
    if missing > 0:
        logger.warning(f"{missing} coordonnées toujours manquantes après imputation")
    return df


# ── 7. Pipeline complet ──────────────────────────────────────────────────────

def run_cleaning_pipeline(df_raw: pd.DataFrame, save: bool = True) -> pd.DataFrame:
    """
    Exécute le pipeline de nettoyage complet dans l'ordre.

    Args:
        df_raw: DataFrame DVF brut combiné.
        save: Si True, sauvegarde le résultat dans data/processed/.

    Returns:
        DataFrame nettoyé et enrichi, prêt pour le feature engineering.
    """
    logger.info("=== Pipeline de nettoyage démarré ===")

    df = clean_dvf(df_raw)
    df = add_prix_m2(df)
    df = impute_coordinates(df)
    df = merge_population(df)
    df = add_population_growth(df)
    df = merge_revenus(df)
    df = merge_chomage(df)
    df = add_school_proximity(df)
    df = add_bus_proximity(df)

    # Suppression colonnes inutiles
    cols_to_drop = ["date_mutation", "nature_mutation", "code_departement"]
    df = df.drop(columns=[c for c in cols_to_drop if c in df.columns])

    logger.info(f"Pipeline terminé — {len(df):,} lignes, {df.shape[1]} colonnes")
    logger.info(f"Valeurs manquantes restantes :\n{df.isna().sum()[df.isna().sum() > 0]}")

    if save:
        out_path = PROCESSED_DIR / "projet_immo_cleaned.csv"
        df.to_csv(out_path, index=False)
        logger.success(f"Données nettoyées sauvegardées → {out_path}")

    return df
