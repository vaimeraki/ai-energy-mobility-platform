# RTE éCO2mix batch ingestion (Phase 1 — implemented)

Pulls French national electricity generation-mix data (15-minute resolution)
from RTE's éCO2mix feed, via the public ODRE Explore API — no API key
required. See `../../../docs/DATA_SOURCES.md` for portal links and license.

## Run it

```
python -m ingestion.batch.rte.ingest                # ingests yesterday
python -m ingestion.batch.rte.ingest --date 2026-12-16
```

Requires the local lakehouse running (`make docker-up` + `make minio-setup`)
and `.env` populated with `MINIO_ROOT_USER` / `MINIO_ROOT_PASSWORD` /
`MINIO_ENDPOINT`.

## What it does

- `client.py` — `RTEEco2mixClient` fetches one *completed* calendar day of
  records (paginated, retried with backoff via `tenacity`). Deliberately
  never fetches "the latest N records" — the newest few 15-minute slots of
  the real-time feed are forecast-only placeholders until a few minutes
  after they happen.
- `ingest.py` — CLI entrypoint. Fetches a day, wraps it with ingestion
  metadata, and writes it as one JSON file to the `aem-raw` MinIO bucket at
  `source=rte/dataset=eco2mix-national-tr/date=YYYY-MM-DD/records.json`.
  Idempotent: re-running for the same date just overwrites that file.

This is bronze-layer (raw) ingestion — records are landed exactly as RTE
returns them, including any quirks in the source data (e.g. one field,
`hydraulique_fil_eau_eclusee`, is sometimes a string instead of a number).
Cleaning and typing happens in the bronze→silver transform (Phase 3), not
here — that's the medallion architecture principle: bronze stores what the
source actually said, not a cleaned-up guess at what it meant.

Unit tests: `../../../tests/ingestion/batch/rte/test_client.py` (mocked,
no network needed).
