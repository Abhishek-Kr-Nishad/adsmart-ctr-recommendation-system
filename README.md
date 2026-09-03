# AdSmart AI — Enterprise AI-Powered Recommendation & Prediction Platform

AdSmart AI is a production-grade enterprise recommendations and click-through rate (CTR) prediction platform designed to ingest and process real-world Amazon Reviews datasets (millions of records) efficiently using chunk-based ETL pipelines.

The architecture integrates **Django/DRF**, **PostgreSQL**, **Redis**, **Celery**, **SentenceTransformers**, **FAISS Vector Indexing**, **XGBoost/LightGBM/CatBoost**, and **SHAP Explainable AI** together with a **React Frontend Dashboard**.

---

## 1. Features
* **Chunk-based ETL pipeline**: Parses multi-gigabyte files dynamically in configurable chunks, removing HTML/URLs/emojis, lemmatizing, and running sentiment analyses.
* **Semantic Search**: Uses Hugging Face `all-MiniLM-L6-v2` dense embeddings to query catalogs concepts in FAISS.
* **CTR Predictions**: Compares Scikit-learn, XGBoost, LightGBM, and CatBoost classifiers, logging metrics to MLflow and saving the best model.
* **Hybrid Recommendations**: Merges Semantic Similarity (45%), CTR probability (35%), and Product Popularity (20%). Includes weight adjustment sliders on the UI.
* **Explainable AI (SHAP)**: Explains CTR model predictions using SHAP attributions, displayed as waterfall charts.
* **RAG Explanation chatbot**: Uses retrieved catalog metadata and review contexts to generate structured LLM justifications.
* **RBAC & Authentication**: JWT token authentication supporting `CUSTOMER`, `ANALYST`, and `ADMIN` user roles.

---

## 2. Quick Start (Local Setup)

### Prerequisites
* Python 3.11
* Node.js v20
* Redis (running locally, e.g. at `redis://127.0.0.1:6379/0`)

### Step 1: Clone and Set Up Virtual Environment
```bash
# Clone the repository and navigate inside
cd "AdSmart AI"

# Create a virtual environment
py -3 -m venv venv

# Activate and install dependencies
venv\Scripts\activate
pip install -r requirements.txt
pip install faiss-cpu
```

### Step 2: Configure Environment Variables
Create a `.env` file at the root:
```ini
DEBUG=True
SECRET_KEY=django-insecure-adsmart-ai-platform-secret-key-1029384756
DATABASE_URL=sqlite:///db.sqlite3
CELERY_BROKER_URL=redis://localhost:6379/0
CELERY_RESULT_BACKEND=redis://localhost:6379/0
MLFLOW_TRACKING_URI=http://localhost:5000
LLM_PROVIDER=mock
LLM_MODEL=gemma-mock
```

### Step 3: Run Database Migrations
```bash
# Setup Python paths and apply migrations
$env:PYTHONPATH=".;backend"
$env:DJANGO_SETTINGS_MODULE="backend.settings"
venv\Scripts\python backend/manage.py makemigrations accounts products reviews recommendation dashboard
venv\Scripts\python backend/manage.py migrate
```

### Step 4: Generate Synthetic Mock Data & Ingest
```bash
# Generate mock reviews and meta catalogs
venv\Scripts\python ml/generate_mock_data.py

# Execute the Ingestion ETL Pipeline synchronously
venv\Scripts\python -c "import django; django.setup(); from reviews.tasks import run_etl_pipeline_task; run_etl_pipeline_task('../data/Cell_Phones_and_Accessories_mock.jsonl', '../data/meta_Cell_Phones_and_Accessories_mock.jsonl', chunk_size=1000)"
```

### Step 5: Retrain CTR Models
```bash
# Run training comparison pipeline
venv\Scripts\python -c "import django; django.setup(); from ctr_prediction.tasks import retrain_ctr_model_task; retrain_ctr_model_task()"
```

### Step 6: Start Web Servers
**Start Django Web API:**
```bash
$env:PYTHONPATH=".;backend"
$env:DJANGO_SETTINGS_MODULE="backend.settings"
venv\Scripts\python backend/manage.py runserver
```

**Start Celery Worker (Optional):**
```bash
celery -A backend worker --loglevel=info -P threads
```

**Start React Frontend Dev Client:**
```bash
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173` to explore the dashboard.

---

## 3. Production Deployment (Docker Compose)
To launch the entire platform in a containerized environment (Database, Redis, API, Celery, React client, MLflow):
```bash
# Build and start all containers
docker-compose up --build
```
* **React Web App**: `http://localhost:5173`
* **Django REST API**: `http://localhost:8000/api/`
* **MLflow Server**: `http://localhost:5000`

---

## 4. Run Automated Test Suite
To verify the entire backend REST API:
```bash
$env:PYTHONPATH=".;backend"
$env:DJANGO_SETTINGS_MODULE="backend.settings"
venv\Scripts\python backend/manage.py test
```

---

## 5. API Reference Catalog

| Endpoint | Method | Auth | Description |
|---|---|---|---|
| `/api/register/register/` | `POST` | Public | Register new user account with role |
| `/api/login/` | `POST` | Public | Acquire access and refresh JWT tokens |
| `/api/token/refresh/` | `POST` | Public | Refresh expired JWT access token |
| `/api/register/profile/` | `GET/POST` | JWT | Get or update preferences & histories |
| `/api/products/` | `GET` | Public | List and search database catalog |
| `/api/products/<asin>/` | `GET` | Public | Retrieve product detail parameters |
| `/api/search/` | `POST` | Public | Run FAISS semantic query |
| `/api/predict/predict/` | `POST` | JWT | Run CTR prediction probability |
| `/api/explain/explain/` | `GET` | JWT | Get SHAP attribution values waterfall |
| `/api/recommend/` | `GET` | JWT | Fetch personalized hybrid recommendations |
| `/api/recommend/click/` | `POST` | JWT | Register user click on recommendations |
| `/api/chat/` | `POST` | JWT | RAG Conversational recommender chat |
| `/api/dashboard/` | `GET` | Public | Fetch analytics charts stats |
