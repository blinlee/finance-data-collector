from __future__ import annotations

from datetime import datetime

import pytest

from finance_data_collector.dimensions.d6_fund_flow import D6_PUBLIC_ADAPTER, build_d6, build_d6_from_public
from finance_data_collector.enums import CoverageStatus
from finance_data_collector.models.identity import TargetContext
from finance_data_collector.providers.base import ActivationPolicy, ProviderRole, ProvenanceClass


def test_d6_public_adapter_stub_is_explicit(fake_a_share_equity: TargetContext, as_of: datetime):
    artifact = build_d6_from_public(
        fake_a_share_equity,
        run_id="run_demo_001",
        as_of=as_of,
        flow_snapshot={"main_force_net_inflow": 98000000},
    )

    assert D6_PUBLIC_ADAPTER.provider_id == "akshare"
    assert D6_PUBLIC_ADAPTER.dimension_id == artifact.metadata.dimension_id
    assert artifact.sources[0].provider_id == D6_PUBLIC_ADAPTER.provider_id
    assert artifact.sources[0].role is ProviderRole.PRIMARY
    assert artifact.sources[0].activation_policy is ActivationPolicy.DEFAULT_ENABLED
    assert artifact.sources[0].provenance is ProvenanceClass.PUBLIC_API


def test_d6_index_target_is_not_applicable(fake_index_target: TargetContext, as_of: datetime):
    artifact = build_d6(fake_index_target, run_id="run_demo_001", as_of=as_of)

    assert artifact.metadata.dimension_id == "D6"
    assert artifact.coverage_status is CoverageStatus.NOT_APPLICABLE
    assert artifact.state.missing_reasons == ["fund flow semantics do not apply to index targets in P1"]
    assert artifact.data["flow_snapshot"] == {}
    assert artifact.sources == []


def test_d6_hk_equity_without_strong_public_route_returns_source_gap(
    fake_hk_equity: TargetContext,
    as_of: datetime,
):
    artifact = build_d6(fake_hk_equity, run_id="run_demo_001", as_of=as_of)

    assert artifact.coverage_status is CoverageStatus.SOURCE_GAP
    assert artifact.state.missing_reasons == ["public fund flow route did not return usable data"]
    assert "weaker_public_route" in artifact.state.uncertainty_flags
    assert artifact.data["flow_snapshot"] == {}
    assert artifact.fallback is None


def test_d6_etf_gap_preserves_governance_gated_fallback_context(fake_etf_target: TargetContext, as_of: datetime):
    artifact = build_d6(fake_etf_target, run_id="run_demo_001", as_of=as_of)

    assert artifact.coverage_status is CoverageStatus.SOURCE_GAP
    assert artifact.state.missing_reasons == ["public fund flow route did not return usable data"]
    assert artifact.fallback is not None
    assert artifact.fallback.fallback_provider == "jin10_etf_flows"
    assert artifact.fallback.fallback_allowed is False
    assert "gated_fallback_withheld" in artifact.state.uncertainty_flags


def test_d6_a_share_equity_payload_returns_available_artifact(
    fake_a_share_equity: TargetContext,
    as_of: datetime,
):
    artifact = build_d6(
        fake_a_share_equity,
        run_id="run_demo_001",
        as_of=as_of,
        flow_snapshot={"main_force_net_inflow": 98000000, "super_large_order_ratio": 0.18},
        period_flows={"5d": 123000000, "20d": 654000000},
    )

    assert artifact.coverage_status is CoverageStatus.AVAILABLE
    assert artifact.data["flow_snapshot"]["main_force_net_inflow"] == 98000000
    assert artifact.data["period_flows"]["20d"] == 654000000
    assert artifact.data["participant_breakdown"] == {}


def test_d6_malformed_payload_types_degrade_to_honest_source_gap(
    fake_a_share_equity: TargetContext,
    as_of: datetime,
):
    artifact = build_d6(
        fake_a_share_equity,
        run_id="run_demo_001",
        as_of=as_of,
        flow_snapshot="bad-shape",
        period_flows=["bad-shape"],
        participant_breakdown="bad-shape",
    )

    assert artifact.coverage_status is CoverageStatus.SOURCE_GAP
    assert artifact.state.missing_reasons == ["public fund flow route did not return usable data"]
    assert artifact.data == {
        "flow_snapshot": {},
        "period_flows": {},
        "participant_breakdown": {},
    }


def test_d6_malformed_derived_metrics_are_normalized_without_crashing(
    fake_a_share_equity: TargetContext,
    as_of: datetime,
):
    artifact = build_d6(
        fake_a_share_equity,
        run_id="run_demo_001",
        as_of=as_of,
        flow_snapshot={"main_force_net_inflow": 98000000},
        derived_metrics="bad-shape",
    )

    assert artifact.coverage_status is CoverageStatus.AVAILABLE
    assert artifact.derived_metrics == {}


@pytest.mark.parametrize(
    "payload",
    [
        {"flow_snapshot": {"note": "temporarily unavailable"}},
        {"participant_breakdown": {"status": "temporarily unavailable"}},
    ],
)
def test_d6_note_or_status_only_payloads_do_not_report_available(
    fake_a_share_equity: TargetContext,
    as_of: datetime,
    payload: dict[str, object],
):
    artifact = build_d6(fake_a_share_equity, run_id="run_demo_001", as_of=as_of, **payload)

    assert artifact.coverage_status is CoverageStatus.SOURCE_GAP
    assert artifact.state.missing_reasons == ["public fund flow route did not return usable data"]
    assert artifact.data == {
        "flow_snapshot": {},
        "period_flows": {},
        "participant_breakdown": {},
    }


def test_d6_representative_literals_degrade_to_honest_source_gap(
    fake_a_share_equity: TargetContext,
    as_of: datetime,
):
    artifact = build_d6(
        fake_a_share_equity,
        run_id="run_demo_001",
        as_of=as_of,
        flow_snapshot={"main_force_net_inflow": "Representative fund flow"},
        period_flows={"5d": "sample/demo period flow"},
        participant_breakdown={"northbound": "demo placeholder participant"},
    )

    assert artifact.coverage_status is CoverageStatus.SOURCE_GAP
    assert artifact.state.missing_reasons == ["public fund flow route did not return usable data"]
    assert artifact.data == {
        "flow_snapshot": {},
        "period_flows": {},
        "participant_breakdown": {},
    }
