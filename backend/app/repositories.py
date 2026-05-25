from __future__ import annotations

from sqlalchemy import desc
from sqlalchemy.orm import Session

from app.models import SavedCase
from app.schemas import CaseDetail, CaseSummary, ParsedPatient, TrialFilters, TrialMatch


def create_case(
    db: Session,
    patient_summary: str,
    parsed_patient: ParsedPatient,
    matches: list[TrialMatch],
    filters: TrialFilters,
) -> SavedCase:
    saved_case = SavedCase(
        patient_summary=patient_summary,
        condition=parsed_patient.condition,
        location=parsed_patient.location,
        filters=filters.model_dump(),
        parsed_patient=parsed_patient.model_dump(),
        matches=[match.model_dump() for match in matches],
    )
    db.add(saved_case)
    db.commit()
    db.refresh(saved_case)
    return saved_case


def list_cases(db: Session, limit: int = 25) -> list[CaseSummary]:
    saved_cases = (
        db.query(SavedCase)
        .order_by(desc(SavedCase.created_at))
        .limit(limit)
        .all()
    )
    return [_to_case_summary(saved_case) for saved_case in saved_cases]


def get_case(db: Session, case_id: int) -> CaseDetail | None:
    saved_case = db.get(SavedCase, case_id)
    if saved_case is None:
        return None
    return _to_case_detail(saved_case)


def _to_case_summary(saved_case: SavedCase) -> CaseSummary:
    return CaseSummary(
        id=saved_case.id,
        patient_summary=saved_case.patient_summary,
        condition=saved_case.condition,
        location=saved_case.location,
        match_count=len(saved_case.matches),
        created_at=saved_case.created_at,
        filters=TrialFilters(**(saved_case.filters or {})),
    )


def _to_case_detail(saved_case: SavedCase) -> CaseDetail:
    return CaseDetail(
        **_to_case_summary(saved_case).model_dump(),
        parsed_patient=ParsedPatient(**saved_case.parsed_patient),
        matches=[TrialMatch(**match) for match in saved_case.matches],
    )
