from __future__ import annotations

import re

from app.schemas import ParsedPatient


BIOMARKER_PATTERNS = {
    "HER2-positive": r"\bHER2(?:[\s-]*(?:positive|pos)|\+)\b",
    "HER2-negative": r"\bHER2[\s-]*(?:negative|neg)\b",
    "ER-positive": r"\bER(?:[\s-]*(?:positive|pos)|\+)\b",
    "ER-negative": r"\bER[\s-]*(?:negative|neg)\b",
    "PR-positive": r"\bPR(?:[\s-]*(?:positive|pos)|\+)\b",
    "PR-negative": r"\bPR[\s-]*(?:negative|neg)\b",
    "BRCA1": r"\bBRCA1\b",
    "BRCA2": r"\bBRCA2\b",
    "EGFR": r"\bEGFR\b",
    "ALK": r"\bALK\b",
    "KRAS": r"\bKRAS\b",
    "BRAF": r"\bBRAF\b",
    "PD-L1": r"\bPD[\s-]?L1\b",
}

SEX_PATTERNS = {
    "female": r"\b(female|woman|women|girl)\b",
    "male": r"\b(male|man|men|boy)\b",
}

COMMON_CONDITIONS = [
    "metastatic breast cancer",
    "breast cancer",
    "triple-negative breast cancer",
    "melanoma",
    "metastatic melanoma",
    "type 2 diabetes",
    "diabetes",
    "hypertension",
    "lung cancer",
    "non-small cell lung cancer",
    "colorectal cancer",
    "prostate cancer",
    "ovarian cancer",
    "leukemia",
    "lymphoma",
]

US_STATES = [
    "Alabama",
    "Alaska",
    "Arizona",
    "Arkansas",
    "California",
    "Colorado",
    "Connecticut",
    "Delaware",
    "Florida",
    "Georgia",
    "Hawaii",
    "Idaho",
    "Illinois",
    "Indiana",
    "Iowa",
    "Kansas",
    "Kentucky",
    "Louisiana",
    "Maine",
    "Maryland",
    "Massachusetts",
    "Michigan",
    "Minnesota",
    "Mississippi",
    "Missouri",
    "Montana",
    "Nebraska",
    "Nevada",
    "New Hampshire",
    "New Jersey",
    "New Mexico",
    "New York",
    "North Carolina",
    "North Dakota",
    "Ohio",
    "Oklahoma",
    "Oregon",
    "Pennsylvania",
    "Rhode Island",
    "South Carolina",
    "South Dakota",
    "Tennessee",
    "Texas",
    "Utah",
    "Vermont",
    "Virginia",
    "Washington",
    "West Virginia",
    "Wisconsin",
    "Wyoming",
]


def parse_patient_summary(summary: str) -> ParsedPatient:
    text = summary.strip()
    lower_text = text.lower()

    age = _extract_age(lower_text)
    sex = _extract_sex(lower_text)
    condition = _extract_condition(lower_text)
    biomarkers = _extract_biomarkers(text)
    location = _extract_location(text)
    prior_treatments = _extract_prior_treatments(text)

    return ParsedPatient(
        age=age,
        sex=sex,
        condition=condition,
        biomarkers=biomarkers,
        location=location,
        prior_treatments=prior_treatments,
    )


def _extract_age(text: str) -> int | None:
    patterns = [
        r"\b(\d{1,3})[\s-]*year[\s-]*old\b",
        r"\b(\d{1,3})[\s-]*yo\b",
        r"\bage[:\s]+(\d{1,3})\b",
    ]
    for pattern in patterns:
        match = re.search(pattern, text)
        if match:
            age = int(match.group(1))
            if 0 < age < 120:
                return age
    return None


def _extract_sex(text: str) -> str | None:
    for sex, pattern in SEX_PATTERNS.items():
        if re.search(pattern, text, re.IGNORECASE):
            return sex
    return None


def _extract_condition(text: str) -> str | None:
    for condition in sorted(COMMON_CONDITIONS, key=len, reverse=True):
        if condition in text:
            return condition

    cancer_match = re.search(r"\b([a-z\s-]+ cancer)\b", text)
    if cancer_match:
        return cancer_match.group(1).strip()
    return None


def _extract_biomarkers(text: str) -> list[str]:
    biomarkers = []
    for label, pattern in BIOMARKER_PATTERNS.items():
        if re.search(pattern, text, re.IGNORECASE):
            biomarkers.append(label)
    return biomarkers


def _extract_location(text: str) -> str | None:
    for state in US_STATES:
        if re.search(rf"\b{re.escape(state)}\b", text, re.IGNORECASE):
            return state

    location_match = re.search(
        r"\b(?:located in|from|near|in)\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)?)\b",
        text,
    )
    if location_match:
        return location_match.group(1)
    return None


def _extract_prior_treatments(text: str) -> list[str]:
    match = re.search(
        r"\b(?:prior|previous|treated with|after)\s+([A-Za-z0-9\s,+-]+?)(?:\.|,|;|$)",
        text,
        re.IGNORECASE,
    )
    if not match:
        return []

    raw_treatments = re.split(r",|\band\b", match.group(1))
    return [t.strip() for t in raw_treatments if t.strip()]
