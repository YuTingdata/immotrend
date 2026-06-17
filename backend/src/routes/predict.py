"""Routes de prediction et d'analyse de marche."""

from __future__ import annotations

from statistics import mean

import httpx
from fastapi import APIRouter, HTTPException, status
from loguru import logger

from src.agent import ImmoTrendAgent
from src.config import settings
from src.database import db_cursor
from src.demo_data import get_city_ml_profile, get_demo_data
from src.schemas import (
    ExternalFactors,
    PredictionRequest,
    PredictionResponse,
    PredictionResult,
)

router = APIRouter(prefix="/api/v1", tags=["Prediction & Marche"])

# Agent initialise une seule fois
_agent: ImmoTrendAgent | None = None


def get_agent() -> ImmoTrendAgent:
    global _agent
    if _agent is None:
        if not settings.groq_api_key:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="GROQ_API_KEY non configuree. Ajoutez-la dans le fichier .env",
            )
        _agent = ImmoTrendAgent(api_key=settings.groq_api_key)
    return _agent


def _compute_trend_metrics(historical_data: list[dict]) -> tuple[int, str, int]:
    """Build a simple city-level forecast from price history."""
    prices = [float(point["prix_m2"]) for point in reversed(historical_data)]
    if not prices:
        return 0, "stable", 50

    current_price = prices[-1]
    previous_price = prices[0]
    change_pct = ((current_price - previous_price) / previous_price) * 100 if previous_price else 0.0
    projected_price = int(round(current_price * (1 + (change_pct / 100) * 0.35)))

    if change_pct > 2:
        tendance = "hausse"
    elif change_pct < -2:
        tendance = "baisse"
    else:
        tendance = "stable"

    confiance = max(52, min(78, int(round(62 + abs(change_pct) * 1.5))))
    return projected_price, tendance, confiance


def _build_analysis(city: str, tendance: str, ml_used: bool, projects: list[dict], data_source: str) -> str:
    parts = []
    if ml_used:
        parts.append(
            f"Estimation basee sur le modele Random Forest entraine sur les donnees DVF de l'Herault pour un bien representatif a {city}."
        )
    else:
        parts.append(
            f"Estimation heuristique calculee a partir de l'historique des prix disponible pour {city}."
        )

    if tendance == "hausse":
        parts.append("La dynamique recente reste orientee a la hausse.")
    elif tendance == "baisse":
        parts.append("La dynamique recente indique un leger repli.")
    else:
        parts.append("La dynamique recente reste globalement stable.")

    if projects:
        parts.append(f"{len(projects)} projet(s) urbain(s) a venir soutiennent la lecture du marche.")

    if data_source == "demo":
        parts.append("Les series historiques proviennent du jeu de demonstration.")

    return " ".join(parts)


def _call_ml_service(city: str) -> dict | None:
    profile = get_city_ml_profile(city)
    if not profile:
        return None

    try:
        response = httpx.post(
            f"{settings.ml_api_url}/api/v1/predict",
            json=profile,
            timeout=8.0,
        )
        response.raise_for_status()
        payload = response.json()
        logger.info(f"Prediction ML utilisee pour '{city}' : {payload.get('prix_m2_estime')} €/m²")
        return payload
    except Exception as exc:
        logger.warning(f"Service ML indisponible pour '{city}' : {exc}")
        return None


def _prediction_from_ml(
    city: str,
    historical_data: list[dict],
    projects: list[dict],
    data_source: str,
    ml_payload: dict,
) -> PredictionResult:
    prix_estime = int(round(float(ml_payload["prix_m2_estime"])))
    prices = [float(point["prix_m2"]) for point in reversed(historical_data)]
    baseline = mean(prices) if prices else prix_estime
    variation = prix_estime - baseline

    if variation > 75:
        tendance = "hausse"
    elif variation < -75:
        tendance = "baisse"
    else:
        tendance = "stable"

    spread = max(120, int(round(prix_estime * 0.08)))
    confidence_map = {"haute": 78, "moyenne": 66, "basse": 56}
    confiance = confidence_map.get(ml_payload.get("confidence_note"), 64)

    facteurs_positifs = []
    facteurs_negatifs = []
    if variation >= 0:
        facteurs_positifs.append("Valorisation du modele superieure a la moyenne historique recente")
    else:
        facteurs_negatifs.append("Valorisation du modele inferieure a la moyenne historique recente")
    if projects:
        facteurs_positifs.append(f"{len(projects)} projet(s) urbain(s) a venir")
    if data_source == "demo":
        facteurs_negatifs.append("Historique local limite au jeu de demonstration")

    analyse = _build_analysis(city, tendance, ml_used=True, projects=projects, data_source=data_source)
    return PredictionResult(
        prix_estime=prix_estime,
        intervalle_bas=max(500, prix_estime - spread),
        intervalle_haut=prix_estime + spread,
        tendance=tendance,
        confiance=confiance,
        facteurs_positifs=facteurs_positifs,
        facteurs_negatifs=facteurs_negatifs,
        analyse=analyse,
    )


def _prediction_from_history(
    city: str,
    historical_data: list[dict],
    projects: list[dict],
    data_source: str,
) -> PredictionResult:
    prix_estime, tendance, confiance = _compute_trend_metrics(historical_data)
    spread = max(100, int(round(prix_estime * 0.07)))
    factors_positive = []
    factors_negative = []

    if tendance == "hausse":
        factors_positive.append("Tendance historique recente positive")
    elif tendance == "stable":
        factors_positive.append("Stabilite relative des prix recents")
    else:
        factors_negative.append("Tendance historique recente moins porteuse")

    if projects:
        factors_positive.append(f"{len(projects)} projet(s) urbain(s) a venir")
    if data_source == "demo":
        factors_negative.append("Prediction fondee sur un historique de demonstration")
    factors_negative.append("Ville hors perimetre direct du modele ML Herault")

    analyse = _build_analysis(city, tendance, ml_used=False, projects=projects, data_source=data_source)
    return PredictionResult(
        prix_estime=prix_estime,
        intervalle_bas=max(500, prix_estime - spread),
        intervalle_haut=prix_estime + spread,
        tendance=tendance,
        confiance=confiance,
        facteurs_positifs=factors_positive,
        facteurs_negatifs=factors_negative,
        analyse=analyse,
    )


@router.post("/predict", response_model=PredictionResponse, summary="Prediction IA des prix")
def predict_price(request: PredictionRequest) -> PredictionResponse:
    """
    Analyse le marche d'une ville et predit les prix pour les 6 prochains mois.
    Utilise le service ML quand un profil de ville supporte existe, sinon fallback heuristique.
    """
    historical_data: list[dict] = []
    projects: list[dict] = []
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
                projects = [
                    {
                        "nom": p["nom"],
                        "type": p["type"],
                        "date_prevue": str(p["date_prevue"]) if p["date_prevue"] else None,
                        "impact_estime": p["impact_estime"],
                    }
                    for p in cur.fetchall()
                ]
            data_source = "database"
    except Exception as exc:
        logger.warning(f"DB indisponible, utilisation des donnees demo : {exc}")

    if not historical_data:
        historical_data = get_demo_data(request.city)
        data_source = "demo"

    ml_payload = _call_ml_service(request.city)
    prediction = (
        _prediction_from_ml(request.city, historical_data, projects, data_source, ml_payload)
        if ml_payload
        else _prediction_from_history(request.city, historical_data, projects, data_source)
    )

    return PredictionResponse(
        city=request.city,
        prediction=prediction,
        data_source="database+ml" if data_source == "database" and ml_payload else ("demo+ml" if ml_payload else data_source),
    )


@router.post("/analyze", summary="Analyse avec facteurs externes personnalises")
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


@router.get("/cities", summary="Liste des villes disponibles")
def get_cities():
    """Retourne la liste des villes presentes en base."""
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
    except Exception as exc:
        logger.warning(f"DB indisponible pour history/{city} : {exc}")

    return {"city": city, "history": get_demo_data(city), "source": "demo"}


@router.get("/projects/{city}", summary="Projets urbains d'une ville")
def get_urban_projects(city: str):
    """Retourne les projets urbains a venir pour une ville."""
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
    except Exception as exc:
        logger.warning(f"DB indisponible pour projects/{city} : {exc}")
        return {"city": city, "projects": [], "source": "demo"}
