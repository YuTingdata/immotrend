"""
Gestion de l'état global de l'API (modèle + encoders).
Singleton chargé une seule fois au démarrage.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from config.settings import MODELS_DIR
from src.features.engineering import load_encoders
from src.models.trainer import load_model


class AppState:
    """Conteneur pour le modèle et les encoders — chargés une seule fois."""

    def __init__(self):
        self.model = None
        self.encoders: dict = {}
        self.feature_names: list[str] = []
        self._loaded = False

    def load(self, model_path: Path | None = None, encoders_path: Path | None = None) -> None:
        self.model = load_model(model_path)
        self.encoders = load_encoders(encoders_path)

        # Récupérer les noms de features depuis les métadonnées du modèle
        meta_path = (model_path or (MODELS_DIR / "model.joblib")).with_suffix(".json")
        if meta_path.exists():
            import json
            with open(meta_path) as f:
                meta = json.load(f)
            self.feature_names = meta.get("feature_names", [])

        self._loaded = True

    @property
    def is_ready(self) -> bool:
        return self._loaded and self.model is not None


app_state = AppState()
