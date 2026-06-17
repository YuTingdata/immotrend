"""
Configuration centrale du projet.
Toutes les constantes et paramètres sont ici — jamais hardcodés ailleurs.
"""

from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


# ── Chemins racine ──────────────────────────────────────────────────────────
ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT_DIR / "data"
RAW_DIR = DATA_DIR / "raw"
PROCESSED_DIR = DATA_DIR / "processed"
EXTERNAL_DIR = DATA_DIR / "external"
MODELS_DIR = ROOT_DIR / "models" / "artifacts"

# Créer les dossiers si absents
for _d in [RAW_DIR, PROCESSED_DIR, EXTERNAL_DIR, MODELS_DIR]:
    _d.mkdir(parents=True, exist_ok=True)


# ── URLs sources de données ─────────────────────────────────────────────────
DVF_URLS: dict[int, str] = {
    2019: "https://files.data.gouv.fr/geo-dvf/latest/csv/2019/departements/34.csv.gz",
    2020: "https://files.data.gouv.fr/geo-dvf/latest/csv/2020/departements/34.csv.gz",
    2021: "https://files.data.gouv.fr/geo-dvf/latest/csv/2021/departements/34.csv.gz",
    2022: "https://files.data.gouv.fr/geo-dvf/latest/csv/2022/departements/34.csv.gz",
    2023: "https://files.data.gouv.fr/geo-dvf/latest/csv/2023/departements/34.csv.gz",
    2024: "https://files.data.gouv.fr/geo-dvf/latest/csv/2024/departements/34.csv.gz",
}

POPULATION_URL = (
    "https://www.herault-data.fr/api/explore/v2.1/catalog/datasets/"
    "historique-pop-communes-herault/exports/csv"
    "?lang=fr&timezone=Europe%2FBerlin&use_labels=true&delimiter=%3B"
)

SCHOOLS_URL = (
    "https://www.herault-data.fr/api/explore/v2.1/catalog/datasets/"
    "colleges_publics_herault/exports/csv"
    "?lang=fr&timezone=Europe%2FBerlin&use_labels=true&delimiter=%3B"
)

# ── Colonnes DVF à conserver ────────────────────────────────────────────────
DVF_COLUMNS = [
    "valeur_fonciere",
    "type_local",
    "surface_reelle_bati",
    "surface_terrain",
    "nombre_pieces_principales",
    "nombre_lots",
    "code_postal",
    "nom_commune",
    "code_commune",
    "code_departement",
    "longitude",
    "latitude",
    "date_mutation",
    "nature_mutation",
    "year",
]

TYPES_LOCAUX_VALIDES = ["Appartement", "Maison"]

NATURES_MUTATION_VALIDES = [
    "Vente",
    "Vente en l'état futur d'achèvement",
    "Vente terrain à bâtir",
]

# ── Features du modèle ──────────────────────────────────────────────────────
FEATURE_COLUMNS = [
    "surface_reelle_bati",
    "nombre_pieces_principales",
    "surface_terrain",
    "type_local_encoded",
    "code_postal_encoded",
    "latitude",
    "longitude",
    "population",
    "popu_croissance",
    "rev_fisc_moyen_reference",
    "unemployment_rate",
    "schools_within_1km",
    "min_distance_km_school",
    "bus_500m",
    "min_km_bus",
    "year",
]

TARGET_COLUMN = "valeur_fonciere"

# ── Paramètres modèle ───────────────────────────────────────────────────────
RF_PARAMS = {
    "n_estimators": 200,
    "max_depth": None,
    "min_samples_split": 5,
    "min_samples_leaf": 2,
    "random_state": 42,
    "n_jobs": -1,
}

XGB_PARAMS = {
    "n_estimators": 300,
    "learning_rate": 0.05,
    "max_depth": 6,
    "subsample": 0.8,
    "colsample_bytree": 0.8,
    "random_state": 42,
    "n_jobs": -1,
}

TEST_SIZE = 0.2
RANDOM_STATE = 42

# ── Paramètres géographiques ────────────────────────────────────────────────
EARTH_RADIUS_KM = 6371.0
SCHOOL_RADIUS_KM = 1.0
BUS_RADIUS_KM = 0.5


# ── Settings de l'API (chargées depuis .env) ────────────────────────────────
class APISettings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    app_name: str = "Immo Prédiction Hérault"
    app_version: str = "0.1.0"
    debug: bool = False
    host: str = "0.0.0.0"
    port: int = 8000
    model_path: str = str(MODELS_DIR / "model.joblib")
    encoders_path: str = str(MODELS_DIR / "encoders.joblib")


api_settings = APISettings()
