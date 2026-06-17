# 🏠 ImmoTrend — Plateforme de prédiction immobilière

Monorepo complet pour la plateforme ImmoTrend, combinant :
- **ML Pipeline** : modèle de prédiction des prix DVF Hérault (Random Forest / XGBoost)
- **Backend** : API FastAPI avec agent IA Groq + base PostgreSQL
- **Frontend** : React + Vite + Tailwind CSS

## 🗺️ Architecture

```
immotrend/
├── ml/              # Pipeline ML (données DVF → modèle → API prédiction)
│   ├── config/      # Settings centralisés
│   ├── src/         # data / features / models
│   ├── scripts/     # CLI ingest, train
│   └── tests/       # unit + integration
│
├── backend/         # API FastAPI — agent Groq + PostgreSQL + ML serve
│   └── src/         # app, agent, routes, db
│
├── frontend/        # React 19 + Vite + Tailwind CSS
│   └── src/         # pages, components, hooks, services
│
├── nginx/           # Reverse proxy (prod)
├── docker-compose.yml         # Dev complet
├── docker-compose.prod.yml    # Production
└── .env.example
```

## 🚀 Démarrage rapide (développement)

```bash
# 1. Copier les variables d'environnement
cp .env.example .env
# Renseigner GROQ_API_KEY dans .env

# 2. Lancer tous les services
docker-compose up --build

# Accès :
# Frontend  → http://localhost:5173
# Backend   → http://localhost:8000/docs
# ML API    → http://localhost:8001/docs
```

## 🔧 Développement sans Docker

```bash
# Backend
cd backend && pip install -r requirements.txt
uvicorn src.app:app --reload --port 8000

# Frontend
cd frontend && npm install && npm run dev

# ML — entraîner le modèle
cd ml && python scripts/ingest.py && python scripts/train.py
```

## 🌐 Services

| Service    | Port  | Description                        |
|------------|-------|------------------------------------|
| Frontend   | 5173  | Interface React                    |
| Backend    | 8000  | API principale (Groq + DB)         |
| ML API     | 8001  | API de prédiction ML               |
| PostgreSQL | 5432  | Base de données                    |

## 📋 Variables d'environnement

| Variable         | Description                    | Requis |
|------------------|--------------------------------|--------|
| `GROQ_API_KEY`   | Clé API Groq (LLM)             | ✅     |
| `DB_PASSWORD`    | Mot de passe PostgreSQL        | ✅     |
| `DB_NAME`        | Nom de la base                 | ✅     |
| `SECRET_KEY`     | Clé JWT (auth future)          | ✅     |
