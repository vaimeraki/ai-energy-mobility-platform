"""CLI entrypoint: pull one day of RTE eco2mix data into the raw (bronze) zone.

Usage:
    python -m ingestion.batch.rte.ingest                # yesterday (default)
    python -m ingestion.batch.rte.ingest --date 2026-12-16
"""

from __future__ import annotations

import argparse
import logging
from datetime import date, timedelta

from ingestion.batch.rte.client import DATASET, RTEEco2mixClient
from ingestion.common.storage import put_json, utcnow_iso

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--date",
        type=date.fromisoformat,
        default=date.today() - timedelta(days=1),
        help="Calendar day to ingest, YYYY-MM-DD (default: yesterday).",
    )
    return parser.parse_args()


def run(day: date) -> None:
    logger.info("Fetching RTE eco2mix national data for %s", day)
    client = RTEEco2mixClient()
    records = client.fetch_day(day)
    logger.info("Fetched %d records for %s", len(records), day)

    if not records:
        logger.warning("No records returned for %s - nothing written", day)
        return

    payload = {
        "source": "rte",
        "dataset": DATASET,
        "date": day.isoformat(),
        "fetched_at": utcnow_iso(),
        "record_count": len(records),
        "records": records,
    }
    key = f"source=rte/dataset={DATASET}/date={day.isoformat()}/records.json"
    bucket = put_json(key, payload)
    logger.info("Wrote %d records to %s/%s", len(records), bucket, key)


if __name__ == "__main__":
    run(parse_args().date)
