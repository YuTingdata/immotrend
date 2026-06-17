"""Gestion de la connexion PostgreSQL."""

from contextlib import contextmanager
from typing import Generator

import psycopg2
from psycopg2.extras import RealDictCursor
from loguru import logger

from src.config import settings


def get_connection():
    """Crée une connexion PostgreSQL."""
    try:
        conn = psycopg2.connect(
            host=settings.db_host,
            port=settings.db_port,
            dbname=settings.db_name,
            user=settings.db_user,
            password=settings.db_password,
            cursor_factory=RealDictCursor,
        )
        return conn
    except Exception as e:
        logger.error(f"Erreur connexion DB : {e}")
        return None


@contextmanager
def db_cursor() -> Generator:
    """Context manager pour un curseur DB avec commit/rollback auto."""
    conn = get_connection()
    if not conn:
        raise RuntimeError("Impossible de se connecter à la base de données")
    try:
        with conn.cursor() as cur:
            yield cur
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def check_db_health() -> bool:
    """Vérifie que la DB est accessible."""
    try:
        conn = get_connection()
        if conn:
            conn.close()
            return True
        return False
    except Exception:
        return False
