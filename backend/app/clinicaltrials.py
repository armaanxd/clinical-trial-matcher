from __future__ import annotations

from typing import Any

import httpx

from app.schemas import ParsedPatient, TrialFilters, TrialSummary


BASE_URL = "https://clinicaltrials.gov/api/v2/studies"


async def search_trials(
    patient: ParsedPatient,
    filters: TrialFilters,
    max_results: int = 10,
) -> list[TrialSummary]:
    query = _build_query(patient, filters)
    upstream_page_size = max_results
    if filters.phase or filters.location:
        upstream_page_size = min(max_results * 5, 50)

    params: dict[str, Any] = {
        "format": "json",
        "pageSize": upstream_page_size,
        "query.term": query,
    }

    condition = filters.condition or patient.condition
    if condition:
        params["query.cond"] = condition

    if filters.status:
        params["filter.overallStatus"] = filters.status

    async with httpx.AsyncClient(timeout=15.0) as client:
        response = await client.get(BASE_URL, params=params)
        response.raise_for_status()
        payload = response.json()

    trials = [_study_to_summary(study) for study in payload.get("studies", [])]
    return _apply_local_filters(trials, filters)[:max_results]


def _build_query(patient: ParsedPatient, filters: TrialFilters) -> str:
    terms = []
    condition = filters.condition or patient.condition
    if condition:
        terms.append(condition)
    terms.extend(patient.biomarkers)
    location = filters.location or patient.location
    if location:
        terms.append(location)
    return " ".join(terms) or "cancer"


def _apply_local_filters(
    trials: list[TrialSummary],
    filters: TrialFilters,
) -> list[TrialSummary]:
    filtered_trials = trials
    if filters.location:
        location = filters.location.lower()
        filtered_trials = [
            trial
            for trial in filtered_trials
            if any(location in trial_location.lower() for trial_location in trial.locations)
        ]
    if filters.phase:
        phase = filters.phase.lower()
        filtered_trials = [
            trial
            for trial in filtered_trials
            if trial.phase and phase in trial.phase.lower().replace(" ", "")
        ]
    return filtered_trials


def _study_to_summary(study: dict[str, Any]) -> TrialSummary:
    protocol = study.get("protocolSection", {})
    identification = protocol.get("identificationModule", {})
    status = protocol.get("statusModule", {})
    design = protocol.get("designModule", {})
    conditions = protocol.get("conditionsModule", {})
    arms = protocol.get("armsInterventionsModule", {})
    contacts = protocol.get("contactsLocationsModule", {})
    eligibility = protocol.get("eligibilityModule", {})

    nct_id = identification.get("nctId", "unknown")
    locations = []
    for location in contacts.get("locations", []) or []:
        city = location.get("city")
        state = location.get("state")
        country = location.get("country")
        locations.append(", ".join(part for part in [city, state, country] if part))

    phases = design.get("phases") or []
    interventions = [
        item.get("name")
        for item in arms.get("interventions", []) or []
        if item.get("name")
    ]

    return TrialSummary(
        nct_id=nct_id,
        title=identification.get("briefTitle")
        or identification.get("officialTitle")
        or "Untitled study",
        status=status.get("overallStatus"),
        phase=", ".join(phases) if phases else None,
        conditions=conditions.get("conditions") or [],
        interventions=interventions,
        locations=locations,
        eligibility=eligibility.get("eligibilityCriteria"),
        url=f"https://clinicaltrials.gov/study/{nct_id}",
    )
