from __future__ import annotations

from datetime import datetime

from finance_data_collector.dimensions.d1_quote_snapshot import D1_PUBLIC_ADAPTER, build_d1, build_d1_from_public
from finance_data_collector.enums import CoverageStatus
from finance_data_collector.models.identity import TargetContext


def test_d1_builder_returns_traceable_artifact(fake_a_share_equity: TargetContext, as_of: datetime):
    artifact = build_d1(
        fake_a_share_equity,
        run_id="run_demo_001",
        as_of=as_of,
        snapshot={
            "last_price": 1668.0,
            "open": 1650.0,
            "high": 1678.0,
            "low": 1648.5,
            "volume": 123456,
        },
    )

    assert artifact.metadata.dimension_id == "D1"
    assert artifact.metadata.artifact_id == "D1.quote_snapshot"
    assert artifact.metadata.path == "dimensions/D1_quote_snapshot.json"
    assert artifact.metadata.ref == "dimensions/D1_quote_snapshot.json"
    assert artifact.metadata.run_id == "run_demo_001"
    assert artifact.metadata.target_context.canonical_id == fake_a_share_equity.canonical_id
    assert artifact.coverage_status is CoverageStatus.AVAILABLE
    assert artifact.state.coverage_status is CoverageStatus.AVAILABLE
    assert artifact.sources[0].provider_id == "akshare"
    assert artifact.data["quote_snapshot"]["last_price"] == 1668.0


def test_d1_public_adapter_stub_is_explicit(fake_a_share_equity: TargetContext, as_of: datetime):
    artifact = build_d1_from_public(
        fake_a_share_equity,
        run_id="run_demo_001",
        as_of=as_of,
        snapshot={"last_price": 1668.0},
    )

    assert D1_PUBLIC_ADAPTER.provider_id == "akshare"
    assert D1_PUBLIC_ADAPTER.dimension_id == artifact.metadata.dimension_id
    assert artifact.sources[0].provider_id == D1_PUBLIC_ADAPTER.provider_id


def test_d1_malformed_public_payload_degrades_to_honest_source_gap(
    fake_a_share_equity: TargetContext,
    as_of: datetime,
):
    artifact = build_d1(
        fake_a_share_equity,
        run_id="run_demo_001",
        as_of=as_of,
        snapshot="bad-shape",
    )

    assert artifact.coverage_status is CoverageStatus.SOURCE_GAP
    assert artifact.state.missing_reasons == ["public quote snapshot route did not return usable data"]
    assert artifact.data == {"quote_snapshot": {}, "trading_session": {}}


def test_d1_representative_literals_degrade_to_honest_source_gap(
    fake_a_share_equity: TargetContext,
    as_of: datetime,
):
    artifact = build_d1(
        fake_a_share_equity,
        run_id="run_demo_001",
        as_of=as_of,
        snapshot={
            "last_price": "Representative quote snapshot",
            "volume": "sample/demo turnover",
        },
    )

    assert artifact.coverage_status is CoverageStatus.SOURCE_GAP
    assert artifact.state.missing_reasons == ["public quote snapshot route did not return usable data"]
    assert artifact.data == {"quote_snapshot": {}, "trading_session": {}}


def test_d1_placeholder_variants_degrade_to_honest_source_gap(
    fake_a_share_equity: TargetContext,
    as_of: datetime,
):
    artifact = build_d1(
        fake_a_share_equity,
        run_id="run_demo_001",
        as_of=as_of,
        snapshot={"last_price": "placeholder price", "volume": "demo data"},
    )

    assert artifact.coverage_status is CoverageStatus.SOURCE_GAP
    assert artifact.state.missing_reasons == ["public quote snapshot route did not return usable data"]
    assert artifact.data == {"quote_snapshot": {}, "trading_session": {}}


def test_d1_keeps_real_quote_fields_but_prunes_representative_annotations(
    fake_a_share_equity: TargetContext,
    as_of: datetime,
):
    artifact = build_d1(
        fake_a_share_equity,
        run_id="run_demo_001",
        as_of=as_of,
        snapshot={
            "last_price": 1668.0,
            "volume": 123456,
            "comment": "Representative quote color",
        },
    )

    assert artifact.coverage_status is CoverageStatus.AVAILABLE
    assert artifact.data["quote_snapshot"] == {
        "last_price": 1668.0,
        "volume": 123456,
    }
