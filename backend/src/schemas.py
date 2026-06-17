from typing import Optional
from pydantic import BaseModel, Field

class PredictionRequest(BaseModel):
    city: str = Field(..., min_length=2)
    neighborhood: Optional[str] = None
    include_projects: bool = True

class ExternalFactors(BaseModel):
    projets_infrastructure: list[str] = []
    nouveaux_transports: list[str] = []
    zones_activite: list[str] = []
    evolution_population: Optional[float] = None

class PricePoint(BaseModel):
    date: str
    prix_m2: float

class PredictionResult(BaseModel):
    prix_estime: Optional[int] = None
    intervalle_bas: Optional[int] = None
    intervalle_haut: Optional[int] = None
    tendance: Optional[str] = None
    confiance: Optional[int] = None
    facteurs_positifs: list[str] = []
    facteurs_negatifs: list[str] = []
    analyse: Optional[str] = None
    error: Optional[str] = None

class PredictionResponse(BaseModel):
    city: str
    prediction: PredictionResult
    data_source: str

class HealthResponse(BaseModel):
    api: str
    database: str
    groq_configured: bool
    ml_service: str
