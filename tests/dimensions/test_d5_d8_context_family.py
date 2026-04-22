from __future__ import annotations

from datetime import datetime, timezone

import pytest

from finance_data_collector.enums import AssetType, CoverageStatus, Market
from finance_data_collector.models.identity import TargetContext
from finance_data_collector.dimensions.d5_industry_board_concept import D5_PUBLIC_ADAPTER, build_d5, build_d5_from_public
from finance_data_collector.dimensions.d6_fund_flow import D6_PUBLIC_ADAPTER, build_d6, build_d6_from_public
from finance_data_collector.dimensions.d7_market_structure import D7_PUBLIC_ADAPTER, build_d7, build_d7_from_public
from finance_data_collector.dimensions.d8_market_heat import D8_PUBLIC_ADAPTER, build_d8, build_d8_from_public
from finance_data_collector.dimensions.d14_index_benchmark import build_d14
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


@pytest.mark.parametrize(
    ("adapter", "builder", "target_factory", "payload"),
    [
        (
            D7_PUBLIC_ADAPTER,
            build_d7_from_public,
            "fake_a_share_equity",
            {"northbound": {"holding_value": 1667900000}, "margin": {"financing_balance": 2800000000}},
        ),
        (
            D8_PUBLIC_ADAPTER,
            build_d8_from_public,
            "fake_index_target",
            {"heat_snapshot": {"turnover_ratio": 0.03}, "breadth_snapshot": {"advancers": 2800}},
        ),
    ],
)
def test_d7_d8_public_adapter_stubs_are_explicit(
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


def test_d7_a_share_equity_preserves_v2_market_structure_blocks(
    fake_a_share_equity: TargetContext,
    as_of: datetime,
):
    artifact = build_d7(
        fake_a_share_equity,
        run_id="run_demo_001",
        as_of=as_of,
        northbound={"holding_value": 12000000000, "holding_change_value": 300000000},
        margin={"financing_balance": 2800000000, "balance_change": 120000000},
        dragon_tiger=[{"trade_date": "2026-04-17", "reason": "日涨幅偏离值达7%", "net_buy": 95000000}],
        shareholder_changes=[{"holder_name": "Test Holder", "change_type": "减持", "shares_changed": 1200000}],
        pledge={"pledged_ratio": 0.0},
        seat_or_structure_meta={"trading_seats": [{"seat_name": "机构专用", "trade_date": "2026-04-17", "net_buy": 95000000}]},
    )

    assert artifact.coverage_status is CoverageStatus.AVAILABLE
    assert artifact.data["northbound"]["holding_value"] == 12000000000
    assert artifact.data["margin"]["financing_balance"] == 2800000000
    assert artifact.data["dragon_tiger"][0]["reason"] == "日涨幅偏离值达7%"
    assert artifact.data["shareholder_changes"][0]["holder_name"] == "Test Holder"
    assert artifact.data["pledge"]["pledged_ratio"] == 0.0
    assert artifact.data["seat_or_structure_meta"]["trading_seats"][0]["seat_name"] == "机构专用"


def test_d7_hk_equity_is_not_applicable(fake_hk_equity: TargetContext, as_of: datetime):
    artifact = build_d7(fake_hk_equity, run_id="run_demo_001", as_of=as_of)

    assert artifact.coverage_status is CoverageStatus.NOT_APPLICABLE
    assert artifact.state.missing_reasons == ["market-structure baseline is not a P1 artifact for this target class"]
    assert artifact.data == {
        "northbound": {},
        "margin": {},
        "dragon_tiger": [],
        "shareholder_changes": [],
        "pledge": {},
        "seat_or_structure_meta": {},
    }


def test_d8_retains_heat_blocks_and_derived_metrics(
    fake_index_target: TargetContext,
    as_of: datetime,
):
    artifact = build_d8(
        fake_index_target,
        run_id="run_demo_001",
        as_of=as_of,
        heat_snapshot={"turnover_ratio": 0.03, "limit_up_count": 82},
        breadth_snapshot={"advancers": 2800, "decliners": 1700},
        sentiment_proxies={"margin_balance_change": 1200000000},
        derived_metrics={"advance_decline_ratio": 1.65},
    )

    assert artifact.coverage_status is CoverageStatus.AVAILABLE
    assert artifact.data["heat_snapshot"]["limit_up_count"] == 82
    assert artifact.data["breadth_snapshot"]["decliners"] == 1700
    assert artifact.data["sentiment_proxies"]["margin_balance_change"] == 1200000000
    assert artifact.derived_metrics == {"advance_decline_ratio": 1.65}


def test_d8_malformed_payload_degrades_to_honest_source_gap(
    fake_a_share_equity: TargetContext,
    as_of: datetime,
):
    artifact = build_d8(
        fake_a_share_equity,
        run_id="run_demo_001",
        as_of=as_of,
        heat_snapshot="bad-shape",
        breadth_snapshot=[1, 2, 3],
        sentiment_proxies="bad-shape",
    )

    assert artifact.coverage_status is CoverageStatus.SOURCE_GAP
    assert artifact.state.missing_reasons == ["public market heat route did not return usable data"]
    assert artifact.data == {
        "heat_snapshot": {},
        "breadth_snapshot": {},
        "sentiment_proxies": {},
    }


@pytest.mark.parametrize(
    ("builder", "target_fixture", "payload", "expected_data", "expected_reason"),
    [
        (
            build_d6,
            "fake_a_share_equity",
            {"flow_snapshot": {"note": "temporarily unavailable"}},
            {
                "flow_snapshot": {},
                "period_flows": {},
                "participant_breakdown": {},
            },
            "public fund flow route did not return usable data",
        ),
        (
            build_d6,
            "fake_a_share_equity",
            {"participant_breakdown": {"status": "temporarily unavailable"}},
            {
                "flow_snapshot": {},
                "period_flows": {},
                "participant_breakdown": {},
            },
            "public fund flow route did not return usable data",
        ),
        (
            build_d7,
            "fake_a_share_equity",
            {"northbound": {"note": "temporarily unavailable"}},
            {
                "northbound": {},
                "margin": {},
                "dragon_tiger": [],
                "shareholder_changes": [],
                "pledge": {},
                "seat_or_structure_meta": {},
            },
            "public market-structure route did not return usable data",
        ),
        (
            build_d7,
            "fake_a_share_equity",
            {"seat_or_structure_meta": {"status": "temporarily unavailable"}},
            {
                "northbound": {},
                "margin": {},
                "dragon_tiger": [],
                "shareholder_changes": [],
                "pledge": {},
                "seat_or_structure_meta": {},
            },
            "public market-structure route did not return usable data",
        ),
        (
            build_d8,
            "fake_index_target",
            {"heat_snapshot": {"note": "temporarily unavailable"}},
            {
                "heat_snapshot": {},
                "breadth_snapshot": {},
                "sentiment_proxies": {},
            },
            "public market heat route did not return usable data",
        ),
        (
            build_d8,
            "fake_index_target",
            {"heat_snapshot": {"status": "temporarily unavailable"}},
            {
                "heat_snapshot": {},
                "breadth_snapshot": {},
                "sentiment_proxies": {},
            },
            "public market heat route did not return usable data",
        ),
        (
            build_d14,
            "fake_index_target",
            {"benchmark_snapshot": {"note": "temporarily unavailable"}},
            {
                "target_market": "cn_a",
                "benchmark_snapshot": {},
                "breadth_snapshot": {},
                "relative_strength": {},
            },
            "public internal benchmark route did not return usable data",
        ),
        (
            build_d14,
            "fake_index_target",
            {"benchmark_snapshot": {"status": "temporarily unavailable"}},
            {
                "target_market": "cn_a",
                "benchmark_snapshot": {},
                "breadth_snapshot": {},
                "relative_strength": {},
            },
            "public internal benchmark route did not return usable data",
        ),
    ],
)
def test_d6_d7_d8_d14_note_or_status_only_payloads_do_not_report_available(
    request: pytest.FixtureRequest,
    as_of: datetime,
    builder,
    target_fixture: str,
    payload: dict[str, object],
    expected_data: dict[str, object],
    expected_reason: str,
):
    target = request.getfixturevalue(target_fixture)
    artifact = builder(target, run_id="run_demo_001", as_of=as_of, **payload)

    assert artifact.coverage_status is CoverageStatus.SOURCE_GAP
    assert artifact.state.missing_reasons == [expected_reason]
    assert artifact.data == expected_data


@pytest.mark.parametrize(
    ("builder", "target_fixture", "payload", "expected_data", "expected_reason"),
    [
        (
            build_d5,
            "fake_a_share_equity",
            {
                "context": {
                    "industry": {"level_2": "Representative industry"},
                    "board": {"name": "demo placeholder board"},
                    "concepts": ["sample/demo concept"],
                    "peers": [{"display_name": "Representative peer"}],
                }
            },
            {
                "industry": {},
                "board": {},
                "concepts": [],
                "peers": [],
            },
            "public industry/context route did not return usable data",
        ),
        (
            build_d6,
            "fake_a_share_equity",
            {
                "flow_snapshot": {"main_force_net_inflow": "Representative fund flow"},
                "period_flows": {"5d": "sample/demo period flow"},
                "participant_breakdown": {"northbound": "demo placeholder participant"},
            },
            {
                "flow_snapshot": {},
                "period_flows": {},
                "participant_breakdown": {},
            },
            "public fund flow route did not return usable data",
        ),
        (
            build_d7,
            "fake_a_share_equity",
            {
                "northbound": {"holding_value": "Representative"},
                "margin": {"financing_balance": "Representative"},
                "seat_or_structure_meta": {"seat_name": "Representative"},
            },
            {
                "northbound": {},
                "margin": {},
                "dragon_tiger": [],
                "shareholder_changes": [],
                "pledge": {},
                "seat_or_structure_meta": {},
            },
            "public market-structure route did not return usable data",
        ),
        (
            build_d8,
            "fake_index_target",
            {
                "heat_snapshot": {"turnover_ratio": "Representative turnover"},
                "breadth_snapshot": {"advancers": "sample/demo breadth"},
                "sentiment_proxies": {"margin_balance_change": "demo placeholder sentiment"},
            },
            {
                "heat_snapshot": {},
                "breadth_snapshot": {},
                "sentiment_proxies": {},
            },
            "public market heat route did not return usable data",
        ),
        (
            build_d14,
            "fake_index_target",
            {
                "benchmark_snapshot": {"benchmark_symbol": "Representative benchmark"},
                "breadth_snapshot": {"advancers": "sample/demo breadth"},
                "relative_strength": {"vs_benchmark_20d": "demo placeholder strength"},
            },
            {
                "target_market": "cn_a",
                "benchmark_snapshot": {},
                "breadth_snapshot": {},
                "relative_strength": {},
            },
            "public internal benchmark route did not return usable data",
        ),
    ],
)
def test_d5_d6_d7_d8_d14_representative_literals_degrade_to_honest_source_gap(
    request: pytest.FixtureRequest,
    as_of: datetime,
    builder,
    target_fixture: str,
    payload: dict[str, object],
    expected_data: dict[str, object],
    expected_reason: str,
):
    target = request.getfixturevalue(target_fixture)
    artifact = builder(target, run_id="run_demo_001", as_of=as_of, **payload)

    assert artifact.coverage_status is CoverageStatus.SOURCE_GAP
    assert artifact.state.missing_reasons == [expected_reason]
    assert artifact.data == expected_data


def test_d5_keeps_real_context_but_prunes_representative_literals(
    fake_a_share_equity: TargetContext,
    as_of: datetime,
):
    artifact = build_d5(
        fake_a_share_equity,
        run_id="run_demo_001",
        as_of=as_of,
        context={
            "industry": {"level_2": "Liquor", "note": "Representative note"},
            "concepts": ["Consumer upgrade", "sample/demo concept"],
            "peers": [
                {"symbol": "SZ000858", "display_name": "Wuliangye"},
                {"display_name": "Representative peer"},
            ],
        },
    )

    assert artifact.coverage_status is CoverageStatus.AVAILABLE
    assert artifact.data == {
        "industry": {"level_2": "Liquor"},
        "board": {},
        "concepts": ["Consumer upgrade"],
        "peers": [{"symbol": "SZ000858", "display_name": "Wuliangye"}],
    }
