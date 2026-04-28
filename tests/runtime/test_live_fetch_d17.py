from __future__ import annotations

import pandas as pd

from finance_data_collector.enums import AssetType, Market
from finance_data_collector.models.identity import TargetContext
from finance_data_collector.runtime import live_fetch
from finance_data_collector.runtime.live_fetch import (
    _frame_pick,
    _global_input_providers,
    _merge_equity_indices,
    _merge_volatility_blocks,
)


import pytest


@pytest.fixture(autouse=True)
def reset_live_fetch_runtime_state() -> None:
    live_fetch.reset_runtime_provider_state()
    yield
    live_fetch.reset_runtime_provider_state()


def test_frame_pick_prefers_exact_code_for_sp500_over_broad_token_match() -> None:
    frame = pd.DataFrame(
        [
            {"代码": "AS51", "名称": "澳大利亚标普200", "最新价": 8949.40, "涨跌幅": -0.04},
            {"代码": "SPX", "名称": "标普500", "最新价": 7103.49, "涨跌幅": -0.08},
        ]
    )

    row = _frame_pick(frame, codes=("SPX",), exact_names=("标普500",), name_tokens=("标普",))

    assert row is not None
    assert str(row["代码"]) == "SPX"
    assert str(row["名称"]) == "标普500"


def test_merge_equity_indices_deduplicates_and_backfills_price_like_windows() -> None:
    merged = _merge_equity_indices(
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
        [
            {
                "canonical_id": "index.us.gspc",
                "symbol": "^GSPC",
                "display_name": "S&P 500",
                "target_market": "us",
                "region": "US",
                "provider": "akshare",
                "price_like": {"latest_value": 7103.5},
            }
        ],
    )

    assert len(merged) == 1
    entry = merged[0]
    assert entry["provider"] == "yfinance"
    assert entry["price_like"]["latest_value"] == 7108.0
    assert entry["price_like"]["change_5d"] == 1.2
    assert entry["price_like"]["change_20d"] == 3.4
    assert entry["price_like"]["change_60d"] == 7.8
    assert entry["price_like"]["vs_ma20_pct"] == 0.8
    assert entry["price_like"]["vs_ma60_pct"] == 2.1


def test_merge_equity_indices_surfaces_primary_vs_fallback_field_ownership() -> None:
    merged = _merge_equity_indices(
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


def test_merge_volatility_promotes_fred_vix_when_yahoo_is_unavailable() -> None:
    merged = _merge_volatility_blocks(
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
    assert merged["vix"]["last"] == 18.87
    assert merged["vix_backup"] == {}
    assert merged["source_resolution"] == {
        "primary_provider": "yfinance",
        "fallback_provider": "fred",
        "selected_provider": "fred",
        "fallback_used": True,
    }


def test_merge_volatility_keeps_fred_as_backup_when_yahoo_primary_exists() -> None:
    merged = _merge_volatility_blocks(
        {
            "vix": {
                "canonical_id": "vol.us.vix",
                "symbol": "^VIX",
                "display_name": "CBOE Volatility Index",
                "last": 18.2,
                "change_pct": 1.4,
                "provider": "yfinance",
            },
            "vix_backup": {},
        },
        {
            "vix": {
                "canonical_id": "vol.us.vix",
                "symbol": "VIXCLS",
                "display_name": "CBOE Volatility Index",
                "last": 18.1,
                "change_pct": 1.1,
                "provider": "fred",
            },
            "vix_backup": {},
        },
    )

    assert merged["vix"]["provider"] == "yfinance"
    assert merged["vix_backup"]["provider"] == "fred"
    assert merged["source_resolution"] == {
        "primary_provider": "yfinance",
        "fallback_provider": "fred",
        "selected_provider": "yfinance",
        "fallback_used": False,
    }


def test_global_input_providers_include_provenance_only_fallback_contributors() -> None:
    providers = _global_input_providers(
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


def test_d16_fast_path_does_not_sync_fetch_jiedu(monkeypatch) -> None:
    target_context = TargetContext(
        canonical_id="equity.hk.00700",
        symbol="00700.HK",
        display_name="Tencent Holdings",
        asset_type=AssetType.EQUITY,
        market=Market.HK,
        exchange="HKEX",
        currency="HKD",
        timezone="Asia/Hong_Kong",
    )

    monkeypatch.setattr(live_fetch, "fetch_jin10_calendar", lambda _date: [{"data_id": "cal-001", "country": "美国", "indicator_name": "CPI", "pub_time": "2026-04-19T02:00:00+00:00"}])
    monkeypatch.setattr(live_fetch, "_jin10_window_dates", lambda **_kwargs: ["2026-04-19"])
    monkeypatch.setattr(live_fetch, "fetch_jin10_events", lambda _date: [])
    monkeypatch.setattr(live_fetch, "fetch_jin10_flash", lambda page=1: [])
    monkeypatch.setattr(live_fetch, "fetch_jin10_holidays", lambda: {})
    monkeypatch.setattr(live_fetch, "fetch_jin10_jiedu", lambda _data_id: pytest.fail("fast path must not sync fetch jiedu"))

    bundle = live_fetch._fetch_jin10_macro_fast_bundle(target_context)

    assert bundle["events"][0]["evidence_refs"] == ["jin10://calendar/cal-001"]
    assert bundle["derived_metrics"]["delivery_governance"]["blocks"]["calendar_jiedu"]["enrich_pending"] is True



def test_fetch_d16_runtime_bundle_keeps_fast_path_when_enrichment_fails(monkeypatch) -> None:
    target_context = TargetContext(
        canonical_id="equity.hk.00700",
        symbol="00700.HK",
        display_name="Tencent Holdings",
        asset_type=AssetType.EQUITY,
        market=Market.HK,
        exchange="HKEX",
        currency="HKD",
        timezone="Asia/Hong_Kong",
    )

    monkeypatch.setattr(
        live_fetch,
        "_fetch_jin10_macro_fast_bundle",
        lambda _target: {
            "target_context": _target,
            "events": [{"event_id": "macro-001", "title": "Fed guidance", "source": "jin10_calendar"}],
            "macro_releases": [{"text": "Fed guidance", "event_time": "2026-04-19T02:00:00+00:00"}],
            "policy_risk_events": [],
            "holiday_context": [],
            "background_explainers": [],
            "source_breakdown": [],
            "top_topics": [],
            "linked_d9_event_ids": [],
            "coverage_window": {"start": "2026-04-16T09:30:00+00:00", "end": "2026-04-19T09:30:00+00:00"},
            "derived_metrics": {
                "global_risk_bias": "mixed",
                "urgency_score": 0.4,
                "path_governance": {"fast_path": "available", "enrich_path": "not_attempted"},
            },
            "uncertainty_flags": [],
            "source_providers": ["jin10_public_macro"],
            "attempted_providers": ["jin10_public_macro"],
        },
    )
    monkeypatch.setattr(
        live_fetch,
        "_enrich_d16_macro_bundle_with_xnews",
        lambda _bundle: (_ for _ in ()).throw(RuntimeError("xnews down")),
    )

    bundle = live_fetch.fetch_d16_runtime_bundle(target_context)

    assert bundle.source_providers == ["jin10_public_macro"]
    assert bundle.macro_bundle["macro_releases"]
    assert "jin10_xnews_partial" in bundle.macro_bundle["uncertainty_flags"]
    assert bundle.macro_bundle["derived_metrics"]["path_governance"] == {
        "fast_path": "available",
        "enrich_path": "runtime_failed",
    }
    assert [attempt.outcome for attempt in bundle.provider_attempts] == ["available", "runtime_failed"]


def test_fetch_d17_runtime_bundle_keeps_core_routes_and_surfaces_gated_etf_enrichment(monkeypatch) -> None:
    target_context = TargetContext(
        canonical_id="equity.cn_a.600519",
        symbol="SH600519",
        display_name="Kweichow Moutai",
        asset_type=AssetType.EQUITY,
        market=Market.CN_A,
        exchange="SH",
        currency="CNY",
        timezone="Asia/Shanghai",
    )

    monkeypatch.setattr(live_fetch, "_fetch_yfinance_bundle", lambda: {"equity_indices": [], "volatility": {"vix": {}, "vix_backup": {}}})
    monkeypatch.setattr(
        live_fetch,
        "_fetch_fred_bundle",
        lambda: {
            "equity_indices": [],
            "rates": {
                "us2y": {"last": 4.71, "provider": "fred"},
                "us10y": {"last": 4.32, "provider": "fred"},
            },
            "fx": {"broad_usd_proxy": {"last": 123.4, "provider": "fred"}},
            "volatility": {"vix": {}, "vix_backup": {}},
        },
    )
    monkeypatch.setattr(
        live_fetch,
        "_fetch_akshare_bundle",
        lambda: {
            "equity_indices": [
                {
                    "canonical_id": "index.us.gspc",
                    "symbol": "^GSPC",
                    "display_name": "S&P 500",
                    "target_market": "us",
                    "region": "US",
                    "provider": "akshare",
                    "price_like": {"latest_value": 7108.0},
                }
            ],
            "fx": {"dxy": {"last": 104.6, "provider": "akshare"}},
            "index_futures": [],
            "commodities": [],
        },
    )

    bundle = live_fetch.fetch_d17_runtime_bundle(target_context)

    assert bundle.source_providers == ["akshare", "fred", "yfinance", "local_derived"]
    assert bundle.global_inputs["etf_flows"] == []
    assert bundle.global_inputs["derived_metrics"]["path_governance"] == {
        "core_path": "available",
        "etf_enrich_path": "gated_before_enablement",
    }
    assert any(attempt.provider == "jin10_etf_flows" and attempt.outcome == "gated_before_enablement" for attempt in bundle.provider_attempts)
    assert any(attempt.provider == "local_derived" and attempt.outcome == "available" for attempt in bundle.provider_attempts)
