"""Shared configuration for ingestion jobs.

Loads settings from environment variables (populated from ``.env`` via
python-dotenv). Centralized here so every ingestion source (RTE, ADEME,
SNCF, ...) configures its MinIO connection the same way instead of each
reinventing it.
"""

from __future__ import annotations

import os
from dataclasses import dataclass

from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class MinioSettings:
    endpoint: str
    access_key: str
    secret_key: str
    secure: bool
    raw_bucket: str


def get_minio_settings() -> MinioSettings:
    """Read MinIO connection settings from the environment.

    Raises:
        RuntimeError: if a required variable is missing, so a
            misconfigured environment fails fast and loudly instead of
            quietly connecting to the wrong place (or nowhere).
    """
    access_key = os.getenv("MINIO_ROOT_USER")
    secret_key = os.getenv("MINIO_ROOT_PASSWORD")
    if not access_key or not secret_key:
        raise RuntimeError(
            "MINIO_ROOT_USER / MINIO_ROOT_PASSWORD are not set. "
            "Copy .env.example to .env and fill them in."
        )
    return MinioSettings(
        endpoint=os.getenv("MINIO_ENDPOINT", "localhost:9000"),
        access_key=access_key,
        secret_key=secret_key,
        secure=os.getenv("MINIO_SECURE", "false").lower() == "true",
        raw_bucket=os.getenv("MINIO_RAW_BUCKET", "aem-raw"),
    )
