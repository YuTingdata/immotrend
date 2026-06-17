"""
Routes d'authentification — register, login, profil.
Les mots de passe sont hashés avec bcrypt.
Les sessions utilisent des JWT (tokens valables 24h).
"""

from datetime import datetime, timedelta
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from jose import JWTError, jwt
from passlib.context import CryptContext
from pydantic import BaseModel, EmailStr
from loguru import logger

from src.config import settings
from src.database import db_cursor

router = APIRouter(prefix="/api/v1/auth", tags=["Authentification"])

# ── Outils crypto ────────────────────────────────────────────────────────────
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login", auto_error=False)


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(plain: str, hashed: str) -> bool:
    return pwd_context.verify(plain, hashed)


def create_token(data: dict, expires_minutes: int = None) -> str:
    expires = datetime.utcnow() + timedelta(
        minutes=expires_minutes or settings.access_token_expire_minutes
    )
    return jwt.encode(
        {**data, "exp": expires},
        settings.secret_key,
        algorithm=settings.algorithm,
    )


# ── Schémas ──────────────────────────────────────────────────────────────────

class RegisterRequest(BaseModel):
    pseudo: str
    email: EmailStr
    password: str

class LoginRequest(BaseModel):
    email: EmailStr
    password: str

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: dict

class UserResponse(BaseModel):
    id: int
    pseudo: str
    email: str
    created_at: str


# ── Dépendance — utilisateur courant ─────────────────────────────────────────

def get_current_user(token: str = Depends(oauth2_scheme)) -> Optional[dict]:
    """Décode le JWT et retourne l'utilisateur. Retourne None si pas de token."""
    if not token:
        return None
    try:
        payload = jwt.decode(token, settings.secret_key, algorithms=[settings.algorithm])
        user_id = payload.get("sub")
        if not user_id:
            return None
        with db_cursor() as cur:
            cur.execute("SELECT id, pseudo, email FROM users WHERE id = %s AND is_active = TRUE", (int(user_id),))
            user = cur.fetchone()
            return dict(user) if user else None
    except (JWTError, Exception):
        return None


def require_user(token: str = Depends(oauth2_scheme)) -> dict:
    """Même chose mais lève une 401 si pas connecté."""
    user = get_current_user(token)
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Non authentifié")
    return user


# ── Endpoints ────────────────────────────────────────────────────────────────

@router.post("/register", response_model=TokenResponse, status_code=201,
             summary="Créer un compte")
def register(req: RegisterRequest):
    """
    Crée un nouveau compte utilisateur.
    Le mot de passe est hashé avec bcrypt avant stockage.
    Retourne un token JWT directement (connexion auto après inscription).
    """
    if len(req.password) < 6:
        raise HTTPException(status_code=400, detail="Mot de passe trop court (min 6 caractères)")
    if len(req.pseudo) < 2:
        raise HTTPException(status_code=400, detail="Pseudo trop court (min 2 caractères)")

    try:
        with db_cursor() as cur:
            # Vérifier email unique
            cur.execute("SELECT id FROM users WHERE email = %s", (req.email,))
            if cur.fetchone():
                raise HTTPException(status_code=400, detail="Cet email est déjà utilisé")

            # Créer l'utilisateur
            cur.execute(
                "INSERT INTO users (pseudo, email, hashed_password) VALUES (%s, %s, %s) RETURNING id, pseudo, email, created_at",
                (req.pseudo, req.email, hash_password(req.password))
            )
            user = dict(cur.fetchone())

        token = create_token({"sub": str(user["id"])})
        logger.info(f"Nouveau compte : {req.email} ({req.pseudo})")

        return TokenResponse(
            access_token=token,
            user={"id": user["id"], "pseudo": user["pseudo"], "email": user["email"]}
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Erreur register : {e}")
        raise HTTPException(status_code=500, detail="Erreur lors de la création du compte")


@router.post("/login", response_model=TokenResponse, summary="Se connecter")
def login(req: LoginRequest):
    """
    Authentifie un utilisateur et retourne un JWT.
    Ce token doit être envoyé dans le header Authorization: Bearer <token>.
    """
    try:
        with db_cursor() as cur:
            cur.execute(
                "SELECT id, pseudo, email, hashed_password FROM users WHERE email = %s AND is_active = TRUE",
                (req.email,)
            )
            user = cur.fetchone()

        if not user or not verify_password(req.password, user["hashed_password"]):
            raise HTTPException(status_code=401, detail="Email ou mot de passe incorrect")

        token = create_token({"sub": str(user["id"])})
        logger.info(f"Connexion : {req.email}")

        return TokenResponse(
            access_token=token,
            user={"id": user["id"], "pseudo": user["pseudo"], "email": user["email"]}
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Erreur login : {e}")
        raise HTTPException(status_code=500, detail="Erreur serveur")


@router.get("/me", response_model=UserResponse, summary="Mon profil")
def get_me(current_user: dict = Depends(require_user)):
    """Retourne les infos de l'utilisateur connecté."""
    with db_cursor() as cur:
        cur.execute("SELECT id, pseudo, email, created_at FROM users WHERE id = %s", (current_user["id"],))
        user = dict(cur.fetchone())
    return UserResponse(
        id=user["id"],
        pseudo=user["pseudo"],
        email=user["email"],
        created_at=str(user["created_at"])
    )


@router.get("/favoris", summary="Mes villes favorites")
def get_favoris(current_user: dict = Depends(require_user)):
    """Retourne les villes favorites de l'utilisateur."""
    with db_cursor() as cur:
        cur.execute("SELECT ville FROM favoris WHERE user_id = %s ORDER BY created_at DESC", (current_user["id"],))
        return {"favoris": [r["ville"] for r in cur.fetchall()]}


@router.post("/favoris/{ville}", summary="Ajouter un favori")
def add_favori(ville: str, current_user: dict = Depends(require_user)):
    try:
        with db_cursor() as cur:
            cur.execute(
                "INSERT INTO favoris (user_id, ville) VALUES (%s, %s) ON CONFLICT DO NOTHING",
                (current_user["id"], ville)
            )
        return {"message": f"{ville} ajouté aux favoris"}
    except Exception:
        raise HTTPException(status_code=500, detail="Erreur")


@router.delete("/favoris/{ville}", summary="Retirer un favori")
def remove_favori(ville: str, current_user: dict = Depends(require_user)):
    with db_cursor() as cur:
        cur.execute("DELETE FROM favoris WHERE user_id = %s AND ville = %s", (current_user["id"], ville))
    return {"message": f"{ville} retiré des favoris"}
