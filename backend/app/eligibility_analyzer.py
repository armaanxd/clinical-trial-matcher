from __future__ import annotations

import re

from app.schemas import EligibilityReview, ParsedPatient, TrialSummary


RED_FLAG_PATTERNS = {
    "Brain/CNS metastases may be excluded": r"\b(CNS|central nervous system|brain)\s+metast",
    "Pregnancy or breastfeeding may be excluded": r"\b(pregnan|breastfeeding|lactating)\b",
    "Uncontrolled infection may be excluded": r"\buncontrolled infection|active infection\b",
    "Cardiac disease may be excluded": r"\bcardiac|cardiovascular|heart disease|LVEF\b",
    "Recent prior therapy may be restricted": r"\bprior (therapy|treatment|chemotherapy)|within \d+ (days|weeks)",
    "HIV or hepatitis may be excluded": r"\bHIV|hepatitis [BC]\b",
}


def analyze_eligibility(
    patient: ParsedPatient,
    trial: TrialSummary,
) -> EligibilityReview:
    eligibility_text = trial.eligibility or ""
    inclusion_text, exclusion_text = _split_eligibility(eligibility_text)
    searchable_text = " ".join(
        [
            trial.title,
            " ".join(trial.conditions),
            " ".join(trial.interventions),
            eligibility_text,
        ]
    )

    inclusion_points = _build_inclusion_points(patient, trial, searchable_text)
    exclusion_points = _build_exclusion_points(exclusion_text)
    red_flags = _build_red_flags(patient, exclusion_text)
    summary = _build_summary(inclusion_points, red_flags, eligibility_text)

    return EligibilityReview(
        summary=summary,
        inclusion_points=inclusion_points,
        exclusion_points=exclusion_points,
        red_flags=red_flags,
    )


def _split_eligibility(eligibility_text: str) -> tuple[str, str]:
    if not eligibility_text:
        return "", ""

    inclusion_match = re.search(
        r"inclusion criteria:?(.*?)(?:exclusion criteria:?|$)",
        eligibility_text,
        re.IGNORECASE | re.DOTALL,
    )
    exclusion_match = re.search(
        r"exclusion criteria:?(.*)$",
        eligibility_text,
        re.IGNORECASE | re.DOTALL,
    )
    return (
        inclusion_match.group(1).strip() if inclusion_match else eligibility_text,
        exclusion_match.group(1).strip() if exclusion_match else "",
    )


def _build_inclusion_points(
    patient: ParsedPatient,
    trial: TrialSummary,
    searchable_text: str,
) -> list[str]:
    points = []
    normalized_text = searchable_text.lower().replace("-", " ")

    if patient.condition and patient.condition.lower().replace("-", " ") in normalized_text:
        points.append(f"Disease area appears relevant: {patient.condition}")

    if patient.age is not None:
        if "18 years" in normalized_text or "18 years of age" in normalized_text:
            points.append(f"Age {patient.age} appears compatible with adult criteria")

    if patient.sex:
        if "sexes eligible for study: all" in normalized_text or "both males and females" in normalized_text:
            points.append("Sex criteria appear open to all participants")
        elif patient.sex in normalized_text:
            points.append(f"Sex criteria mention {patient.sex} participants")

    for biomarker in patient.biomarkers:
        normalized_biomarker = biomarker.lower().replace("-", " ")
        if normalized_biomarker in normalized_text:
            points.append(f"Biomarker appears in trial text: {biomarker}")

    if patient.location and any(
        patient.location.lower() in location.lower() for location in trial.locations
    ):
        points.append(f"Trial has a listed site in {patient.location}")

    if trial.status:
        points.append(f"Recruitment status: {trial.status}")

    return _dedupe(points)[:8]


def _build_exclusion_points(exclusion_text: str) -> list[str]:
    if not exclusion_text:
        return []

    points = []
    for item in _criteria_items(exclusion_text):
        lowered = item.lower()
        if any(
            keyword in lowered
            for keyword in [
                "pregnan",
                "metastases",
                "infection",
                "cardiac",
                "hepatitis",
                "hiv",
                "prior",
                "uncontrolled",
            ]
        ):
            points.append(_clean_criterion(item))
    return _dedupe(points)[:6]


def _build_red_flags(patient: ParsedPatient, exclusion_text: str) -> list[str]:
    red_flags = []
    for label, pattern in RED_FLAG_PATTERNS.items():
        if re.search(pattern, exclusion_text, re.IGNORECASE):
            red_flags.append(label)

    for treatment in patient.prior_treatments:
        if treatment.lower() in exclusion_text.lower():
            red_flags.append(f"Prior treatment mentioned in exclusions: {treatment}")

    return _dedupe(red_flags)[:6]


def _criteria_items(text: str) -> list[str]:
    items = []
    for line in text.splitlines():
        cleaned = line.strip().lstrip("*-0123456789. )")
        if len(cleaned) >= 24:
            items.append(cleaned)
    if items:
        return items

    return [part.strip() for part in re.split(r";|\.\s+", text) if len(part.strip()) >= 24]


def _clean_criterion(value: str) -> str:
    cleaned = re.sub(r"\s+", " ", value).strip()
    return cleaned[:240]


def _build_summary(
    inclusion_points: list[str],
    red_flags: list[str],
    eligibility_text: str,
) -> str:
    if not eligibility_text:
        return "No eligibility criteria were returned for structured review."
    if inclusion_points and red_flags:
        return "Relevant match signals found, but review red flags before considering this trial."
    if inclusion_points:
        return "Relevant match signals found in the trial record."
    if red_flags:
        return "Limited positive eligibility signals found; review red flags carefully."
    return "Eligibility text is available, but only limited structured signals were detected."


def _dedupe(values: list[str]) -> list[str]:
    seen = set()
    deduped = []
    for value in values:
        if value not in seen:
            seen.add(value)
            deduped.append(value)
    return deduped
