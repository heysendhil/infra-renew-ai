"""Minimal environment-based configuration foundation.

No setting here is required for the health endpoint to function.
Values are read from environment variables with safe, non-secret
defaults; nothing here is a real credential.
"""

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    app_name: str = "InfraRenew AI"
    environment: str = os.getenv("ENVIRONMENT", "development")
    database_url: str = os.getenv(
        "DATABASE_URL",
        "postgresql+psycopg://postgres:postgres@localhost:5432/infrarenew",
    )


def get_settings() -> Settings:
    return Settings()
