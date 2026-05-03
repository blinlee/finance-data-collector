from __future__ import annotations

from datetime import datetime, timezone

import pytest

from finance_data_collector.enums import AssetType, CoverageStatus, Market
from finance_data_collector.models.identity import TargetContext
from finance_data_collector.dimensions.d1_quote_snapshot import D1_PUBLIC_ADAPTER, build_d1, build_d1_from_public
from finance_data_collector.dimensions.d2_price_window import D2_PUBLIC_ADAPTER, build_d2, build_d2_from_public
from finance_data_collector.dimensions.d3_fundamentals import D3_PUBLIC_ADAPTER, build_d3, build_d3_from_public
from finance_data_collector.dimensions.d4_valuation_ratios import D4_PUBLIC_ADAPTER, build_d4, build_d4_from_public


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


def test_d1_builder_returns_traceable_artifact(fake_a_share_equity: TargetContext, as_of: datetime):
    artifact = build_d1(
        fake_a_share_equity,
        run_id="run_demo_001",
        as_of=as_of,
        snapshot={
            "quote": {
                "last_price": 1668.0,
                "open": 1650.0,
                "high": 1678.0,
                "low": 1648.5,
                "volume_shares": 123456,
            },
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
    assert artifact.data["quote"]["last_price"] == 1668.0


@pytest.mark.parametrize(
    ("adapter", "builder", "payload"),
    [
        (
            D1_PUBLIC_ADAPTER,
            build_d1_from_public,
            {"snapshot": {"last_price": 1668.0}},
        ),
        (
            D2_PUBLIC_ADAPTER,
            build_d2_from_public,
            {"recent_bars": [{"date": "2026-04-18", "close": 1668.0}]},
        ),
        (
            D3_PUBLIC_ADAPTER,
            build_d3_from_public,
            {"basics": {"industry": "Liquor"}},
        ),
        (
            D4_PUBLIC_ADAPTER,
            build_d4_from_public,
            {"ratios": {"pe_ttm": 28.5}},
        ),
    ],
)
def test_d1_d4_public_adapter_stubs_are_explicit(
    fake_a_share_equity: TargetContext,
    as_of: datetime,
    adapter,
    builder,
    payload: dict[str, object],
):
    artifact = builder(
        fake_a_share_equity,
        run_id="run_demo_001",
        as_of=as_of,
        **payload,
    )

    assert adapter.provider_id == "akshare"
    assert adapter.dimension_id == artifact.metadata.dimension_id
    assert artifact.sources[0].provider_id == adapter.provider_id


def test_d2_builder_keeps_window_shape_and_derived_metrics_reserve(
    fake_a_share_equity: TargetContext,
    as_of: datetime,
):
    artifact = build_d2(
        fake_a_share_equity,
        run_id="run_demo_001",
        as_of=as_of,
        recent_bars=[
            {"date": "2026-04-17", "close": 1660.0, "volume": 1000},
            {"date": "2026-04-18", "close": 1668.0, "volume": 1200},
        ],
        derived_metrics={"pct_change_2d": 0.48, "average_volume_2d": 1100},
    )

    assert artifact.metadata.dimension_id == "D2"
    assert artifact.coverage_status is CoverageStatus.AVAILABLE
    assert artifact.data["recent_window"]["bars"][1]["close"] == 1668.0
    assert artifact.data["history_window"]["bars"] == []
    assert artifact.derived_metrics["pct_change_2d"] == 0.48
    assert artifact.sources[0].provider_id == "akshare"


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


@pytest.mark.parametrize(
    ("builder", "payload", "expected_data"),
    [
        (
            build_d1,
            {"snapshot": "bad-shape"},
            {"quote": {}, "orderbook_lite": {}, "trading_status": {}},
        ),
        (
            build_d2,
            {"recent_bars": "bad-shape", "history_bars": {"date": "2026-04-18"}},
            {"recent_window": {"bars": []}, "history_window": {"bars": []}},
        ),
        (
            build_d3,
            {"basics": "bad-shape"},
            {"profile_type": "issuer", "issuer_basics": {}, "product_basics": {}},
        ),
        (
            build_d4,
            {"ratios": "bad-shape"},
            {"valuation_basis": "issuer_direct", "ratios": {}},
        ),
    ],
)
def test_d1_d4_malformed_public_payloads_degrade_to_honest_source_gap(
    fake_a_share_equity: TargetContext,
    as_of: datetime,
    builder,
    payload: dict[str, object],
    expected_data: dict[str, object],
):
    artifact = builder(
        fake_a_share_equity,
        run_id="run_demo_001",
        as_of=as_of,
        **payload,
    )

    assert artifact.coverage_status is CoverageStatus.SOURCE_GAP
    assert artifact.state.missing_reasons
    assert artifact.data == expected_data


@pytest.mark.parametrize(
    ("builder", "payload"),
    [
        (
            build_d2,
            {"recent_bars": [{}], "derived_metrics": "bad-shape"},
        ),
        (
            build_d4,
            {"ratios": {"pe_ttm": 28.5}, "derived_metrics": "bad-shape"},
        ),
    ],
)
def test_d2_d4_malformed_derived_metrics_are_normalized_without_crashing(
    fake_a_share_equity: TargetContext,
    as_of: datetime,
    builder,
    payload: dict[str, object],
):
    artifact = builder(
        fake_a_share_equity,
        run_id="run_demo_001",
        as_of=as_of,
        **payload,
    )

    assert artifact.derived_metrics == {}


def test_d2_semantically_empty_bar_entries_do_not_report_available(
    fake_a_share_equity: TargetContext,
    as_of: datetime,
):
    artifact = build_d2(
        fake_a_share_equity,
        run_id="run_demo_001",
        as_of=as_of,
        recent_bars=[{}],
    )

    assert artifact.coverage_status is CoverageStatus.SOURCE_GAP
    assert artifact.state.missing_reasons == ["public price window route did not return usable data"]
    assert artifact.data == {
        "recent_window": {"bars": []},
        "history_window": {"bars": []},
    }


@pytest.mark.parametrize(
    ("builder", "payload", "expected_data"),
    [
        (
            build_d1,
            {
                "snapshot": {
                    "last_price": "Representative quote snapshot",
                    "volume": "sample/demo turnover",
                }
            },
            {"quote": {}, "orderbook_lite": {}, "trading_status": {}},
        ),
        (
            build_d2,
            {
                "recent_bars": [
                    {
                        "date": "2026-04-18",
                        "close": "Representative close",
                        "volume": "demo placeholder volume",
                    }
                ],
                "history_bars": [
                    {
                        "date": "2026-03-18",
                        "close": "sample/demo close",
                    }
                ],
            },
            {"recent_window": {"bars": []}, "history_window": {"bars": []}},
        ),
        (
            build_d3,
            {
                "basics": {
                    "industry": "Representative sector",
                    "employees": "sample/demo headcount",
                }
            },
            {"profile_type": "issuer", "issuer_basics": {}, "product_basics": {}},
        ),
        (
            build_d4,
            {"ratios": {"pe_ttm": "Representative PE", "pb": "demo placeholder PB"}},
            {"valuation_basis": "issuer_direct", "ratios": {}},
        ),
    ],
)
def test_d1_d4_representative_literals_degrade_to_honest_source_gap(
    fake_a_share_equity: TargetContext,
    as_of: datetime,
    builder,
    payload: dict[str, object],
    expected_data: dict[str, object],
):
    artifact = builder(
        fake_a_share_equity,
        run_id="run_demo_001",
        as_of=as_of,
        **payload,
    )

    assert artifact.coverage_status is CoverageStatus.SOURCE_GAP
    assert artifact.state.missing_reasons
    assert artifact.data == expected_data


@pytest.mark.parametrize(
    ("builder", "payload", "expected_data"),
    [
        (
            build_d1,
            {"snapshot": {"last_price": "placeholder price", "volume": "demo data"}},
            {"quote": {}, "orderbook_lite": {}, "trading_status": {}},
        ),
        (
            build_d2,
            {
                "recent_bars": [{"date": "2026-04-18", "close": "sample / demo close"}],
                "history_bars": [{"date": "2026-03-18", "close": "仅供演示"}],
            },
            {"recent_window": {"bars": []}, "history_window": {"bars": []}},
        ),
        (
            build_d3,
            {"basics": {"industry": "sample / demo", "employees": "仅供演示"}},
            {"profile_type": "issuer", "issuer_basics": {}, "product_basics": {}},
        ),
        (
            build_d4,
            {"ratios": {"pe_ttm": "仅供演示", "pb": "demo-data pb"}},
            {"valuation_basis": "issuer_direct", "ratios": {}},
        ),
    ],
)
def test_d1_d4_placeholder_variants_degrade_to_honest_source_gap(
    fake_a_share_equity: TargetContext,
    as_of: datetime,
    builder,
    payload: dict[str, object],
    expected_data: dict[str, object],
):
    artifact = builder(
        fake_a_share_equity,
        run_id="run_demo_001",
        as_of=as_of,
        **payload,
    )

    assert artifact.coverage_status is CoverageStatus.SOURCE_GAP
    assert artifact.state.missing_reasons
    assert artifact.data == expected_data


@pytest.mark.parametrize(
    ("builder", "payload", "expected_data"),
    [
        (
            build_d3,
            {"basics": {"note": "temporarily unavailable"}},
            {"profile_type": "issuer", "issuer_basics": {}, "product_basics": {}},
        ),
        (
            build_d3,
            {"basics": {"status": "temporarily unavailable"}},
            {"profile_type": "issuer", "issuer_basics": {}, "product_basics": {}},
        ),
        (
            build_d4,
            {"ratios": {"note": "temporarily unavailable"}},
            {"valuation_basis": "issuer_direct", "ratios": {}},
        ),
        (
            build_d4,
            {"ratios": {"status": "temporarily unavailable"}},
            {"valuation_basis": "issuer_direct", "ratios": {}},
        ),
    ],
)
def test_d3_d4_note_or_status_only_payloads_do_not_report_available(
    fake_a_share_equity: TargetContext,
    as_of: datetime,
    builder,
    payload: dict[str, object],
    expected_data: dict[str, object],
):
    artifact = builder(
        fake_a_share_equity,
        run_id="run_demo_001",
        as_of=as_of,
        **payload,
    )

    assert artifact.coverage_status is CoverageStatus.SOURCE_GAP
    assert artifact.state.missing_reasons
    assert artifact.data == expected_data


def test_d1_keeps_real_quote_fields_but_prunes_representative_annotations(
    fake_a_share_equity: TargetContext,
    as_of: datetime,
):
    artifact = build_d1(
        fake_a_share_equity,
        run_id="run_demo_001",
        as_of=as_of,
        snapshot={
            "quote": {
                "last_price": 1668.0,
                "volume_shares": 123456,
                "comment": "Representative quote color",
            },
        },
    )

    assert artifact.coverage_status is CoverageStatus.AVAILABLE
    assert artifact.data["quote"] == {
        "last_price": 1668.0,
        "volume_shares": 123456,
    }
