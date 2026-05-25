from __future__ import annotations

import os


def get_cors_origins() -> list[str]:
    raw_origins = os.getenv("CORS_ORIGINS", "")
    origins = [origin.strip() for origin in raw_origins.split(",") if origin.strip()]
    if origins:
        return origins

    return [
        "http://127.0.0.1:8000",
        "http://localhost:8000",
    ]


def get_cors_allow_credentials() -> bool:
    return "*" not in get_cors_origins()


def get_port() -> int:
    return int(os.getenv("PORT", "8000"))
