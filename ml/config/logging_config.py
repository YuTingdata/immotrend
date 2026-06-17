"""Configuration du système de logs (loguru)."""

import sys
from pathlib import Path

from loguru import logger

LOG_DIR = Path(__file__).resolve().parent.parent / "logs"
LOG_DIR.mkdir(exist_ok=True)


def setup_logging(level: str = "INFO") -> None:
    """Configure loguru pour la console et un fichier rotatif."""
    logger.remove()

    # Console — lisible humainement
    logger.add(
        sys.stdout,
        level=level,
        format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | "
               "<level>{level: <8}</level> | "
               "<cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> — "
               "<level>{message}</level>",
        colorize=True,
    )

    # Fichier — JSON structuré (rotation 10 Mo, rétention 7 jours)
    logger.add(
        LOG_DIR / "immo_{time:YYYY-MM-DD}.log",
        level="DEBUG",
        format="{time:YYYY-MM-DDTHH:mm:ss} | {level} | {name}:{function}:{line} | {message}",
        rotation="10 MB",
        retention="7 days",
        compression="zip",
        serialize=False,
    )


setup_logging()

__all__ = ["logger"]
