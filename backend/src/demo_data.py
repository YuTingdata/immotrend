"""Demo market data and representative ML request profiles."""

CITY_ML_PROFILES: dict[str, dict] = {
    "Montpellier": {
        "surface_reelle_bati": 67.0,
        "nombre_pieces_principales": 3,
        "surface_terrain": 0.0,
        "type_local": "Appartement",
        "code_postal": "34000",
        "nom_commune": "Montpellier",
        "latitude": 43.6119,
        "longitude": 3.8772,
        "population": 302_454.0,
        "popu_croissance": 1.2,
        "rev_fisc_moyen_reference": 25_000.0,
        "unemployment_rate": 12.5,
        "schools_within_1km": 2,
        "min_distance_km_school": 0.8,
        "bus_500m": 4,
        "min_km_bus": 0.2,
        "year": 2024,
    },
}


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
    """Return demo price history for a city, falling back to Montpellier."""
    return DEMO_PRICES.get(city, DEMO_PRICES["Montpellier"])


def get_city_ml_profile(city: str) -> dict | None:
    """Return a representative payload for the internal ML API."""
    return CITY_ML_PROFILES.get(city)
