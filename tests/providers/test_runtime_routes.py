import json
from datetime import datetime, timezone

import pytest

from finance_data_collector.dimensions import d16_external_context_runtime as d16_runtime_surface
from finance_data_collector.dimensions.d16_external_context import representative_d16_macro_bundle
from finance_data_collector.dimensions.d17_global_regime_factor_board import representative_d17_global_inputs
from finance_data_collector.enums import AssetType, CoverageStatus, Market
from finance_data_collector.models.identity import TargetContext
from finance_data_collector.providers.ah_public import build_ah_public_route
from finance_data_collector.providers.governance import build_provider_attempts_from_routes, derive_runtime_state
from finance_data_collector.providers.registry import resolve_runtime_routes
from finance_data_collector.runtime import orchestrator as runtime_orchestrator
from finance_data_collector.runtime.orchestrator import run_collection, status_for_run
from finance_data_collector.runtime.support import payloads as runtime_payloads


REMOVED_SENTIMENT_DIMENSION = "D" + str(11)


@pytest.fixture(autouse=True)
def stub_runtime_fetches(monkeypatch):
    from finance_data_collector.dimensions import (
        d1_quote_snapshot,
        d2_price_window,
        d7_market_structure,
        d10_research_digest,
        d12_event_rule_metadata,
        d16_external_context,
        d17_global_regime_factor_board,
    )

    def available_attempt(provider: str, detail: str):
        return runtime_orchestrator.ProviderAttempt(
            provider=provider,
            route_role="mainline_public",
            attempted=True,
            outcome="available",
            detail=detail,
        )

    def fake_d1_payload(target_context):
        if target_context.asset_type is not AssetType.EQUITY or target_context.market not in {Market.CN_A, Market.HK}:
            return runtime_payloads.D1RuntimePayload(
                quote={},
                orderbook_lite={},
                trading_status={},
                meta={},
                provider_attempts=[],
                source_providers=[],
            )
        return runtime_payloads.D1RuntimePayload(
            quote={
                "last_price": 1688.0,
                "prev_close": 1672.3,
                "open": 1675.0,
                "high": 1692.5,
                "low": 1668.2,
                "change_amount": 15.7,
                "change_pct": 0.939,
                "volume_shares": 3520180,
                "turnover_amount": 5943000000,
                "quote_timestamp": "2026-04-27T09:35:00+08:00",
                "trade_date": "2026-04-27",
                "currency": "CNY",
            },
            orderbook_lite={
                "bids": [{"level": 1, "price": 1687.9, "volume_shares": 3200}],
                "asks": [{"level": 1, "price": 1688.1, "volume_shares": 2100}],
                "best_bid": 1687.9,
                "best_ask": 1688.1,
            },
            trading_status={
                "market_status": "trading",
                "session_phase": "continuous_auction",
                "is_halted": False,
                "tradable": True,
                "limit_state": "normal",
            },
            meta={
                "provider_observed_at": "2026-04-27T01:35:00+00:00",
                "quote_source_family": "akshare.stock_bid_ask_em",
                "orderbook_lite_source_family": "akshare.stock_bid_ask_em",
                "trading_status_source_family": "akshare.stock_bid_ask_em+stock_tfp_em",
            },
            provider_attempts=[
                available_attempt("akshare", "AKShare stock_bid_ask_em D1 quote snapshot route executed"),
                available_attempt("akshare", "AKShare stock_tfp_em D1 halt registry route executed"),
            ],
            source_providers=["akshare"],
        )

    def fake_d2_payload(target_context):
        if target_context.asset_type is not AssetType.EQUITY or target_context.market not in {Market.CN_A, Market.HK}:
            return runtime_payloads.D2RuntimePayload(
                recent_bars={},
                intraday_window={},
                derived_metrics={},
                provider_attempts=[],
                source_providers=[],
            )
        return runtime_payloads.D2RuntimePayload(
            recent_bars={
                "bars": [
                    {"date": "2026-04-24", "open": 1668.0, "close": 1672.3},
                    {"date": "2026-04-25", "open": 1673.0, "close": 1688.0},
                ]
            },
            intraday_window={"benchmark": "CSI300", "window": "representative"},
            derived_metrics={"recent_bar_count": 2, "return_5d": 1.12},
            provider_attempts=[available_attempt("akshare", "AKShare D2 route executed")],
            source_providers=["akshare"],
        )

    def fake_d7_payload(target_context):
        if target_context.market is not Market.CN_A or target_context.asset_type is not AssetType.EQUITY:
            return runtime_payloads.D7RuntimePayload(
                northbound={},
                southbound={},
                margin={},
                dragon_tiger=[],
                shareholder_changes=[],
                pledge={},
                seat_or_structure_meta={},
                derived_metrics={},
                provider_attempts=[],
                source_providers=[],
            )
        return runtime_payloads.D7RuntimePayload(
            northbound={"holding_value": 12000000000},
            southbound={
                "applicable": False,
                "reason": "southbound holdings apply to Hong Kong targets only",
                "current_target_market": "cn_a",
            },
            margin={"financing_balance": 2800000000},
            dragon_tiger=[{"trade_date": "2026-04-17", "net_buy": 95000000}],
            shareholder_changes=[{"holder_name": "Test Holder"}],
            pledge={"pledged_ratio": 0.0},
            seat_or_structure_meta={"trading_seats": [{"seat_name": "机构专用"}], "source_family": "dragon_tiger_public_seat_stats"},
            derived_metrics={"populated_block_count": 7, "expected_block_count": 7, "provider_backed_block_count": 6},
            provider_attempts=[available_attempt("akshare", "AKShare D7 route executed")],
            source_providers=["akshare"],
        )

    def fake_d10_payload(target_context):
        if target_context.market is not Market.CN_A or target_context.asset_type is not AssetType.EQUITY:
            return runtime_payloads.D10RuntimePayload(
                entries=[],
                source_breakdown=[],
                top_topics=[],
                linked_d9_event_ids=[],
                coverage_window=None,
                uncertainty_flags=[],
                provider_attempts=[],
                source_providers=[],
            )
        return runtime_payloads.D10RuntimePayload(
            entries=[
                {
                    "report_id": "rpt-001",
                    "date": "2026-04-17",
                    "institution": "Test Securities",
                    "rating": "Buy",
                    "rating_action": "maintain",
                    "title": "Moutai refresh",
                    "source": "Eastmoney Data Center / 个股研报",
                    "summary": "Research coverage stub for Task 11 route tests.",
                    "target_price": 1920.0,
                    "eps_fy1": 74.2,
                    "eps_fy2": 81.5,
                    "forecast_revision_direction": "up",
                    "derived_metrics": {"importance": 0.88},
                }
            ],
            source_breakdown=[
                {
                    "source": "Eastmoney Data Center / 个股研报",
                    "type": "research_report",
                    "item_count": 1,
                    "effective_item_count": 1,
                }
            ],
            top_topics=[
                {
                    "topic": "渠道动销",
                    "topic_scope": "target_linked",
                    "stance": "bullish",
                    "mention_count": 1,
                }
            ],
            linked_d9_event_ids=[],
            coverage_window={"start": "2026-04-17", "end": "2026-04-17"},
            uncertainty_flags=["linked_d9_event_ids_unavailable"],
            provider_attempts=[available_attempt("akshare", "AKShare D10 route executed")],
            source_providers=["akshare"],
        )

    def fake_d16_payload(target_context):
        return runtime_payloads.D16RuntimePayload(
            macro_bundle={
                **representative_d16_macro_bundle(target_context),
                "source_breakdown": [
                    {"source": "jin10_calendar", "type": "macro_release", "item_count": 2, "effective_item_count": 2},
                    {"source": "jin10_event", "type": "policy_or_geopolitical", "item_count": 1, "effective_item_count": 1},
                ],
                "top_topics": [
                    {"topic": "Fed guidance", "topic_scope": "market_wide", "stance": "neutral_or_mixed", "mention_count": 2},
                ],
                "macro_releases": [{"text": "Fed speakers stressed patience and data dependence.", "event_time": "2026-04-19T02:00:00+00:00"}],
                "policy_risk_events": [{"text": "Tariff rhetoric may keep export-sensitive sectors volatile.", "event_time": "2026-04-19T05:00:00+00:00"}],
                "holiday_context": [{"text": "No major market holiday mismatch today.", "event_time": "2026-04-19T00:00:00+00:00"}],
                "background_explainers": [{"text": "A softer dollar impulse can partially offset tariff-driven pressure for Hong Kong risk assets.", "event_time": "2026-04-19T06:00:00+00:00"}],
                "linked_d9_event_ids": [],
                "coverage_window": {
                    "start": "2026-04-16T09:30:00+00:00",
                    "end": "2026-04-19T09:30:00+00:00",
                },
            },
            provider_attempts=[available_attempt("jin10_public_macro", "Jin10 D16 route executed")],
            source_providers=["jin10_public_macro"],
        )

    def fake_d17_payload(target_context):
        return runtime_payloads.D17RuntimePayload(
            global_inputs=representative_d17_global_inputs(target_context),
            provider_attempts=[available_attempt("yfinance", "YFinance D17 route executed")],
            source_providers=["yfinance"],
        )

    def fake_d12_payload(_target_context):
        return runtime_payloads.D12RuntimePayload(
            actions=[{"action_type": "dividend", "effective_date": "2026-04-20"}],
            buybacks=[{"announcement_date": "2026-04-03", "action_type": "repurchase_progress"}],
            share_unlocks=[],
            other_corporate_actions=[],
            earnings_calendar={"schedule": [{"date": "2026-04-30", "period": "2026Q1"}]},
            contract_specs={},
            rolling_schedule={},
            delivery_rules={},
            trading_rules={"lot_size": 100},
            derived_metrics={"price_limit_pct": 0.1},
            provider_attempts=[available_attempt("akshare", "AKShare D12 route executed")],
            source_providers=["akshare"],
        )

    monkeypatch.setattr(runtime_orchestrator, "fetch_d1_runtime_payload", fake_d1_payload)
    monkeypatch.setattr(runtime_orchestrator, "fetch_d2_runtime_payload", fake_d2_payload)
    monkeypatch.setattr(runtime_orchestrator, "fetch_a_share_d7_runtime_payload", fake_d7_payload)
    monkeypatch.setattr(runtime_orchestrator, "fetch_a_share_d10_runtime_payload", fake_d10_payload)
    monkeypatch.setattr(runtime_orchestrator, "fetch_d16_fast_context", fake_d16_payload)
    monkeypatch.setattr(runtime_orchestrator, "fetch_d17_global_core", fake_d17_payload)
    monkeypatch.setattr(runtime_orchestrator, "fetch_a_share_d12_runtime_payload", fake_d12_payload)

    monkeypatch.setattr(d1_quote_snapshot, "fetch_d1_runtime_payload", fake_d1_payload)
    monkeypatch.setattr(d2_price_window, "fetch_d2_runtime_payload", fake_d2_payload)
    monkeypatch.setattr(d7_market_structure, "fetch_a_share_d7_runtime_payload", fake_d7_payload)
    monkeypatch.setattr(d10_research_digest, "fetch_a_share_d10_runtime_payload", fake_d10_payload)
    monkeypatch.setattr(d12_event_rule_metadata, "fetch_a_share_d12_runtime_payload", fake_d12_payload)
    monkeypatch.setattr(d16_external_context, "fetch_d16_fast_context", fake_d16_payload)
    monkeypatch.setattr(d17_global_regime_factor_board, "fetch_d17_global_core", fake_d17_payload)


def test_source_gap_requires_attempted_route_evidence():
    attempts = build_provider_attempts_from_routes(
        [build_ah_public_route(dimension_id="D1", target_class="a_share_equity")],
        coverage_status=CoverageStatus.SOURCE_GAP,
    )

    assert attempts[0].attempted is True
    assert attempts[0].outcome == "insufficient"
    assert derive_runtime_state(CoverageStatus.SOURCE_GAP, attempts) == CoverageStatus.SOURCE_GAP.value


def test_default_runtime_route_restores_d1_quote_snapshot_with_honest_provider_stack(tmp_path):
    result = run_collection("600519", root=tmp_path, selected_dimensions=["D1"])
    status = status_for_run(result["run_id"], root=tmp_path)["dimension_matrix"]["D1"]

    assert status["coverage_status"] == "available"
    assert status["runtime_state"] == "available"
    assert status["runtime_mode"] == "real_fetch"
    assert status["source_providers"] == ["akshare"]
    assert status["attempted_providers"] == ["akshare"]
    assert [attempt["provider"] for attempt in status["provider_attempts"]] == ["akshare", "akshare"]
    assert all(attempt["outcome"] == "available" for attempt in status["provider_attempts"])


def test_default_runtime_route_restores_a_share_research_digest_with_real_fetch(tmp_path):
    result = run_collection("600519", root=tmp_path, selected_dimensions=["D10"])
    status = status_for_run(result["run_id"], root=tmp_path)["dimension_matrix"]["D10"]
    payload = json.loads((tmp_path / f"runs/{result['run_id']}/dimensions/D10_research_index.json").read_text(encoding="utf-8"))

    assert status["coverage_status"] == "available"
    assert status["runtime_state"] == "available"
    assert status["runtime_mode"] == "real_fetch"
    assert status["source_providers"] == ["akshare"]
    assert status["attempted_providers"] == ["akshare"]
    assert [attempt["provider"] for attempt in status["provider_attempts"]] == ["akshare"]
    assert all(attempt["outcome"] == "available" for attempt in status["provider_attempts"])
    assert all(attempt["attempted"] is True for attempt in status["provider_attempts"])
    assert payload["coverage_window"] == {"start": "2026-04-17", "end": "2026-04-17"}
    assert payload["entries"][0]["target_price"] == 1920.0
    assert payload["entries"][0]["eps_fy1"] == 74.2
    assert payload["entries"][0]["eps_fy2"] == 81.5
    assert payload["entries"][0]["forecast_revision_direction"] == "up"
    assert payload["source_breakdown"][0]["type"] == "research_report"
    assert payload["top_topics"][0]["topic"] == "渠道动销"
    assert payload["uncertainty_flags"] == ["linked_d9_event_ids_unavailable"]


def test_default_runtime_route_persists_d16_route_breakdown_and_fresh_window(tmp_path):
    result = run_collection("600519", root=tmp_path, selected_dimensions=["D16"])
    status = status_for_run(result["run_id"], root=tmp_path)["dimension_matrix"]["D16"]
    payload = json.loads((tmp_path / f"runs/{result['run_id']}/dimensions/D16_external_macro_events_index.json").read_text(encoding="utf-8"))

    assert status["source_providers"] == ["jin10_public_macro"]
    assert payload["coverage_window"] == {"start": "2026-04-16T09:30:00+00:00", "end": "2026-04-19T09:30:00+00:00"}
    assert payload["source_breakdown"] == [
        {"source": "jin10_calendar", "type": "macro_release", "item_count": 2, "effective_item_count": 2},
        {"source": "jin10_event", "type": "policy_or_geopolitical", "item_count": 1, "effective_item_count": 1},
    ]
    assert payload["top_topics"][0]["topic"] == "Fed guidance"
    assert payload["linked_d9_event_ids"] == []
    assert "linked_d9_event_ids_unavailable_d9_digest" in payload["uncertainty_flags"]


def test_default_runtime_route_persists_d7_market_boundary_and_real_source_blocks(tmp_path):
    result = run_collection("600519", root=tmp_path, selected_dimensions=["D7"])
    payload = json.loads((tmp_path / f"runs/{result['run_id']}/dimensions/D7_market_structure.json").read_text(encoding="utf-8"))

    assert payload["data"]["southbound"] == {
        "applicable": False,
        "reason": "southbound holdings apply to Hong Kong targets only",
        "current_target_market": "cn_a",
    }
    assert payload["data"]["seat_or_structure_meta"]["source_family"] == "dragon_tiger_public_seat_stats"
    assert payload["derived_metrics"]["populated_block_count"] == 7
    assert payload["derived_metrics"]["expected_block_count"] == 7
    assert payload["derived_metrics"]["provider_backed_block_count"] == 6
    assert "seat_or_structure_meta" in payload["derived_metrics"]["block_coverage"]
    assert payload["derived_metrics"]["provider_governance"]["akshare"]["activation_policy"] == "default_enabled"


def test_jin10_macro_bundle_fetches_each_date_touched_by_72h_window_and_dedupes(monkeypatch):
    observed_at = datetime(2026, 4, 19, 9, 30, tzinfo=timezone.utc)

    class FrozenDateTime(datetime):
        @classmethod
        def now(cls, tz=None):
            if tz is None:
                return observed_at.replace(tzinfo=None)
            return observed_at.astimezone(tz)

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
    calendar_calls: list[str] = []
    event_calls: list[str] = []
    jiedu_calls: list[str] = []
    calendar_rows = {
        "2026-04-16": [
            {
                "data_id": "cal-older",
                "country": "美国",
                "indicator_name": "Retail Sales",
                "pub_time": "2026-04-16T12:30:00+00:00",
                "actual": "0.6%",
                "forecast": "0.4%",
            },
            {
                "data_id": "cal-dup",
                "country": "美国",
                "indicator_name": "CPI",
                "pub_time": "2026-04-16T13:30:00+00:00",
            },
        ],
        "2026-04-17": [
            {
                "data_id": "cal-dup",
                "country": "美国",
                "indicator_name": "CPI",
                "pub_time": "2026-04-16T13:30:00+00:00",
            }
        ],
        "2026-04-18": [],
        "2026-04-19": [
            {
                "data_id": "cal-today",
                "country": "欧元区",
                "indicator_name": "CPI Final",
                "pub_time": "2026-04-19T08:00:00+00:00",
            }
        ],
    }
    event_rows = {
        "2026-04-16": [
            {
                "id": "event-older",
                "country": "美国",
                "event_content": "Tariff announcement widens supply chain risk",
                "event_time": "2026-04-16T15:00:00+00:00",
            },
            {
                "id": "event-dup",
                "country": "英国",
                "event_content": "Sanctions headline pressures European exporters",
                "event_time": "2026-04-16T17:00:00+00:00",
            },
        ],
        "2026-04-17": [
            {
                "id": "event-dup",
                "country": "英国",
                "event_content": "Sanctions headline pressures European exporters",
                "event_time": "2026-04-16T17:00:00+00:00",
            }
        ],
        "2026-04-18": [],
        "2026-04-19": [
            {
                "id": "event-today",
                "country": "日本",
                "event_content": "BOJ comments keep FX markets alert",
                "event_time": "2026-04-19T07:00:00+00:00",
            }
        ],
    }

    monkeypatch.setattr(d16_runtime_surface, "datetime", FrozenDateTime)
    monkeypatch.setattr(
        d16_runtime_surface,
        "fetch_jin10_calendar",
        lambda date_str: calendar_calls.append(date_str) or list(calendar_rows[date_str]),
    )
    monkeypatch.setattr(
        d16_runtime_surface,
        "fetch_jin10_events",
        lambda date_str: event_calls.append(date_str) or list(event_rows[date_str]),
    )
    monkeypatch.setattr(
        d16_runtime_surface,
        "fetch_jin10_jiedu",
        lambda data_id: jiedu_calls.append(str(data_id)) or {"paraphrase": f"jiedu for {data_id}"},
    )
    monkeypatch.setattr(d16_runtime_surface, "fetch_jin10_flash", lambda page=1: [])
    monkeypatch.setattr(d16_runtime_surface, "fetch_jin10_holidays", lambda: {})
    monkeypatch.setattr(d16_runtime_surface, "fetch_jin10_xnews_listing", lambda section_id=53, page=1: [])

    bundle = d16_runtime_surface._fetch_jin10_macro_bundle(target_context)

    assert calendar_calls == ["2026-04-16", "2026-04-17", "2026-04-18", "2026-04-19"]
    assert event_calls == ["2026-04-16", "2026-04-17", "2026-04-18", "2026-04-19"]
    assert jiedu_calls == []
    assert bundle["coverage_window"] == {
        "start": "2026-04-16T09:30:00+00:00",
        "end": "2026-04-19T09:30:00+00:00",
    }
    assert [entry["event_id"] for entry in bundle["events"] if entry["event_id"].startswith("jin10-calendar-")] == [
        "jin10-calendar-cal-older",
        "jin10-calendar-cal-dup",
        "jin10-calendar-cal-today",
    ]
    assert [entry["event_id"] for entry in bundle["events"] if entry["event_id"].startswith("jin10-event-")] == [
        "jin10-event-event-older",
        "jin10-event-event-dup",
        "jin10-event-event-today",
    ]


def test_default_runtime_route_is_not_reported_as_available_for_etf_digest_without_execution(tmp_path):
    result = run_collection("510300", root=tmp_path, selected_dimensions=["D10"])
    status = status_for_run(result["run_id"], root=tmp_path)["dimension_matrix"]["D10"]

    assert status["runtime_state"] == "not_attempted_yet"
    assert status["coverage_status"] == "not_attempted_yet"
    assert status["attempted_providers"] == []
    assert all(attempt["outcome"] == "not_attempted" for attempt in status["provider_attempts"])


def test_runtime_route_plan_for_default_dimensions_is_mainline_public_truth():
    routes = resolve_runtime_routes("D1", "a_share_equity")
    attempts = build_provider_attempts_from_routes(routes, coverage_status=CoverageStatus.AVAILABLE)

    assert [route.provider for route in routes] == ["akshare", "eastmoney_public", "tencent_quote"]
    assert all(route.attempt_evidence == "coverage_status" for route in routes)
    assert [attempt.provider for attempt in attempts] == ["akshare", "eastmoney_public", "tencent_quote"]
    assert all(attempt.attempted is True for attempt in attempts)
    assert all(attempt.outcome == "available" for attempt in attempts)


def test_runtime_route_plan_can_surface_gated_before_enablement_without_attempted_source_gap():
    routes = resolve_runtime_routes("D6", "hk_equity")
    attempts = build_provider_attempts_from_routes(routes, coverage_status=CoverageStatus.SOURCE_GAP)

    assert [route.provider for route in routes] == ["jin10_etf_flows"]
    assert routes[0].attempt_evidence == "gated_before_enablement"
    assert attempts[0].provider == "jin10_etf_flows"
    assert attempts[0].attempted is False
    assert attempts[0].outcome == "gated_before_enablement"
    assert derive_runtime_state(CoverageStatus.SOURCE_GAP, attempts) == "gated_before_enablement"


def test_deferred_route_evidence_is_derived_from_route_plan_without_claiming_execution(tmp_path):
    result = run_collection("CSI300", root=tmp_path, selected_dimensions=["D4"])
    status = status_for_run(result["run_id"], root=tmp_path)["dimension_matrix"]["D4"]

    assert status["coverage_status"] == "not_attempted_yet"
    assert status["runtime_state"] == "not_attempted_yet"
    assert status["source_providers"] == []
    assert status["fixture_source_providers"] == []
    assert status["attempted_providers"] == []
    assert [attempt["provider"] for attempt in status["provider_attempts"]] == ["eastmoney_public", "tencent_quote"]
    assert all(attempt["attempted"] is False for attempt in status["provider_attempts"])


@pytest.mark.parametrize("dimension_id", ["D3", "D4", "D5", "D6", "D8", "D9", "D14"])
def test_delete_and_rebuild_dimensions_are_reported_as_decontaminated_before_rebuild(tmp_path, dimension_id: str):
    result = run_collection("600519", root=tmp_path, selected_dimensions=[dimension_id])
    status = status_for_run(result["run_id"], root=tmp_path)["dimension_matrix"][dimension_id]

    assert status["coverage_status"] == "not_attempted_yet"
    assert status["runtime_state"] == "not_attempted_yet"
    assert status["runtime_mode"] == "deferred_runtime"
    assert status["attempted_providers"] == []
    assert status["source_providers"] == []
    assert status["provider_attempts"]
    assert all(attempt["attempted"] is False for attempt in status["provider_attempts"])


@pytest.mark.parametrize(
    ("dimension_id", "target_class", "expected_providers"),
    [
        ("D1", "a_share_equity", ["akshare", "eastmoney_public", "tencent_quote"]),
        ("D2", "a_share_equity", ["akshare"]),
        ("D9", "a_share_equity", ["akshare"]),
        ("D16", "hk_equity", ["jin10_public_macro"]),
        ("D17", "a_share_equity", ["yfinance", "fred", "akshare", "jin10_etf_flows", "local_derived"]),
    ],
)
def test_default_ah_runtime_routes_do_not_fall_back_to_demo_fixtures(
    dimension_id: str,
    target_class: str,
    expected_providers: list[str],
):
    routes = resolve_runtime_routes(dimension_id, target_class)
    attempts = build_provider_attempts_from_routes(routes, coverage_status=CoverageStatus.SOURCE_GAP)

    assert [route.provider for route in routes] == expected_providers
    assert all(route.attempt_evidence == "coverage_status" for route in routes)
    assert all(route.route_role == "mainline_public" for route in routes)
    assert [attempt.provider for attempt in attempts] == expected_providers
    assert all(attempt.attempted is True for attempt in attempts)
    assert all(attempt.outcome == "insufficient" for attempt in attempts)


def test_removed_sentiment_runtime_routes_are_removed_from_registry():
    assert resolve_runtime_routes(REMOVED_SENTIMENT_DIMENSION, "a_share_equity") == []
    assert resolve_runtime_routes(REMOVED_SENTIMENT_DIMENSION, "hk_equity") == []
