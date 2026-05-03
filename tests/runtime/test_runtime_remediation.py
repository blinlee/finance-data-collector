from __future__ import annotations

from finance_data_collector.enums import AssetType, Market
from finance_data_collector.models.identity import TargetContext
from finance_data_collector.runtime import live_fetch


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


def test_live_fetch_d7_route_forwarder_delegates_to_dimension_runtime(monkeypatch) -> None:
    from finance_data_collector.dimensions import d7_market_structure_runtime

    monkeypatch.setattr(d7_market_structure_runtime, "_fetch_a_share_northbound", lambda _target: {"holding_value": 1})

    assert live_fetch._fetch_a_share_northbound(fake_a_share_equity()) == {"holding_value": 1}


def test_live_fetch_d12_route_forwarder_delegates_to_dimension_runtime(monkeypatch) -> None:
    from finance_data_collector.dimensions import d12_event_rule_metadata_runtime

    monkeypatch.setattr(d12_event_rule_metadata_runtime, "_fetch_a_share_actions", lambda _target: [{"action_type": "dividend"}])

    assert live_fetch._fetch_a_share_actions(fake_a_share_equity()) == [{"action_type": "dividend"}]


def test_live_fetch_d17_route_forwarder_delegates_to_dimension_runtime(monkeypatch) -> None:
    from finance_data_collector.dimensions import d17_global_regime_factor_board_runtime

    monkeypatch.setattr(
        d17_global_regime_factor_board_runtime,
        "_fetch_yfinance_bundle",
        lambda: {"equity_indices": [], "volatility": {"vix": {}, "vix_backup": {}}},
    )

    assert live_fetch._fetch_yfinance_bundle() == {"equity_indices": [], "volatility": {"vix": {}, "vix_backup": {}}}
