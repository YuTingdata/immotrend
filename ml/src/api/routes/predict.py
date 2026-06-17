"""Main prediction endpoint for the ML API."""

from __future__ import annotations

import sys
from pathlib import Path

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, Field, field_validator

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from config.logging_config import logger
from src.api.state import app_state
from src.features.engineering import prepare_inference_input

router = APIRouter()


class PredictionRequest(BaseModel):
    """Input payload for property valuation."""

    surface_reelle_bati: float = Field(
        ...,
        gt=5,
        le=2000,
        description="Surface habitable en m2",
        json_schema_extra={"example": 85.0},
    )
    nombre_pieces_principales: int = Field(
        ...,
        ge=1,
        le=20,
        description="Nombre de pieces principales",
        json_schema_extra={"example": 3},
    )
    surface_terrain: float = Field(
        default=0.0,
        ge=0,
        description="Surface terrain en m2 (0 pour appartement)",
        json_schema_extra={"example": 0.0},
    )
    type_local: str = Field(
        ...,
        description="Type de bien : Appartement ou Maison",
        json_schema_extra={"example": "Appartement"},
    )
    code_postal: str = Field(
        ...,
        min_length=5,
        max_length=5,
        description="Code postal du perimetre supporte",
        json_schema_extra={"example": "34000"},
    )
    nom_commune: str = Field(
        ...,
        description="Nom de la commune",
        json_schema_extra={"example": "Montpellier"},
    )
    latitude: float = Field(
        ...,
        ge=43.0,
        le=44.5,
        description="Latitude GPS",
        json_schema_extra={"example": 43.6119},
    )
    longitude: float = Field(
        ...,
        ge=2.5,
        le=4.5,
        description="Longitude GPS",
        json_schema_extra={"example": 3.8772},
    )
    population: float = Field(
        default=10000.0,
        gt=0,
        description="Population de la commune",
        json_schema_extra={"example": 295542.0},
    )
    popu_croissance: float = Field(
        default=0.0,
        description="Taux de croissance de la population (%)",
        json_schema_extra={"example": 1.2},
    )
    rev_fisc_moyen_reference: float = Field(
        default=25000.0,
        gt=0,
        description="Revenu fiscal moyen de reference",
        json_schema_extra={"example": 28500.0},
    )
    unemployment_rate: float = Field(
        default=10.0,
        ge=0,
        le=100,
        description="Taux de chomage (%)",
        json_schema_extra={"example": 12.5},
    )
    schools_within_1km: int = Field(
        default=0,
        ge=0,
        description="Nombre de colleges dans un rayon de 1 km",
        json_schema_extra={"example": 1},
    )
    min_distance_km_school: float = Field(
        default=5.0,
        ge=0,
        description="Distance minimale au college le plus proche (km)",
        json_schema_extra={"example": 0.8},
    )
    bus_500m: int = Field(
        default=0,
        ge=0,
        description="Nombre d'arrets de bus a moins de 500 m",
        json_schema_extra={"example": 3},
    )
    min_km_bus: float = Field(
        default=1.0,
        ge=0,
        description="Distance minimale a l'arret de bus le plus proche (km)",
        json_schema_extra={"example": 0.2},
    )
    year: int = Field(
        default=2024,
        ge=2019,
        le=2026,
        description="Annee de la transaction",
        json_schema_extra={"example": 2024},
    )

    @field_validator("type_local")
    @classmethod
    def validate_type_local(cls, value: str) -> str:
        valid = {"Appartement", "Maison"}
        if value not in valid:
            raise ValueError(f"type_local doit etre parmi : {valid}")
        return value

    @field_validator("code_postal")
    @classmethod
    def validate_code_postal(cls, value: str) -> str:
        if not value.startswith("34") and not value.startswith("30"):
            raise ValueError("Code postal doit etre dans le departement 34 (ou 30440)")
        return value


class PredictionResponse(BaseModel):
    """Prediction response."""

    valeur_fonciere_estimee: float = Field(..., description="Prix estime en EUR")
    prix_m2_estime: float = Field(..., description="Prix estime au m2")
    surface_reelle_bati: float
    type_local: str
    code_postal: str
    confidence_note: str = Field(..., description="Note de confiance : basse / moyenne / haute")


def _confidence_note(surface: float, type_local: str) -> str:
    """Simple confidence heuristic based on property size."""
    if surface < 20 or surface > 500:
        return "basse"
    if type_local == "Appartement" and 30 <= surface <= 200:
        return "haute"
    if type_local == "Maison" and 60 <= surface <= 300:
        return "haute"
    return "moyenne"


@router.post(
    "/predict",
    response_model=PredictionResponse,
    status_code=status.HTTP_200_OK,
    summary="Predire le prix d'un bien immobilier",
)
def predict_price(request: PredictionRequest) -> PredictionResponse:
    """Predict the value of a property in the Herault perimeter."""
    if not app_state.is_ready:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Modele non charge. Veuillez entrainer le modele d'abord.",
        )

    try:
        df_input = prepare_inference_input(request.model_dump(), app_state.encoders)
        prediction = float(app_state.model.predict(df_input)[0])
        prediction = max(10_000.0, round(prediction, 2))
        prix_m2 = round(prediction / request.surface_reelle_bati, 1)

        logger.info(
            f"Prediction - {request.type_local} {request.surface_reelle_bati}m2 "
            f"{request.code_postal} -> {prediction:,.0f} EUR"
        )

        return PredictionResponse(
            valeur_fonciere_estimee=prediction,
            prix_m2_estime=prix_m2,
            surface_reelle_bati=request.surface_reelle_bati,
            type_local=request.type_local,
            code_postal=request.code_postal,
            confidence_note=_confidence_note(request.surface_reelle_bati, request.type_local),
        )
    except Exception as err:
        logger.error(f"Erreur de prediction : {err}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Erreur lors de la prediction : {err}",
        ) from err
