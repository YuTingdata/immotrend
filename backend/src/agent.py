"""
Agent IA Groq pour l'analyse et la prédiction immobilière.
Version améliorée : meilleure gestion d'erreurs, retry, fallback.
"""

from __future__ import annotations

import json
import time
from typing import Any

from groq import Groq
from loguru import logger

SYSTEM_PROMPT = """Tu es un expert en analyse immobilière française.
Tu analyses les données du marché pour prédire les prix au m².

CONTEXTE DE TON EXPERTISE :
- Tu connais parfaitement le marché immobilier du sud de la France
- Tu analyses les tendances historiques des prix
- Tu prends en compte les facteurs économiques locaux
- Tu considères les projets d'urbanisme et d'infrastructure

QUAND ON TE DONNE DES DONNÉES, TU DOIS :
1. Analyser l'évolution historique des prix
2. Identifier la tendance (hausse, baisse, stable)
3. Considérer les facteurs externes (projets, transports, etc.)
4. Donner une estimation du prix futur avec un intervalle de confiance

FORMAT DE RÉPONSE (JSON strict, aucun texte autour) :
{
    "prix_estime": <entier en €/m²>,
    "intervalle_bas": <entier>,
    "intervalle_haut": <entier>,
    "tendance": "hausse" | "baisse" | "stable",
    "confiance": <entier 0-100>,
    "facteurs_positifs": ["facteur1", "facteur2"],
    "facteurs_negatifs": ["facteur1", "facteur2"],
    "analyse": "<explication concise du raisonnement>"
}

Réponds UNIQUEMENT avec le JSON valide, sans markdown, sans texte avant ou après."""


class ImmoTrendAgent:
    """Agent IA pour la prédiction et l'analyse du marché immobilier."""

    def __init__(self, api_key: str):
        self.client = Groq(api_key=api_key)
        self.model = "llama-3.3-70b-versatile"
        self._call_count = 0

    def _call_groq(self, user_prompt: str, max_tokens: int = 1000, retries: int = 2) -> dict:
        """Appel à l'API Groq avec retry automatique."""
        for attempt in range(retries + 1):
            try:
                self._call_count += 1
                response = self.client.chat.completions.create(
                    model=self.model,
                    messages=[
                        {"role": "system", "content": SYSTEM_PROMPT},
                        {"role": "user", "content": user_prompt},
                    ],
                    temperature=0.3,
                    max_tokens=max_tokens,
                )

                raw = response.choices[0].message.content.strip()

                # Nettoyer si le LLM a quand même mis des backticks
                if raw.startswith("```"):
                    raw = raw.split("```")[1]
                    if raw.startswith("json"):
                        raw = raw[4:]
                raw = raw.strip()

                return json.loads(raw)

            except json.JSONDecodeError as e:
                logger.warning(f"Réponse Groq non-JSON (tentative {attempt + 1}) : {e}")
                if attempt == retries:
                    return {"error": "Réponse mal formatée par le LLM", "detail": str(e)}
                time.sleep(1)

            except Exception as e:
                logger.error(f"Erreur API Groq (tentative {attempt + 1}) : {e}")
                if attempt == retries:
                    return {"error": str(e)}
                time.sleep(2)

        return {"error": "Échec après plusieurs tentatives"}

    def predict(
        self,
        city: str,
        historical_data: list[dict],
        external_factors: dict[str, Any] | None = None,
    ) -> dict:
        """
        Prédit le prix au m² pour une ville sur les 6 prochains mois.

        Args:
            city: Nom de la ville.
            historical_data: Liste de {date, prix_m2}.
            external_factors: Facteurs externes (projets, transports…).

        Returns:
            Dictionnaire de prédiction ou d'erreur.
        """
        prompt = f"""Analyse le marché immobilier de {city}.

DONNÉES HISTORIQUES DES PRIX AU M² :
{json.dumps(historical_data, indent=2, ensure_ascii=False)}
"""
        if external_factors:
            prompt += f"""
FACTEURS EXTERNES À CONSIDÉRER :
{json.dumps(external_factors, indent=2, ensure_ascii=False)}
"""
        prompt += "\nDonne-moi ta prédiction pour les 6 prochains mois."

        logger.info(f"Prédiction Groq pour '{city}' — {len(historical_data)} points historiques")
        result = self._call_groq(prompt)

        if "error" not in result:
            logger.success(f"Prédiction OK pour '{city}' : {result.get('prix_estime')} €/m²")

        return result

    def analyze_zone(self, city: str, neighborhood: str, data: dict) -> dict:
        """Analyse approfondie d'un quartier."""
        prompt = f"""Fais une analyse approfondie du quartier {neighborhood} à {city}.

DONNÉES DU MARCHÉ :
- Prix moyen actuel : {data.get('prix_moyen', 'N/A')} €/m²
- Évolution sur 1 an : {data.get('evolution_1an', 'N/A')}%
- Nombre de transactions : {data.get('transactions', 'N/A')}
- Type de biens majoritaire : {data.get('type_biens', 'N/A')}

PROJETS DANS LA ZONE :
{json.dumps(data.get('projets', []), indent=2, ensure_ascii=False)}

Donne ta prédiction et tes recommandations."""

        return self._call_groq(prompt, max_tokens=1500)
