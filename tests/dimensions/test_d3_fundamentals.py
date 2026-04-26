from __future__ import annotations

from datetime import datetime

from finance_data_collector.dimensions.d3_fundamentals import D3_PUBLIC_ADAPTER, build_d3, build_d3_from_public
from finance_data_collector.enums import CoverageStatus
from finance_data_collector.models.identity import TargetContext


def test_d3_public_adapter_stub_is_explicit(fake_a_share_equity: TargetContext, as_of: datetime):
    artifact = build_d3_from_public(
        fake_a_share_equity,
        run_id="run_demo_001",
        as_of=as_of,
        basics={"industry": "Liquor"},
    )

    assert D3_PUBLIC_ADAPTER.provider_id == "akshare"
    assert D3_PUBLIC_ADAPTER.dimension_id == artifact.metadata.dimension_id
    assert artifact.sources[0].provider_id == D3_PUBLIC_ADAPTER.provider_id


def test_d3_equity_builder_keeps_issuer_basics(fake_a_share_equity: TargetContext, as_of: datetime):
    artifact = build_d3(
        fake_a_share_equity,
        run_id="run_demo_001",
        as_of=as_of,
        basics={
            "listing_board": "Main Board",
            "industry": "Liquor",
            "employees": 35000,
        },
    )

    assert artifact.metadata.dimension_id == "D3"
    assert artifact.coverage_status is CoverageStatus.AVAILABLE
    assert artifact.data["profile_type"] == "issuer"
    assert artifact.data["issuer_basics"]["industry"] == "Liquor"
    assert artifact.data["product_basics"] == {}


def test_d3_etf_builder_switches_to_product_basics(fake_etf_target: TargetContext, as_of: datetime):
    artifact = build_d3(
        fake_etf_target,
        run_id="run_demo_001",
        as_of=as_of,
        basics={
            "fund_manager": "ChinaAMC",
            "tracking_index": "CSI 300",
            "aum": 123000000000,
        },
    )

    assert artifact.coverage_status is CoverageStatus.AVAILABLE
    assert artifact.data["profile_type"] == "product"
    assert artifact.data["product_basics"]["tracking_index"] == "CSI 300"
    assert artifact.data["issuer_basics"] == {}


def test_d3_index_target_is_not_applicable(fake_index_target: TargetContext, as_of: datetime):
    artifact = build_d3(fake_index_target, run_id="run_demo_001", as_of=as_of)

    assert artifact.coverage_status is CoverageStatus.NOT_APPLICABLE
    assert artifact.state.missing_reasons == ["fundamentals semantics do not apply to index targets in P1"]
    assert artifact.data["profile_type"] == "unsupported"
    assert artifact.sources == []


def test_d3_malformed_public_payload_degrades_to_honest_source_gap(
    fake_a_share_equity: TargetContext,
    as_of: datetime,
):
    artifact = build_d3(
        fake_a_share_equity,
        run_id="run_demo_001",
        as_of=as_of,
        basics="bad-shape",
    )

    assert artifact.coverage_status is CoverageStatus.SOURCE_GAP
    assert artifact.state.missing_reasons == ["public fundamentals route did not return usable data"]
    assert artifact.data == {"profile_type": "issuer", "issuer_basics": {}, "product_basics": {}}


def test_d3_representative_literals_degrade_to_honest_source_gap(
    fake_a_share_equity: TargetContext,
    as_of: datetime,
):
    artifact = build_d3(
        fake_a_share_equity,
        run_id="run_demo_001",
        as_of=as_of,
        basics={
            "industry": "Representative sector",
            "employees": "sample/demo headcount",
        },
    )

    assert artifact.coverage_status is CoverageStatus.SOURCE_GAP
    assert artifact.state.missing_reasons == ["public fundamentals route did not return usable data"]
    assert artifact.data == {"profile_type": "issuer", "issuer_basics": {}, "product_basics": {}}


def test_d3_placeholder_variants_degrade_to_honest_source_gap(
    fake_a_share_equity: TargetContext,
    as_of: datetime,
):
    artifact = build_d3(
        fake_a_share_equity,
        run_id="run_demo_001",
        as_of=as_of,
        basics={
            "industry": "sample / demo",
            "employees": "仅供演示",
        },
    )

    assert artifact.coverage_status is CoverageStatus.SOURCE_GAP
    assert artifact.state.missing_reasons == ["public fundamentals route did not return usable data"]
    assert artifact.data == {"profile_type": "issuer", "issuer_basics": {}, "product_basics": {}}


def test_d3_note_only_payload_does_not_report_available(fake_a_share_equity: TargetContext, as_of: datetime):
    artifact = build_d3(
        fake_a_share_equity,
        run_id="run_demo_001",
        as_of=as_of,
        basics={"note": "temporarily unavailable"},
    )

    assert artifact.coverage_status is CoverageStatus.SOURCE_GAP
    assert artifact.state.missing_reasons == ["public fundamentals route did not return usable data"]
    assert artifact.data == {"profile_type": "issuer", "issuer_basics": {}, "product_basics": {}}


def test_d3_status_only_payload_does_not_report_available(fake_a_share_equity: TargetContext, as_of: datetime):
    artifact = build_d3(
        fake_a_share_equity,
        run_id="run_demo_001",
        as_of=as_of,
        basics={"status": "temporarily unavailable"},
    )

    assert artifact.coverage_status is CoverageStatus.SOURCE_GAP
    assert artifact.state.missing_reasons == ["public fundamentals route did not return usable data"]
    assert artifact.data == {"profile_type": "issuer", "issuer_basics": {}, "product_basics": {}}
