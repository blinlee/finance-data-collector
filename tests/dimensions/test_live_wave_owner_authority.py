from __future__ import annotations

from finance_data_collector.enums import AssetType, Market
from finance_data_collector.models.identity import TargetContext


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


def test_d1_fetch_uses_dimension_local_route_helpers(monkeypatch) -> None:
    from finance_data_collector.dimensions import d1_quote_snapshot

    monkeypatch.setattr(d1_quote_snapshot, "_now_iso", lambda: "2026-05-03T09:35:00+08:00")
    monkeypatch.setattr(d1_quote_snapshot, "_resolve_cn_a_snapshot_trade_date", lambda _observed_at: "2026-05-03")
    monkeypatch.setattr(d1_quote_snapshot, "_fetch_xq_individual_snapshot", lambda _target: {"货币": "CNY"})
    monkeypatch.setattr(d1_quote_snapshot, "_fetch_akshare_bid_ask_snapshot", lambda _symbol: {"买一": 1687.9, "买一量": 32, "卖一": 1688.1, "卖一量": 21})
    monkeypatch.setattr(d1_quote_snapshot, "_fetch_eastmoney_quote", lambda _target: {})
    monkeypatch.setattr(d1_quote_snapshot, "_fetch_tencent_quote", lambda _symbol: {})
    monkeypatch.setattr(d1_quote_snapshot, "_fetch_cn_a_halt_rows", lambda _trade_date: [])

    payload = d1_quote_snapshot.fetch_d1_runtime_payload(fake_a_share_equity())

    assert payload.orderbook_lite["best_bid"] == 1687.9
    assert payload.source_providers == []


def test_d7_fetch_uses_dimension_runtime_surface(monkeypatch) -> None:
    from finance_data_collector.dimensions import d7_market_structure, d7_market_structure_runtime

    monkeypatch.setattr(d7_market_structure_runtime, "_fetch_a_share_northbound", lambda _target: {"holding_value": 12})
    monkeypatch.setattr(d7_market_structure_runtime, "_fetch_a_share_margin", lambda _target: {"financing_balance": 34})
    monkeypatch.setattr(d7_market_structure_runtime, "_fetch_a_share_dragon_tiger", lambda _target, include_structure_meta=True: ([{"trade_date": "2026-05-03"}], {"provider_variant": "test"}))
    monkeypatch.setattr(d7_market_structure_runtime, "_fetch_a_share_shareholder_changes", lambda _target: [{"holder_name": "A"}])
    monkeypatch.setattr(d7_market_structure_runtime, "_fetch_a_share_pledge", lambda _target: {"pledged_ratio": 0.0})
    monkeypatch.setattr(d7_market_structure_runtime, "_fetch_a_share_top10_shareholders", lambda _target: ([{"holder_name": "HKCC"}], "2026-05-02"))
    monkeypatch.setattr(d7_market_structure_runtime, "_fetch_a_share_restricted_unlock_calendar", lambda _target: [{"unlock_date": "2026-05-10"}])

    payload = d7_market_structure.fetch_a_share_d7_runtime_payload(fake_a_share_equity())

    assert payload.northbound["holding_value"] == 12
    assert payload.derived_metrics["block_coverage"]["northbound"] == "available"


def test_d12_fetch_uses_dimension_runtime_surface(monkeypatch) -> None:
    from finance_data_collector.dimensions import d12_event_rule_metadata, d12_event_rule_metadata_runtime

    monkeypatch.setattr(d12_event_rule_metadata_runtime, "_fetch_a_share_actions", lambda _target: [{"action_type": "dividend"}])
    monkeypatch.setattr(d12_event_rule_metadata_runtime, "_fetch_a_share_earnings_calendar", lambda _target: {"schedule": [{"period": "2026Q1"}]})
    monkeypatch.setattr(d12_event_rule_metadata_runtime, "_fetch_a_share_notice_corporate_actions_bundle", lambda _target: {"buybacks": [], "other_corporate_actions": []})
    monkeypatch.setattr(d12_event_rule_metadata_runtime, "_fetch_a_share_share_unlocks_bundle", lambda _target: {"share_unlocks": []})
    monkeypatch.setattr(d12_event_rule_metadata_runtime, "_fetch_a_share_trading_rules_bundle", lambda _target: {"trading_rules": {"lot_size": 100}})

    payload = d12_event_rule_metadata.fetch_a_share_d12_runtime_payload(fake_a_share_equity())

    assert payload.actions[0]["action_type"] == "dividend"
    assert payload.derived_metrics["block_coverage"]["actions"] == "available"
    assert payload.provider_attempts[-1].provider == "akshare"


def test_d17_fetch_uses_dimension_runtime_surface(monkeypatch) -> None:
    from finance_data_collector.dimensions import d17_global_regime_factor_board, d17_global_regime_factor_board_runtime

    monkeypatch.setattr(d17_global_regime_factor_board_runtime, "_fetch_yfinance_bundle", lambda: {"equity_indices": [], "volatility": {"vix": {}, "vix_backup": {}}})
    monkeypatch.setattr(d17_global_regime_factor_board_runtime, "_fetch_fred_bundle", lambda: {"equity_indices": [], "rates": {}, "fx": {}, "volatility": {"vix": {}, "vix_backup": {}}})
    monkeypatch.setattr(d17_global_regime_factor_board_runtime, "_fetch_akshare_bundle", lambda: {"equity_indices": [], "fx": {}, "index_futures": [], "commodities": []})
    monkeypatch.setattr(d17_global_regime_factor_board_runtime, "_fetch_jin10_etf_bundle", lambda: {"etf_flows": []})

    payload = d17_global_regime_factor_board.fetch_d17_global_core(fake_a_share_equity())

    assert payload.global_inputs["derived_metrics"]["sync_deferred_blocks"] == ["etf_flows"]
    assert payload.source_providers == ["yfinance", "local_derived"]
