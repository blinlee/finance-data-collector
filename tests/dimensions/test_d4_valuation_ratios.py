from __future__ import annotations

from datetime import datetime

from finance_data_collector.dimensions.d4_valuation_ratios import D4_PUBLIC_ADAPTER, build_d4, build_d4_from_public
from finance_data_collector.enums import CoverageStatus
from finance_data_collector.models.identity import TargetContext


def test_d4_public_adapter_stub_is_explicit(fake_a_share_equity: TargetContext, as_of: datetime):
    artifact = build_d4_from_public(
        fake_a_share_equity,
        run_id="run_demo_001",
        as_of=as_of,
        ratios={"pe_ttm": 28.5},
    )

    assert D4_PUBLIC_ADAPTER.provider_id == "akshare"
    assert D4_PUBLIC_ADAPTER.dimension_id == artifact.metadata.dimension_id
    assert artifact.sources[0].provider_id == D4_PUBLIC_ADAPTER.provider_id


def test_d4_builder_keeps_ratio_payload_for_equity(fake_a_share_equity: TargetContext, as_of: datetime):
    artifact = build_d4(
        fake_a_share_equity,
        run_id="run_demo_001",
        as_of=as_of,
        ratios={"pe_ttm": 28.5, "pb": 10.2, "dividend_yield": 0.015},
    )

    assert artifact.metadata.dimension_id == "D4"
    assert artifact.coverage_status is CoverageStatus.AVAILABLE
    assert artifact.data["valuation_basis"] == "issuer_direct"
    assert artifact.data["ratios"]["pe_ttm"] == 28.5
    assert artifact.data["ratios"]["dividend_yield"] == 0.015
    assert artifact.derived_metrics == {}


def test_d4_index_without_public_ratio_route_is_source_gap_not_not_applicable(
    fake_index_target: TargetContext,
    as_of: datetime,
):
    artifact = build_d4(fake_index_target, run_id="run_demo_001", as_of=as_of)

    assert artifact.coverage_status is CoverageStatus.SOURCE_GAP
    assert artifact.state.coverage_status is CoverageStatus.SOURCE_GAP
    assert artifact.state.missing_reasons == ["public valuation ratio route did not return usable data"]
    assert artifact.data["valuation_basis"] == "index_aggregate_or_proxy"
    assert artifact.data["ratios"] == {}


def test_d4_malformed_public_payload_degrades_to_honest_source_gap(
    fake_a_share_equity: TargetContext,
    as_of: datetime,
):
    artifact = build_d4(
        fake_a_share_equity,
        run_id="run_demo_001",
        as_of=as_of,
        ratios="bad-shape",
    )

    assert artifact.coverage_status is CoverageStatus.SOURCE_GAP
    assert artifact.state.missing_reasons == ["public valuation ratio route did not return usable data"]
    assert artifact.data == {"valuation_basis": "issuer_direct", "ratios": {}}


def test_d4_malformed_derived_metrics_are_normalized_without_crashing(
    fake_a_share_equity: TargetContext,
    as_of: datetime,
):
    artifact = build_d4(
        fake_a_share_equity,
        run_id="run_demo_001",
        as_of=as_of,
        ratios={"pe_ttm": 28.5},
        derived_metrics="bad-shape",
    )

    assert artifact.coverage_status is CoverageStatus.AVAILABLE
    assert artifact.derived_metrics == {}


def test_d4_representative_literals_degrade_to_honest_source_gap(
    fake_a_share_equity: TargetContext,
    as_of: datetime,
):
    artifact = build_d4(
        fake_a_share_equity,
        run_id="run_demo_001",
        as_of=as_of,
        ratios={"pe_ttm": "Representative PE", "pb": "demo placeholder PB"},
    )

    assert artifact.coverage_status is CoverageStatus.SOURCE_GAP
    assert artifact.state.missing_reasons == ["public valuation ratio route did not return usable data"]
    assert artifact.data == {"valuation_basis": "issuer_direct", "ratios": {}}


def test_d4_placeholder_variants_degrade_to_honest_source_gap(
    fake_a_share_equity: TargetContext,
    as_of: datetime,
):
    artifact = build_d4(
        fake_a_share_equity,
        run_id="run_demo_001",
        as_of=as_of,
        ratios={"pe_ttm": "仅供演示", "pb": "demo-data pb"},
    )

    assert artifact.coverage_status is CoverageStatus.SOURCE_GAP
    assert artifact.state.missing_reasons == ["public valuation ratio route did not return usable data"]
    assert artifact.data == {"valuation_basis": "issuer_direct", "ratios": {}}


def test_d4_note_only_payload_does_not_report_available(fake_a_share_equity: TargetContext, as_of: datetime):
    artifact = build_d4(
        fake_a_share_equity,
        run_id="run_demo_001",
        as_of=as_of,
        ratios={"note": "temporarily unavailable"},
    )

    assert artifact.coverage_status is CoverageStatus.SOURCE_GAP
    assert artifact.state.missing_reasons == ["public valuation ratio route did not return usable data"]
    assert artifact.data == {"valuation_basis": "issuer_direct", "ratios": {}}


def test_d4_status_only_payload_does_not_report_available(fake_a_share_equity: TargetContext, as_of: datetime):
    artifact = build_d4(
        fake_a_share_equity,
        run_id="run_demo_001",
        as_of=as_of,
        ratios={"status": "temporarily unavailable"},
    )

    assert artifact.coverage_status is CoverageStatus.SOURCE_GAP
    assert artifact.state.missing_reasons == ["public valuation ratio route did not return usable data"]
    assert artifact.data == {"valuation_basis": "issuer_direct", "ratios": {}}
