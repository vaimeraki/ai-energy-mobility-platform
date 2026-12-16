"""Unit tests for RTEEco2mixClient.

These tests never touch the network: requests.Session.get is replaced
with a stub so CI can run them with zero external dependencies. See
docs/DATA_SOURCES.md for what the real API returns.
"""

from __future__ import annotations

from datetime import date
from typing import Any
from unittest.mock import MagicMock

from ingestion.batch.rte.client import PAGE_SIZE, RTEEco2mixClient


def _mock_response(payload: dict[str, Any]) -> MagicMock:
    response = MagicMock()
    response.json.return_value = payload
    response.raise_for_status.return_value = None
    return response


def test_fetch_day_single_page() -> None:
    session = MagicMock()
    session.get.return_value = _mock_response(
        {
            "total_count": 2,
            "results": [
                {"date_heure": "2026-12-16T00:00:00+00:00", "taux_co2": 40},
                {"date_heure": "2026-12-16T00:15:00+00:00", "taux_co2": 41},
            ],
        }
    )

    client = RTEEco2mixClient(session=session)
    records = client.fetch_day(date(2026, 12, 16))

    assert len(records) == 2
    assert records[0]["taux_co2"] == 40
    session.get.assert_called_once()
    _, kwargs = session.get.call_args
    assert kwargs["params"]["refine"] == "date:2026-12-16"
    assert kwargs["params"]["offset"] == 0


def test_fetch_day_pages_until_exhausted() -> None:
    session = MagicMock()
    first_page = {
        "total_count": PAGE_SIZE + 1,
        "results": [{"date_heure": f"t{i}"} for i in range(PAGE_SIZE)],
    }
    second_page = {
        "total_count": PAGE_SIZE + 1,
        "results": [{"date_heure": "t_last"}],
    }
    session.get.side_effect = [_mock_response(first_page), _mock_response(second_page)]

    client = RTEEco2mixClient(session=session)
    records = client.fetch_day(date(2026, 12, 16))

    assert len(records) == PAGE_SIZE + 1
    assert session.get.call_count == 2
    offsets = [call.kwargs["params"]["offset"] for call in session.get.call_args_list]
    assert offsets == [0, PAGE_SIZE]


def test_fetch_day_empty_result_stops_pagination() -> None:
    session = MagicMock()
    session.get.return_value = _mock_response({"total_count": 0, "results": []})

    client = RTEEco2mixClient(session=session)
    records = client.fetch_day(date(2026, 12, 16))

    assert records == []
    session.get.assert_called_once()
