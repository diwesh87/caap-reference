# Quickstart

## Docker (3 commands)

```bash
cp .env.example .env
docker compose up --build
python data/seed_db.py   # optional: populate the dashboard with the 200-resume synthetic dataset
```

- API + Swagger UI: http://localhost:8000/docs
- Dashboard: http://localhost:3000
- CAAP metrics: http://localhost:8000/metrics/caap

## Local development (without Docker)

Backend:

```bash
cd caap-reference
python -m venv .venv
.venv/Scripts/activate   # or `source .venv/bin/activate` on macOS/Linux
pip install -e .
cp .env.example .env
uvicorn caap.api.main:app --reload
```

(`pyproject.toml` is Poetry-formatted; `poetry install` works identically if you have Poetry.)

Seed the database and run the test suite:

```bash
python data/generate_dataset.py   # regenerate the synthetic dataset (optional — one is already committed)
python data/seed_db.py
pytest --cov=caap --cov-report=term-missing
```

Frontend:

```bash
cd frontend
npm install
npm run dev
```

## First things to try

1. Open Swagger UI (`/docs`) and `POST /decisions` with a synthetic resume — response includes the
   decision, confidence zone, and explanation together.
2. `GET /audit/{decision_id}` with the `decision_id` from step 1 — full reconstruction.
3. `POST /appeal` against that decision, then `GET /appeal/metrics`.
4. `GET /metrics/caap` — check `confidence_floor_compliance`. It should read `1.0`. If it doesn't,
   something is wrong with Acc.4 enforcement — see [`caap-metrics.md`](../../caap-spec/spec/caap-metrics.md).
5. Open the dashboard and watch the decision feed populate as you submit resumes from the "Submit
   synthetic resume" form or from the API directly.
