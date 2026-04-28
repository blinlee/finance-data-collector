import pytest
from pydantic import ValidationError

from finance_data_collector.models.rule_packet import RulePacket


BASE_PACKET = {
    "schema_version": "2026-04-19.shared-runtime-v1",
    "master_id": "technical_analyst",
    "time_range": {
        "start_date": "2026-01-01",
        "end_date": "2026-01-31",
    },
    "input_refs": {
        "request": "request.json",
        "shared_snapshot": "shared_snapshot.json",
        "artifacts": ["dimensions/D1_quote_snapshot.json"],
    },
    "sub_analyses": {"trend": {"signal": "bullish"}},
    "key_metrics": {"close": 1700.0},
    "dimension_governance": {
        "D16": {
            "path_governance": {"fast_path": "available", "enrich_path": "runtime_failed"},
            "delivery_governance": {
                "artifact_contract": {
                    "dimension_id": "D16",
                    "mode": "single_artifact_plus_enrich_governance",
                    "separate_fast_path_artifact": False,
                    "separate_enrich_artifact": False,
                    "standard_run_artifacts": {
                        "digest": "dimensions/D16_external_macro_geopolitical_context.md",
                        "sidecar": "dimensions/D16_external_macro_events_index.json",
                    },
                    "reason": "standard run keeps the frozen digest+sidecar pair",
                }
            },
        }
    },
    "uncertainty_flags": ["news_latency"],
    "missing_data_flags": [],
}


def test_rule_packet_requires_explicit_allowlisted_artifact_refs():
    payload = dict(BASE_PACKET)
    payload["input_refs"] = {
        "request": "request.json",
        "shared_snapshot": "shared_snapshot.json",
    }

    with pytest.raises(ValidationError):
        RulePacket.model_validate(payload)


def test_rule_packet_rejects_directory_wide_artifact_ref():
    payload = dict(BASE_PACKET)
    payload["input_refs"] = {
        "request": "request.json",
        "shared_snapshot": "shared_snapshot.json",
        "artifacts": ["dimensions/"],
    }

    with pytest.raises(ValidationError):
        RulePacket.model_validate(payload)


def test_rule_packet_requires_time_range_or_run_scope_ref():
    payload = dict(BASE_PACKET)
    payload.pop("time_range")

    with pytest.raises(ValidationError):
        RulePacket.model_validate(payload)


def test_rule_packet_accepts_run_scope_ref_without_time_range_as_compatibility_fallback():
    payload = dict(BASE_PACKET)
    payload.pop("time_range")
    payload["run_scope_ref"] = "run:2026-04-19T09:30Z"

    packet = RulePacket.model_validate(payload)

    assert packet.run_scope_ref == "run:2026-04-19T09:30Z"
    assert packet.time_range is None


def test_rule_packet_keeps_allowlisted_artifact_refs_and_flags():
    packet = RulePacket.model_validate(BASE_PACKET)

    assert packet.master_id == "technical_analyst"
    assert packet.input_refs.artifacts == ["dimensions/D1_quote_snapshot.json"]
    assert packet.dimension_governance["D16"]["path_governance"]["fast_path"] == "available"
    assert packet.uncertainty_flags == ["news_latency"]
