from __future__ import annotations

from datetime import datetime, timezone

import pytest

from finance_data_collector.enums import AssetType, CoverageStatus, Market
from finance_data_collector.models.identity import TargetContext
from finance_data_collector.dimensions.d5_industry_board_concept import D5_PUBLIC_ADAPTER, build_d5, build_d5_from_public
from finance_data_collector.dimensions.d6_fund_flow import D6_PUBLIC_ADAPTER, build_d6, build_d6_from_public
from finance_data_collector.providers.base import ActivationPolicy, ProviderRole, ProvenanceClass


@pytest.fixture
def as_of() -> datetime:
    return datetime(2026, 4, 19, 9, 30, tzinfo=timezone.utc)


@pytest.fixture
def fake_a_share_equity() -> TargetContext:
    return TargetContext(
        canonical_id="equity.cn_a.600519",
        symbol="SH600519",
        display_name="Kweichow Moutai",
        asset_type=AssetType.EQUITY,
        market=Market.CN_A,
        exchange="SH",
        currency="CNY",
        timezone="Asia/Shanghai",
    )


@pytest.fixture
def fake_hk_equity() -> TargetContext:
    return TargetContext(
        canonical_id="equity.hk.00700",
        symbol="00700.HK",
        display_name="Tencent Holdings",
        asset_type=AssetType.EQUITY,
        market=Market.HK,
        exchange="HK",
        currency="HKD",
        timezone="Asia/Hong_Kong",
    )


@pytest.fixture
def fake_index_target() -> TargetContext:
    return TargetContext(
        canonical_id="index.cn_a.000300",
        symbol="SH000300",
        display_name="CSI 300",
        asset_type=AssetType.INDEX,
        market=Market.CN_A,
        exchange="SH",
        currency="CNY",
        timezone="Asia/Shanghai",
    )


@pytest.fixture
def fake_etf_target() -> TargetContext:
    return TargetContext(
        canonical_id="fund.cn_a.510300",
        symbol="SH510300",
        display_name="CSI 300 ETF",
        asset_type=AssetType.FUND,
        market=Market.CN_A,
        exchange="SH",
        currency="CNY",
        timezone="Asia/Shanghai",
    )


def test_d5_builder_retains_context_blocks_and_peer_metrics(
    fake_a_share_equity: TargetContext,
    as_of: datetime,
):
    artifact = build_d5(
        fake_a_share_equity,
        run_id="run_demo_001",
        as_of=as_of,
        context={
            "industry": {"level_1": "Food & Beverage", "level_2": "Liquor"},
            "board": {"name": "SSE Main Board"},
            "concepts": ["Consumer upgrade", "Northbound favorites"],
            "peers": [
                {"symbol": "SZ000858", "display_name": "Wuliangye"},
                {"symbol": "SH600809", "display_name": "Shanxi Fenjiu"},
            ],
        },
        derived_metrics={"peer_count": 2},
    )

    assert artifact.metadata.dimension_id == "D5"
    assert artifact.coverage_status is CoverageStatus.AVAILABLE
    assert artifact.data["industry"]["level_2"] == "Liquor"
    assert artifact.data["concepts"][0] == "Consumer upgrade"
    assert artifact.derived_metrics["peer_count"] == 2


@pytest.mark.parametrize(
    ("adapter", "builder", "target_factory", "payload"),
    [
        (
            D5_PUBLIC_ADAPTER,
            build_d5_from_public,
            "fake_a_share_equity",
            {"context": {"industry": {"level_2": "Liquor"}}},
        ),
        (
            D6_PUBLIC_ADAPTER,
            build_d6_from_public,
            "fake_a_share_equity",
            {"flow_snapshot": {"main_force_net_inflow": 98000000}},
        ),
    ],
)
def test_d5_d6_public_adapter_stubs_are_explicit(
    request: pytest.FixtureRequest,
    as_of: datetime,
    adapter,
    builder,
    target_factory: str,
    payload: dict[str, object],
):
    target = request.getfixturevalue(target_factory)
    artifact = builder(target, run_id="run_demo_001", as_of=as_of, **payload)

    assert adapter.provider_id == "akshare"
    assert adapter.dimension_id == artifact.metadata.dimension_id
    assert artifact.sources[0].provider_id == adapter.provider_id
    assert artifact.sources[0].role is ProviderRole.PRIMARY
    assert artifact.sources[0].activation_policy is ActivationPolicy.DEFAULT_ENABLED
    assert artifact.sources[0].provenance is ProvenanceClass.PUBLIC_API


def test_d5_noncanonical_payload_does_not_report_available(
    fake_a_share_equity: TargetContext,
    as_of: datetime,
):
    artifact = build_d5(
        fake_a_share_equity,
        run_id="run_demo_001",
        as_of=as_of,
        context={"unrelated": "value"},
    )

    assert artifact.coverage_status is CoverageStatus.SOURCE_GAP
    assert artifact.state.missing_reasons == ["public industry/context route did not return usable data"]
    assert artifact.data == {
        "industry": {},
        "board": {},
        "concepts": [],
        "peers": [],
    }


@pytest.mark.parametrize(
    "context",
    [
        {"industry": "Liquor"},
        {"concepts": "AI"},
        {"peers": {"symbol": "SZ000858"}},
        {"concepts": [1, True, None]},
        {"peers": [{}]},
    ],
)
def test_d5_malformed_payload_types_do_not_report_available(
    fake_a_share_equity: TargetContext,
    as_of: datetime,
    context: dict[str, object],
):
    artifact = build_d5(
        fake_a_share_equity,
        run_id="run_demo_001",
        as_of=as_of,
        context=context,
    )

    assert artifact.coverage_status is CoverageStatus.SOURCE_GAP
    assert artifact.state.missing_reasons == ["public industry/context route did not return usable data"]
    assert artifact.data == {
        "industry": {},
        "board": {},
        "concepts": [],
        "peers": [],
    }


@pytest.mark.parametrize("builder_kwargs", [{"derived_metrics": "bad-shape"}, {"derived_metrics": [1, 2, 3]}])
def test_d5_malformed_derived_metrics_are_normalized_without_crashing(
    fake_a_share_equity: TargetContext,
    as_of: datetime,
    builder_kwargs: dict[str, object],
):
    artifact = build_d5(
        fake_a_share_equity,
        run_id="run_demo_001",
        as_of=as_of,
        context={"industry": {"level_2": "Liquor"}},
        **builder_kwargs,
    )

    assert artifact.coverage_status is CoverageStatus.AVAILABLE
    assert artifact.derived_metrics == {}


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
