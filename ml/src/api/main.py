"""
API FastAPI — Prédiction de prix immobiliers (Hérault).
"""

from __future__ import annotations

import sys
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from config.logging_config import logger
from config.settings import api_settings
from src.api.routes import health, predict
from src.api.state import app_state


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Charge le modèle au démarrage, libère les ressources à l'arrêt."""
    logger.info("Démarrage de l'API — chargement du modèle…")
    try:
        app_state.load()
        logger.success("Modèle chargé et prêt")
    except Exception as e:
        logger.error(f"Impossible de charger le modèle : {e}")
        logger.warning("L'API démarre sans modèle — /predict ne fonctionnera pas")
    yield
    logger.info("Arrêt de l'API")


app = FastAPI(
    title=api_settings.app_name,
    version=api_settings.app_version,
    description=(
        "API de prédiction des prix immobiliers dans le département de l'Hérault (34). "
        "Basée sur les données DVF enrichies avec des indicateurs socio-économiques locaux."
    ),
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

# CORS — à restreindre en production
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Routers
app.include_router(health.router, tags=["Santé"])
app.include_router(predict.router, prefix="/api/v1", tags=["Prédiction"])
