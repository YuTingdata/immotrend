"""Routes de prédiction et d'analyse de marché."""

from fastapi import APIRouter, HTTPException, status
from loguru import logger

from src.agent import ImmoTrendAgent
from src.config import settings
from src.database import db_cursor
from src.demo_data import get_demo_data
from src.schemas import (
    ExternalFactors,
    PredictionRequest,
    PredictionResponse,
    PredictionResult,
)

router = APIRouter(prefix="/api/v1", tags=["Prédiction & Marché"])

# Agent initialisé une seule fois
_agent: ImmoTrendAgent | None = None


def get_agent() -> ImmoTrendAgent:
    global _agent
    if _agent is None:
        if not settings.groq_api_key:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="GROQ_API_KEY non configurée. Ajoutez-la dans le fichier .env",
            )
        _agent = ImmoTrendAgent(api_key=settings.groq_api_key)
    return _agent


# ── Prédiction ────────────────────────────────────────────────────────────────

@router.post("/predict", response_model=PredictionResponse, summary="Prédiction IA des prix")
def predict_price(request: PredictionRequest) -> PredictionResponse:
    """
    Analyse le marché d'une ville et prédit les prix pour les 6 prochains mois.
    Utilise Groq (Llama 3.3) enrichi avec les données historiques et projets urbains.
    """
    agent = get_agent()
    historical_data = []
    external_factors: dict = {}
    data_source = "demo"

    try:
        with db_cursor() as cur:
            cur.execute(
                """
                SELECT date, prix_m2
                FROM prix_historique
                WHERE ville = %s
                ORDER BY date DESC
                LIMIT 24
                """,
                (request.city,),
            )
            rows = cur.fetchall()
            historical_data = [
                {"date": str(row["date"]), "prix_m2": float(row["prix_m2"])} for row in rows
            ]

            if request.include_projects:
                cur.execute(
                    """
                    SELECT nom, type, date_prevue, impact_estime
                    FROM projets_urbains
                    WHERE ville = %s AND date_prevue > NOW()
                    ORDER BY date_prevue
                    """,
                    (request.city,),
                )
                projects = cur.fetchall()
                external_factors["projets"] = [
                    {
                        "nom": p["nom"],
                        "type": p["type"],
                        "date_prevue": str(p["date_prevue"]) if p["date_prevue"] else None,
                        "impact_estime": p["impact_estime"],
                    }
                    for p in projects
                ]
            data_source = "database"

    except Exception as e:
        logger.warning(f"DB indisponible, utilisation des données démo : {e}")

    if not historical_data:
        historical_data = get_demo_data(request.city)
        data_source = "demo"

    raw_prediction = agent.predict(
        city=request.city,
        historical_data=historical_data,
        external_factors=external_factors or None,
    )

    return PredictionResponse(
        city=request.city,
        prediction=PredictionResult(**raw_prediction),
        data_source=data_source,
    )


@router.post("/analyze", summary="Analyse avec facteurs externes personnalisés")
def analyze_market(city: str, factors: ExternalFactors):
    """Analyse avec des facteurs externes fournis manuellement."""
    agent = get_agent()

    external = {
        "projets_infrastructure": factors.projets_infrastructure,
        "nouveaux_transports": factors.nouveaux_transports,
        "zones_activite": factors.zones_activite,
        "evolution_population": factors.evolution_population,
    }

    historical_data = get_demo_data(city)
    prediction = agent.predict(city=city, historical_data=historical_data, external_factors=external)
    return {"city": city, "analysis": prediction}


# ── Données de marché ─────────────────────────────────────────────────────────

@router.get("/cities", summary="Liste des villes disponibles")
def get_cities():
    """Retourne la liste des villes présentes en base."""
    try:
        with db_cursor() as cur:
            cur.execute("SELECT DISTINCT ville FROM prix_historique ORDER BY ville")
            cities = [row["ville"] for row in cur.fetchall()]
            return {"cities": cities, "source": "database"}
    except Exception:
        from src.demo_data import DEFAULT_CITIES
        return {"cities": DEFAULT_CITIES, "source": "demo"}


@router.get("/history/{city}", summary="Historique des prix d'une ville")
def get_price_history(city: str):
    """Retourne l'historique complet des prix au m² pour une ville."""
    try:
        with db_cursor() as cur:
            cur.execute(
                """
                SELECT date, prix_m2, nb_transactions
                FROM prix_historique
                WHERE ville = %s
                ORDER BY date
                """,
                (city,),
            )
            rows = cur.fetchall()
            if rows:
                return {
                    "city": city,
                    "history": [
                        {
                            "date": str(r["date"]),
                            "prix_m2": float(r["prix_m2"]),
                            "nb_transactions": r.get("nb_transactions"),
                        }
                        for r in rows
                    ],
                    "source": "database",
                }
    except Exception as e:
        logger.warning(f"DB indisponible pour history/{city} : {e}")

    return {"city": city, "history": get_demo_data(city), "source": "demo"}


@router.get("/projects/{city}", summary="Projets urbains d'une ville")
def get_urban_projects(city: str):
    """Retourne les projets urbains à venir pour une ville."""
    try:
        with db_cursor() as cur:
            cur.execute(
                """
                SELECT nom, type, description, date_prevue, impact_estime
                FROM projets_urbains
                WHERE ville = %s
                ORDER BY date_prevue
                """,
                (city,),
            )
            rows = cur.fetchall()
            return {
                "city": city,
                "projects": [
                    {**dict(r), "date_prevue": str(r["date_prevue"]) if r["date_prevue"] else None}
                    for r in rows
                ],
            }
    except Exception as e:
        logger.warning(f"DB indisponible pour projects/{city} : {e}")
        return {"city": city, "projects": [], "source": "demo"}
