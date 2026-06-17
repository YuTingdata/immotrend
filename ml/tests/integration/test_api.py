"""Tests d'intégration — API FastAPI."""

import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

import numpy as np
import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))


@pytest.fixture
def mock_model():
    """Mock du modèle ML."""
    model = MagicMock()
    model.predict.return_value = np.array([250000.0])
    return model


@pytest.fixture
def mock_encoders():
    """Mock des encoders."""
    from sklearn.preprocessing import LabelEncoder
    le_type = LabelEncoder()
    le_type.fit(["Appartement", "Maison"])
    le_postal = LabelEncoder()
    le_postal.fit(["34000", "34070", "34080", "34090", "34670"])
    le_commune = LabelEncoder()
    le_commune.fit(["Montpellier", "Lattes", "Castelnau-le-Lez"])
    return {
        "type_local": le_type,
        "code_postal": le_postal,
        "nom_commune": le_commune,
    }


@pytest.fixture
def client(mock_model, mock_encoders):
    """Client de test avec modèle mocké."""
    from src.api.main import app
    from src.api.state import app_state

    app_state.model = mock_model
    app_state.encoders = mock_encoders
    app_state._loaded = True

    return TestClient(app)


class TestHealthEndpoint:
    def test_health_returns_ok(self, client):
        response = client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "ok"
        assert data["model_loaded"] is True


class TestPredictEndpoint:
    def valid_payload(self) -> dict:
        return {
            "surface_reelle_bati": 85.0,
            "nombre_pieces_principales": 3,
            "surface_terrain": 0.0,
            "type_local": "Appartement",
            "code_postal": "34000",
            "nom_commune": "Montpellier",
            "latitude": 43.6119,
            "longitude": 3.8772,
            "population": 295542.0,
            "popu_croissance": 0.8,
            "rev_fisc_moyen_reference": 28500.0,
            "unemployment_rate": 12.5,
            "schools_within_1km": 1,
            "min_distance_km_school": 0.8,
            "bus_500m": 3,
            "min_km_bus": 0.2,
            "year": 2024,
        }

    def test_predict_returns_200(self, client):
        response = client.post("/api/v1/predict", json=self.valid_payload())
        assert response.status_code == 200

    def test_predict_response_structure(self, client):
        response = client.post("/api/v1/predict", json=self.valid_payload())
        data = response.json()
        assert "valeur_fonciere_estimee" in data
        assert "prix_m2_estime" in data
        assert "confidence_note" in data

    def test_predict_invalid_type_local(self, client):
        payload = self.valid_payload()
        payload["type_local"] = "Garage"
        response = client.post("/api/v1/predict", json=payload)
        assert response.status_code == 422

    def test_predict_invalid_surface(self, client):
        payload = self.valid_payload()
        payload["surface_reelle_bati"] = 0.5  # trop petite
        response = client.post("/api/v1/predict", json=payload)
        assert response.status_code == 422

    def test_predict_wrong_department(self, client):
        payload = self.valid_payload()
        payload["code_postal"] = "75001"  # Paris
        response = client.post("/api/v1/predict", json=payload)
        assert response.status_code == 422
