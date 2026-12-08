# FormTrust Auditor - Backend

FastAPI backend for FormTrust Auditor (P05).

## Quick start
```bash
cp .env.example .env
docker compose up --build
```

API: `http://localhost:8000` (OpenAPI: `/docs`)

## Local (without Docker)
```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r backend/requirements.txt
uvicorn app.main:app --app-dir backend --reload
```

## Tests
```bash
cd backend
pytest -q
```

## Evaluation
```bash
python evaluation/evaluate.py --predictions data/predictions_sample.json --labels data/labels_500_template.csv --baseline data/baseline_rules_sample.json
```

## Notes
- No real secrets committed. Use `.env` from `.env.example`.
- PII (email/phone) is pseudonymized (salted hash) for storage/indexing; raw values are not logged.
