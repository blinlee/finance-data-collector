from __future__ import annotations

from datetime import datetime, timezone

import pandas as pd
import pytest
from requests.exceptions import JSONDecodeError

from finance_data_collector.dimensions import d17_global_regime_factor_board_runtime as runtime_surface
from finance_data_collector.dimensions.d17_global_regime_factor_board import (
    build_d17,
    enrich_d17_global_core,
    fetch_d17_global_core,
    rehydrate_d17_global_inputs,
    representative_d17_global_inputs,
)
from finance_data_collector.enums import AssetType, CoverageStatus, Market
from finance_data_collector.models.identity import TargetContext
from finance_data_collector.providers.base import ActivationPolicy, ProviderRole, ProvenanceClass


@pytest.fixture
def as_of() -> datetime:
    return datetime(2026, 4, 19, 9, 30, tzinfo=timezone.utc)


@pytest.fixture
def fake_target_context() -> TargetContext:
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
def fake_global_inputs(fake_target_context: TargetContext) -> dict[str, object]:
    return {
        "target_context": fake_target_context,
        "equity_indices": [
            {
                "canonical_id": "index.us.sp500",
                "symbol": "^GSPC",
                "display_name": "S&P 500",
                "target_market": "us",
                "region": "US",
                "provider": "yfinance",
                "price_like": {
                    "latest_value": 5188.0,
                    "change_5d": -0.82,
                    "change_20d": 1.74,
                    "change_60d": 6.21,
                    "vs_ma20_pct": -0.34,
                    "vs_ma60_pct": 2.15,
                },
            },
            {
                "canonical_id": "index.eu.stoxx50",
                "symbol": "SX5E",
                "display_name": "Euro Stoxx 50",
                "region": "EU",
                "provider": "akshare",
                "price_like": {
                    "latest_value": 5042.0,
                    "change_5d": 0.55,
                    "change_20d": 2.12,
                    "change_60d": 7.01,
                    "vs_ma20_pct": 0.42,
                    "vs_ma60_pct": 1.88,
                },
            },
            {
                "canonical_id": "index.cn.csi300",
                "symbol": "SH000300",
                "display_name": "CSI 300",
                "target_market": "cn",
                "region": "CN",
                "provider": "akshare",
                "price_like": {"latest_value": 3642.2},
            },
            {
                "canonical_id": "index.hk.hsi",
                "symbol": "^HSI",
                "display_name": "Hang Seng Index",
                "target_market": "hk",
                "region": "HK",
                "provider": "yfinance",
                "price_like": {"latest_value": 17140.3},
            },
        ],
        "index_futures": [
            {
                "canonical_id": "futures.us.es_continuous",
                "symbol": "ES=F",
                "display_name": "E-mini S&P 500",
                "region": "US",
                "last": 5231.25,
                "change_pct": -0.64,
                "provider": "akshare",
            }
        ],
        "volatility": {
            "vix": {
                "canonical_id": "vol.us.vix",
                "symbol": "^VIX",
                "display_name": "CBOE Volatility Index",
                "last": 18.2,
                "change_pct": 1.4,
                "provider": "yfinance",
            },
            "vix_backup": {
                "canonical_id": "vol.us.vix.backup",
                "symbol": "VIX",
                "display_name": "VIX backup candidate",
                "last": 18.1,
                "provider": "finance_data_reader",
            },
        },
        "fx": {
            "dxy": {
                "canonical_id": "fx.us.dxy",
                "symbol": "DXY",
                "display_name": "US Dollar Index",
                "last": 104.6,
                "change_pct": 0.21,
                "provider_observed_at": "2026-04-19T09:30:00+00:00",
                "provider": "akshare",
            },
            "broad_usd_proxy": {
                "canonical_id": "fx.us.broad_usd_proxy",
                "symbol": "DTWEXBGS",
                "display_name": "Broad USD Index Proxy",
                "series": "DTWEXBGS",
                "last": 123.4,
                "change_pct": 0.08,
                "is_proxy": True,
                "provider": "fred",
            },
        },
        "rates": {
            "us2y": {
                "canonical_id": "rate.us.2y",
                "symbol": "UST2Y",
                "display_name": "US 2Y Treasury Yield",
                "series": "DGS2",
                "last": 4.71,
                "unit": "pct",
                "provider": "fred",
            },
            "us10y": {
                "canonical_id": "rate.us.10y",
                "symbol": "UST10Y",
                "display_name": "US 10Y Treasury Yield",
                "series": "DGS10",
                "last": 4.32,
                "unit": "pct",
                "provider": "fred",
            },
        },
        "commodities": [
            {
                "canonical_id": "commodity.xauusd.futures",
                "symbol": "GC=F",
                "display_name": "Gold",
                "category": "precious_metal",
                "last": 2388.2,
                "change_pct": 0.45,
                "provider": "akshare",
            },
            {
                "canonical_id": "commodity.xagusd.futures",
                "symbol": "SI=F",
                "display_name": "Silver",
                "category": "precious_metal",
                "last": 29.9,
                "change_pct": 0.61,
                "provider": "akshare",
            },
            {
                "canonical_id": "commodity.brent.futures",
                "symbol": "BZ=F",
                "display_name": "Brent",
                "category": "energy",
                "last": 84.6,
                "change_pct": -0.37,
                "provider": "akshare",
            },
            {
                "canonical_id": "commodity.wti.futures",
                "symbol": "CL=F",
                "display_name": "WTI",
                "category": "energy",
                "last": 81.3,
                "change_pct": -0.41,
                "provider": "akshare",
                "history_status": "partial",
            },
        ],
        "etf_flows": [
            {
                "canonical_id": "etf.us.gld",
                "symbol": "GLD",
                "display_name": "SPDR Gold Shares",
                "metric": "holdings_ton",
                "latest_value": 874.3,
                "change_1d": -1.2,
                "as_of_date": "2026-04-17",
                "provider": "jin10_etf_flows",
            },
            {
                "canonical_id": "etf.us.slv",
                "symbol": "SLV",
                "display_name": "iShares Silver Trust",
                "metric": "holdings_ton",
                "latest_value": 13922.4,
                "change_1d": 24.0,
                "as_of_date": "2026-04-17",
                "provider": "jin10_etf_flows",
            },
        ],
        "derived_metrics": {
            "global_risk_mode": "mixed",
            "asia_open_pressure": "watch_usd_and_rates",
        },
        "uncertainty_flags": ["cross_market_linkage_requires_human_synthesis"],
    }


def test_d17_retains_all_required_blocks(fake_global_inputs: dict[str, object], as_of: datetime):
    artifact = build_d17(fake_global_inputs, run_id="run_demo_001", as_of=as_of)

    assert artifact.metadata.dimension_id == "D17"
    assert artifact.coverage_status is CoverageStatus.PARTIAL
    assert artifact.data["block_coverage"]["equity_indices"] == CoverageStatus.PARTIAL.value
    assert set(artifact.data.keys()) >= {
        "equity_indices",
        "index_futures",
        "volatility",
        "fx",
        "rates",
        "commodities",
        "etf_flows",
        "relative_value_factors",
    }


def test_d17_flags_exact_dxy_history_as_partial(fake_global_inputs: dict[str, object], as_of: datetime):
    artifact = build_d17(fake_global_inputs, run_id="run_demo_001", as_of=as_of)

    assert "exact_dxy_history_partial" in artifact.state.uncertainty_flags
    assert artifact.data["unresolved_items"]["exact_dxy_history"]["activation_policy"] == "default_partial"
    assert artifact.data["fx"]["dxy"]["change_pct"] == 0.21
    assert artifact.data["fx"]["dxy"]["provider_observed_at"] == "2026-04-19T09:30:00+00:00"


def test_d17_clears_exact_history_and_vix_partial_flags_when_runtime_supplies_real_history(
    fake_global_inputs: dict[str, object],
    as_of: datetime,
):
    fake_global_inputs["fx"] = {
        "dxy": {
            **dict(fake_global_inputs["fx"]["dxy"]),
            "history_status": "available",
            "history_as_of_date": "2026-04-19",
        },
        "broad_usd_proxy": dict(fake_global_inputs["fx"]["broad_usd_proxy"]),
        "source_resolution": {
            "primary_provider": "akshare",
            "fallback_provider": "fred",
            "selected_provider": "akshare",
            "fallback_used": False,
            "uses_proxy_history": False,
        },
    }
    fake_global_inputs["volatility"] = {
        "vix": {
            **dict(fake_global_inputs["volatility"]["vix"]),
            "as_of_date": "2026-04-19",
        },
        "vix_backup": {},
        "source_resolution": {
            "primary_provider": "yfinance",
            "fallback_provider": "fred",
            "selected_provider": "fred",
            "fallback_used": True,
        },
    }
    fake_global_inputs["commodities"] = [
        {
            **dict(entry),
            "history_status": "available" if entry.get("display_name") in {"WTI", "Brent"} else entry.get("history_status"),
            "history_as_of_date": "2026-04-19" if entry.get("display_name") in {"WTI", "Brent"} else entry.get("history_as_of_date"),
        }
        for entry in fake_global_inputs["commodities"]
    ]

    artifact = build_d17(fake_global_inputs, run_id="run_demo_001", as_of=as_of)

    assert artifact.data["block_coverage"]["volatility"] == CoverageStatus.AVAILABLE.value
    assert "exact_dxy_history" not in artifact.data["unresolved_items"]
    assert "wti_history_stability" not in artifact.data["unresolved_items"]
    assert "exact_dxy_history_partial" not in artifact.state.uncertainty_flags
    assert "vix_backup_partial" not in artifact.state.uncertainty_flags
    assert "wti_history_partial" not in artifact.state.uncertainty_flags


def test_d17_surfaces_sync_deferred_etf_block_in_uncertainty_and_metrics(
    fake_global_inputs: dict[str, object],
    as_of: datetime,
):
    fake_global_inputs["etf_flows"] = []
    fake_global_inputs["derived_metrics"] = {
        **dict(fake_global_inputs["derived_metrics"]),
        "sync_deferred_blocks": ["etf_flows"],
    }
    fake_global_inputs["uncertainty_flags"] = [
        *list(fake_global_inputs["uncertainty_flags"]),
        "sync_deferred_block:etf_flows",
    ]

    artifact = build_d17(fake_global_inputs, run_id="run_demo_001", as_of=as_of)

    assert artifact.data["etf_flows"] == []
    assert artifact.data["block_coverage"]["etf_flows"] == CoverageStatus.SOURCE_GAP.value
    assert artifact.derived_metrics["sync_deferred_blocks"] == ["etf_flows"]
    assert "sync_deferred_block:etf_flows" in artifact.state.missing_reasons
    assert "sync_deferred_block:etf_flows" in artifact.state.uncertainty_flags


def test_d17_source_gap_still_surfaces_sync_deferred_block_reason(
    fake_global_inputs: dict[str, object],
    as_of: datetime,
):
    fake_global_inputs["equity_indices"] = []
    fake_global_inputs["index_futures"] = []
    fake_global_inputs["volatility"] = {"vix": {}, "vix_backup": {}}
    fake_global_inputs["fx"] = {}
    fake_global_inputs["rates"] = {}
    fake_global_inputs["commodities"] = []
    fake_global_inputs["etf_flows"] = []
    fake_global_inputs["derived_metrics"] = {
        **dict(fake_global_inputs["derived_metrics"]),
        "sync_deferred_blocks": ["etf_flows"],
    }
    fake_global_inputs["uncertainty_flags"] = [
        *list(fake_global_inputs["uncertainty_flags"]),
        "sync_deferred_block:etf_flows",
    ]

    artifact = build_d17(fake_global_inputs, run_id="run_demo_001", as_of=as_of)

    assert artifact.coverage_status is CoverageStatus.SOURCE_GAP
    assert artifact.state.missing_reasons == [
        "global regime board did not return usable payload",
        "sync_deferred_block:etf_flows",
    ]


def test_d17_preserves_target_market_bridge_semantics(fake_global_inputs: dict[str, object], as_of: datetime):
    artifact = build_d17(fake_global_inputs, run_id="run_demo_001", as_of=as_of)

    target_markets = {entry["display_name"]: entry["target_market"] for entry in artifact.data["equity_indices"]}
    assert target_markets["S&P 500"] == "us"
    assert target_markets["Euro Stoxx 50"] == "global"
    assert target_markets["CSI 300"] == "cn"
    assert target_markets["Hang Seng Index"] == "hk"


def test_d17_surfaces_provider_resolution_for_equity_fx_and_volatility_blocks(
    fake_global_inputs: dict[str, object],
    as_of: datetime,
):
    artifact = build_d17(fake_global_inputs, run_id="run_demo_001", as_of=as_of)

    sp500_entry = next(entry for entry in artifact.data["equity_indices"] if entry["display_name"] == "S&P 500")
    assert sp500_entry["provider_resolution"] == {
        "primary_provider": "yfinance",
        "selected_provider": "yfinance",
        "fallback_providers": [],
        "fallback_used": False,
    }
    assert sp500_entry["price_like"]["field_provenance"] == {
        "latest_value": "yfinance",
        "change_5d": "yfinance",
        "change_20d": "yfinance",
        "change_60d": "yfinance",
        "vs_ma20_pct": "yfinance",
        "vs_ma60_pct": "yfinance",
    }
    assert artifact.data["volatility"]["source_resolution"] == {
        "primary_provider": "yfinance",
        "fallback_provider": "finance_data_reader",
        "selected_provider": "yfinance",
        "fallback_used": False,
    }
    assert artifact.data["fx"]["source_resolution"] == {
        "primary_provider": "akshare",
        "fallback_provider": "fred",
        "selected_provider": "akshare",
        "fallback_used": True,
        "uses_proxy_history": True,
    }


def test_d17_provider_sources_include_provenance_only_fallback_contributors(
    fake_target_context: TargetContext,
    as_of: datetime,
):
    artifact = build_d17(
        {
            "target_context": fake_target_context,
            "equity_indices": [
                {
                    "canonical_id": "index.us.sp500",
                    "symbol": "^GSPC",
                    "display_name": "S&P 500",
                    "target_market": "us",
                    "region": "US",
                    "provider": "yfinance",
                    "price_like": {
                        "latest_value": 5188.0,
                        "change_5d": -0.82,
                        "field_provenance": {
                            "latest_value": "yfinance",
                            "change_5d": "fred",
                        },
                    },
                    "provider_resolution": {
                        "primary_provider": "yfinance",
                        "selected_provider": "yfinance",
                        "fallback_providers": ["fred"],
                        "fallback_used": True,
                    },
                }
            ],
            "volatility": {
                "vix": {
                    "canonical_id": "vol.us.vix",
                    "symbol": "^VIX",
                    "display_name": "CBOE Volatility Index",
                    "last": 18.2,
                    "provider": "yfinance",
                },
                "source_resolution": {
                    "primary_provider": "yfinance",
                    "fallback_provider": "finance_data_reader",
                    "selected_provider": "yfinance",
                    "fallback_used": False,
                },
            },
        },
        run_id="run_demo_001",
        as_of=as_of,
    )

    assert [source.provider_id for source in artifact.sources] == [
        "yfinance",
        "fred",
        "finance_data_reader",
        "local_derived",
    ]


def test_d17_derives_relative_value_factors_locally(fake_global_inputs: dict[str, object], as_of: datetime):
    artifact = build_d17(fake_global_inputs, run_id="run_demo_001", as_of=as_of)

    factors = artifact.data["relative_value_factors"]
    assert factors["gold_silver_ratio"] == pytest.approx(2388.2 / 29.9, rel=1e-6)
    assert factors["10Y-2Y"] == pytest.approx((4.32 - 4.71) * 100, rel=1e-6)
    assert factors["Brent-WTI"] == pytest.approx(84.6 - 81.3, rel=1e-6)
    assert factors["derived_by"] == "local_derived"


def test_d17_keeps_multi_source_governance_visible(fake_global_inputs: dict[str, object], as_of: datetime):
    artifact = build_d17(fake_global_inputs, run_id="run_demo_001", as_of=as_of)

    sources_by_provider = {source.provider_id: source for source in artifact.sources}
    assert {
        "yfinance",
        "akshare",
        "fred",
        "finance_data_reader",
        "jin10_etf_flows",
        "local_derived",
    } <= set(sources_by_provider)

    governance = artifact.data["provider_governance"]
    assert governance["jin10_etf_flows"]["role"] == ProviderRole.PRIMARY.value
    assert governance["jin10_etf_flows"]["activation_policy"] == ActivationPolicy.GATED_BEFORE_ENABLEMENT.value
    assert governance["jin10_etf_flows"]["auto_activate"] is False
    assert governance["finance_data_reader"]["activation_policy"] == ActivationPolicy.DEFAULT_PARTIAL.value

    local_derived_governance = governance["local_derived"]
    assert local_derived_governance["role"] == ProviderRole.PRIMARY.value
    assert local_derived_governance["activation_policy"] == ActivationPolicy.DEFAULT_ENABLED.value
    assert local_derived_governance["provenance"] == ProvenanceClass.MIXED.value
    assert local_derived_governance["auto_activate"] is True

    local_derived_source = sources_by_provider["local_derived"]
    assert local_derived_source.role is ProviderRole.PRIMARY
    assert local_derived_source.activation_policy is ActivationPolicy.DEFAULT_ENABLED
    assert local_derived_source.provenance is ProvenanceClass.MIXED


def test_d17_stays_source_gap_when_only_local_derived_metadata_exists(
    fake_target_context: TargetContext,
    as_of: datetime,
):
    artifact = build_d17({"target_context": fake_target_context}, run_id="run_demo_001", as_of=as_of)

    assert artifact.coverage_status is CoverageStatus.SOURCE_GAP
    assert artifact.state.coverage_status is CoverageStatus.SOURCE_GAP
    assert artifact.state.missing_reasons == ["global regime board did not return usable payload"]
    assert artifact.data["relative_value_factors"] == {
        "gold_silver_ratio": None,
        "10Y-2Y": None,
        "us10y_minus_us2y_bps": None,
        "Brent-WTI": None,
        "brent_wti_spread": None,
        "derived_by": "local_derived",
    }


def test_d17_representative_metadata_degrades_to_honest_partials_but_keeps_frozen_8_block_floor(
    fake_target_context: TargetContext,
    as_of: datetime,
):
    artifact = build_d17(
        {
            "target_context": fake_target_context,
            "equity_indices": [
                {
                    "canonical_id": "index.us.sp500",
                    "symbol": "^GSPC",
                    "display_name": "S&P 500",
                    "provider": "yfinance",
                    "price_like": {"latest_value": 5188.0},
                }
            ],
            "index_futures": [
                {
                    "canonical_id": "futures.us.es_continuous",
                    "symbol": "ES=F",
                    "display_name": "Representative futures block",
                    "provider": "akshare",
                }
            ],
            "volatility": {
                "vix": {
                    "canonical_id": "vol.us.vix",
                    "symbol": "^VIX",
                    "display_name": "Representative volatility block",
                    "provider": "yfinance",
                }
            },
            "fx": {
                "dxy": {
                    "canonical_id": "fx.us.dxy",
                    "symbol": "DXY",
                    "display_name": "US Dollar Index",
                    "last": 104.6,
                    "provider": "akshare",
                },
                "broad_usd_proxy": {
                    "canonical_id": "fx.us.usd_proxy",
                    "symbol": "DTWEXBGS",
                    "display_name": "sample/demo usd proxy",
                    "provider": "fred",
                },
            },
            "rates": {
                "us2y": {
                    "canonical_id": "rate.us.2y",
                    "symbol": "UST2Y",
                    "display_name": "US 2Y Treasury Yield",
                    "last": 4.71,
                    "provider": "fred",
                },
                "us10y": {
                    "canonical_id": "rate.us.10y",
                    "symbol": "UST10Y",
                    "display_name": "US 10Y Treasury Yield",
                    "last": 4.32,
                    "provider": "fred",
                },
            },
            "commodities": [
                {
                    "canonical_id": "commodity.xauusd.futures",
                    "symbol": "GC=F",
                    "display_name": "Gold",
                    "last": 2388.2,
                    "provider": "akshare",
                },
                {
                    "canonical_id": "commodity.xagusd.futures",
                    "symbol": "SI=F",
                    "display_name": "Silver",
                    "last": 29.9,
                    "provider": "akshare",
                },
                {
                    "canonical_id": "commodity.brent.futures",
                    "symbol": "BZ=F",
                    "display_name": "Brent",
                    "last": 84.6,
                    "provider": "akshare",
                },
                {
                    "canonical_id": "commodity.wti.futures",
                    "symbol": "CL=F",
                    "display_name": "WTI",
                    "last": 81.3,
                    "provider": "akshare",
                    "history_status": "partial",
                },
            ],
            "etf_flows": [
                {
                    "canonical_id": "etf.us.gld",
                    "symbol": "GLD",
                    "display_name": "Representative ETF flow",
                    "provider": "jin10_etf_flows",
                }
            ],
        },
        run_id="run_demo_001",
        as_of=as_of,
    )

    assert artifact.coverage_status is CoverageStatus.PARTIAL
    assert set(artifact.data) >= {
        "equity_indices",
        "index_futures",
        "volatility",
        "fx",
        "rates",
        "commodities",
        "etf_flows",
        "relative_value_factors",
    }
    assert artifact.data["index_futures"] == []
    assert artifact.data["volatility"] == {"vix": {}, "vix_backup": {}}
    assert artifact.data["fx"]["broad_usd_proxy"] == {}
    assert artifact.data["etf_flows"] == []
    assert artifact.data["block_coverage"]["equity_indices"] == CoverageStatus.PARTIAL.value


@pytest.mark.parametrize(
    ("block_name", "block_value", "expected_block"),
    [
        (
            "volatility",
            {"vix": "bad-payload", "vix_backup": 1},
            {"vix": {}, "vix_backup": {}},
        ),
        (
            "fx",
            {"dxy": "bad-payload", "broad_usd_proxy": 1},
            {"dxy": {}, "broad_usd_proxy": {}},
        ),
        (
            "rates",
            {"us2y": "bad-payload", "us10y": 1},
            {"us2y": {}, "us10y": {}},
        ),
    ],
)
def test_d17_degrades_malformed_nested_blocks_to_empty_payload(
    block_name: str,
    block_value: dict[str, object],
    expected_block: dict[str, object],
    fake_target_context: TargetContext,
    as_of: datetime,
):
    artifact = build_d17(
        {"target_context": fake_target_context, block_name: block_value},
        run_id="run_demo_001",
        as_of=as_of,
    )

    assert artifact.coverage_status is CoverageStatus.SOURCE_GAP
    assert artifact.data[block_name] == expected_block


def test_d17_bool_metric_values_do_not_count_as_payload(
    fake_target_context: TargetContext,
    as_of: datetime,
):
    artifact = build_d17(
        {
            "target_context": fake_target_context,
            "fx": {
                "dxy": {
                    "canonical_id": "fx.us.dxy",
                    "symbol": "DXY",
                    "display_name": "US Dollar Index",
                    "last": False,
                    "change_pct": True,
                    "provider": "akshare",
                }
            },
            "commodities": [
                {
                    "canonical_id": "commodity.xauusd.futures",
                    "symbol": "GC=F",
                    "display_name": "Gold",
                    "last": False,
                    "change_pct": True,
                    "provider": "akshare",
                }
            ],
        },
        run_id="run_demo_001",
        as_of=as_of,
    )

    assert artifact.coverage_status is CoverageStatus.SOURCE_GAP
    assert artifact.state.coverage_status is CoverageStatus.SOURCE_GAP
    assert artifact.state.missing_reasons == ["global regime board did not return usable payload"]
    assert artifact.data["fx"] == {"dxy": {}, "broad_usd_proxy": {}}
    assert artifact.data["commodities"] == []


def test_d17_dimension_owned_fetch_entrypoint_preserves_deferred_etf_visibility(
    monkeypatch: pytest.MonkeyPatch,
    fake_target_context: TargetContext,
) -> None:
    from finance_data_collector.runtime.support.governance import reset_runtime_route_failure_memory

    reset_runtime_route_failure_memory()
    monkeypatch.setattr(
        runtime_surface,
        "_fetch_yfinance_bundle",
        lambda: {
            "equity_indices": [{
                "canonical_id": "index.us.gspc",
                "symbol": "^GSPC",
                "display_name": "S&P 500",
                "target_market": "us",
                "region": "US",
                "provider": "yfinance",
                "price_like": {"latest_value": 7108.0},
            }],
            "volatility": {"vix": {"last": 18.2, "provider": "yfinance"}, "vix_backup": {}},
        },
    )
    monkeypatch.setattr(
        runtime_surface,
        "_fetch_fred_bundle",
        lambda: {
            "equity_indices": [],
            "rates": {"us10y": {"last": 4.2, "provider": "fred"}},
            "fx": {"broad_usd_proxy": {"last": 123.4, "provider": "fred"}},
            "volatility": {"vix": {}, "vix_backup": {}},
        },
    )
    monkeypatch.setattr(
        runtime_surface,
        "_fetch_akshare_bundle",
        lambda: {
            "equity_indices": [],
            "fx": {"dxy": {"last": 104.6, "provider": "akshare"}},
            "index_futures": [],
            "commodities": [{"display_name": "Gold", "last": 2388.2, "provider": "akshare"}],
        },
    )
    monkeypatch.setattr(
        runtime_surface,
        "_fetch_jin10_etf_bundle",
        lambda: pytest.fail("sync D17 ETF flow fetch should not run"),
    )

    payload = fetch_d17_global_core(fake_target_context)

    assert payload.global_inputs["etf_flows"] == []
    assert payload.global_inputs["derived_metrics"]["sync_deferred_blocks"] == ["etf_flows"]
    assert "sync_deferred_block:etf_flows" in payload.global_inputs["uncertainty_flags"]
    assert payload.provider_attempts[-1].provider == "jin10_etf_flows"
    assert payload.provider_attempts[-1].attempted is False
    assert payload.provider_attempts[-1].outcome == "not_attempted"


def test_d17_dimension_owned_fetch_marks_exact_dxy_history_as_resolved_when_akshare_supplies_it(
    monkeypatch: pytest.MonkeyPatch,
    fake_target_context: TargetContext,
) -> None:
    from finance_data_collector.runtime.support.governance import reset_runtime_route_failure_memory

    reset_runtime_route_failure_memory()
    monkeypatch.setattr(
        runtime_surface,
        "_fetch_yfinance_bundle",
        lambda: {"equity_indices": [], "volatility": {"vix": {"last": 18.2, "change_pct": 1.2, "provider": "yfinance"}, "vix_backup": {}}},
    )
    monkeypatch.setattr(
        runtime_surface,
        "_fetch_fred_bundle",
        lambda: {"equity_indices": [], "rates": {}, "fx": {"broad_usd_proxy": {"last": 123.4, "provider": "fred"}}, "volatility": {"vix": {}, "vix_backup": {}}},
    )
    monkeypatch.setattr(
        runtime_surface,
        "_fetch_akshare_bundle",
        lambda: {
            "equity_indices": [],
            "fx": {"dxy": {"last": 104.6, "change_pct": 0.21, "provider": "akshare", "history_status": "available", "history_as_of_date": "2026-04-19"}},
            "index_futures": [],
            "commodities": [{"display_name": "WTI", "last": 81.3, "provider": "akshare", "history_status": "available"}],
        },
    )

    payload = fetch_d17_global_core(fake_target_context)

    assert payload.global_inputs["fx"]["source_resolution"] == {
        "primary_provider": "akshare",
        "fallback_provider": "fred",
        "selected_provider": "akshare",
        "fallback_used": False,
        "uses_proxy_history": False,
    }
    assert "exact_dxy_history_partial" not in payload.global_inputs["uncertainty_flags"]


def test_d17_dimension_owned_rehydrate_entrypoint_restores_global_inputs(
    fake_target_context: TargetContext,
) -> None:
    payload = {
        "metadata": {"target_context": fake_target_context.model_dump(mode="json")},
        "data": {
            "rates": {"us10y": {"last": 4.2, "provider": "fred"}},
            "provider_governance": {
                "yfinance": {"activation_policy": "default_enabled"},
                "fred": {"activation_policy": "default_enabled"},
            },
        },
        "derived_metrics": {"sync_deferred_blocks": ["etf_flows"]},
        "state": {"uncertainty_flags": ["sync_deferred_block:etf_flows"]},
    }

    global_inputs = rehydrate_d17_global_inputs(payload)

    assert global_inputs["target_context"] == fake_target_context
    assert global_inputs["derived_metrics"] == {"sync_deferred_blocks": ["etf_flows"]}
    assert global_inputs["uncertainty_flags"] == ["sync_deferred_block:etf_flows"]
    assert global_inputs["provider_stack"] == ["yfinance", "fred"]


def test_d17_dimension_owned_representative_inputs_keep_owner_shape(
    fake_target_context: TargetContext,
) -> None:
    assert representative_d17_global_inputs(fake_target_context) == {"target_context": fake_target_context}


def test_d17_dimension_owned_enrich_entrypoint_executes_staged_etf_flow_fetch(
    monkeypatch: pytest.MonkeyPatch,
    fake_target_context: TargetContext,
) -> None:
    from finance_data_collector.runtime.support.governance import reset_runtime_route_failure_memory

    reset_runtime_route_failure_memory()
    global_inputs = {
        "target_context": fake_target_context,
        "equity_indices": [],
        "index_futures": [],
        "volatility": {"vix": {}, "vix_backup": {}},
        "fx": {},
        "rates": {},
        "commodities": [],
        "etf_flows": [],
        "provider_stack": ["yfinance", "fred", "akshare", "jin10_etf_flows", "local_derived"],
        "derived_metrics": {"sync_deferred_blocks": ["etf_flows"]},
        "uncertainty_flags": ["sync_deferred_block:etf_flows"],
    }
    monkeypatch.setattr(
        runtime_surface,
        "_fetch_jin10_etf_bundle",
        lambda: {
            "etf_flows": [{
                "canonical_id": "etf.us.gld",
                "symbol": "GLD",
                "display_name": "SPDR Gold Shares",
                "metric": "holdings_ton",
                "latest_value": 874.3,
                "change_1d": -1.2,
                "as_of_date": "2026-04-17",
                "provider": "jin10_etf_flows",
            }]
        },
    )

    payload = enrich_d17_global_core(fake_target_context, global_inputs)

    assert payload.global_inputs["derived_metrics"]["sync_deferred_blocks"] == []
    assert "sync_deferred_block:etf_flows" not in payload.global_inputs["uncertainty_flags"]
    assert payload.global_inputs["etf_flows"][0]["provider"] == "jin10_etf_flows"
    assert payload.provider_attempts[0].outcome == "available"


def test_d17_runtime_surface_frame_pick_prefers_exact_code_over_broad_token_match() -> None:
    frame = pd.DataFrame(
        [
            {"代码": "AS51", "名称": "澳大利亚标普200", "最新价": 8949.40, "涨跌幅": -0.04},
            {"代码": "SPX", "名称": "标普500", "最新价": 7103.49, "涨跌幅": -0.08},
        ]
    )

    row = runtime_surface._frame_pick(frame, codes=("SPX",), exact_names=("标普500",), name_tokens=("标普",))

    assert row is not None
    assert str(row["代码"]) == "SPX"
    assert str(row["名称"]) == "标普500"



def test_d17_runtime_surface_merge_equity_indices_surfaces_primary_vs_fallback_field_ownership() -> None:
    merged = runtime_surface._merge_equity_indices(
        [
            {
                "canonical_id": "index.us.gspc",
                "symbol": "^GSPC",
                "display_name": "S&P 500",
                "target_market": "us",
                "region": "US",
                "provider": "yfinance",
                "price_like": {"latest_value": 7108.0, "provider_observed_at": "2026-04-21T10:00:00+00:00"},
            }
        ],
        [
            {
                "canonical_id": "index.us.gspc",
                "symbol": "^GSPC",
                "display_name": "S&P 500",
                "target_market": "us",
                "region": "US",
                "provider": "fred",
                "price_like": {
                    "latest_value": 7109.1,
                    "change_5d": 1.2,
                    "change_20d": 3.4,
                    "change_60d": 7.8,
                    "vs_ma20_pct": 0.8,
                    "vs_ma60_pct": 2.1,
                },
            }
        ],
    )

    entry = merged[0]
    assert entry["provider_resolution"] == {
        "primary_provider": "yfinance",
        "selected_provider": "yfinance",
        "fallback_providers": ["fred"],
        "fallback_used": True,
    }
    assert entry["price_like"]["field_provenance"] == {
        "latest_value": "yfinance",
        "provider_observed_at": "yfinance",
        "change_5d": "fred",
        "change_20d": "fred",
        "change_60d": "fred",
        "vs_ma20_pct": "fred",
        "vs_ma60_pct": "fred",
    }



def test_d17_runtime_surface_merge_volatility_promotes_fred_vix_when_yahoo_is_unavailable() -> None:
    merged = runtime_surface._merge_volatility_blocks(
        {"vix": {}, "vix_backup": {}},
        {
            "vix": {
                "canonical_id": "vol.us.vix",
                "symbol": "VIXCLS",
                "display_name": "CBOE Volatility Index",
                "last": 18.87,
                "change_pct": 7.95,
                "provider": "fred",
            },
            "vix_backup": {},
        },
    )

    assert merged["vix"]["provider"] == "fred"
    assert merged["source_resolution"] == {
        "primary_provider": "yfinance",
        "fallback_provider": "fred",
        "selected_provider": "fred",
        "fallback_used": True,
    }



def test_d17_runtime_surface_global_input_providers_include_provenance_only_fallback_contributors() -> None:
    providers = runtime_surface._global_input_providers(
        {
            "equity_indices": [
                {
                    "provider": "yfinance",
                    "price_like": {
                        "latest_value": 7108.0,
                        "change_5d": 1.2,
                        "field_provenance": {
                            "latest_value": "yfinance",
                            "change_5d": "fred",
                        },
                    },
                    "provider_resolution": {
                        "primary_provider": "yfinance",
                        "selected_provider": "yfinance",
                        "fallback_providers": ["fred"],
                        "fallback_used": True,
                    },
                }
            ],
            "volatility": {
                "vix": {
                    "provider": "yfinance",
                    "last": 18.2,
                },
                "source_resolution": {
                    "primary_provider": "yfinance",
                    "fallback_provider": "finance_data_reader",
                    "selected_provider": "yfinance",
                    "fallback_used": False,
                },
            },
        }
    )

    assert providers == ["yfinance", "fred", "finance_data_reader", "local_derived"]



def test_d17_runtime_surface_keeps_futures_and_commodities_when_index_spot_fails(monkeypatch: pytest.MonkeyPatch) -> None:
    futures_frame = runtime_surface._prepare_frame_pick_frame(
        pd.DataFrame(
            [
                {"代码": "ES00Y", "名称": "小型标普当月连续", "最新价": 7161.25, "涨跌幅": -0.14, "昨结": 7171.0, "持仓量": 0},
                {"代码": "NQ00Y", "名称": "小型纳指当月连续", "最新价": 27198.58, "涨跌幅": 0.11, "昨结": 27168.0, "持仓量": 0},
                {"代码": "YM00Y", "名称": "小型道指当月连续", "最新价": 49276.0, "涨跌幅": -0.04, "昨结": 49296.0, "持仓量": 74716},
                {"代码": "GC00Y", "名称": "COMEX黄金", "最新价": 4575.4, "涨跌幅": -0.72, "昨结": 4608.6, "持仓量": 263419},
                {"代码": "SI00Y", "名称": "COMEX白银", "最新价": 73.065, "涨跌幅": -0.92, "昨结": 73.745, "持仓量": 71246},
                {"代码": "CL00Y", "名称": "NYMEX原油", "最新价": 103.43, "涨跌幅": 3.5, "昨结": 99.93, "持仓量": 296855},
                {"代码": "B27M", "名称": "布伦特原油2706", "最新价": 80.27, "涨跌幅": 1.47, "昨结": 79.10, "持仓量": 138155},
                {"代码": "B27F", "名称": "布伦特原油2701", "最新价": 86.11, "涨跌幅": 1.74, "昨结": 84.64, "持仓量": 74680},
            ]
        )
    )

    def boom():
        raise JSONDecodeError("bad json", "", 0)

    monkeypatch.setattr(runtime_surface, "_fetch_akshare_global_index_frame", boom)
    monkeypatch.setattr(runtime_surface, "_fetch_akshare_global_futures_frame", lambda: futures_frame)

    bundle = runtime_surface._fetch_akshare_bundle()

    assert bundle["equity_indices"] == []
    assert bundle["fx"] == {"dxy": {}}
    assert [entry["symbol"] for entry in bundle["index_futures"]] == ["ES=F", "NQ=F", "YM=F"]
    assert [entry["display_name"] for entry in bundle["commodities"]] == ["Gold", "Silver", "WTI", "Brent"]
