"""Route de santé — monitoring."""

from fastapi import APIRouter
from pydantic import BaseModel

from src.api.state import app_state

router = APIRouter()


class HealthResponse(BaseModel):
    status: str
    model_loaded: bool
    version: str


@router.get("/health", response_model=HealthResponse, summary="Vérification de l'état de l'API")
def health_check() -> HealthResponse:
    """Retourne l'état de santé de l'API et si le modèle est chargé."""
    from config.settings import api_settings
    return HealthResponse(
        status="ok" if app_state.is_ready else "degraded",
        model_loaded=app_state.is_ready,
        version=api_settings.app_version,
    )
