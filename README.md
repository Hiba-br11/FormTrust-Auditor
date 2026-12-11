# FormTrust Auditor

> A secure, explainable platform for detecting duplicate and suspicious form submissions.

FormTrust Auditor combines a FastAPI backend, a React/TypeScript web interface, deterministic validation rules, and an optional LightGBM model to help analysts identify suspicious submissions, review alerts, and maintain an auditable decision history.

## Overview

Organizations often receive large volumes of form submissions containing duplicates, invalid data, automated entries, or other suspicious patterns. FormTrust Auditor provides an end-to-end workflow to:

- Import submission data from CSV files.
- Validate and normalize personal-data fields.
- Score submissions using rules and, when available, a LightGBM model.
- Rank the most suspicious submissions for analyst review.
- Compare rule-based and model-based Precision@20 metrics.
- Record review decisions and audit events.
- Export analyzed submissions for downstream use.

The system is designed to keep raw personal information out of logs and to return masked contact details in review-oriented API responses.

## Key Features

### Submission analysis

- CSV import with required-field validation.
- Duplicate and suspicious-submission detection.
- Hybrid scoring using business rules and optional ML inference.
- Explainable results with up to three reasons per alert.
- Top-20 ranking of the highest-scoring submissions.

### Analyst dashboard

- KPI cards for analyzed submissions, duplicates, and suspicious records.
- Weekly activity visualization.
- Rule-versus-model Precision@20 comparison when metrics are available.
- CSV preview before analysis begins.
- Review workflow for changing submission status.
- Export of analyzed submissions.

### Authentication and governance

- JWT-based authentication.
- Role-based access control for `Admin`, `Analyste`, and `Lecteur` users.
- Admin-only user creation.
- Audit logging for logins, imports, user creation, and reviews.
- Salted hashing/pseudonymization for stored PII identifiers.

### Machine learning pipeline

- Reproducible synthetic-data generation.
- Feature engineering for validity, text, behavior, and duplicate signals.
- LightGBM binary classification.
- Feature-importance and SHAP-related output artifacts.
- Safe rules-based fallback when the model artifact is unavailable.

## Architecture

```text
┌──────────────────────────┐
│ React + TypeScript + Vite│
│ Material UI + Recharts   │
└────────────┬─────────────┘
             │ REST / JWT
             ▼
┌──────────────────────────┐
│ FastAPI application      │
│ Auth · Import · Review   │
│ Stats · Export · Health  │
└───────┬──────────┬───────┘
        │          │
        ▼          ▼
┌────────────┐  ┌──────────────────┐
│ PostgreSQL │  │ Rules + LightGBM │
│ audit data │  │ scoring service  │
└────────────┘  └──────────────────┘
```

## Technology Stack

| Layer | Technologies |
|---|---|
| Frontend | React 19, TypeScript, Vite, Material UI, Recharts, Papa Parse |
| Backend | Python, FastAPI, SQLAlchemy, Pydantic |
| Database | PostgreSQL 16, `pg_trgm` |
| Authentication | JWT, Passlib/Bcrypt |
| Machine learning | LightGBM, NumPy, Pandas |
| Testing | Pytest, FastAPI TestClient |
| Local orchestration | Docker Compose |

## Repository Structure

```text
FormTrust/
├── backend/
│   ├── app/
│   │   ├── api/routes/          # Authentication and submission endpoints
│   │   ├── core/                # Configuration, security, normalization
│   │   ├── db/                  # Database session and initialization
│   │   ├── models/              # SQLAlchemy entities
│   │   ├── schemas/             # API request/response schemas
│   │   └── services/            # Import, scoring, rules, and ML services
│   ├── tests/                   # API and ML integration tests
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/FormTrust-Auditor/
│   └── formtrust-front/         # React web application
├── scripts/
│   ├── data/                    # Synthetic dataset generation
│   └── ml/                      # Feature engineering and model training
├── data/                        # Input and generated datasets
├── models/                      # Model artifacts and feature metadata
├── results/outputs/             # Predictions and evaluation outputs
├── evaluation/                  # Evaluation utilities
├── docs/                        # Progress and test documentation
├── docker-compose.yml
└── .env.example
```

## Quick Start with Docker

### Prerequisites

- Docker Desktop with Docker Compose.
- Git.

### 1. Configure the environment

```bash
cp .env.example .env
```

On Windows PowerShell, copy the file with:

```powershell
Copy-Item .env.example .env
```

Before using the application beyond local development, replace the placeholder values for `SECRET_KEY`, `PII_HASH_SALT`, `POSTGRES_PASSWORD`, `ADMIN_EMAIL`, and `ADMIN_PASSWORD`.

### 2. Start the backend and database

```bash
docker compose up --build
```

The services will be available at:

- API: <http://localhost:8000>
- Swagger UI: <http://localhost:8000/docs>
- ReDoc: <http://localhost:8000/redoc>
- Health check: <http://localhost:8000/health>

Stop the services with:

```bash
docker compose down
```

To remove the persisted local PostgreSQL volume as well:

```bash
docker compose down -v
```

> The final command deletes local database data. Use it only when that is intended.

## Run the Backend Locally

Create and activate a virtual environment, then install the dependencies:

```bash
python -m venv .venv
```

Windows:

```powershell
.venv\Scripts\Activate.ps1
```

macOS/Linux:

```bash
source .venv/bin/activate
```

Install packages and start the API:

```bash
pip install -r backend/requirements.txt
uvicorn app.main:app --app-dir backend --reload
```

A PostgreSQL instance must be running and `DATABASE_URL` must point to it. The Docker Compose setup is the simplest way to provide the database locally.

## Run the Frontend Locally

The frontend is located at `frontend/FormTrust-Auditor/formtrust-front`:

```bash
cd frontend/FormTrust-Auditor/formtrust-front
npm install
```

Create a local environment file based on the example in `frontend/FormTrust-Auditor/.env.example`, then configure the API URL:

```env
VITE_API_URL=http://localhost:8000
VITE_USE_MOCK=false
```

Start the development server:

```bash
npm run dev
```

Useful frontend commands:

```bash
npm run build
npm run lint
npm run preview
```

For UI-only development, mock mode can be enabled with `VITE_USE_MOCK=true`.

## Machine Learning Pipeline

The ML workflow can be run end to end with:

```bash
python scripts/data/generate_synthetic_data.py
python scripts/ml/feature_engineering.py \
  --input data/synthetic/synthetic_dataset.csv \
  --output data/synthetic/feature_matrix.csv \
  --duplicate-ids data/synthetic/duplicate_ids.json
python scripts/ml/train_lightgbm.py \
  --features data/synthetic/feature_matrix.csv \
  --duplicate-ids data/synthetic/duplicate_ids.json \
  --top-n 20
```

Typical generated artifacts include:

- `data/synthetic/synthetic_dataset.csv`
- `data/synthetic/feature_matrix.csv`
- `data/synthetic/duplicate_ids.json`
- `models/formtrust_lgbm_model.txt`
- `models/feature_importance.csv`
- `models/training_params.json`
- `results/outputs/predictions_subset.json`

The API loads the model artifact when available. If it cannot be loaded, scoring continues with the deterministic rules engine so that analysis remains available.

### Model limitations

The included training data is synthetic and intentionally small. Its evaluation results are useful for validating the pipeline, not for claiming production-level model quality. Before deployment, retrain and validate the model with representative, consented data and establish thresholds appropriate for the target workflow.

## API Overview

Interactive and machine-readable API documentation is available at `/docs` when the backend is running.

| Method | Endpoint | Access | Purpose |
|---|---|---|---|
| `GET` | `/health` | Public | Report database and model health |
| `POST` | `/auth/login` | Public | Authenticate with JSON credentials |
| `POST` | `/auth/token` | Public | OAuth2-compatible token endpoint |
| `POST` | `/login` | Public | Backward-compatible login response |
| `POST` | `/auth/users` | Admin | Create a user |
| `POST` | `/import` | Admin, Analyste | Import and analyze a CSV file |
| `GET` | `/stats` | All authenticated roles | Retrieve dashboard statistics |
| `GET` | `/top20` | All authenticated roles | Retrieve highest-scoring submissions |
| `GET` | `/submissions/{id}` | All authenticated roles | Retrieve one submission |
| `POST` | `/revue/{id}` | Admin, Analyste | Record a review decision |
| `GET` | `/export` | Admin, Analyste | Export analyzed submissions |

For CSV imports, the frontend validates the required columns `nom`, `email`, and `telephone` before upload. Additional fields such as address, date, IP address, user agent, message, and form-fill duration can contribute to analysis when present.

## Testing

Run the backend test suite from the repository root:

```bash
pytest -q backend/tests
```

The tests cover:

- Health and authentication contracts.
- Role-based authorization.
- CSV import, ranking, statistics, and review workflows.
- Feature-contract compatibility with the saved model metadata.
- Rules fallback when the ML artifact is unavailable.
- Hybrid rules-plus-model scoring.

## Security Notes

- Never use the placeholder secrets from `.env.example` in a shared or production environment.
- Do not commit `.env` files, credentials, private keys, or real PII.
- Use HTTPS and a restricted CORS policy in production.
- Store database credentials in a secret manager or deployment secret store.
- Review retention, access, and deletion requirements before processing real personal data.
- Treat model scores as decision support; retain appropriate human review and monitoring.

## Documentation

- [`QUICK_START.md`](QUICK_START.md) — ML pipeline quick start.
- [`docs/README.md`](docs/README.md) — Data-generation and ML documentation.
- [`docs/PROGRESS.md`](docs/PROGRESS.md) — Project progress and implementation notes.
- [`docs/TEST_RESULTS.md`](docs/TEST_RESULTS.md) — Pipeline test results and evaluation details.
- [`scripts/ml/README.md`](scripts/ml/README.md) — ML component documentation.

## Contributors

This project was designed and developed by:

| Contributor | Responsibilities |
|---|---|
| Eya Ghadhoun | Backend architecture, API, authentication, and integration |
| Hiba Braham | Frontend interface and dashboard |
| Omar Nasreddine Zouari | Data engineering, machine learning, testing, and documentation |

## License

No license has been declared yet. Add a `LICENSE` file before distributing the project publicly.

---

Built for explainable, auditable form-submission quality analysis.
