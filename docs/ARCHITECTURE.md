# Architecture & System Design Documentation - AdSmart AI

This document provides a technical walkthrough of the enterprise-grade AI Product Recommendation & CTR Prediction Platform.

## 1. System Overview

AdSmart AI combines traditional databases, machine learning, vector indexing, and large language models into a modular system. It is designed to process massive customer interactions and catalog catalogs incrementally using chunk-based streaming pipelines.

```mermaid
graph TB
    subgraph Client Space
        FE[React Frontend Dashboard]
    end

    subgraph Backend REST API
        API[DRF API Endpoints]
        AUTH[SimpleJWT RBAC]
    end

    subgraph Background Task Queue
        CELERY[Celery Workers]
        REDIS[Redis Broker]
    end

    subgraph Data Stores
        DB[(PostgreSQL DB)]
        FAISS[FAISS Vector Store]
    end

    subgraph ML & MLOps
        SENT[VADER Sentiment]
        EMB[all-MiniLM-L6-v2 Embeddings]
        CTR[CTR Training Pipeline]
        SHAP[SHAP Explanation Explainer]
        RAG[RAG Prompt Orchestrator]
        LLM[LLM Abstraction Providers]
        MLFLOW[MLflow Tracking Server]
    end

    FE -->|HTTP / JSON| API
    API --> AUTH
    API --> DB
    API --> FAISS
    API --> RAG
    API --> SHAP
    API --> CTR
    
    RAG --> LLM
    CTR --> MLFLOW
    
    CELERY -->|Ingestion / Training| DB
    CELERY -->|Index vectors| FAISS
    CELERY -->|Broker| REDIS
```

---

## 2. Database ER Diagram

The platform utilizes PostgreSQL as its primary transaction engine.

```mermaid
erDiagram
    UserProfile {
        int id PK
        int user_id FK "OneToOne User"
        string role "ADMIN | CUSTOMER | ANALYST"
        json preferred_brands
        json preferred_categories
        json purchase_history
        json search_history
        binary user_embedding
    }
    
    Product {
        int id PK
        string asin UK "Index"
        string title
        string brand
        json category
        text description
        string image_url
        float average_rating
        int review_count
        decimal price
        datetime created_at
    }

    Review {
        int id PK
        int product_id FK "Product"
        string reviewer_id "Index"
        text review_text
        int rating
        boolean verified_purchase
        int helpful_votes
        datetime review_date
        string sentiment
        float sentiment_score
        boolean embedding_generated
    }

    RecommendationHistory {
        int id PK
        int user_id FK "User"
        int product_id FK "Product"
        float ctr_score
        float similarity_score
        float popularity_score
        float final_score
        boolean clicked
        datetime timestamp
    }

    ProcessingLog {
        uuid job_id PK
        string status "IN_PROGRESS | SUCCESS | FAILED"
        int processed_chunks
        int total_records
        text error_message
        datetime created_at
    }

    UserProfile ||--|| User : has
    Product ||--o{ Review : contains
    UserProfile ||--o{ RecommendationHistory : logs
    Product ||--o{ RecommendationHistory : references
```

---

## 3. Core Pipelines & Workflows

### 3.1. Chunk-Based ETL Ingestion Pipeline

To process multi-gigabyte datasets (like Amazon Reviews 2023) without memory exhaustion, the platform employs a chunk-based ETL workflow:

```mermaid
sequenceDiagram
    participant Celery as Celery ETL Job
    participant Pandas as Pandas Chunk Reader
    participant PostgreSQL as PostgreSQL DB
    participant HF as SentenceTransformers (all-MiniLM-L6-v2)
    participant FAISS as FAISS Vector DB

    Celery->>Pandas: read_json(chunk_size=1000)
    activate Pandas
    Pandas-->>Celery: df_chunk
    deactivate Pandas

    Celery->>Celery: Clean texts (HTML, URLs, emojis)
    Celery->>Celery: Run VADER Sentiment Classifier
    Celery->>PostgreSQL: Bulk upsert Products & Reviews
    PostgreSQL-->>Celery: return inserted Review objects with primary keys (ids)

    Celery->>HF: batch encode review texts
    activate HF
    HF-->>Celery: dense embeddings (384-dim)
    deactivate HF

    Celery->>FAISS: add_with_ids(embeddings, review_ids)
    Celery->>PostgreSQL: update reviews set embedding_generated=True
    Celery->>Celery: update ProcessingLog progress checkpoint
```

---

### 3.2. Hybrid Recommendation Scoring Sequence

Recommendations are computed using a combined heuristic:
$$\text{Final Score} = 0.45 \times \text{Semantic Similarity} + 0.35 \times \text{CTR Probability} + 0.20 \times \text{Product Popularity}$$

```mermaid
sequenceDiagram
    participant User as React UI client
    participant View as Recommendations View
    participant Search as Semantic Search Service
    participant FAISS as FAISS Vector DB
    participant CTR as CTR Predictor
    participant Engine as Hybrid Engine

    User->>View: GET /api/recommend/?query=overheat
    activate View

    alt query is provided
        View->>Search: search_products(query)
        Search->>FAISS: search(query_vector)
        FAISS-->>Search: return matching reviews & similarity scores
        Search-->>View: return candidate products list
    else query is empty
        View->>View: Fetch products matching user preferences
    end

    View->>CTR: predict_probabilities(user, candidates)
    activate CTR
    CTR->>CTR: build feature matrix (match tags, ratings dev, brand pop)
    CTR-->>View: return array of click probabilities
    deactivate CTR

    View->>Engine: get_recommendations(candidates, similarity, CTR, popularity)
    activate Engine
    Engine->>Engine: normalize component scores
    Engine->>Engine: apply weights (0.45, 0.35, 0.20) and sort descending
    Engine-->>View: return ranked listings
    deactivate Engine

    View->>User: JSON response
    deactivate View
```

---

## 4. CTR Model Training & MLOps

During CTR model retraining:
1. **Label Generation**: Treats highly rated reviews (rating >= 4) or verified purchases as positive interactions (label=1). Generates synthetic unreviewed matches as negative interactions (label=0) to construct balanced classifiers.
2. **Model Selection**: Trains Logistic Regression, Random Forest, XGBoost, LightGBM, and CatBoost models.
3. **MLflow logging**: Parameters (estimators, learning rate, depth) and metrics (ROC-AUC, F1, Accuracy) are recorded in MLflow runs.
4. **Deploy**: The model with the highest ROC-AUC score is serialized as `models/best_ctr_model.pkl`.
