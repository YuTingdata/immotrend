from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from loguru import logger

from src.config import settings
from src.database import check_db_health
from src.routes.predict import router as predict_router
from src.routes.auth import router as auth_router
from src.schemas import HealthResponse

app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="API backend ImmoTrend — Auth JWT + Agent Groq + PostgreSQL",
    docs_url="/docs",
    redoc_url="/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000", "*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(predict_router)

@app.get("/")
def root():
    return {"message": f"{settings.app_name} v{settings.app_version}", "docs": "/docs"}

@app.get("/health", response_model=HealthResponse)
def health_check():
    db_ok = check_db_health()
    ml_status = "not_configured"
    try:
        import httpx
        resp = httpx.get(f"{settings.ml_api_url}/health", timeout=2.0)
        ml_status = "connected" if resp.status_code == 200 else "unreachable"
    except Exception:
        ml_status = "unreachable"
    return HealthResponse(
        api="healthy",
        database="connected" if db_ok else "disconnected",
        groq_configured=bool(settings.groq_api_key),
        ml_service=ml_status,
    )

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000, reload=settings.debug)
