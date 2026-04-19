import pytest
from pydantic import ValidationError

from finance_data_collector.enums import CoverageStatus
from finance_data_collector.models.shared_snapshot import SharedSnapshot, SharedSnapshotMetadata


TARGET_CONTEXT = {
    "canonical_id": "equity.cn.600519",
    "symbol": "SH600519",
    "display_name": "贵州茅台",
    "asset_type": "equity",
    "market": "cn_a",
    "exchange": "SSE",
}

BASE_SNAPSHOT = {
    "schema_version": "2026-04-19.shared-runtime-v1",
    "run_id": "run_001",
    "request_ref": "request.json",
    "generated_at": "2026-04-19T09:45:00+08:00",
    "market_data": {"quote": {"last_price": 1700.0}},
    "financial_data": {},
    "news_or_sentiment": {},
    "metadata": {
        "target_context": TARGET_CONTEXT,
        "identity_registry_ref": "shared/shared_canonical_identity_registry.json",
        "dimension_artifacts": [
            {
                "dimension_id": "D1",
                "artifact_id": "D1.quote_snapshot",
                "path": "dimensions/D1_quote_snapshot.json",
                "format": "json",
            }
        ],
    },
    "data_sources": {"primary": ["akshare"]},
    "coverage": {
        "datasets": {"quote": "available"},
        "dimensions": {"D1": "available"},
    },
}


def test_shared_snapshot_requires_target_context():
    payload = dict(BASE_SNAPSHOT)
    payload["metadata"] = {"dimension_artifacts": []}

    with pytest.raises(ValidationError):
        SharedSnapshot.model_validate(payload)


def test_shared_snapshot_rejects_semantically_empty_payload():
    payload = dict(BASE_SNAPSHOT)
    payload["market_data"] = {}
    payload["data_sources"] = {}
    payload["metadata"] = {
        "target_context": TARGET_CONTEXT,
        "dimension_artifacts": [],
    }
    payload["coverage"] = {"datasets": {}, "dimensions": {}}

    with pytest.raises(ValidationError):
        SharedSnapshot.model_validate(payload)


def test_shared_snapshot_retains_target_context_and_dimension_refs():
    snapshot = SharedSnapshot.model_validate(BASE_SNAPSHOT)

    assert snapshot.metadata.target_context.canonical_id == "equity.cn.600519"
    assert snapshot.metadata.identity_registry_ref == "shared/shared_canonical_identity_registry.json"
    assert snapshot.metadata.dimension_artifacts[0].artifact_id == "D1.quote_snapshot"
    assert snapshot.coverage.dimensions["D1"] is CoverageStatus.AVAILABLE


def test_shared_snapshot_metadata_declares_identity_registry_ref_contract_field():
    assert "identity_registry_ref" in SharedSnapshotMetadata.model_fields


def test_shared_snapshot_coverage_accepts_gated_before_enablement_dimension_truth():
    payload = dict(BASE_SNAPSHOT)
    payload["coverage"] = {
        "datasets": {"quote": "available"},
        "dimensions": {"D1": "available", "D6": "gated_before_enablement"},
    }

    snapshot = SharedSnapshot.model_validate(payload)

    assert snapshot.coverage.dimensions["D6"] == "gated_before_enablement"


def test_shared_snapshot_coverage_accepts_not_attempted_dimension_truth():
    payload = dict(BASE_SNAPSHOT)
    payload["coverage"] = {
        "datasets": {"quote": "available"},
        "dimensions": {"D1": "not_attempted_yet", "D12": "not_attempted_yet"},
    }

    snapshot = SharedSnapshot.model_validate(payload)

    assert snapshot.coverage.dimensions["D1"] == "not_attempted_yet"
    assert snapshot.coverage.dimensions["D12"] == "not_attempted_yet"
