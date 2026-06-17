"""Données de démonstration — utilisées quand la DB est indisponible."""

DEMO_PRICES: dict[str, list[dict]] = {
    "Montpellier": [
        {"date": "2023-04", "prix_m2": 3100},
        {"date": "2023-07", "prix_m2": 3150},
        {"date": "2023-10", "prix_m2": 3200},
        {"date": "2024-01", "prix_m2": 3250},
        {"date": "2024-04", "prix_m2": 3300},
    ],
    "Toulouse": [
        {"date": "2023-04", "prix_m2": 3200},
        {"date": "2023-07", "prix_m2": 3280},
        {"date": "2023-10", "prix_m2": 3350},
        {"date": "2024-01", "prix_m2": 3400},
        {"date": "2024-04", "prix_m2": 3424},
    ],
    "Carcassonne": [
        {"date": "2023-04", "prix_m2": 1350},
        {"date": "2023-07", "prix_m2": 1380},
        {"date": "2023-10", "prix_m2": 1410},
        {"date": "2024-01", "prix_m2": 1440},
        {"date": "2024-04", "prix_m2": 1461},
    ],
    "Perpignan": [
        {"date": "2023-04", "prix_m2": 1580},
        {"date": "2023-07", "prix_m2": 1610},
        {"date": "2023-10", "prix_m2": 1640},
        {"date": "2024-01", "prix_m2": 1660},
        {"date": "2024-04", "prix_m2": 1675},
    ],
}

DEFAULT_CITIES = list(DEMO_PRICES.keys())


def get_demo_data(city: str) -> list[dict]:
    """Retourne les données démo pour une ville (fallback sur Montpellier)."""
    return DEMO_PRICES.get(city, DEMO_PRICES["Montpellier"])
