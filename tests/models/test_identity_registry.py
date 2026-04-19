from datetime import datetime

import pytest
from pydantic import ValidationError

from finance_data_collector.enums import AssetType, Market
from finance_data_collector.models.identity import (
    SharedCanonicalIdentityRegistry,
    SharedCanonicalIdentityRegistryEntry,
)


BASE_ENTRY = {
    "canonical_identity": {
        "canonical_id": "equity.cn.600519",
        "normalized_code": "600519",
        "symbol": "SH600519",
        "display_name": "贵州茅台",
        "asset_type": "equity",
        "market": "cn_a",
        "exchange": "SSE",
        "currency": "CNY",
        "timezone": "Asia/Shanghai",
    },
    "provider_symbols": {"akshare": "600519"},
    "primary_source": "akshare",
    "updated_at": "2026-04-19T09:30:00+08:00",
    "fallback_sources": ["efinance"],
    "snapshot_capability": True,
    "history_capability": True,
}

LEGACY_FLAT_ENTRY = {
    "canonical_id": "equity.cn.600519",
    "normalized_code": "600519",
    "symbol": "SH600519",
    "display_name": "贵州茅台",
    "asset_type": "equity",
    "market": "cn_a",
    "exchange": "SSE",
    "currency": "CNY",
    "timezone": "Asia/Shanghai",
    "provider_symbols": {"akshare": "600519"},
    "primary_source": "akshare",
    "updated_at": "2026-04-19T09:30:00+08:00",
    "fallback_sources": ["efinance"],
    "snapshot_capability": True,
    "history_capability": True,
}


@pytest.mark.parametrize(
    "missing_field",
    ["canonical_identity", "provider_symbols", "primary_source", "updated_at"],
)
def test_identity_registry_entry_requires_contract_fields(missing_field: str):
    payload = dict(BASE_ENTRY)
    payload.pop(missing_field)

    with pytest.raises(ValidationError):
        SharedCanonicalIdentityRegistryEntry.model_validate(payload)


def test_identity_registry_entry_rejects_empty_provider_symbols():
    payload = dict(BASE_ENTRY)
    payload["provider_symbols"] = {}

    with pytest.raises(ValidationError):
        SharedCanonicalIdentityRegistryEntry.model_validate(payload)


def test_shared_canonical_identity_registry_accepts_minimum_contract_shape():
    registry = SharedCanonicalIdentityRegistry.model_validate(
        {
            "schema_version": "2026-04-19.shared-runtime-v1",
            "generated_at": "2026-04-19T09:31:00+08:00",
            "entries": [BASE_ENTRY],
        }
    )

    entry = registry.entries[0]
    assert entry.canonical_identity.canonical_id == "equity.cn.600519"
    assert entry.canonical_identity.normalized_code == "600519"
    assert entry.canonical_identity.symbol == "SH600519"
    assert entry.canonical_identity.display_name == "贵州茅台"
    assert entry.canonical_identity.asset_type is AssetType.EQUITY
    assert entry.canonical_identity.market is Market.CN_A
    assert entry.provider_symbols == {"akshare": "600519"}
    assert entry.snapshot_capability is True
    assert entry.history_capability is True


def test_identity_registry_entry_accepts_legacy_flat_identity_shape():
    entry = SharedCanonicalIdentityRegistryEntry.model_validate(LEGACY_FLAT_ENTRY)

    assert entry.canonical_identity.canonical_id == "equity.cn.600519"
    assert entry.canonical_identity.normalized_code == "600519"
    assert entry.canonical_identity.symbol == "SH600519"
    assert entry.canonical_identity.display_name == "贵州茅台"
    assert entry.canonical_identity.asset_type is AssetType.EQUITY
    assert entry.canonical_identity.market is Market.CN_A
    assert entry.provider_symbols == {"akshare": "600519"}


def test_shared_canonical_identity_registry_accepts_legacy_records_alias():
    registry = SharedCanonicalIdentityRegistry.model_validate(
        {
            "schema_version": "2026-04-19.shared-runtime-v1",
            "generated_at": "2026-04-19T09:31:00+08:00",
            "records": [LEGACY_FLAT_ENTRY],
        }
    )

    assert len(registry.entries) == 1
    assert len(registry.records) == 1
    assert registry.entries[0].canonical_identity.canonical_id == "equity.cn.600519"


def test_identity_registry_entry_merge_keeps_newer_authoritative_metadata_when_older_entry_arrives_later():
    newer = SharedCanonicalIdentityRegistryEntry.model_validate(BASE_ENTRY)
    older = SharedCanonicalIdentityRegistryEntry.model_validate(
        {
            "canonical_identity": {
                **BASE_ENTRY["canonical_identity"],
                "symbol": "600519.SH",
                "display_name": "Kweichow Moutai Co., Ltd.",
            },
            "provider_symbols": {"legacyfeed": "600519.SH"},
            "primary_source": "legacyfeed",
            "updated_at": "2026-04-19T09:00:00+08:00",
            "fallback_sources": ["legacyfeed", "oldbackup"],
            "snapshot_capability": False,
            "history_capability": False,
        }
    )

    merged = newer.merged_with(older)

    assert merged.canonical_identity == newer.canonical_identity
    assert merged.primary_source == "akshare"
    assert merged.updated_at == datetime.fromisoformat("2026-04-19T09:30:00+08:00")
    assert merged.provider_symbols == {
        "akshare": "600519",
        "legacyfeed": "600519.SH",
    }
    assert merged.fallback_sources == ["efinance", "legacyfeed", "oldbackup"]
    assert merged.snapshot_capability is True
    assert merged.history_capability is True
