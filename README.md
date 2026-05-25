# Clinical Trial Matcher

Deployable clinical trial matching app. Users submit a patient summary, the app extracts basic clinical attributes, searches ClinicalTrials.gov, ranks matching trials, explains eligibility signals, saves cases, and exports PDF reports.

## Features

- Unified FastAPI app serving both frontend and API
- Rule-based patient summary parser
- ClinicalTrials.gov API v2 integration
- Condition, location, recruitment status, and phase filters
- Ranked trial matches with explainable reasons and warnings
- Structured eligibility review with inclusion signals, possible exclusions, and red flags
- SQLite saved-case history
- PDF report export for saved cases

## Local Run

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m app.entrypoint
```

Open:

```text
http://127.0.0.1:8000
```

API docs:

```text
http://127.0.0.1:8000/docs
```

## Docker Run

```bash
docker compose up --build
```

Open:

```text
http://127.0.0.1:8000
```

The Docker setup stores SQLite data in a named volume.

## Environment Variables

```text
DATABASE_URL=sqlite:///./data/clinical_trials.db
CORS_ORIGINS=http://127.0.0.1:8000,http://localhost:8000
PORT=8000
```

For a hosted deployment, set `PORT` to the platform-provided value if required. The app reads it automatically.

## API Examples

```bash
curl -X POST "http://127.0.0.1:8000/match-trials" \
  -H "Content-Type: application/json" \
  -d '{
    "patient_summary": "52-year-old female with HER2-positive metastatic breast cancer, prior trastuzumab treatment, located in California.",
    "max_results": 10,
    "save": true,
    "condition_filter": "breast cancer",
    "location_filter": "California",
    "status_filter": "RECRUITING",
    "phase_filter": "PHASE1"
  }'
```

```bash
curl "http://127.0.0.1:8000/cases"
curl "http://127.0.0.1:8000/cases/1"
curl -o case-1-report.pdf "http://127.0.0.1:8000/cases/1/report.pdf"
```

## Deploy On Render

Use these settings for a Docker-based Render Web Service:

```text
Environment: Docker
Dockerfile Path: ./Dockerfile
Health Check Path: /health
```

Environment variables:

```text
DATABASE_URL=sqlite:////app/backend/data/clinical_trials.db
CORS_ORIGINS=*
```

For a stricter production setting, replace `*` with your deployed URL after Render gives you one.

After deploying, open `/ready` once to verify that the frontend file and database connection are both available:

```text
https://YOUR-APP.onrender.com/ready
```

For persistent saved cases on Render, attach a persistent disk mounted at:

```text
/app/backend/data
```

## Notes

This is not medical advice and should not be used for clinical decision-making. Trial eligibility must be reviewed by qualified clinical staff.
