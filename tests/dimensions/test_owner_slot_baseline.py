from __future__ import annotations

import importlib
from datetime import datetime, timezone

from finance_data_collector.dimensions.contracts import digest_sidecar_to_result, structured_artifact_to_result
from finance_data_collector.dimensions.d11_sentiment_digest import build_d11
from finance_data_collector.dimensions.d13_commodity_special import build_d13
from finance_data_collector.dimensions.registry import DIMENSION_REGISTRY
from finance_data_collector.enums import CoverageStatus
from finance_data_collector.models.identity import TargetContext


def test_every_registry_owner_binding_resolves_to_a_real_symbol() -> None:
    for entry in DIMENSION_REGISTRY:
        module = importlib.import_module(entry.owner_binding.module_path)
        assert hasattr(module, entry.owner_binding.symbol_name), entry.dimension


def test_d11_owner_slot_can_emit_canonical_dimension_result_envelope(tmp_path) -> None:
    target_context = TargetContext(
        canonical_id="equity.cn_a.600519",
        symbol="SH600519",
        display_name="Kweichow Moutai",
        asset_type="equity",
        market="cn_a",
        exchange="SH",
        currency="CNY",
        timezone="Asia/Shanghai",
    )
    _digest_path, sidecar = build_d11(
        target_context,
        run_id="run_demo_001",
        output_dir=tmp_path,
        as_of=datetime(2026, 5, 2, tzinfo=timezone.utc),
    )

    result = digest_sidecar_to_result(sidecar)

    assert result.dimension == "D11"
    assert result.status is CoverageStatus.SOURCE_GAP
    assert result.output_artifact is not None
    assert result.provider_trace_declared_absent is True


def test_d13_owner_slot_can_emit_canonical_dimension_result_envelope(fake_a_share_equity: TargetContext) -> None:
    artifact = build_d13(fake_a_share_equity, run_id="run_demo_001")

    result = structured_artifact_to_result(artifact)

    assert result.dimension == "D13"
    assert result.status is CoverageStatus.NOT_APPLICABLE
    assert result.output_artifact is not None
    assert result.provider_trace_declared_absent is True
