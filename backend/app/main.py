from __future__ import annotations

from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException, Response
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware
from httpx import HTTPError
from sqlalchemy.orm import Session

from app.clinicaltrials import search_trials
from app.config import get_cors_allow_credentials, get_cors_origins
from app.database import check_database, create_tables, get_db
from app.matcher import rank_trials
from app.patient_parser import parse_patient_summary
from app.pdf_report import build_case_report_pdf
from app.repositories import create_case, get_case, list_cases
from app.schemas import CaseDetail, CaseSummary, MatchRequest, MatchResponse, TrialFilters


app = FastAPI(
    title="Clinical Trial Matcher API",
    description="Prototype API for parsing patient summaries and ranking ClinicalTrials.gov studies.",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=get_cors_origins(),
    allow_credentials=get_cors_allow_credentials(),
    allow_methods=["*"],
    allow_headers=["*"],
)

FRONTEND_INDEX = Path(__file__).resolve().parents[2] / "frontend" / "index.html"


@app.on_event("startup")
def on_startup() -> None:
    create_tables()


@app.get("/", include_in_schema=False)
def frontend() -> FileResponse:
    return FileResponse(FRONTEND_INDEX)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/ready")
def ready() -> dict[str, str]:
    check_database()
    if not FRONTEND_INDEX.exists():
        raise HTTPException(status_code=500, detail="Frontend index.html not found")
    return {"status": "ready"}


@app.post("/match-trials", response_model=MatchResponse)
async def match_trials(
    request: MatchRequest,
    db: Session = Depends(get_db),
) -> MatchResponse:
    parsed_patient = parse_patient_summary(request.patient_summary)
    filters = TrialFilters(
        condition=_clean_filter_value(request.condition_filter),
        location=_clean_filter_value(request.location_filter),
        status=_clean_filter_value(request.status_filter),
        phase=_clean_filter_value(request.phase_filter),
    )

    try:
        trials = await search_trials(
            parsed_patient,
            filters=filters,
            max_results=request.max_results,
        )
    except HTTPError as exc:
        raise HTTPException(
            status_code=502,
            detail=f"ClinicalTrials.gov request failed: {exc}",
        ) from exc

    matches = rank_trials(parsed_patient, trials)
    case_id = None
    if request.save:
        saved_case = create_case(
            db,
            request.patient_summary,
            parsed_patient,
            matches,
            filters,
        )
        case_id = saved_case.id

    return MatchResponse(
        parsed_patient=parsed_patient,
        matches=matches,
        case_id=case_id,
        filters=filters,
    )


@app.get("/cases", response_model=list[CaseSummary])
def saved_cases(
    limit: int = 25,
    db: Session = Depends(get_db),
) -> list[CaseSummary]:
    return list_cases(db, limit=limit)


@app.get("/cases/{case_id}", response_model=CaseDetail)
def saved_case(
    case_id: int,
    db: Session = Depends(get_db),
) -> CaseDetail:
    case_detail = get_case(db, case_id)
    if case_detail is None:
        raise HTTPException(status_code=404, detail="Saved case not found")
    return case_detail


@app.get("/cases/{case_id}/report.pdf")
def saved_case_report(
    case_id: int,
    db: Session = Depends(get_db),
) -> Response:
    case_detail = get_case(db, case_id)
    if case_detail is None:
        raise HTTPException(status_code=404, detail="Saved case not found")

    pdf = build_case_report_pdf(case_detail)
    return Response(
        content=pdf,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="clinical-trial-case-{case_id}.pdf"'
        },
    )


def _clean_filter_value(value: str | None) -> str | None:
    if value is None:
        return None
    stripped = value.strip()
    return stripped or None
