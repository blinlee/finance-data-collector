import json
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace

import pytest

from finance_data_collector.enums import AssetType, Market
from finance_data_collector.models.identity import SharedCanonicalIdentityRegistry
from finance_data_collector.runtime import live_fetch as runtime_live_fetch
from finance_data_collector.runtime import orchestrator as runtime_orchestrator
from finance_data_collector.runtime import readers as runtime_readers
from finance_data_collector.runtime.orchestrator import (
    explain_artifact,
    locate_artifact,
    read_artifact,
    run_collection,
    status_for_run,
)
from finance_data_collector.runtime.rule_packet import build_rule_packet_truth


REAL_FETCH_AVAILABLE_DIMENSIONS = ("D1", "D2", "D10", "D16")
REAL_FETCH_PARTIAL_DIMENSIONS = ("D12", "D17")
DECONTAMINATED_DIMENSIONS = ("D3", "D4", "D5", "D6", "D8", "D9", "D14")
REMOVED_SENTIMENT_DIMENSION = "D" + str(11)
REMOVED_SENTIMENT_SIDECAR = REMOVED_SENTIMENT_DIMENSION + "_sentiment_scores.json"


@pytest.fixture(autouse=True)
def reset_live_fetch_runtime_state():
    runtime_live_fetch.reset_runtime_provider_state()
    yield
    runtime_live_fetch.reset_runtime_provider_state()


@pytest.fixture(autouse=True)
def stub_runtime_fetches(monkeypatch):
    def available_attempt(provider: str, detail: str):
        return runtime_orchestrator.ProviderAttempt(
            provider=provider,
            route_role="mainline_public",
            attempted=True,
            outcome="available",
            detail=detail,
        )

    def fake_d7_payload(target_context):
        if target_context.market is not Market.CN_A or target_context.asset_type is not AssetType.EQUITY:
            return runtime_live_fetch.D7RuntimePayload(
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
        return runtime_live_fetch.D7RuntimePayload(
            northbound={"holding_value": 12000000000},
            southbound={
                "applicable": False,
                "reason": "southbound holdings apply to Hong Kong targets only",
                "current_target_market": "cn_a",
            },
            margin={"financing_balance": 2800000000},
            dragon_tiger=[{"trade_date": "2026-04-17", "net_buy": 95000000}],
            shareholder_changes=[],
            pledge={"pledged_share_pct_of_total": 0.0},
            seat_or_structure_meta={},
            derived_metrics={
                "populated_block_count": 5,
                "expected_block_count": 7,
                "provider_backed_block_count": 4,
                "path_governance": {"sync_path": "available", "enrich_path": "not_attempted"},
                "delivery_governance": {
                    "coverage_status_mapping": {"internal_partial": "source_gap"},
                    "block_delivery": {
                        "shareholder_changes": {"delivery_class": "enrich", "enrich_pending": True},
                        "seat_or_structure_meta": {"delivery_class": "enrich", "enrich_pending": True},
                    },
                },
            },
            provider_attempts=[available_attempt("akshare", "AKShare D7 route executed")],
            source_providers=["akshare"],
        )

    def fake_d1_payload(target_context):
        if target_context.asset_type is not AssetType.EQUITY or target_context.market is not Market.CN_A:
            return runtime_live_fetch.D1RuntimePayload(
                quote={},
                orderbook_lite={},
                trading_status={},
                meta={},
                provider_attempts=[],
                source_providers=[],
            )
        return runtime_live_fetch.D1RuntimePayload(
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
                "is_halted": False,
                "tradable": True,
                "limit_state": "normal",
            },
            meta={
                "provider_observed_at": "2026-04-27T09:35:00+08:00",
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
        if target_context.market is not Market.CN_A or target_context.asset_type is not AssetType.EQUITY:
            return SimpleNamespace(
                recent_bars={},
                intraday_window={},
                derived_metrics={},
                provider_attempts=[],
                source_providers=[],
            )
        return SimpleNamespace(
            recent_bars={
                "frequency": "1d",
                "adjustment": "forward",
                "bars": [
                    {"date": "2026-04-21", "open": 1662.0, "high": 1669.0, "low": 1658.0, "close": 1668.0, "volume_shares": 3100000, "turnover_cny": 5200000000.0, "change_pct": 0.61},
                    {"date": "2026-04-22", "open": 1668.0, "high": 1674.0, "low": 1661.0, "close": 1671.0, "volume_shares": 3180000, "turnover_cny": 5280000000.0, "change_pct": 0.18},
                    {"date": "2026-04-23", "open": 1671.0, "high": 1678.0, "low": 1665.0, "close": 1675.5, "volume_shares": 3250000, "turnover_cny": 5360000000.0, "change_pct": 0.27},
                    {"date": "2026-04-24", "open": 1675.5, "high": 1683.0, "low": 1670.0, "close": 1679.0, "volume_shares": 3320000, "turnover_cny": 5480000000.0, "change_pct": 0.21},
                    {"date": "2026-04-25", "open": 1679.0, "high": 1688.0, "low": 1673.0, "close": 1684.0, "volume_shares": 3410000, "turnover_cny": 5620000000.0, "change_pct": 0.3},
                    {"date": "2026-04-26", "open": 1684.0, "high": 1692.5, "low": 1678.0, "close": 1688.0, "volume_shares": 3520180, "turnover_cny": 5943000000.0, "change_pct": 0.2375},
                ],
            },
            intraday_window={
                "frequency": "1m",
                "session_date": "2026-04-26",
                "bars": [
                    {"timestamp": "2026-04-26T14:54:00+08:00", "open": 1687.1, "high": 1687.8, "low": 1686.9, "close": 1687.6, "volume_shares": 14800, "turnover_cny": 24900000.0},
                    {"timestamp": "2026-04-26T14:55:00+08:00", "open": 1687.6, "high": 1688.2, "low": 1687.4, "close": 1688.0, "volume_shares": 15200, "turnover_cny": 25600000.0},
                ],
                "coverage_note": "latest trading session intraday bars",
            },
            derived_metrics={"recent_bar_count": 6, "return_5d": 1.1998, "vs_ma5_pct": 0.7888},
            provider_attempts=[
                available_attempt("akshare", "AKShare D2 daily route executed"),
                available_attempt("akshare", "AKShare D2 intraday route executed"),
            ],
            source_providers=["akshare"],
        )

    def fake_d10_payload(target_context):
        if target_context.market is not Market.CN_A or target_context.asset_type is not AssetType.EQUITY:
            return runtime_live_fetch.D10RuntimePayload(
                entries=[],
                source_breakdown=[],
                top_topics=[],
                linked_d9_event_ids=[],
                coverage_window=None,
                uncertainty_flags=[],
                provider_attempts=[],
                source_providers=[],
            )
        return runtime_live_fetch.D10RuntimePayload(
            entries=[
                {
                    "report_id": "rpt-001",
                    "date": "2026-04-17",
                    "institution": "Test Securities",
                    "rating": "Buy",
                    "rating_action": "maintain",
                    "title": "Moutai refresh",
                    "source": "Eastmoney Data Center / 个股研报",
                    "summary": "Research coverage stub for Task 11 runtime tests.",
                    "target_price_cny": 1920.0,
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

    def fake_external_bundle(target_context):
        d16_attempt = available_attempt("jin10_public_macro", "Jin10 D16 route executed")
        d17_attempts = [
            available_attempt("yfinance", "YFinance D17 route executed"),
            available_attempt("fred", "FRED D17 route executed"),
            available_attempt("akshare", "AKShare D17 route executed"),
            available_attempt("jin10_etf_flows", "Jin10 ETF flow route executed"),
            available_attempt("local_derived", "Local derived D17 route executed"),
        ]
        macro_bundle = {
            "target_context": target_context,
            "overview": "Fed guidance, a softer USD tone, and a tariff headline jointly shaped risk appetite.",
            "events": [
                {
                    "event_id": "macro-001",
                    "event_time": "2026-04-19T02:00:00+00:00",
                    "region": "US",
                    "category": "macro_release",
                    "title": "Federal Reserve speakers reinforce data dependence",
                    "source": "jin10_flash",
                    "summary": "Officials pushed back on near-term easing expectations but emphasized incoming data.",
                    "impact_channels": ["rates", "fx"],
                    "affected_markets": ["us", "hk", "cn"],
                    "derived_metrics": {"global_risk_bias": "mixed", "urgency_score": 0.64},
                    "evidence_refs": ["macro/fed-20260419.json"],
                },
                {
                    "event_id": "macro-002",
                    "event_time": "2026-04-19T05:00:00+00:00",
                    "region": "Global",
                    "category": "policy",
                    "title": "Fresh tariff headline raises supply-chain concerns",
                    "source": "macro_note",
                    "summary": "The headline mainly matters through shipping cost and export-demand expectations.",
                    "impact_channels": ["equities", "commodities"],
                    "affected_markets": ["cn", "hk"],
                    "evidence_refs": ["macro/tariff-note.md"],
                },
            ],
            "macro_releases": [{"text": "Fed speakers stressed patience and data dependence.", "event_time": "2026-04-19T02:00:00+00:00"}],
            "policy_risk_events": [{"text": "Tariff rhetoric may keep export-sensitive sectors volatile.", "event_time": "2026-04-19T05:00:00+00:00"}],
            "holiday_context": [{"text": "No major market holiday mismatch today.", "event_time": "2026-04-19T00:00:00+00:00"}],
            "background_explainers": [{"text": "A softer dollar impulse can partially offset tariff-driven pressure for Hong Kong risk assets.", "event_time": "2026-04-19T06:00:00+00:00"}],
            "source_breakdown": [
                {"source": "jin10_calendar", "type": "macro_release", "item_count": 1, "effective_item_count": 1},
                {"source": "macro_note", "type": "policy_or_geopolitical", "item_count": 1, "effective_item_count": 1},
            ],
            "top_topics": [
                {"topic": "Fed guidance", "topic_scope": "market_wide", "stance": "neutral_or_mixed", "mention_count": 1},
            ],
            "linked_d9_event_ids": [],
            "coverage_window": {
                "start": "2026-04-16T09:30:00+00:00",
                "end": "2026-04-19T09:30:00+00:00",
            },
            "derived_metrics": {
                "global_risk_bias": "mixed",
                "urgency_score": 0.71,
                "path_governance": {"fast_path": "available", "enrich_path": "available"},
                "delivery_governance": {
                    "artifact_contract": {
                        "dimension_id": "D16",
                        "mode": "single_artifact_plus_enrich_governance",
                        "separate_fast_path_artifact": False,
                        "separate_enrich_artifact": False,
                        "standard_run_artifacts": {
                            "digest": "dimensions/D16_external_macro_geopolitical_context.md",
                            "sidecar": "dimensions/D16_external_macro_events_index.json",
                        },
                        "reason": "V3 freezes D16 as one markdown digest plus one sidecar; fast/enrich split only changes execution staging, not artifact contract.",
                    }
                },
            },
            "uncertainty_flags": ["cross-market transmission_still_evolving"],
        }
        global_inputs = {
            "target_context": target_context,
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
                "path_governance": {"core_path": "available", "etf_enrich_path": "gated_before_enablement"},
                "delivery_governance": {
                    "artifact_contract": {
                        "dimension_id": "D17",
                        "mode": "single_artifact_plus_staged_enrich_governance",
                        "separate_fast_path_artifact": False,
                        "separate_enrich_artifact": False,
                        "standard_run_artifacts": {"board": "dimensions/D17_global_regime_factor_board.json"},
                        "reason": "V3 freezes D17 as one canonical board artifact; staged enrich only changes provider assembly inside the same mandatory-block contract.",
                    }
                },
            },
            "uncertainty_flags": ["cross_market_linkage_requires_human_synthesis"],
        }
        return runtime_live_fetch.ExternalRuntimeBundle(
            macro_bundle=macro_bundle,
            global_inputs=global_inputs,
            dimension_attempts={"D16": [d16_attempt], "D17": d17_attempts},
            dimension_sources={
                "D16": ["jin10_public_macro"],
                "D17": ["yfinance", "fred", "akshare", "jin10_etf_flows", "local_derived"],
            },
        )

    def fake_d12_payload(_target_context):
        return runtime_live_fetch.D12RuntimePayload(
            actions=[{"action_type": "dividend", "effective_date": "2026-04-20"}],
            earnings_calendar={"schedule": [{"date": "2026-04-30", "period": "2026Q1"}]},
            contract_specs={},
            rolling_schedule={},
            delivery_rules={},
            trading_rules={"lot_size": 100, "price_limit_pct": 0.1},
            derived_metrics={"next_report_date": "2026-04-30"},
            provider_attempts=[available_attempt("akshare", "AKShare D12 route executed")],
            source_providers=["akshare"],
        )

    monkeypatch.setattr(runtime_orchestrator, "fetch_d1_runtime_payload", fake_d1_payload)
    monkeypatch.setattr(runtime_orchestrator, "fetch_d2_runtime_payload", fake_d2_payload, raising=False)
    monkeypatch.setattr(runtime_orchestrator, "fetch_a_share_d7_runtime_payload", fake_d7_payload)
    monkeypatch.setattr(runtime_orchestrator, "fetch_a_share_d10_runtime_payload", fake_d10_payload)
    monkeypatch.setattr(runtime_orchestrator, "fetch_external_runtime_bundle", fake_external_bundle)
    monkeypatch.setattr(runtime_orchestrator, "fetch_a_share_d12_runtime_payload", fake_d12_payload)


def test_run_collection_preserves_required_runtime_order_and_returns_lightweight_payload(tmp_path):
    result = run_collection("600519", root=tmp_path)

    assert result["stage_order"] == ["request", "resolve", "build", "index", "shared_registry", "snapshot"]
    assert result["packet_ref"] is None
    assert result["artifact_count"] == 16
    assert len(result["artifact_refs"]) == result["artifact_count"]
    assert (tmp_path / result["request_ref"]).exists()
    assert (tmp_path / result["artifact_index_ref"]).exists()
    assert (tmp_path / result["shared_snapshot_ref"]).exists()

    status = status_for_run(result["run_id"], root=tmp_path)
    assert status["dimension_matrix"]["D13"]["runtime_state"] == "not_applicable"
    assert status["dimension_matrix"]["D15"]["runtime_state"] == "not_applicable"


def test_run_collection_can_optionally_cut_a_rule_packet_with_real_metrics(tmp_path):
    result = run_collection("600519", root=tmp_path, include_packet=True, packet_master_id="technical_analyst")

    packet = json.loads((tmp_path / result["packet_ref"]).read_text(encoding="utf-8"))
    snapshot = json.loads((tmp_path / result["shared_snapshot_ref"]).read_text(encoding="utf-8"))
    assert packet["master_id"] == "technical_analyst"
    assert packet["input_refs"]["request"] == result["request_ref"]
    assert packet["time_range"]["start_date"]
    assert packet["time_range"]["end_date"]
    assert any(ref.endswith("D16_external_macro_geopolitical_context.md") for ref in packet["input_refs"]["artifacts"])
    d1_payload = json.loads((tmp_path / result["artifact_refs"][0]).read_text(encoding="utf-8"))
    assert d1_payload["data"]["quote"]["turnover_amount"] == 5943000000
    assert "turnover_cny" not in d1_payload["data"]["quote"]
    assert "turnover_ratio" not in d1_payload["data"]["quote"]
    assert "order_book" not in d1_payload["data"]
    assert d1_payload["data"]["orderbook_lite"]["best_bid"] == 1687.9
    assert packet["dimension_states"]["D1"] == "available"
    assert packet["dimension_states"]["D13"] == "not_applicable"
    assert packet["key_metrics"]["last_price"] == 1688.0
    assert packet["key_metrics"]["change_pct"] == pytest.approx(0.939)
    assert packet["sub_analyses"]["market"]["quote"]["last_price"] == 1688.0
    assert packet["sub_analyses"]["market"]["quote"]["change_pct"] == pytest.approx(0.939)
    assert snapshot["market_data"]["quote"]["snapshot"]["last_price"] == 1688.0
    assert snapshot["market_data"]["quote"]["snapshot"]["change_pct"] == pytest.approx(0.939)
    assert packet["score"] == pytest.approx(51.88)
    assert packet["sub_analyses"]["macro"]["global_regime"]["global_risk_mode"] in {"risk_on", "mixed", "risk_off"}
    assert packet["sub_analyses"]["macro"]["global_regime"]["block_coverage"]["etf_flows"] != "gated_before_enablement"
    assert packet["sub_analyses"]["macro"]["global_regime"]["fx_source_resolution"] == {
        "primary_provider": "akshare",
        "fallback_provider": "fred",
        "selected_provider": "akshare",
        "fallback_used": True,
        "uses_proxy_history": True,
    }
    assert packet["sub_analyses"]["macro"]["global_regime"]["volatility_source_resolution"] == {
        "primary_provider": "yfinance",
        "fallback_provider": "finance_data_reader",
        "selected_provider": "yfinance",
        "fallback_used": False,
    }
    assert packet["dimension_governance"]["D16"]["delivery_governance"]["artifact_contract"] == {
        "dimension_id": "D16",
        "mode": "single_artifact_plus_enrich_governance",
        "separate_fast_path_artifact": False,
        "separate_enrich_artifact": False,
        "standard_run_artifacts": {
            "digest": "dimensions/D16_external_macro_geopolitical_context.md",
            "sidecar": "dimensions/D16_external_macro_events_index.json",
        },
        "reason": "V3 freezes D16 as one markdown digest plus one sidecar; fast/enrich split only changes execution staging, not artifact contract.",
    }
    assert packet["dimension_governance"]["D17"]["delivery_governance"]["artifact_contract"]["mode"] == "single_artifact_plus_staged_enrich_governance"
    assert snapshot["market_data"]["global_regime"]["fx_source_resolution"] == {
        "primary_provider": "akshare",
        "fallback_provider": "fred",
        "selected_provider": "akshare",
        "fallback_used": True,
        "uses_proxy_history": True,
    }
    assert snapshot["market_data"]["global_regime"]["volatility_source_resolution"] == {
        "primary_provider": "yfinance",
        "fallback_provider": "finance_data_reader",
        "selected_provider": "yfinance",
        "fallback_used": False,
    }


def test_runtime_helpers_surface_gated_and_not_applicable_states_without_masking_them_as_real_fetch(tmp_path):
    result = run_collection("00700.HK", root=tmp_path)

    location = locate_artifact(tmp_path, result["run_id"], "D6")
    preview = read_artifact(tmp_path, result["run_id"], "D6")
    explanation = explain_artifact(tmp_path, result["run_id"], "D6")

    assert location["artifact_id"] == "D6.fund_flow"
    assert location["runtime_state"] == "gated_before_enablement"
    assert location["runtime_mode"] == "deferred_runtime"
    assert preview["preview"]["coverage_status"] == "gated_before_enablement"
    assert preview["preview"]["attempted_providers"] == []
    assert explanation["coverage_status"] == "gated_before_enablement"
    assert explanation["runtime_state"] == "gated_before_enablement"
    assert explanation["runtime_mode"] == "deferred_runtime"

    d13_location = locate_artifact(tmp_path, result["run_id"], "D13")
    d13_preview = read_artifact(tmp_path, result["run_id"], "D13")
    assert d13_location["runtime_state"] == "not_applicable"
    assert d13_preview["preview"]["coverage_status"] == "not_applicable"


def test_runtime_decontaminates_delete_and_rebuild_dimensions_before_rebuild(tmp_path):
    result = run_collection("600519", root=tmp_path)
    status = status_for_run(result["run_id"], root=tmp_path)

    for dimension_id in REAL_FETCH_AVAILABLE_DIMENSIONS:
        dimension = status["dimension_matrix"][dimension_id]
        assert dimension["coverage_status"] == "available"
        assert dimension["runtime_mode"] == "real_fetch"
        assert dimension["attempted_providers"]
        assert any(attempt["attempted"] for attempt in dimension["provider_attempts"])

    for dimension_id in REAL_FETCH_PARTIAL_DIMENSIONS:
        dimension = status["dimension_matrix"][dimension_id]
        assert dimension["coverage_status"] == "partial"
        assert dimension["runtime_state"] == "partial"
        assert dimension["runtime_mode"] == "real_fetch"
        assert dimension["attempted_providers"]
        assert any(attempt["attempted"] for attempt in dimension["provider_attempts"])

    for dimension_id in DECONTAMINATED_DIMENSIONS:
        dimension = status["dimension_matrix"][dimension_id]
        assert dimension["coverage_status"] == "not_attempted_yet"
        assert dimension["runtime_state"] == "not_attempted_yet"
        assert dimension["runtime_mode"] == "deferred_runtime"
        assert dimension["attempted_providers"] == []
        assert not any(attempt["attempted"] for attempt in dimension["provider_attempts"])

    d12 = status["dimension_matrix"]["D12"]
    assert d12["coverage_status"] == "partial"
    assert d12["runtime_state"] == "partial"
    assert d12["runtime_mode"] == "real_fetch"
    assert d12["source_providers"] == ["akshare"]
    assert set(d12["attempted_providers"]) == {"akshare"}

    d12_payload = json.loads(
        (tmp_path / "runs" / result["run_id"] / "dimensions" / "D12_event_rule_metadata.json").read_text(encoding="utf-8")
    )
    assert d12_payload["data"]["actions"]
    assert d12_payload["data"]["earnings_calendar"]["schedule"]
    assert d12_payload["data"]["trading_rules"]["lot_size"] == 100
    assert d12_payload["data"]["trading_rules"]["price_limit_pct"] == 0.1
    assert set(d12_payload["data"].keys()) == {"actions", "earnings_calendar", "trading_rules"}
    assert d12_payload["derived_metrics"]["next_report_date"] == "2026-04-30"
    assert "missing_block:buybacks" in d12_payload["state"]["missing_reasons"]


def test_run_collection_d12_explain_surfaces_concrete_missing_block_reasons(tmp_path, monkeypatch):
    attempted = runtime_orchestrator.ProviderAttempt(
        provider="akshare",
        route_role="mainline_public",
        attempted=True,
        outcome="available",
        detail="AKShare D12 route executed",
    )

    def fake_d12_payload(_target_context):
        return runtime_live_fetch.D12RuntimePayload(
            actions=[{"action_type": "dividend", "effective_date": "2026-04-20"}],
            earnings_calendar={},
            contract_specs={},
            rolling_schedule={},
            delivery_rules={},
            trading_rules={"lot_size": 100},
            derived_metrics={},
            provider_attempts=[attempted],
            source_providers=["akshare"],
        )

    monkeypatch.setattr(runtime_orchestrator, "fetch_a_share_d12_runtime_payload", fake_d12_payload)

    result = run_collection("600519", root=tmp_path)
    explanation = explain_artifact(tmp_path, result["run_id"], "D12")
    payload = json.loads(
        (tmp_path / "runs" / result["run_id"] / "dimensions" / "D12_event_rule_metadata.json").read_text(encoding="utf-8")
    )

    assert "missing_block:earnings_calendar" in payload["state"]["missing_reasons"]
    assert "missing_block:buybacks" in payload["state"]["missing_reasons"]
    assert "missing_block:earnings_calendar" in explanation["message"]
    assert "missing_block:buybacks" in explanation["message"]
    assert "usable but incomplete coverage" in explanation["message"]


def test_run_collection_restores_d7_real_fetch_payload_for_a_share_equity(tmp_path, monkeypatch):
    attempted = runtime_orchestrator.ProviderAttempt(
        provider="akshare",
        route_role="mainline_public",
        attempted=True,
        outcome="available",
        detail="AKShare A-share D7 route executed",
    )

    def fake_d7_payload(_target_context):
        return runtime_live_fetch.D7RuntimePayload(
            northbound={"holding_value": 12000000000},
            southbound={
                "applicable": False,
                "reason": "southbound holdings apply to Hong Kong targets only",
                "current_target_market": "cn_a",
            },
            margin={"financing_balance": 2800000000},
            dragon_tiger=[{"trade_date": "2026-04-17", "net_buy": 95000000}],
            shareholder_changes=[],
            pledge={"pledged_share_pct_of_total": 0.0},
            seat_or_structure_meta={},
            derived_metrics={
                "populated_block_count": 5,
                "expected_block_count": 7,
                "provider_backed_block_count": 4,
                "path_governance": {"sync_path": "available", "enrich_path": "not_attempted"},
                "delivery_governance": {
                    "coverage_status_mapping": {"internal_partial": "source_gap"},
                    "block_delivery": {
                        "shareholder_changes": {"delivery_class": "enrich", "enrich_pending": True},
                        "seat_or_structure_meta": {"delivery_class": "enrich", "enrich_pending": True},
                    },
                },
            },
            provider_attempts=[attempted],
            source_providers=["akshare"],
        )

    def fake_d10_payload(_target_context):
        return SimpleNamespace(
            entries=[],
            provider_attempts=[],
            source_providers=[],
        )

    def fake_external_bundle(target_context):
        return SimpleNamespace(
            macro_bundle=runtime_orchestrator._representative_macro_bundle(target_context),
            global_inputs=runtime_orchestrator._representative_global_inputs(target_context),
            dimension_attempts={},
            dimension_sources={},
        )

    monkeypatch.setattr(runtime_orchestrator, "fetch_a_share_d7_runtime_payload", fake_d7_payload, raising=False)
    monkeypatch.setattr(runtime_orchestrator, "fetch_a_share_d10_runtime_payload", fake_d10_payload, raising=False)
    monkeypatch.setattr(runtime_orchestrator, "fetch_external_runtime_bundle", fake_external_bundle)

    result = run_collection("600519", root=tmp_path)
    status = status_for_run(result["run_id"], root=tmp_path)["dimension_matrix"]["D7"]

    assert status["coverage_status"] == "source_gap"
    assert status["runtime_state"] == "partial"
    assert status["runtime_mode"] == "real_fetch"
    assert status["source_providers"] == ["akshare"]
    assert status["attempted_providers"] == ["akshare"]
    assert status["governance"]["delivery_governance"]["block_delivery"]["shareholder_changes"]["enrich_pending"] is True

    payload = json.loads(
        (tmp_path / "runs" / result["run_id"] / "dimensions" / "D7_market_structure.json").read_text(encoding="utf-8")
    )
    assert payload["data"]["northbound"]["holding_value"] == 12000000000
    assert payload["data"]["southbound"] == {
        "applicable": False,
        "reason": "southbound holdings apply to Hong Kong targets only",
        "current_target_market": "cn_a",
    }
    assert payload["data"]["margin"]["financing_balance"] == 2800000000
    assert payload["data"]["dragon_tiger"][0]["net_buy"] == 95000000
    assert payload["data"]["shareholder_changes"] == []
    assert payload["data"]["pledge"]["pledged_share_pct_of_total"] == 0.0
    assert payload["data"]["seat_or_structure_meta"] == {}
    assert payload["coverage_status"] == "source_gap"
    assert payload["runtime_state"] == "partial"
    assert payload["derived_metrics"]["delivery_governance"]["block_delivery"]["shareholder_changes"]["enrich_pending"] is True
    assert payload["derived_metrics"]["delivery_governance"]["block_delivery"]["seat_or_structure_meta"]["enrich_pending"] is True
    assert "missing_block:shareholder_changes" in payload["state"]["missing_reasons"]
    assert "missing_block:seat_or_structure_meta" in payload["state"]["missing_reasons"]


def test_runtime_restores_d2_price_window_with_real_fetch_payloads(tmp_path):
    result = run_collection("600519", root=tmp_path)
    status = status_for_run(result["run_id"], root=tmp_path)["dimension_matrix"]["D2"]

    assert status["coverage_status"] == "available"
    assert status["runtime_state"] == "available"
    assert status["runtime_mode"] == "real_fetch"
    assert status["source_providers"] == ["akshare"]
    assert status["attempted_providers"] == ["akshare"]
    assert [attempt["provider"] for attempt in status["provider_attempts"]] == ["akshare", "akshare"]

    payload = json.loads(
        (tmp_path / "runs" / result["run_id"] / "dimensions" / "D2_price_window.json").read_text(encoding="utf-8")
    )
    assert payload["data"]["recent_bars"]["frequency"] == "1d"
    assert payload["data"]["recent_bars"]["adjustment"] == "forward"
    assert payload["data"]["intraday_window"]["frequency"] == "1m"
    assert payload["data"]["intraday_window"]["coverage_note"] == "latest trading session intraday bars"
    assert "history_bars" not in payload["data"]
    assert "window_meta" not in payload["data"]["recent_bars"]
    assert payload["derived_metrics"]["return_5d"] == pytest.approx(1.1998)


@pytest.mark.parametrize(
    ("target", "dimension_id", "expected_status"),
    [
        ("CSI300", "D1", "not_attempted_yet"),
        ("CSI300", "D4", "not_attempted_yet"),
        ("510300", "D7", "not_attempted_yet"),
        ("00700.HK", "D6", "gated_before_enablement"),
    ],
)
def test_non_equity_and_gated_dimensions_do_not_claim_route_metadata_as_execution_success(
    tmp_path,
    target: str,
    dimension_id: str,
    expected_status: str,
):
    result = run_collection(target, root=tmp_path)
    status = status_for_run(result["run_id"], root=tmp_path)
    dimension = status["dimension_matrix"][dimension_id]

    assert dimension["coverage_status"] == expected_status
    if expected_status == "gated_before_enablement":
        assert dimension["runtime_mode"] == "deferred_runtime"
    else:
        assert dimension["runtime_mode"] == "deferred_runtime"
        assert dimension["attempted_providers"] == []


def test_run_collection_keeps_cn_a_fund_d7_southbound_boundary_explicit(tmp_path):
    result = run_collection("510300", root=tmp_path)
    status = status_for_run(result["run_id"], root=tmp_path)["dimension_matrix"]["D7"]
    payload = json.loads(
        (tmp_path / "runs" / result["run_id"] / "dimensions" / "D7_market_structure.json").read_text(encoding="utf-8")
    )

    assert status["coverage_status"] == "not_attempted_yet"
    assert status["runtime_mode"] == "deferred_runtime"
    assert status["attempted_providers"] == []
    assert payload["data"]["southbound"] == {
        "applicable": False,
        "reason": "southbound holdings apply to Hong Kong targets only",
        "current_target_market": "cn_a",
    }


def test_run_collection_preserves_hk_d7_deferred_shell_surface_reason(tmp_path):
    result = run_collection("00700.HK", root=tmp_path)
    status = status_for_run(result["run_id"], root=tmp_path)["dimension_matrix"]["D7"]
    preview = read_artifact(tmp_path, result["run_id"], "D7")
    explanation = explain_artifact(tmp_path, result["run_id"], "D7")

    assert status["coverage_status"] == "source_gap"
    assert status["runtime_state"] == "source_gap"
    assert status["attempted_providers"] == []
    assert "southbound holdings remain in scope for Hong Kong targets" in status["message"]
    assert any(
        "southbound holdings remain in scope for Hong Kong targets" in reason
        for reason in status["missing_reasons"]
    )
    assert preview["preview"]["coverage_status"] == "source_gap"
    assert explanation["runtime_state"] == "source_gap"
    assert "southbound holdings remain in scope for Hong Kong targets" in explanation["message"]


def test_dimension_execution_truth_does_not_treat_route_metadata_as_real_execution():
    truth = runtime_orchestrator._dimension_execution_truth(
        dimension_id="D1",
        target_class="a_share_equity",
        coverage_status=runtime_orchestrator.CoverageStatus.AVAILABLE,
        raw_source_providers=[],
    )

    assert truth.runtime_mode == runtime_orchestrator.RuntimeMode.DEFERRED_RUNTIME
    assert truth.source_providers == []
    assert truth.fixture_source_providers == []
    assert [attempt.provider for attempt in truth.provider_attempts] == ["akshare"]
    assert all(attempt.attempted is False for attempt in truth.provider_attempts)
    assert all(attempt.outcome == "not_attempted" for attempt in truth.provider_attempts)
    assert runtime_orchestrator.derive_runtime_state(
        runtime_orchestrator.CoverageStatus.AVAILABLE,
        truth.provider_attempts,
    ) == "not_attempted_yet"


def test_run_collection_emits_real_d10_digest_entries_for_a_share_equity(tmp_path):
    result = run_collection("600519", root=tmp_path)

    sidecar_payload = json.loads(
        (tmp_path / "runs" / result["run_id"] / "dimensions" / "D10_research_index.json").read_text(encoding="utf-8")
    )

    assert sidecar_payload["coverage_status"] == "available"
    assert sidecar_payload["entries"]

    first_entry = sidecar_payload["entries"][0]
    assert sidecar_payload["coverage_window"] == {"start": "2026-04-17", "end": "2026-04-17"}
    assert sidecar_payload["source_breakdown"] == [
        {
            "source": "Eastmoney Data Center / 个股研报",
            "type": "research_report",
            "item_count": 1,
            "effective_item_count": 1,
        }
    ]
    assert sidecar_payload["top_topics"] == [
        {
            "topic": "渠道动销",
            "topic_scope": "target_linked",
            "stance": "bullish",
            "mention_count": 1,
            "llm_digest": None,
        }
    ]

    first_entry = sidecar_payload["entries"][0]
    assert first_entry["entry_id"]
    assert first_entry["date"]
    assert first_entry["institution"]
    assert first_entry["rating"]
    assert first_entry["title"]
    assert first_entry["source"] == "Eastmoney Data Center / 个股研报"
    assert first_entry["md_anchor"].startswith("#")
    assert first_entry["target_price_cny"] == 1920.0
    assert first_entry["eps_fy1"] == 74.2
    assert first_entry["eps_fy2"] == 81.5
    assert first_entry["forecast_revision_direction"] == "up"
    assert first_entry["derived_metrics"] == {"importance": 0.88}


def test_run_collection_passes_d10_cache_governance_into_sidecar(tmp_path, monkeypatch):
    monkeypatch.setattr(runtime_orchestrator, "fetch_d1_runtime_payload", lambda *_args, **_kwargs: pytest.fail("D1 fetch should not run"), raising=False)
    monkeypatch.setattr(runtime_orchestrator, "fetch_d2_runtime_payload", lambda *_args, **_kwargs: pytest.fail("D2 fetch should not run"), raising=False)
    monkeypatch.setattr(runtime_orchestrator, "fetch_a_share_d7_runtime_payload", lambda *_args, **_kwargs: pytest.fail("D7 fetch should not run"))
    monkeypatch.setattr(runtime_orchestrator, "fetch_a_share_d12_runtime_payload", lambda *_args, **_kwargs: pytest.fail("D12 fetch should not run"))
    monkeypatch.setattr(runtime_orchestrator, "fetch_external_runtime_bundle", lambda *_args, **_kwargs: pytest.fail("external bundle should not run"))

    attempted = runtime_orchestrator.ProviderAttempt(
        provider="akshare",
        route_role="mainline_public",
        attempted=False,
        outcome="not_attempted",
        detail="served fresh cached D10 research digest snapshot",
    )

    monkeypatch.setattr(
        runtime_orchestrator,
        "fetch_a_share_d10_runtime_payload",
        lambda _target_context: runtime_live_fetch.D10RuntimePayload(
            entries=[
                {
                    "report_id": "cached-rpt-001",
                    "date": "2026-04-21",
                    "institution": "开源证券",
                    "rating": "买入",
                    "title": "缓存研报快照",
                    "source": "Eastmoney Data Center / 个股研报",
                    "provider_id": "akshare",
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
            top_topics=[],
            linked_d9_event_ids=[],
            coverage_window={"start": "2026-04-21", "end": "2026-04-21"},
            uncertainty_flags=["linked_d9_event_ids_unavailable"],
            provider_attempts=[attempted],
            source_providers=["akshare"],
            derived_metrics={
                "delivery_governance": {
                    "state": "fresh_hit",
                    "cached": True,
                    "stale_served": False,
                    "enrich_pending": False,
                }
            },
        ),
        raising=False,
    )

    result = run_collection("600519", root=tmp_path, selected_dimensions=["D10"])
    sidecar_payload = json.loads(
        (tmp_path / "runs" / result["run_id"] / "dimensions" / "D10_research_index.json").read_text(encoding="utf-8")
    )
    status = status_for_run(result["run_id"], root=tmp_path)["dimension_matrix"]["D10"]
    location = locate_artifact(tmp_path, result["run_id"], "D10")
    preview = read_artifact(tmp_path, result["run_id"], "D10")
    explanation = explain_artifact(tmp_path, result["run_id"], "D10")

    assert sidecar_payload["derived_metrics"]["delivery_governance"]["state"] == "fresh_hit"
    assert sidecar_payload["derived_metrics"]["delivery_governance"]["cached"] is True
    assert sidecar_payload["attempted_providers"] == []
    assert status["coverage_status"] == "available"
    assert status["runtime_state"] == "available"
    assert status["attempted_providers"] == []
    assert status["source_providers"] == ["akshare"]
    assert status["governance"]["delivery_governance"]["state"] == "fresh_hit"
    assert location["ref"].endswith("D10_research_index.json")
    assert location["digest_ref"].endswith("D10_research_digest.md")
    assert preview["ref"].endswith("D10_research_index.json")
    assert preview["digest_ref"].endswith("D10_research_digest.md")
    assert preview["preview"]["coverage_status"] == "available"
    assert preview["preview"]["entry_count"] == 1
    assert preview["preview"]["governance"]["delivery_governance"]["state"] == "fresh_hit"
    assert explanation["runtime_state"] == "available"
    assert explanation["ref"].endswith("D10_research_index.json")
    assert explanation["digest_ref"].endswith("D10_research_digest.md")
    assert "structured sidecar first" in explanation["message"]


def test_run_collection_surfaces_cached_d12_blocks_as_partial_runtime_truth(tmp_path, monkeypatch):
    monkeypatch.setattr(runtime_orchestrator, "fetch_d1_runtime_payload", lambda *_args, **_kwargs: pytest.fail("D1 fetch should not run"), raising=False)
    monkeypatch.setattr(runtime_orchestrator, "fetch_d2_runtime_payload", lambda *_args, **_kwargs: pytest.fail("D2 fetch should not run"), raising=False)
    monkeypatch.setattr(runtime_orchestrator, "fetch_a_share_d7_runtime_payload", lambda *_args, **_kwargs: pytest.fail("D7 fetch should not run"))
    monkeypatch.setattr(runtime_orchestrator, "fetch_a_share_d10_runtime_payload", lambda *_args, **_kwargs: pytest.fail("D10 fetch should not run"))
    monkeypatch.setattr(runtime_orchestrator, "fetch_external_runtime_bundle", lambda *_args, **_kwargs: pytest.fail("external bundle should not run"))

    cached_actions = runtime_orchestrator.ProviderAttempt(
        provider="akshare",
        route_role="mainline_public",
        attempted=False,
        outcome="not_attempted",
        detail="served fresh cached D12 actions snapshot",
    )
    cached_earnings = runtime_orchestrator.ProviderAttempt(
        provider="akshare",
        route_role="mainline_public",
        attempted=False,
        outcome="not_attempted",
        detail="served fresh cached D12 earnings calendar snapshot",
    )

    monkeypatch.setattr(
        runtime_orchestrator,
        "fetch_a_share_d12_runtime_payload",
        lambda _target_context: runtime_live_fetch.D12RuntimePayload(
            actions=[{"action_type": "dividend", "effective_date": "2026-04-20"}],
            earnings_calendar={"schedule": [{"date": "2026-04-30", "period": "2026Q1"}]},
            contract_specs={},
            rolling_schedule={},
            delivery_rules={},
            trading_rules={"lot_size": 100},
            derived_metrics={
                "delivery_governance": {
                    "blocks": {
                        "actions": {"state": "fresh_hit", "cached": True},
                        "earnings_calendar": {"state": "fresh_hit", "cached": True},
                    }
                }
            },
            provider_attempts=[cached_actions, cached_earnings],
            source_providers=["akshare"],
        ),
        raising=False,
    )

    result = run_collection("600519", root=tmp_path, selected_dimensions=["D12"])
    status = status_for_run(result["run_id"], root=tmp_path)["dimension_matrix"]["D12"]
    preview = read_artifact(tmp_path, result["run_id"], "D12")
    explanation = explain_artifact(tmp_path, result["run_id"], "D12")

    assert status["coverage_status"] == "partial"
    assert status["runtime_state"] == "partial"
    assert status["attempted_providers"] == []
    assert status["source_providers"] == ["akshare"]
    assert status["governance"]["delivery_governance"]["blocks"]["actions"]["state"] == "fresh_hit"
    assert preview["preview"]["coverage_status"] == "partial"
    assert preview["preview"]["governance"]["delivery_governance"]["blocks"]["earnings_calendar"]["state"] == "fresh_hit"
    assert explanation["runtime_state"] == "partial"


def test_run_collection_excludes_removed_sentiment_runtime_surfaces(tmp_path):
    result = run_collection("600519", root=tmp_path)
    status = status_for_run(result["run_id"], root=tmp_path)

    assert REMOVED_SENTIMENT_DIMENSION not in status["dimension_matrix"]
    assert not (tmp_path / "runs" / result["run_id"] / "dimensions" / REMOVED_SENTIMENT_SIDECAR).exists()



def test_run_collection_filters_d16_entries_to_coverage_window_before_section_honesty(monkeypatch, tmp_path):
    def available_attempt(provider: str, detail: str):
        return runtime_orchestrator.ProviderAttempt(
            provider=provider,
            route_role="mainline_public",
            attempted=True,
            outcome="available",
            detail=detail,
        )

    def fake_external_bundle(target_context):
        return runtime_live_fetch.ExternalRuntimeBundle(
            macro_bundle={
                "target_context": target_context,
                "events": [
                    {
                        "event_id": "macro-001",
                        "event_time": "2026-04-19T02:00:00+00:00",
                        "region": "US",
                        "category": "macro_release",
                        "title": "Federal Reserve speakers reinforce data dependence",
                        "source": "jin10_calendar",
                    },
                    {
                        "event_id": "macro-002",
                        "event_time": "2026-04-15T08:00:00+00:00",
                        "region": "Global",
                        "category": "policy",
                        "title": "Old tariff headline should be excluded",
                        "source": "jin10_flash",
                    },
                ],
                "macro_releases": [
                    {
                        "text": "Fed speakers stressed patience and data dependence.",
                        "event_time": "2026-04-19T02:00:00+00:00",
                    }
                ],
                "policy_risk_events": [
                    {
                        "text": "Old tariff headline should be excluded.",
                        "event_time": "2026-04-15T08:00:00+00:00",
                    }
                ],
                "holiday_context": [],
                "background_explainers": [],
                "coverage_window": {
                    "start": "2026-04-16T09:30:00+00:00",
                    "end": "2026-04-19T09:30:00+00:00",
                },
            },
            global_inputs=runtime_orchestrator._representative_global_inputs(target_context),
            dimension_attempts={
                "D16": [available_attempt("jin10_public_macro", "Jin10 D16 route executed")],
                "D17": [available_attempt("yfinance", "YFinance D17 route executed")],
            },
            dimension_sources={"D16": ["jin10_public_macro"], "D17": ["yfinance"]},
        )

    monkeypatch.setattr(runtime_orchestrator, "fetch_external_runtime_bundle", fake_external_bundle)

    result = run_collection("600519", root=tmp_path)
    payload = json.loads((tmp_path / f"runs/{result['run_id']}/dimensions/D16_external_macro_events_index.json").read_text(encoding="utf-8"))

    assert payload["coverage_status"] == "partial"
    assert [entry["event_id"] for entry in payload["entries"]] == ["macro-001"]
    assert payload["derived_metrics"]["section_coverage"]["policy_or_geopolitical"] == "source_gap"
    assert payload["source_breakdown"] == [
        {"source": "jin10_calendar", "type": "macro_release", "item_count": 1, "effective_item_count": 1},
        {"source": "jin10_flash", "type": "policy_or_geopolitical", "item_count": 1, "effective_item_count": 0},
    ]


def test_run_collection_uses_real_d16_runtime_to_fetch_all_dates_touched_by_72h_window(monkeypatch, tmp_path):
    observed_at = datetime(2026, 4, 19, 9, 30, tzinfo=timezone.utc)

    class FrozenDateTime(datetime):
        @classmethod
        def now(cls, tz=None):
            if tz is None:
                return observed_at.replace(tzinfo=None)
            return observed_at.astimezone(tz)

    calendar_calls: list[str] = []
    event_calls: list[str] = []
    calendar_rows = {
        "2026-04-16": [
            {
                "data_id": "cal-older",
                "country": "美国",
                "indicator_name": "Retail Sales",
                "pub_time": "2026-04-16T12:30:00+00:00",
                "actual": "0.6%",
                "forecast": "0.4%",
            }
        ],
        "2026-04-17": [],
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
            }
        ],
        "2026-04-17": [],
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

    monkeypatch.setattr(runtime_live_fetch, "datetime", FrozenDateTime)
    monkeypatch.setattr(
        runtime_live_fetch,
        "fetch_jin10_calendar",
        lambda date_str: calendar_calls.append(date_str) or list(calendar_rows[date_str]),
    )
    monkeypatch.setattr(
        runtime_live_fetch,
        "fetch_jin10_events",
        lambda date_str: event_calls.append(date_str) or list(event_rows[date_str]),
    )
    monkeypatch.setattr(runtime_live_fetch, "fetch_jin10_jiedu", lambda data_id: {"paraphrase": f"jiedu for {data_id}"})
    monkeypatch.setattr(runtime_live_fetch, "fetch_jin10_flash", lambda page=1: [])
    monkeypatch.setattr(runtime_live_fetch, "fetch_jin10_holidays", lambda: {})
    monkeypatch.setattr(runtime_live_fetch, "fetch_jin10_xnews_listing", lambda section_id=53, page=1: [])
    monkeypatch.setattr(runtime_live_fetch, "_fetch_yfinance_bundle", lambda: {"equity_indices": [], "volatility": {"vix": {}, "vix_backup": {}}})
    monkeypatch.setattr(runtime_live_fetch, "_fetch_fred_bundle", lambda: {"equity_indices": [], "rates": {}, "fx": {}, "volatility": {"vix": {}, "vix_backup": {}}})
    monkeypatch.setattr(runtime_live_fetch, "_fetch_akshare_bundle", lambda: {"equity_indices": [], "fx": {}, "index_futures": [], "commodities": []})
    monkeypatch.setattr(runtime_live_fetch, "_fetch_jin10_etf_bundle", lambda: {"etf_flows": []})
    monkeypatch.setattr(runtime_orchestrator, "fetch_external_runtime_bundle", runtime_live_fetch.fetch_external_runtime_bundle)

    result = run_collection("600519", root=tmp_path)
    payload = json.loads((tmp_path / f"runs/{result['run_id']}/dimensions/D16_external_macro_events_index.json").read_text(encoding="utf-8"))

    assert calendar_calls == ["2026-04-16", "2026-04-17", "2026-04-18", "2026-04-19"]
    assert event_calls == ["2026-04-16", "2026-04-17", "2026-04-18", "2026-04-19"]
    assert payload["coverage_window"] == {
        "start": "2026-04-16T09:30:00+00:00",
        "end": "2026-04-19T09:30:00+00:00",
    }
    assert {entry["event_id"] for entry in payload["entries"]} >= {
        "jin10-calendar-cal-older",
        "jin10-calendar-cal-today",
        "jin10-event-event-older",
        "jin10-event-event-today",
    }
    assert payload["source_breakdown"] == [
        {"source": "jin10_calendar", "type": "macro_release", "item_count": 2, "effective_item_count": 2},
        {"source": "jin10_event", "type": "policy_or_geopolitical", "item_count": 2, "effective_item_count": 2},
    ]



def test_rule_packet_truth_extracts_gold_from_d17_commodity_list_payloads():
    packet = build_rule_packet_truth(
        records=[],
        payloads={
            "D17": {
                "data": {
                    "commodities": [
                        {"display_name": "Gold Futures", "last": 2388.2},
                        {"display_name": "Silver Futures", "last": 29.9},
                    ],
                    "volatility": {
                        "vix": {"last": 18.2},
                        "source_resolution": {
                            "primary_provider": "yfinance",
                            "fallback_provider": "fred",
                            "selected_provider": "yfinance",
                            "fallback_used": False,
                        },
                    },
                    "fx": {
                        "dxy": {"last": 104.6},
                        "broad_usd_proxy": {"last": 123.4},
                        "source_resolution": {
                            "primary_provider": "akshare",
                            "fallback_provider": "fred",
                            "selected_provider": "akshare",
                            "fallback_used": True,
                            "uses_proxy_history": True,
                        },
                    },
                    "block_coverage": {"etf_flows": "source_gap"},
                    "unresolved_items": {},
                },
                "derived_metrics": {"global_risk_mode": "mixed"},
            }
        },
    )

    assert packet["key_metrics"]["gold"] == 2388.2
    assert packet["key_metrics"]["global_risk_mode"] == "mixed"
    assert packet["sub_analyses"]["macro"]["global_regime"]["block_coverage"]["etf_flows"] == "source_gap"
    assert packet["sub_analyses"]["macro"]["global_regime"]["fx_source_resolution"] == {
        "primary_provider": "akshare",
        "fallback_provider": "fred",
        "selected_provider": "akshare",
        "fallback_used": True,
        "uses_proxy_history": True,
    }
    assert packet["sub_analyses"]["macro"]["global_regime"]["volatility_source_resolution"] == {
        "primary_provider": "yfinance",
        "fallback_provider": "fred",
        "selected_provider": "yfinance",
        "fallback_used": False,
    }


def test_rule_packet_truth_gates_legacy_schema_reads_for_decontaminated_dimensions():
    decontaminated_reason = "Task 6 decontamination removed the legacy implementation"
    packet = build_rule_packet_truth(
        records=[],
        payloads={
            "D1": {
                "coverage_status": "source_gap",
                "missing_reasons": [decontaminated_reason],
                "data": {
                    "quote_snapshot": {"last_price": 999.0, "pct_change": 9.9},
                    "quote": {"last_price": 123.0},
                },
            },
            "D2": {
                "coverage_status": "source_gap",
                "missing_reasons": [decontaminated_reason],
                "derived_metrics": {"return_5d": 4.2, "return_20d": 10.8},
                "data": {
                    "recent_bars": {"bars": [{"close": 999.0}]},
                    "intraday_window": {"bars": [{"close": 998.0}]},
                },
            },
            "D3": {
                "coverage_status": "source_gap",
                "missing_reasons": [decontaminated_reason],
                "data": {"issuer_basics": {"industry": "Legacy", "listing_board": "Legacy Board"}},
            },
            "D4": {
                "coverage_status": "source_gap",
                "missing_reasons": [decontaminated_reason],
                "data": {"ratios": {"pe_ttm": 18.5, "pb": 3.2, "market_cap": 1000000000}},
            },
            "D14": {
                "coverage_status": "source_gap",
                "missing_reasons": [decontaminated_reason],
                "data": {
                    "benchmark_snapshot": {"benchmark_pct_change": 1.5},
                    "relative_strength": {"vs_benchmark_20d": 0.3},
                },
            },
            "D17": {
                "data": {"block_coverage": {}, "unresolved_items": {}},
                "derived_metrics": {"global_risk_mode": "mixed"},
            },
        },
    )

    assert packet["key_metrics"] == {"global_risk_mode": "mixed"}
    assert packet["sub_analyses"] == {"macro": {"global_regime": {"global_risk_mode": "mixed"}}}


def test_rule_packet_truth_reads_d1_from_current_schema_without_legacy_quote_snapshot_aliases():
    packet = build_rule_packet_truth(
        records=[],
        payloads={
            "D1": {
                "data": {
                    "quote_snapshot": {"last_price": 999.0, "pct_change": 9.9, "turnover_ratio": 88.8},
                    "quote": {"last_price": 123.0, "change_pct": 1.23, "turnover_ratio": 66.6},
                },
            }
        },
    )

    assert packet["key_metrics"] == {"last_price": 123.0, "change_pct": 1.23}
    assert "quote_snapshot" not in packet["sub_analyses"]["market"]
    assert packet["sub_analyses"]["market"]["quote"] == {
        "last_price": 123.0,
        "change_pct": 1.23,
    }
    assert "turnover_ratio" not in packet["sub_analyses"]["market"]["quote"]


def test_shared_snapshot_builder_sees_persisted_registry_for_current_run(tmp_path, monkeypatch):
    original_builder = runtime_orchestrator._build_shared_snapshot
    observed: dict[str, object] = {}

    def wrapped_builder(layout, *, target_context, records, payloads, generated_at, request_as_of=None):
        observed["registry_exists"] = layout.shared_registry.path.exists()
        observed["registry_ref"] = layout.shared_registry.ref
        if layout.shared_registry.path.exists():
            registry = SharedCanonicalIdentityRegistry.model_validate_json(
                layout.shared_registry.path.read_text(encoding="utf-8")
            )
            observed["canonical_ids"] = [entry.canonical_identity.canonical_id for entry in registry.entries]
        return original_builder(
            layout,
            target_context=target_context,
            records=records,
            payloads=payloads,
            generated_at=generated_at,
            request_as_of=request_as_of,
        )

    monkeypatch.setattr(runtime_orchestrator, "_build_shared_snapshot", wrapped_builder)
    result = run_collection("600519", root=tmp_path)

    assert observed["registry_exists"] is True
    assert observed["registry_ref"] == result["shared_registry_ref"]
    assert "equity.cn.600519" in observed["canonical_ids"]


def test_runtime_readers_module_matches_orchestrator_dimension_surfaces(tmp_path):
    result = run_collection("00700.HK", root=tmp_path)

    assert runtime_readers.status_for_run(result["run_id"], root=tmp_path) == status_for_run(
        result["run_id"], root=tmp_path
    )
    assert runtime_readers.locate_artifact(tmp_path, result["run_id"], "D6") == locate_artifact(
        tmp_path, result["run_id"], "D6"
    )
    assert runtime_readers.read_artifact(tmp_path, result["run_id"], "D13") == read_artifact(
        tmp_path, result["run_id"], "D13"
    )
    assert runtime_readers.explain_artifact(tmp_path, result["run_id"], "D13") == explain_artifact(
        tmp_path, result["run_id"], "D13"
    )


def test_runtime_helpers_support_explicit_rule_packet_selection(tmp_path):
    first = run_collection("600519", root=tmp_path, include_packet=True, packet_master_id="technical_analyst")
    second = run_collection("600519", root=tmp_path, include_packet=True, packet_master_id="fundamental_analyst")

    first_location = locate_artifact(tmp_path, first["run_id"], "rule_packet:technical_analyst")
    second_preview = read_artifact(tmp_path, second["run_id"], "rule_packet:fundamental_analyst")
    explanation = explain_artifact(tmp_path, first["run_id"], "rule_packet:technical_analyst")

    assert first_location["ref"] == f"runs/{first['run_id']}/rule_packets/technical_analyst.json"
    assert second_preview["preview"]["master_id"] == "fundamental_analyst"
    assert second_preview["preview"]["dimension_governance"]["D16"]["delivery_governance"]["artifact_contract"]["mode"] == "single_artifact_plus_enrich_governance"
    assert "explicit allowlisted refs" in explanation["message"]


def test_runtime_helpers_fall_back_to_shared_snapshot_dimension_matrix_when_artifact_index_has_no_dimensions(tmp_path):
    result = run_collection("CSI300", root=tmp_path)
    artifact_index_path = tmp_path / result["artifact_index_ref"]
    persisted_index = json.loads(artifact_index_path.read_text(encoding="utf-8"))
    persisted_index.pop("dimensions", None)
    artifact_index_path.write_text(json.dumps(persisted_index, ensure_ascii=False, indent=2), encoding="utf-8")

    location = locate_artifact(tmp_path, result["run_id"], "D1")
    preview = read_artifact(tmp_path, result["run_id"], "D1")
    explanation = explain_artifact(tmp_path, result["run_id"], "D1")
    status = status_for_run(result["run_id"], root=tmp_path)

    assert location["ref"] == f"runs/{result['run_id']}/dimensions/D1_quote_snapshot.json"
    assert preview["preview"]["coverage_status"] == "not_attempted_yet"
    assert explanation["runtime_state"] == "not_attempted_yet"
    assert status["dimension_matrix"]["D13"]["runtime_state"] == "not_applicable"


def test_shared_snapshot_and_rule_packet_handoffs_keep_d13_and_dimension_truth_explicit(tmp_path):
    result = run_collection("600519", root=tmp_path, include_packet=True, packet_master_id="technical_analyst")

    snapshot = json.loads((tmp_path / result["shared_snapshot_ref"]).read_text(encoding="utf-8"))
    packet = json.loads((tmp_path / result["packet_ref"]).read_text(encoding="utf-8"))

    assert snapshot["coverage"]["dimensions"]["D13"] == "not_applicable"
    assert any(ref["dimension_id"] == "D16" and ref["path"].endswith("D16_external_macro_geopolitical_context.md") for ref in snapshot["metadata"]["dimension_artifacts"])
    assert snapshot["metadata"]["dimension_matrix"]["D16"]["path"].endswith("D16_external_macro_geopolitical_context.md")
    assert snapshot["metadata"]["dimension_matrix"]["D13"]["runtime_state"] == "not_applicable"
    assert packet["dimension_states"]["D13"] == "not_applicable"
    assert packet["dimension_states"]["D1"] == "available"
    assert packet["dimension_states"]["D12"] == "partial"
    assert packet["dimension_states"]["D16"] == "available"
    assert packet["dimension_coverages"]["D16"] == "available"
    assert packet["dimension_coverages"]["D17"] == "partial"
    assert packet["dimension_governance"]["D16"]["path_governance"]["fast_path"] == "available"
    assert packet["dimension_governance"]["D17"]["path_governance"]["etf_enrich_path"] == "gated_before_enablement"
    assert packet["sub_analyses"]["macro"]["global_regime"]["etf_flows_status"] != "gated_before_enablement"

    assert snapshot["market_data"]["global_regime"]["block_coverage"]["etf_flows"] != "gated_before_enablement"


def test_d16_digest_sidecar_persists_route_breakdown_topics_window_and_honest_d9_linkage_status(tmp_path):
    result = run_collection("600519", root=tmp_path)

    payload = json.loads((tmp_path / f"runs/{result['run_id']}/dimensions/D16_external_macro_events_index.json").read_text(encoding="utf-8"))

    assert payload["coverage_window"] == {"start": "2026-04-16T09:30:00+00:00", "end": "2026-04-19T09:30:00+00:00"}
    assert payload["source_breakdown"] == [
        {"source": "jin10_calendar", "type": "macro_release", "item_count": 1, "effective_item_count": 1},
        {"source": "macro_note", "type": "policy_or_geopolitical", "item_count": 1, "effective_item_count": 1},
    ]
    assert payload["top_topics"] == [
        {"topic": "Fed guidance", "topic_scope": "market_wide", "stance": "neutral_or_mixed", "mention_count": 1, "llm_digest": None},
    ]
    assert payload["linked_d9_event_ids"] == []
    assert "linked_d9_event_ids_unavailable_d9_digest" in payload["uncertainty_flags"]


@pytest.mark.parametrize(
    ("name", "invoke"),
    [
        ("status", lambda root: status_for_run("run_cn_equity_600519", root=root)),
        ("locate", lambda root: locate_artifact(root, "600519", "request")),
        ("read", lambda root: read_artifact(root, "600519", "request")),
        ("explain", lambda root: explain_artifact(root, "600519", "request")),
    ],
)
def test_runtime_helpers_fail_for_missing_runs_without_creating_directories(tmp_path, name, invoke):
    with pytest.raises(FileNotFoundError, match=r"run not found: run_cn_equity_600519"):
        invoke(tmp_path)

    assert not (tmp_path / "shared").exists(), name
    assert not (tmp_path / "runs").exists(), name


def test_run_collection_can_limit_execution_to_selected_dimensions(tmp_path, monkeypatch):
    attempted = runtime_orchestrator.ProviderAttempt(
        provider="akshare",
        route_role="mainline_public",
        attempted=True,
        outcome="available",
        detail="AKShare stock_bid_ask_em D1 quote snapshot route executed",
    )

    monkeypatch.setattr(
        runtime_orchestrator,
        "fetch_d1_runtime_payload",
        lambda _target_context: runtime_live_fetch.D1RuntimePayload(
            quote={
                "last_price": 1688.0,
                "change_pct": 0.939,
                "quote_timestamp": "2026-04-27T09:35:00+08:00",
                "trade_date": "2026-04-27",
                "currency": "CNY",
            },
            orderbook_lite={},
            trading_status={},
            meta={"quote_source_family": "akshare.stock_bid_ask_em"},
            provider_attempts=[attempted],
            source_providers=["akshare"],
        ),
    )
    monkeypatch.setattr(runtime_orchestrator, "fetch_d2_runtime_payload", lambda *_args, **_kwargs: pytest.fail("D2 fetch should not run"), raising=False)
    monkeypatch.setattr(runtime_orchestrator, "fetch_a_share_d7_runtime_payload", lambda *_args, **_kwargs: pytest.fail("D7 fetch should not run"))
    monkeypatch.setattr(runtime_orchestrator, "fetch_a_share_d10_runtime_payload", lambda *_args, **_kwargs: pytest.fail("D10 fetch should not run"))
    monkeypatch.setattr(runtime_orchestrator, "fetch_a_share_d12_runtime_payload", lambda *_args, **_kwargs: pytest.fail("D12 fetch should not run"))
    monkeypatch.setattr(runtime_orchestrator, "fetch_external_runtime_bundle", lambda *_args, **_kwargs: pytest.fail("external bundle should not run"))

    result = run_collection("600519", root=tmp_path, selected_dimensions=["D1"])
    status = status_for_run(result["run_id"], root=tmp_path)

    assert result["artifact_count"] == 1
    assert result["selected_dimensions"] == ["D1"]
    assert result["shared_snapshot_ref"] is None
    assert result["packet_ref"] is None
    assert set(status["dimension_matrix"]) == {"D1"}
    assert status["coverage_summary"]["dimensions"]["D1"] in {"available", "partial"}
    assert (tmp_path / result["runtime_profile_ref"]).exists()


def test_selected_d16_run_stays_dimension_scoped_and_prefers_sidecar_control_plane(tmp_path, monkeypatch):
    attempted = runtime_orchestrator.ProviderAttempt(
        provider="jin10_public_macro",
        route_role="mainline_public",
        attempted=True,
        outcome="available",
        detail="Jin10 D16 route executed",
    )

    monkeypatch.setattr(runtime_orchestrator, "fetch_external_runtime_bundle", lambda *_args, **_kwargs: pytest.fail("shared external bundle should not run"))
    monkeypatch.setattr(runtime_orchestrator, "fetch_d17_runtime_bundle", lambda *_args, **_kwargs: pytest.fail("D17 bundle should not run"))
    monkeypatch.setattr(
        runtime_orchestrator,
        "fetch_d16_runtime_bundle",
        lambda target_context: runtime_live_fetch.D16RuntimeBundle(
            macro_bundle={
                **runtime_orchestrator._representative_macro_bundle(target_context),
                "events": [
                    {
                        "event_id": "macro-001",
                        "title": "Fed guidance",
                        "source": "jin10_calendar",
                        "event_time": "2026-04-19T02:00:00+00:00",
                        "category": "macro_release",
                        "summary": "Fed held rates steady.",
                        "evidence_refs": ["jin10://calendar/macro-001", "jin10://jiedu/macro-001"],
                    }
                ],
                "macro_releases": [{"text": "Fed guidance | held rates steady", "event_time": "2026-04-19T02:00:00+00:00"}],
                "source_breakdown": [{"source": "jin10_calendar", "type": "macro_release", "item_count": 1, "effective_item_count": 1}],
                "top_topics": [{"topic": "Fed guidance", "topic_scope": "market_wide", "stance": "neutral_or_mixed", "mention_count": 1}],
                "coverage_window": {"start": "2026-04-16T09:30:00+00:00", "end": "2026-04-19T09:30:00+00:00"},
                "derived_metrics": {
                    "path_governance": {"fast_path": "available", "enrich_path": "available"},
                    "delivery_governance": {"artifact_contract": {"mode": "single_artifact_plus_enrich_governance"}},
                },
                "uncertainty_flags": ["linked_d9_event_ids_unavailable_d9_digest"],
            },
            provider_attempts=[attempted],
            source_providers=["jin10_public_macro"],
        ),
    )

    result = run_collection("600519", root=tmp_path, selected_dimensions=["D16"])
    status = status_for_run(result["run_id"], root=tmp_path)
    location = locate_artifact(tmp_path, result["run_id"], "D16")
    preview = read_artifact(tmp_path, result["run_id"], "D16")
    explanation = explain_artifact(tmp_path, result["run_id"], "D16")

    assert result["selected_dimensions"] == ["D16"]
    assert set(status["dimension_matrix"]) == {"D16"}
    assert location["ref"].endswith("D16_external_macro_events_index.json")
    assert location["digest_ref"].endswith("D16_external_macro_geopolitical_context.md")
    assert preview["ref"].endswith("D16_external_macro_events_index.json")
    assert preview["digest_ref"].endswith("D16_external_macro_geopolitical_context.md")
    assert preview["preview"]["entry_count"] == 1
    assert explanation["ref"].endswith("D16_external_macro_events_index.json")
    assert explanation["digest_ref"].endswith("D16_external_macro_geopolitical_context.md")



def test_selected_d17_run_stays_dimension_scoped(tmp_path, monkeypatch):
    attempted = runtime_orchestrator.ProviderAttempt(
        provider="yfinance",
        route_role="mainline_public",
        attempted=True,
        outcome="available",
        detail="YFinance D17 route executed",
    )

    monkeypatch.setattr(runtime_orchestrator, "fetch_external_runtime_bundle", lambda *_args, **_kwargs: pytest.fail("shared external bundle should not run"))
    monkeypatch.setattr(runtime_orchestrator, "fetch_d16_runtime_bundle", lambda *_args, **_kwargs: pytest.fail("D16 bundle should not run"))
    monkeypatch.setattr(
        runtime_orchestrator,
        "fetch_d17_runtime_bundle",
        lambda target_context: runtime_live_fetch.D17RuntimeBundle(
            global_inputs={
                **runtime_orchestrator._representative_global_inputs(target_context),
                "equity_indices": [],
                "index_futures": [],
                "volatility": {"vix": {}, "vix_backup": {}},
                "fx": {},
                "rates": {},
                "commodities": [],
                "etf_flows": [],
                "provider_stack": ["yfinance", "local_derived"],
                "derived_metrics": {"path_governance": {"core_path": "available", "etf_enrich_path": "gated_before_enablement"}},
                "uncertainty_flags": [],
            },
            provider_attempts=[attempted],
            source_providers=["yfinance"],
        ),
    )

    result = run_collection("600519", root=tmp_path, selected_dimensions=["D17"])
    status = status_for_run(result["run_id"], root=tmp_path)

    assert result["selected_dimensions"] == ["D17"]
    assert set(status["dimension_matrix"]) == {"D17"}



def test_dimension_scoped_run_status_and_read_stay_artifact_index_first(tmp_path, monkeypatch):
    attempted = runtime_orchestrator.ProviderAttempt(
        provider="akshare",
        route_role="mainline_public",
        attempted=True,
        outcome="available",
        detail="AKShare stock_bid_ask_em D1 quote snapshot route executed",
    )

    monkeypatch.setattr(
        runtime_orchestrator,
        "fetch_d1_runtime_payload",
        lambda _target_context: runtime_live_fetch.D1RuntimePayload(
            quote={
                "last_price": 1688.0,
                "change_pct": 0.939,
                "quote_timestamp": "2026-04-27T09:35:00+08:00",
                "trade_date": "2026-04-27",
                "currency": "CNY",
            },
            orderbook_lite={},
            trading_status={},
            meta={"quote_source_family": "akshare.stock_bid_ask_em"},
            provider_attempts=[attempted],
            source_providers=["akshare"],
        ),
    )
    monkeypatch.setattr(runtime_orchestrator, "fetch_d2_runtime_payload", lambda *_args, **_kwargs: pytest.fail("D2 fetch should not run"), raising=False)
    monkeypatch.setattr(runtime_orchestrator, "fetch_a_share_d7_runtime_payload", lambda *_args, **_kwargs: pytest.fail("D7 fetch should not run"))
    monkeypatch.setattr(runtime_orchestrator, "fetch_a_share_d10_runtime_payload", lambda *_args, **_kwargs: pytest.fail("D10 fetch should not run"))
    monkeypatch.setattr(runtime_orchestrator, "fetch_a_share_d12_runtime_payload", lambda *_args, **_kwargs: pytest.fail("D12 fetch should not run"))
    monkeypatch.setattr(runtime_orchestrator, "fetch_external_runtime_bundle", lambda *_args, **_kwargs: pytest.fail("external bundle should not run"))

    result = run_collection("600519", root=tmp_path, selected_dimensions=["D1"])
    status = status_for_run(result["run_id"], root=tmp_path)
    preview = read_artifact(tmp_path, result["run_id"], "D1")
    profile_location = locate_artifact(tmp_path, result["run_id"], "runtime_profile")
    profile_preview = read_artifact(tmp_path, result["run_id"], "runtime_profile")
    profile_explain = explain_artifact(tmp_path, result["run_id"], "runtime_profile")

    assert result["shared_snapshot_ref"] is None
    assert status["shared_snapshot_ref"] is None
    assert set(status["dimension_matrix"]) == {"D1"}
    assert preview["preview"]["coverage_status"] in {"available", "partial"}
    assert preview["preview"]["runtime_state"] in {"available", "partial"}
    assert profile_location["ref"] == result["runtime_profile_ref"]
    assert profile_preview["preview"]["selected_dimensions"] == ["D1"]
    assert profile_preview["preview"]["event_count"] >= 0
    assert "dimension-scoped execution" in profile_explain["message"]


def test_run_collection_persists_structured_runtime_profile_events(tmp_path, monkeypatch):
    monkeypatch.setattr(runtime_orchestrator, "fetch_d1_runtime_payload", runtime_live_fetch.fetch_d1_runtime_payload)
    monkeypatch.setattr(runtime_orchestrator, "fetch_d2_runtime_payload", lambda *_args, **_kwargs: pytest.fail("D2 fetch should not run"), raising=False)
    monkeypatch.setattr(runtime_orchestrator, "fetch_a_share_d7_runtime_payload", lambda *_args, **_kwargs: pytest.fail("D7 fetch should not run"))
    monkeypatch.setattr(runtime_orchestrator, "fetch_a_share_d10_runtime_payload", lambda *_args, **_kwargs: pytest.fail("D10 fetch should not run"))
    monkeypatch.setattr(runtime_orchestrator, "fetch_a_share_d12_runtime_payload", lambda *_args, **_kwargs: pytest.fail("D12 fetch should not run"))
    monkeypatch.setattr(runtime_orchestrator, "fetch_external_runtime_bundle", lambda *_args, **_kwargs: pytest.fail("external bundle should not run"))

    monkeypatch.setattr(runtime_live_fetch, "_resolve_cn_a_snapshot_trade_date", lambda _observed_at: "2026-04-27")
    monkeypatch.setattr(runtime_live_fetch, "_fetch_xq_individual_snapshot", lambda _target_context: {"货币": "CNY"})
    monkeypatch.setattr(
        runtime_live_fetch,
        "_fetch_akshare_bid_ask_snapshot",
        lambda _symbol: {"最新": 1688.0, "涨跌额": 15.7, "涨跌幅": 0.939, "总手": 35201.8, "金额": 5943000000.0},
    )
    monkeypatch.setattr(runtime_live_fetch, "_fetch_cn_a_halt_rows", lambda _trade_date: [{"代码": "000001"}])
    monkeypatch.setattr(runtime_live_fetch, "_fetch_akshare_spot_snapshot", lambda _symbol: pytest.fail("spot fallback should not run"))

    result = run_collection("600519", root=tmp_path, selected_dimensions=["D1"])
    profile = json.loads((tmp_path / result["runtime_profile_ref"]).read_text(encoding="utf-8"))

    assert profile["run_id"] == result["run_id"]
    assert profile["selected_dimensions"] == ["D1"]
    assert profile["events"]
    assert {event["provider"] for event in profile["events"]} == {"akshare"}
    assert {event["route"] for event in profile["events"]} >= {
        "_fetch_akshare_bid_ask_snapshot",
        "_fetch_cn_a_halt_rows",
    }
    assert all(isinstance(event["elapsed_ms"], int) and event["elapsed_ms"] >= 0 for event in profile["events"])
    assert all(event["outcome"] == "available" for event in profile["events"])
    assert all("dimension_id" in event for event in profile["events"])
    assert all("error_type" in event for event in profile["events"])


def test_run_collection_persists_d10_cache_hit_runtime_profile_events(tmp_path, monkeypatch):
    monkeypatch.setattr(runtime_orchestrator, "fetch_d1_runtime_payload", lambda *_args, **_kwargs: pytest.fail("D1 fetch should not run"), raising=False)
    monkeypatch.setattr(runtime_orchestrator, "fetch_d2_runtime_payload", lambda *_args, **_kwargs: pytest.fail("D2 fetch should not run"), raising=False)
    monkeypatch.setattr(runtime_orchestrator, "fetch_a_share_d7_runtime_payload", lambda *_args, **_kwargs: pytest.fail("D7 fetch should not run"))
    monkeypatch.setattr(runtime_orchestrator, "fetch_a_share_d12_runtime_payload", lambda *_args, **_kwargs: pytest.fail("D12 fetch should not run"))
    monkeypatch.setattr(runtime_orchestrator, "fetch_external_runtime_bundle", lambda *_args, **_kwargs: pytest.fail("external bundle should not run"))
    monkeypatch.setattr(runtime_orchestrator, "fetch_a_share_d10_runtime_payload", runtime_live_fetch.fetch_a_share_d10_runtime_payload)
    monkeypatch.setattr(
        runtime_live_fetch,
        "_fetch_a_share_research_digest_entries",
        lambda _target_context: [
            {
                "report_id": "cache-rpt-001",
                "date": "2026-04-21",
                "institution": "开源证券",
                "rating": "买入",
                "title": "缓存命中测试",
                "source": "Eastmoney Data Center / 个股研报",
                "provider_id": "akshare",
            }
        ],
    )

    run_collection("600519", root=tmp_path, selected_dimensions=["D10"])
    second = run_collection("600519", root=tmp_path, selected_dimensions=["D10"])
    profile = json.loads((tmp_path / second["runtime_profile_ref"]).read_text(encoding="utf-8"))

    assert profile["events"] == [
        {
            "provider": "akshare",
            "route": "d10_cache_research_digest",
            "outcome": "fresh_hit",
            "elapsed_ms": 0,
            "error_type": None,
            "dimension_id": "D10",
        }
    ]



def test_run_collection_persists_d12_cache_hit_runtime_profile_events(tmp_path, monkeypatch):
    monkeypatch.setattr(runtime_orchestrator, "fetch_d1_runtime_payload", lambda *_args, **_kwargs: pytest.fail("D1 fetch should not run"), raising=False)
    monkeypatch.setattr(runtime_orchestrator, "fetch_d2_runtime_payload", lambda *_args, **_kwargs: pytest.fail("D2 fetch should not run"), raising=False)
    monkeypatch.setattr(runtime_orchestrator, "fetch_a_share_d7_runtime_payload", lambda *_args, **_kwargs: pytest.fail("D7 fetch should not run"))
    monkeypatch.setattr(runtime_orchestrator, "fetch_a_share_d10_runtime_payload", lambda *_args, **_kwargs: pytest.fail("D10 fetch should not run"))
    monkeypatch.setattr(runtime_orchestrator, "fetch_external_runtime_bundle", lambda *_args, **_kwargs: pytest.fail("external bundle should not run"))
    monkeypatch.setattr(runtime_orchestrator, "fetch_a_share_d12_runtime_payload", runtime_live_fetch.fetch_a_share_d12_runtime_payload)
    monkeypatch.setattr(
        runtime_live_fetch,
        "_fetch_a_share_actions",
        lambda _target_context: [{"action_type": "dividend", "effective_date": "2026-04-20"}],
    )
    monkeypatch.setattr(
        runtime_live_fetch,
        "_fetch_a_share_earnings_calendar",
        lambda _target_context: {"schedule": [{"date": "2026-04-30", "period": "2026Q1"}]},
    )

    run_collection("600519", root=tmp_path, selected_dimensions=["D12"])
    second = run_collection("600519", root=tmp_path, selected_dimensions=["D12"])
    profile = json.loads((tmp_path / second["runtime_profile_ref"]).read_text(encoding="utf-8"))

    assert profile["events"] == [
        {
            "provider": "akshare",
            "route": "d12_cache_actions",
            "outcome": "fresh_hit",
            "elapsed_ms": 0,
            "error_type": None,
            "dimension_id": "D12",
        },
        {
            "provider": "akshare",
            "route": "d12_cache_earnings_calendar",
            "outcome": "fresh_hit",
            "elapsed_ms": 0,
            "error_type": None,
            "dimension_id": "D12",
        },
    ]



def test_runtime_cache_scopes_to_run_root(tmp_path, monkeypatch):
    root_a = tmp_path / "root-a"
    root_b = tmp_path / "root-b"
    call_log: list[str] = []

    monkeypatch.setattr(runtime_orchestrator, "fetch_d1_runtime_payload", lambda *_args, **_kwargs: pytest.fail("D1 fetch should not run"), raising=False)
    monkeypatch.setattr(runtime_orchestrator, "fetch_d2_runtime_payload", lambda *_args, **_kwargs: pytest.fail("D2 fetch should not run"), raising=False)
    monkeypatch.setattr(runtime_orchestrator, "fetch_a_share_d7_runtime_payload", lambda *_args, **_kwargs: pytest.fail("D7 fetch should not run"))
    monkeypatch.setattr(runtime_orchestrator, "fetch_a_share_d12_runtime_payload", lambda *_args, **_kwargs: pytest.fail("D12 fetch should not run"))
    monkeypatch.setattr(runtime_orchestrator, "fetch_external_runtime_bundle", lambda *_args, **_kwargs: pytest.fail("external bundle should not run"))
    monkeypatch.setattr(runtime_orchestrator, "fetch_a_share_d10_runtime_payload", runtime_live_fetch.fetch_a_share_d10_runtime_payload)
    monkeypatch.setattr(
        runtime_live_fetch,
        "_fetch_a_share_research_digest_entries",
        lambda _target_context: call_log.append(str(len(call_log) + 1)) or [
            {
                "report_id": f"root-{len(call_log)}",
                "date": "2026-04-21",
                "institution": "开源证券",
                "rating": "买入",
                "title": f"root-{len(call_log)}",
                "source": "Eastmoney Data Center / 个股研报",
                "provider_id": "akshare",
            }
        ],
    )

    first = run_collection("600519", root=root_a, selected_dimensions=["D10"])
    second = run_collection("600519", root=root_b, selected_dimensions=["D10"])

    first_payload = json.loads((root_a / f"runs/{first['run_id']}/dimensions/D10_research_index.json").read_text(encoding="utf-8"))
    second_payload = json.loads((root_b / f"runs/{second['run_id']}/dimensions/D10_research_index.json").read_text(encoding="utf-8"))

    assert call_log == ["1", "2"]
    assert first_payload["entries"][0]["entry_id"] == "root-1"
    assert second_payload["entries"][0]["entry_id"] == "root-2"
    assert (root_a / "shared/runtime_cache/d10_research_digest").exists()
    assert (root_b / "shared/runtime_cache/d10_research_digest").exists()
