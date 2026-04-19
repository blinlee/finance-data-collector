import pytest
from pydantic import ValidationError

from finance_data_collector.models.request import Request


BASE_TARGET = {
    "handle_type": "ticker",
    "value": "SH600519",
}


def test_request_requires_explicit_target_handle():
    with pytest.raises(ValidationError):
        Request.model_validate(
            {
                "schema_version": "2026-04-19.shared-runtime-v1",
                "start_date": "2026-01-01",
                "end_date": "2026-01-31",
            }
        )


def test_request_rejects_partial_date_window():
    with pytest.raises(ValidationError):
        Request.model_validate(
            {
                "schema_version": "2026-04-19.shared-runtime-v1",
                "target": BASE_TARGET,
                "start_date": "2026-01-01",
            }
        )


def test_request_accepts_explicit_target_handle_and_scope_hints_without_time_scope():
    request = Request.model_validate(
        {
            "schema_version": "2026-04-19.shared-runtime-v1",
            "target": BASE_TARGET,
            "runtime_hints": {
                "selected_dimensions": ["D1", "D2"],
                "selected_consumers": ["technical_analyst"],
            },
        }
    )

    assert request.target.handle_type == "ticker"
    assert request.target.value == "SH600519"
    assert request.runtime_hints.selected_dimensions == ["D1", "D2"]
    assert request.runtime_hints.selected_consumers == ["technical_analyst"]


def test_request_accepts_as_of_scope_when_present():
    request = Request.model_validate(
        {
            "schema_version": "2026-04-19.shared-runtime-v1",
            "target": BASE_TARGET,
            "as_of": "2026-01-31",
        }
    )

    assert request.as_of.isoformat() == "2026-01-31"
