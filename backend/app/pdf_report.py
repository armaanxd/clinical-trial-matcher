from __future__ import annotations

import textwrap
from datetime import datetime

from app.schemas import CaseDetail, TrialMatch


PAGE_WIDTH = 612
PAGE_HEIGHT = 792
MARGIN = 54
LINE_HEIGHT = 14
BODY_SIZE = 10
TITLE_SIZE = 16


def build_case_report_pdf(case_detail: CaseDetail) -> bytes:
    lines = _case_report_lines(case_detail)
    pages = _paginate(lines)
    return _write_pdf(pages)


def _case_report_lines(case_detail: CaseDetail) -> list[tuple[str, int]]:
    patient = case_detail.parsed_patient
    filters = case_detail.filters
    lines: list[tuple[str, int]] = [
        ("Clinical Trial Matching Report", TITLE_SIZE),
        (f"Case ID: {case_detail.id}", BODY_SIZE),
        (f"Generated: {datetime.utcnow().strftime('%Y-%m-%d %H:%M UTC')}", BODY_SIZE),
        ("", BODY_SIZE),
        ("Patient Summary", 12),
        (case_detail.patient_summary, BODY_SIZE),
        ("", BODY_SIZE),
        ("Parsed Patient", 12),
        (f"Age: {patient.age or 'Unknown'}", BODY_SIZE),
        (f"Sex: {patient.sex or 'Unknown'}", BODY_SIZE),
        (f"Condition: {patient.condition or 'Unknown'}", BODY_SIZE),
        (f"Biomarkers: {_list_value(patient.biomarkers)}", BODY_SIZE),
        (f"Location: {patient.location or 'Unknown'}", BODY_SIZE),
        (f"Prior treatments: {_list_value(patient.prior_treatments)}", BODY_SIZE),
        ("", BODY_SIZE),
        ("Search Filters", 12),
        (f"Condition: {filters.condition or 'Any'}", BODY_SIZE),
        (f"Location: {filters.location or 'Any'}", BODY_SIZE),
        (f"Status: {filters.status or 'Any'}", BODY_SIZE),
        (f"Phase: {filters.phase or 'Any'}", BODY_SIZE),
        ("", BODY_SIZE),
        (f"Ranked Trials ({len(case_detail.matches)})", 12),
    ]

    for index, match in enumerate(case_detail.matches, start=1):
        lines.extend(_trial_lines(index, match))

    lines.extend(
        [
            ("", BODY_SIZE),
            ("Disclaimer", 12),
            (
                "This report is an educational prototype and is not medical advice. "
                "Trial eligibility must be reviewed by qualified clinical staff.",
                BODY_SIZE,
            ),
        ]
    )
    return lines


def _trial_lines(index: int, match: TrialMatch) -> list[tuple[str, int]]:
    trial = match.trial
    review = match.eligibility_review
    lines: list[tuple[str, int]] = [
        ("", BODY_SIZE),
        (f"{index}. {trial.title}", 12),
        (f"NCT ID: {trial.nct_id}", BODY_SIZE),
        (f"Score: {match.score}", BODY_SIZE),
        (f"Status: {trial.status or 'Unknown'}", BODY_SIZE),
        (f"Phase: {trial.phase or 'Unknown'}", BODY_SIZE),
        (f"Conditions: {_list_value(trial.conditions)}", BODY_SIZE),
        (f"Locations: {_list_value(trial.locations[:8])}", BODY_SIZE),
        (f"URL: {trial.url}", BODY_SIZE),
        ("Match Reasons", 11),
    ]
    lines.extend((f"- {item}", BODY_SIZE) for item in match.match_reasons or ["None detected."])
    lines.append(("Warnings", 11))
    lines.extend((f"- {item}", BODY_SIZE) for item in match.warnings or ["None detected."])
    lines.append(("Eligibility Review", 11))
    lines.append((review.summary, BODY_SIZE))
    lines.append(("Likely matched", 10))
    lines.extend((f"- {item}", BODY_SIZE) for item in review.inclusion_points or ["None detected."])
    lines.append(("Possible exclusions", 10))
    lines.extend((f"- {item}", BODY_SIZE) for item in review.exclusion_points or ["None detected."])
    lines.append(("Red flags", 10))
    lines.extend((f"- {item}", BODY_SIZE) for item in review.red_flags or ["None detected."])
    return lines


def _paginate(lines: list[tuple[str, int]]) -> list[list[tuple[str, int]]]:
    pages: list[list[tuple[str, int]]] = []
    current_page: list[tuple[str, int]] = []
    y = PAGE_HEIGHT - MARGIN

    for text, size in lines:
        wrapped_lines = _wrap_text(text, size)
        for wrapped in wrapped_lines:
            if y < MARGIN:
                pages.append(current_page)
                current_page = []
                y = PAGE_HEIGHT - MARGIN
            current_page.append((wrapped, size))
            y -= LINE_HEIGHT if size <= BODY_SIZE else LINE_HEIGHT + 2

    if current_page:
        pages.append(current_page)
    return pages


def _wrap_text(text: str, size: int) -> list[str]:
    if not text:
        return [""]
    width = 84 if size <= BODY_SIZE else 68
    return textwrap.wrap(_sanitize(text), width=width) or [""]


def _write_pdf(pages: list[list[tuple[str, int]]]) -> bytes:
    objects: list[bytes] = []
    objects.append(b"<< /Type /Catalog /Pages 2 0 R >>")

    page_object_ids = [3 + index * 2 for index in range(len(pages))]
    kids = " ".join(f"{page_id} 0 R" for page_id in page_object_ids)
    objects.append(f"<< /Type /Pages /Kids [{kids}] /Count {len(pages)} >>".encode("ascii"))

    for page_index, page in enumerate(pages):
        page_id = page_object_ids[page_index]
        content_id = page_id + 1
        content = _page_content(page)
        objects.append(
            (
                f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {PAGE_WIDTH} {PAGE_HEIGHT}] "
                f"/Resources << /Font << /F1 << /Type /Font /Subtype /Type1 "
                f"/BaseFont /Helvetica >> >> >> /Contents {content_id} 0 R >>"
            ).encode("ascii")
        )
        objects.append(
            b"<< /Length " + str(len(content)).encode("ascii") + b" >>\nstream\n"
            + content
            + b"\nendstream"
        )

    pdf = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for index, obj in enumerate(objects, start=1):
        offsets.append(len(pdf))
        pdf.extend(f"{index} 0 obj\n".encode("ascii"))
        pdf.extend(obj)
        pdf.extend(b"\nendobj\n")

    xref_offset = len(pdf)
    pdf.extend(f"xref\n0 {len(objects) + 1}\n".encode("ascii"))
    pdf.extend(b"0000000000 65535 f \n")
    for offset in offsets[1:]:
        pdf.extend(f"{offset:010d} 00000 n \n".encode("ascii"))
    pdf.extend(
        (
            f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\n"
            f"startxref\n{xref_offset}\n%%EOF\n"
        ).encode("ascii")
    )
    return bytes(pdf)


def _page_content(page: list[tuple[str, int]]) -> bytes:
    commands = []
    y = PAGE_HEIGHT - MARGIN
    for text, size in page:
        commands.append(f"BT /F1 {size} Tf {MARGIN} {y} Td ({_escape_pdf(text)}) Tj ET")
        y -= LINE_HEIGHT if size <= BODY_SIZE else LINE_HEIGHT + 2
    return "\n".join(commands).encode("ascii")


def _escape_pdf(value: str) -> str:
    return _sanitize(value).replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def _sanitize(value: object) -> str:
    return str(value).encode("ascii", errors="replace").decode("ascii")


def _list_value(values: list[str]) -> str:
    return ", ".join(values) if values else "None found"
