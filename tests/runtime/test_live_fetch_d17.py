from __future__ import annotations

import pandas as pd

from finance_data_collector.runtime.live_fetch import (
    _frame_pick,
    _global_input_providers,
    _merge_equity_indices,
    _merge_volatility_blocks,
)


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
