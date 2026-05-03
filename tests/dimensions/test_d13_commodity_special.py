from __future__ import annotations

from datetime import datetime

from finance_data_collector.dimensions.base import StructuredDimensionArtifact
from finance_data_collector.dimensions.d13_commodity_special import build_d13
from finance_data_collector.dimensions.registry import registry_by_dimension, load_owner_binding
from finance_data_collector.enums import CoverageStatus
from finance_data_collector.models.identity import TargetContext


def test_d13_has_first_class_dimension_module() -> None:
    artifact = build_d13(
        TargetContext(
            canonical_id="equity.cn_a.600519",
            symbol="SH600519",
            display_name="Kweichow Moutai",
            asset_type="equity",
            market="cn_a",
            exchange="SH",
            currency="CNY",
            timezone="Asia/Shanghai",
        ),
        run_id="run_demo_001",
    )
    assert artifact.metadata.dimension_id == "D13"


def test_d13_uses_applicability_context_skeleton_in_decontaminated_state(
    fake_a_share_equity: TargetContext,
    as_of: datetime,
):
    owner = load_owner_binding(registry_by_dimension()["D13"].owner_binding)
    artifact = owner(
        type("Ctx", (), {"target_context": fake_a_share_equity, "run_id": "run_demo_001", "as_of": as_of})()
    ).artifact

    assert isinstance(artifact, StructuredDimensionArtifact)
    assert artifact.metadata.dimension_id == 'D13'
    assert artifact.metadata.path == 'dimensions/D13_commodity_special.json'
    assert artifact.coverage_status is CoverageStatus.NOT_APPLICABLE
    assert artifact.data == {
        'applicability_context': {
            'applicable': False,
            'reason': 'Commodity-special coverage is outside the current A/H phase-1 scope.',
            'expected_asset_types': ['commodity', 'commodity_fund', 'resource_equity_proxy'],
            'current_target_asset_type': 'equity',
        }
    }


def test_d13_module_matches_orchestrator_owner_output(
    fake_a_share_equity: TargetContext,
    as_of: datetime,
):
    artifact = build_d13(fake_a_share_equity, run_id="run_demo_001", as_of=as_of)
    owner = load_owner_binding(registry_by_dimension()["D13"].owner_binding)
    orchestrator_artifact = owner(
        type("Ctx", (), {"target_context": fake_a_share_equity, "run_id": "run_demo_001", "as_of": as_of})()
    ).artifact

    assert artifact.metadata.dimension_id == orchestrator_artifact.metadata.dimension_id
    assert artifact.metadata.path == orchestrator_artifact.metadata.path
    assert artifact.coverage_status == orchestrator_artifact.coverage_status
    assert artifact.data == orchestrator_artifact.data
    assert artifact.state.missing_reasons == orchestrator_artifact.state.missing_reasons
