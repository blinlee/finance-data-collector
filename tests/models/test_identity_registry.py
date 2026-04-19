import pytest
from pydantic import ValidationError

from finance_data_collector.models.identity import (
    IdentityRegistryRecord,
    SharedCanonicalIdentityRegistry,
)


BASE_RECORD = {
    "canonical_id": "equity.cn.600519",
    "symbol": "SH600519",
    "display_name": "贵州茅台",
    "asset_type": "equity",
    "market": "cn_a",
    "provider_symbols": {"akshare": "600519"},
    "primary_source": "akshare",
    "updated_at": "2026-04-19T09:30:00+08:00",
}


@pytest.mark.parametrize(
    "missing_field",
    ["canonical_id", "symbol", "display_name", "provider_symbols"],
)
def test_identity_registry_record_requires_contract_fields(missing_field: str):
    payload = dict(BASE_RECORD)
    payload.pop(missing_field)

    with pytest.raises(ValidationError):
        IdentityRegistryRecord.model_validate(payload)


def test_identity_registry_record_rejects_empty_provider_symbols():
    payload = dict(BASE_RECORD)
    payload["provider_symbols"] = {}

    with pytest.raises(ValidationError):
        IdentityRegistryRecord.model_validate(payload)


def test_shared_canonical_identity_registry_accepts_minimum_contract_shape():
    registry = SharedCanonicalIdentityRegistry.model_validate(
        {
            "schema_version": "2026-04-19.shared-runtime-v1",
            "generated_at": "2026-04-19T09:31:00+08:00",
            "records": [BASE_RECORD],
        }
    )

    record = registry.records[0]
    assert record.canonical_id == "equity.cn.600519"
    assert record.symbol == "SH600519"
    assert record.display_name == "贵州茅台"
    assert record.provider_symbols == {"akshare": "600519"}
