"""Tests unitaires — nettoyage des données."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from src.data.cleaning import (
    add_prix_m2,
    add_population_growth,
    clean_dvf,
    impute_coordinates,
    merge_population,
)


@pytest.fixture
def sample_dvf() -> pd.DataFrame:
    """DataFrame DVF minimal pour les tests."""
    return pd.DataFrame({
        "valeur_fonciere": [250000.0, 180000.0, None, 50000.0],
        "type_local": ["Appartement", "Maison", "Appartement", "Local industriel, commercial ou assimilé"],
        "surface_reelle_bati": [85.0, 120.0, None, 60.0],
        "surface_terrain": [0.0, 350.0, 0.0, None],
        "nombre_pieces_principales": [3.0, 5.0, 2.0, None],
        "code_postal": ["34000", "34670", "34000", "34000"],
        "nom_commune": ["Montpellier", "Lattes", "Montpellier", "Montpellier"],
        "code_commune": ["34172", "34129", "34172", "34172"],
        "code_departement": ["34", "34", "34", "34"],
        "longitude": [3.877, 3.900, None, 3.877],
        "latitude": [43.612, 43.572, None, 43.612],
        "date_mutation": ["2023-05-15", "2022-08-10", "2023-01-01", "2023-03-01"],
        "nature_mutation": ["Vente", "Vente", "Vente", "Vente"],
        "year": [2023, 2022, 2023, 2023],
        "nombre_lots": [1, 1, 1, 1],
    })


class TestCleanDvf:
    def test_removes_invalid_type_local(self, sample_dvf):
        result = clean_dvf(sample_dvf)
        assert "Local industriel, commercial ou assimilé" not in result["type_local"].values

    def test_removes_null_surface(self, sample_dvf):
        result = clean_dvf(sample_dvf)
        assert result["surface_reelle_bati"].isna().sum() == 0

    def test_removes_null_valeur(self, sample_dvf):
        result = clean_dvf(sample_dvf)
        assert result["valeur_fonciere"].isna().sum() == 0

    def test_surface_terrain_filled(self, sample_dvf):
        result = clean_dvf(sample_dvf)
        assert result["surface_terrain"].isna().sum() == 0

    def test_output_has_fewer_rows(self, sample_dvf):
        result = clean_dvf(sample_dvf)
        assert len(result) < len(sample_dvf)


class TestAddPrixM2:
    def test_calculates_correctly(self):
        df = pd.DataFrame({
            "valeur_fonciere": [100000.0],
            "surface_reelle_bati": [50.0],
        })
        result = add_prix_m2(df)
        assert result["prix_m2"].iloc[0] == 2000.0

    def test_filters_extreme_values(self):
        df = pd.DataFrame({
            "valeur_fonciere": [100000.0, 1000.0, 5_000_000.0],
            "surface_reelle_bati": [50.0, 50.0, 50.0],  # → 2000, 20 (filtré), 100000 (filtré)
        })
        result = add_prix_m2(df)
        assert len(result) == 1  # seulement le premier


class TestImputeCoordinates:
    def test_fills_missing_from_commune_mean(self):
        df = pd.DataFrame({
            "code_commune": ["34172", "34172", "34172"],
            "latitude": [43.6, 43.7, None],
            "longitude": [3.8, 3.9, None],
        })
        result = impute_coordinates(df)
        assert result["latitude"].isna().sum() == 0
        assert result["longitude"].isna().sum() == 0

    def test_imputed_value_is_mean(self):
        df = pd.DataFrame({
            "code_commune": ["34172", "34172", "34172"],
            "latitude": [43.6, 43.8, None],
            "longitude": [3.8, 3.8, None],
        })
        result = impute_coordinates(df)
        assert result["latitude"].iloc[2] == pytest.approx(43.7, rel=1e-3)


class TestPopulationEnrichment:
    def test_merge_population_without_file_adds_default_columns(self, monkeypatch, tmp_path):
        df = pd.DataFrame({
            "code_commune": ["34172", "34129"],
            "year": [2023, 2022],
        })

        monkeypatch.setattr("src.data.cleaning.EXTERNAL_DIR", tmp_path)

        result = merge_population(df)
        result = add_population_growth(result)

        assert "population" in result.columns
        assert "popu_croissance" in result.columns
        assert result["population"].tolist() == [0.0, 0.0]
        assert result["popu_croissance"].tolist() == [0.0, 0.0]
