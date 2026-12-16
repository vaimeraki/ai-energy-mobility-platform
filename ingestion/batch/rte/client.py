"""Client for RTE's eco2mix-national-tr dataset via the ODRE Explore API.

ODRE (Open Data Reseaux Energies) re-publishes RTE's eco2mix feed
through OpenDataSoft's public Explore API v2.1 - no API key needed at
this volume. See docs/DATA_SOURCES.md for the portal links and license.

Important: the most recent few 15-minute slots of the "real-time" feed
are placeholders (every field except the day-ahead forecast is null)
because measurements for a slot land a few minutes after it happens.
This client always fetches one COMPLETED calendar day at a time, never
"the latest N records", so bronze never captures nulls that would have
filled in a few minutes later.
"""

from __future__ import annotations

from datetime import date
from typing import Any

import requests
from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

BASE_URL = "https://odre.opendatasoft.com/api/explore/v2.1/catalog/datasets"
DATASET = "eco2mix-national-tr"
PAGE_SIZE = 100  # ODRE Explore API v2.1 caps `limit` at 100 per request.


class RTEEco2mixClient:
    """Fetches one day of French national generation-mix data."""

    def __init__(self, session: requests.Session | None = None) -> None:
        self._session = session or requests.Session()

    @retry(
        retry=retry_if_exception_type(requests.exceptions.RequestException),
        stop=stop_after_attempt(4),
        wait=wait_exponential(multiplier=1, min=2, max=30),
        reraise=True,
    )
    def _fetch_page(self, day: date, offset: int) -> dict[str, Any]:
        params: dict[str, str | int] = {
            "refine": f"date:{day.isoformat()}",
            "order_by": "date_heure asc",
            "limit": PAGE_SIZE,
            "offset": offset,
        }
        response = self._session.get(
            f"{BASE_URL}/{DATASET}/records",
            params=params,
            timeout=30,
        )
        response.raise_for_status()
        page: dict[str, Any] = response.json()
        return page

    def fetch_day(self, day: date) -> list[dict[str, Any]]:
        """Return every record for ``day``, in ascending time order.

        Pages through the API defensively (offset += page length) even
        though a single day of this dataset (96 records at 15-minute
        resolution) fits in one page today - if RTE ever raises the
        resolution, this keeps working without a code change.
        """
        records: list[dict[str, Any]] = []
        offset = 0
        total_count: int | None = None

        while total_count is None or offset < total_count:
            page = self._fetch_page(day, offset)
            total_count = page["total_count"]
            batch: list[dict[str, Any]] = page["results"]
            if not batch:
                break
            records.extend(batch)
            offset += len(batch)

        return records
