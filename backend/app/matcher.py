from __future__ import annotations

import re

from app.eligibility_analyzer import analyze_eligibility
from app.schemas import ParsedPatient, TrialMatch, TrialSummary


def rank_trials(patient: ParsedPatient, trials: list[TrialSummary]) -> list[TrialMatch]:
    matches = [_score_trial(patient, trial) for trial in trials]
    return sorted(matches, key=lambda item: item.score, reverse=True)


def _score_trial(patient: ParsedPatient, trial: TrialSummary) -> TrialMatch:
    score = 0.0
    reasons: list[str] = []
    warnings: list[str] = []

    searchable_text = " ".join(
        [
            trial.title,
            " ".join(trial.conditions),
            " ".join(trial.interventions),
            " ".join(trial.locations),
            trial.eligibility or "",
        ]
    ).lower()

    if patient.condition and patient.condition.lower() in searchable_text:
        score += 40
        reasons.append(f"Condition matches: {patient.condition}")

    for biomarker in patient.biomarkers:
        if biomarker.lower().replace("-", " ") in searchable_text.replace("-", " "):
            score += 15
            reasons.append(f"Biomarker mentioned: {biomarker}")

    if patient.location and patient.location.lower() in searchable_text:
        score += 15
        reasons.append(f"Location mentioned: {patient.location}")

    if trial.status in {"RECRUITING", "NOT_YET_RECRUITING", "ACTIVE_NOT_RECRUITING"}:
        score += 15
        reasons.append(f"Study status is {trial.status}")
    elif trial.status:
        warnings.append(f"Study status is {trial.status}")

    if patient.age is not None and trial.eligibility:
        age_result = _check_age(patient.age, trial.eligibility)
        if age_result == "eligible":
            score += 10
            reasons.append("Age appears compatible with eligibility text")
        elif age_result == "possibly_ineligible":
            warnings.append("Age may conflict with eligibility text")

    if patient.sex and trial.eligibility:
        sex_result = _check_sex(patient.sex, trial.eligibility)
        if sex_result == "eligible":
            score += 5
            reasons.append("Sex appears compatible with eligibility text")
        elif sex_result == "possibly_ineligible":
            warnings.append("Sex may conflict with eligibility text")

    normalized_score = round(min(score, 100), 2)
    if not reasons:
        warnings.append("Limited explicit match signals found in returned trial data")

    return TrialMatch(
        trial=trial,
        score=normalized_score,
        match_reasons=reasons,
        warnings=warnings,
        eligibility_review=analyze_eligibility(patient, trial),
    )


def _check_age(age: int, eligibility: str) -> str:
    text = eligibility.lower()
    if "18 years" in text and age >= 18:
        return "eligible"
    pediatric_pattern = r"\b(children|pediatric|paediatric)\b|\bchild\b(?![-\s]?bearing)"
    if re.search(pediatric_pattern, text) and age >= 18:
        return "possibly_ineligible"
    return "unknown"


def _check_sex(sex: str, eligibility: str) -> str:
    text = eligibility.lower()
    if "sexes eligible for study: all" in text or "gender: all" in text:
        return "eligible"
    if sex == "female" and "female" in text:
        return "eligible"
    if sex == "male" and "male" in text:
        return "eligible"
    if sex == "female" and "male" in text and "female" not in text:
        return "possibly_ineligible"
    if sex == "male" and "female" in text and "male" not in text:
        return "possibly_ineligible"
    return "unknown"
