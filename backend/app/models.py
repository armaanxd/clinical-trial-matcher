from __future__ import annotations

from datetime import datetime
from typing import Optional

from sqlalchemy import JSON, DateTime, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class SavedCase(Base):
    __tablename__ = "saved_cases"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    patient_summary: Mapped[str] = mapped_column(Text, nullable=False)
    condition: Mapped[Optional[str]] = mapped_column(String(255), nullable=True, index=True)
    location: Mapped[Optional[str]] = mapped_column(String(255), nullable=True, index=True)
    filters: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    parsed_patient: Mapped[dict] = mapped_column(JSON, nullable=False)
    matches: Mapped[list] = mapped_column(JSON, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
        nullable=False,
        index=True,
    )
