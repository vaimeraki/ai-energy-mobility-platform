"""Minimal helpers for writing raw (bronze) data into MinIO.

Phase 1 only needs "write this JSON payload idempotently to this key" -
no reads, no deletes. Keeping this file small on purpose: it is the one
place every ingestion source goes through to touch the lakehouse, so it
stays easy to review and easy to swap out later for an Azure Blob client.
"""

from __future__ import annotations

import io
import json
from datetime import datetime, timezone
from typing import Any

from minio import Minio
from minio.error import S3Error

from ingestion.common.config import get_minio_settings


def get_client() -> Minio:
    settings = get_minio_settings()
    return Minio(
        settings.endpoint,
        access_key=settings.access_key,
        secret_key=settings.secret_key,
        secure=settings.secure,
    )


def put_json(key: str, payload: dict[str, Any], bucket: str | None = None) -> str:
    """Write ``payload`` as a JSON object at ``key`` in the raw bucket.

    Overwrites whatever was at ``key`` before. That is deliberate: raw
    ingestion is idempotent by design (re-running the same day's job
    should always produce the same bronze file, not a second copy).

    Returns the bucket the object was written to, for logging.
    """
    settings = get_minio_settings()
    bucket = bucket or settings.raw_bucket
    client = get_client()

    if not client.bucket_exists(bucket):
        raise RuntimeError(
            f"Bucket '{bucket}' does not exist. Run 'make minio-setup' first."
        )

    body = json.dumps(payload, ensure_ascii=False, indent=2).encode("utf-8")
    try:
        client.put_object(
            bucket,
            key,
            data=io.BytesIO(body),
            length=len(body),
            content_type="application/json",
        )
    except S3Error as exc:
        raise RuntimeError(f"Failed to write {bucket}/{key} to MinIO: {exc}") from exc

    return bucket


def utcnow_iso() -> str:
    """Current UTC time as an ISO 8601 string, for 'fetched_at' stamps."""
    return datetime.now(timezone.utc).isoformat()
