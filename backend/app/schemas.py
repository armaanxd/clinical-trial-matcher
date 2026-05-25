from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class TrialFilters(BaseModel):
    condition: Optional[str] = None
    location: Optional[str] = None
    status: Optional[str] = None
    phase: Optional[str] = None


class MatchRequest(BaseModel):
    patient_summary: str = Field(..., min_length=10)
    max_results: int = Field(default=10, ge=1, le=50)
    save: bool = False
    condition_filter: Optional[str] = None
    location_filter: Optional[str] = None
    status_filter: Optional[str] = None
    phase_filter: Optional[str] = None


class ParsedPatient(BaseModel):
    age: Optional[int] = None
    sex: Optional[str] = None
    condition: Optional[str] = None
    biomarkers: list[str] = Field(default_factory=list)
    location: Optional[str] = None
    prior_treatments: list[str] = Field(default_factory=list)


class TrialSummary(BaseModel):
    nct_id: str
    title: str
    status: Optional[str] = None
    phase: Optional[str] = None
    conditions: list[str] = Field(default_factory=list)
    interventions: list[str] = Field(default_factory=list)
    locations: list[str] = Field(default_factory=list)
    eligibility: Optional[str] = None
    url: str


class EligibilityReview(BaseModel):
    summary: str
    inclusion_points: list[str] = Field(default_factory=list)
    exclusion_points: list[str] = Field(default_factory=list)
    red_flags: list[str] = Field(default_factory=list)


class TrialMatch(BaseModel):
    trial: TrialSummary
    score: float
    match_reasons: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    eligibility_review: EligibilityReview = Field(
        default_factory=lambda: EligibilityReview(
            summary="No structured eligibility review available.",
        )
    )


class MatchResponse(BaseModel):
    parsed_patient: ParsedPatient
    matches: list[TrialMatch]
    case_id: Optional[int] = None
    filters: TrialFilters = Field(default_factory=TrialFilters)


class CaseSummary(BaseModel):
    id: int
    patient_summary: str
    condition: Optional[str] = None
    location: Optional[str] = None
    match_count: int
    created_at: datetime
    filters: TrialFilters = Field(default_factory=TrialFilters)


class CaseDetail(CaseSummary):
    parsed_patient: ParsedPatient
    matches: list[TrialMatch]
