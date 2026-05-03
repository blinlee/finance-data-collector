from __future__ import annotations

from datetime import datetime
import json

import pandas as pd
import pytest

from finance_data_collector.dimensions import d7_market_structure as dimension_module
from finance_data_collector.dimensions import d7_market_structure_runtime as runtime_surface
from finance_data_collector.dimensions.d7_market_structure import (
    D7_PUBLIC_ADAPTER,
    build_d7,
    build_d7_from_public,
    fetch_a_share_d7_runtime_payload,
)
from finance_data_collector.enums import CoverageStatus
from finance_data_collector.models.identity import TargetContext
from finance_data_collector.providers.base import ActivationPolicy, ProviderRole, ProvenanceClass
from finance_data_collector.runtime import orchestrator as runtime_orchestrator
from finance_data_collector.runtime.orchestrator import run_collection, status_for_run
from finance_data_collector.runtime.support import payloads as runtime_payloads
from finance_data_collector.runtime.support.governance import reset_runtime_route_failure_memory


def test_d7_public_adapter_stub_is_explicit(fake_a_share_equity: TargetContext, as_of: datetime):
    artifact = build_d7_from_public(
        fake_a_share_equity,
        run_id="run_demo_001",
        as_of=as_of,
        northbound={"holding_value": 1667900000},
        margin={"financing_balance": 2800000000},
    )

    assert D7_PUBLIC_ADAPTER.provider_id == "akshare"
    assert D7_PUBLIC_ADAPTER.dimension_id == artifact.metadata.dimension_id
    assert artifact.sources[0].provider_id == D7_PUBLIC_ADAPTER.provider_id
    assert artifact.sources[0].role is ProviderRole.PRIMARY
    assert artifact.sources[0].activation_policy is ActivationPolicy.DEFAULT_ENABLED
    assert artifact.sources[0].provenance is ProvenanceClass.PUBLIC_API


def test_d7_a_share_equity_preserves_frozen_market_structure_families(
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
    assert artifact.data["southbound"] == {
        "applicable": False,
        "reason": "southbound holdings apply to Hong Kong targets only",
        "current_target_market": "cn_a",
    }
    assert artifact.data["margin"]["financing_balance"] == 2800000000
    assert artifact.data["dragon_tiger"][0]["reason"] == "日涨幅偏离值达7%"
    assert artifact.data["shareholder_changes"][0]["holder_name"] == "Test Holder"
    assert artifact.data["pledge"]["pledged_ratio"] == 0.0
    assert artifact.data["seat_or_structure_meta"]["trading_seats"][0]["seat_name"] == "机构专用"
    assert artifact.data["seat_or_structure_meta"]["source_family"] == "dragon_tiger_public_seat_stats"
    assert artifact.derived_metrics["block_coverage"]["shareholder_changes"] == "available"
    assert artifact.derived_metrics["block_sources"]["southbound"] == ["local_market_boundary"]
    assert artifact.derived_metrics["provider_governance"]["akshare"]["provenance"] == ProvenanceClass.PUBLIC_API.value


def test_d7_hk_equity_is_not_applicable(fake_hk_equity: TargetContext, as_of: datetime):
    artifact = build_d7(fake_hk_equity, run_id="run_demo_001", as_of=as_of)

    assert artifact.coverage_status is CoverageStatus.NOT_APPLICABLE
    assert artifact.state.missing_reasons == ["market-structure baseline is not a P1 artifact for this target class"]
    assert artifact.data == {
        "northbound": {},
        "southbound": {},
        "margin": {},
        "dragon_tiger": [],
        "shareholder_changes": [],
        "pledge": {},
        "seat_or_structure_meta": {},
    }


def test_d7_sync_deferred_block_is_visible_in_artifact_state(
    fake_a_share_equity: TargetContext,
    as_of: datetime,
):
    artifact = build_d7(
        fake_a_share_equity,
        run_id="run_demo_001",
        as_of=as_of,
        northbound={"holding_value": 12000000000},
        margin={"financing_balance": 2800000000},
        dragon_tiger=[{"trade_date": "2026-04-17", "net_buy": 95000000}],
        pledge={"pledged_ratio": 0.0},
        seat_or_structure_meta={"statistics_window": "近三月", "coverage_mode": "sync_lightweight_partial"},
        derived_metrics={
            "sync_deferred_blocks": ["shareholder_changes"],
            "sync_partial_blocks": ["seat_or_structure_meta"],
        },
    )

    assert artifact.coverage_status is CoverageStatus.PARTIAL
    assert artifact.data["seat_or_structure_meta"]["statistics_window"] == "近三月"
    assert "sync_deferred_block:shareholder_changes" in artifact.state.missing_reasons
    assert "sync_partial_block:seat_or_structure_meta" in artifact.state.missing_reasons
    assert artifact.derived_metrics["enrich_pending"] == ["shareholder_changes", "seat_or_structure_meta"]
    assert artifact.derived_metrics["block_coverage"]["seat_or_structure_meta"] == "partial"
    assert artifact.state.uncertainty_flags == [
        "sync_partial_block:seat_or_structure_meta",
        "sync_deferred_block:shareholder_changes",
    ]


def test_d7_cn_a_fund_preserves_explicit_southbound_boundary(
    fake_etf_target: TargetContext,
    as_of: datetime,
):
    artifact = build_d7(fake_etf_target, run_id="run_demo_001", as_of=as_of)

    assert artifact.coverage_status is CoverageStatus.SOURCE_GAP
    assert artifact.data["southbound"] == {
        "applicable": False,
        "reason": "southbound holdings apply to Hong Kong targets only",
        "current_target_market": "cn_a",
    }
    assert artifact.state.missing_reasons == ["public market-structure route did not return usable data"]


@pytest.mark.parametrize(
    "payload",
    [
        {"northbound": {"note": "temporarily unavailable"}},
        {"seat_or_structure_meta": {"status": "temporarily unavailable"}},
    ],
)
def test_d7_note_or_status_only_payloads_do_not_report_available(
    fake_a_share_equity: TargetContext,
    as_of: datetime,
    payload: dict[str, object],
):
    artifact = build_d7(fake_a_share_equity, run_id="run_demo_001", as_of=as_of, **payload)

    assert artifact.coverage_status is CoverageStatus.SOURCE_GAP
    assert artifact.state.missing_reasons == ["public market-structure route did not return usable data"]
    assert artifact.data == {
        "northbound": {},
        "southbound": {
            "applicable": False,
            "reason": "southbound holdings apply to Hong Kong targets only",
            "current_target_market": "cn_a",
        },
        "margin": {},
        "dragon_tiger": [],
        "shareholder_changes": [],
        "pledge": {},
        "seat_or_structure_meta": {},
    }


def test_d7_representative_literals_degrade_to_honest_source_gap(
    fake_a_share_equity: TargetContext,
    as_of: datetime,
):
    artifact = build_d7(
        fake_a_share_equity,
        run_id="run_demo_001",
        as_of=as_of,
        northbound={"holding_value": "Representative"},
        margin={"financing_balance": "Representative"},
        seat_or_structure_meta={"seat_name": "Representative"},
    )

    assert artifact.coverage_status is CoverageStatus.SOURCE_GAP
    assert artifact.state.missing_reasons == ["public market-structure route did not return usable data"]
    assert artifact.data == {
        "northbound": {},
        "southbound": {
            "applicable": False,
            "reason": "southbound holdings apply to Hong Kong targets only",
            "current_target_market": "cn_a",
        },
        "margin": {},
        "dragon_tiger": [],
        "shareholder_changes": [],
        "pledge": {},
        "seat_or_structure_meta": {},
    }


def test_d7_dimension_owned_runtime_entrypoint_preserves_fetch_contract(
    monkeypatch,
    fake_a_share_equity: TargetContext,
):
    reset_runtime_route_failure_memory()
    monkeypatch.setattr(runtime_surface, "_fetch_a_share_northbound", lambda _: {"holding_value": 12000000000})
    monkeypatch.setattr(runtime_surface, "_fetch_a_share_margin", lambda _: {"financing_balance": 2800000000})
    monkeypatch.setattr(
        runtime_surface,
        "_fetch_a_share_dragon_tiger",
        lambda _target, include_structure_meta=True: (
            [{"trade_date": "2026-04-17", "net_buy": 95000000}],
            {"trading_seats": [{"seat_name": "机构专用"}], "statistics_window": "近三月"},
        ),
    )
    monkeypatch.setattr(
        runtime_surface,
        "_fetch_a_share_shareholder_changes",
        lambda _: [{"holder_name": "Test Holder", "shares_changed": 1200000}],
    )
    monkeypatch.setattr(runtime_surface, "_fetch_a_share_pledge", lambda _: {"pledged_ratio": 0.0})
    monkeypatch.setattr(
        runtime_surface,
        "_fetch_a_share_top10_shareholders",
        lambda _target: ([{"holder_name": "香港中央结算有限公司", "holding_pct": 0.0469}], "2026-04-25"),
    )
    monkeypatch.setattr(runtime_surface, "_fetch_a_share_restricted_unlock_calendar", lambda _target: [])

    payload = fetch_a_share_d7_runtime_payload(fake_a_share_equity)

    assert payload.northbound["holding_value"] == 12000000000
    assert payload.margin["financing_balance"] == 2800000000
    assert payload.dragon_tiger[0]["net_buy"] == 95000000
    assert payload.shareholder_changes[0]["holder_name"] == "Test Holder"
    assert payload.pledge["pledged_ratio"] == 0.0
    assert payload.seat_or_structure_meta["source_family"] == "dragon_tiger_public_seat_stats"
    assert payload.derived_metrics["provider_backed_block_count"] == 6
    assert payload.source_providers == ["akshare"]
    assert [attempt.provider for attempt in payload.provider_attempts] == ["akshare"] * 5
    reset_runtime_route_failure_memory()


def test_d7_dimension_scoped_run_restores_real_fetch_payload_for_a_share_equity(
    tmp_path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    attempted = runtime_orchestrator.ProviderAttempt(
        provider="akshare",
        route_role="mainline_public",
        attempted=True,
        outcome="available",
        detail="AKShare A-share D7 route executed",
    )

    monkeypatch.setattr(
        dimension_module,
        "fetch_a_share_d7_runtime_payload",
        lambda _target_context: runtime_payloads.D7RuntimePayload(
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
            provider_attempts=[attempted],
            source_providers=["akshare"],
        ),
        raising=False,
    )

    result = run_collection("600519", root=tmp_path, selected_dimensions=["D7"])
    status = status_for_run(result["run_id"], root=tmp_path)["dimension_matrix"]["D7"]

    assert status["coverage_status"] == "available"
    assert status["runtime_state"] == "available"
    assert status["runtime_mode"] == "real_fetch"
    assert status["source_providers"] == ["akshare"]
    assert status["attempted_providers"] == ["akshare"]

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
    assert payload["data"]["shareholder_changes"][0]["holder_name"] == "Test Holder"
    assert payload["data"]["pledge"]["pledged_ratio"] == 0.0
    assert payload["data"]["seat_or_structure_meta"]["trading_seats"][0]["seat_name"] == "机构专用"
    assert payload["data"]["seat_or_structure_meta"]["source_family"] == "dragon_tiger_public_seat_stats"
    assert payload["derived_metrics"]["block_coverage"]["shareholder_changes"] == "available"
    assert payload["derived_metrics"]["provider_governance"]["akshare"]["activation_policy"] == "default_enabled"


def test_d7_runtime_surface_combines_split_mx_pledge_queries(
    monkeypatch: pytest.MonkeyPatch,
    fake_a_share_equity: TargetContext,
) -> None:
    monkeypatch.setattr(runtime_surface, "_mx_api_key", lambda: "test-key")

    def fake_rows(query: str):
        if "质押比例" in query:
            return [{"date": "2026-04-29", "质押比例": "0.06"}]
        if "质押股数" in query:
            return [{"date": "2026-04-28", "质押数量": "73.66万"}]
        if "质押笔数" in query:
            return [{"date": "2026-04-29", "质押笔数": "7"}]
        return []

    monkeypatch.setattr(runtime_surface, "_mx_rows_for_query", fake_rows)

    payload = runtime_surface._fetch_a_share_pledge(fake_a_share_equity)

    assert payload["trade_date"] == "2026-04-29"
    assert payload["pledged_ratio"] == pytest.approx(0.0006)
    assert payload["pledged_shares"] == pytest.approx(736600.0)
    assert payload["pledge_count"] == pytest.approx(7.0)
    assert payload["data_basis"] == "mx_current_pledge_metrics"



def test_d7_runtime_surface_returns_empty_pledge_payload_when_live_routes_find_no_record(
    monkeypatch: pytest.MonkeyPatch,
    fake_a_share_equity: TargetContext,
) -> None:
    class StubAkshare:
        @staticmethod
        def stock_gpzy_individual_pledge_ratio_detail_em(symbol: str) -> pd.DataFrame:
            assert symbol == "600519"
            return pd.DataFrame()

        @staticmethod
        def stock_cg_equity_mortgage_cninfo(date: str) -> pd.DataFrame:
            return pd.DataFrame()

        @staticmethod
        def stock_gpzy_pledge_ratio_em(date: str) -> pd.DataFrame:
            return pd.DataFrame()

    monkeypatch.setattr(runtime_surface, "_akshare_module", lambda: StubAkshare)
    monkeypatch.setattr(runtime_surface, "_candidate_trade_dates", lambda lookback_days=10: ["20260422", "20260421"])
    monkeypatch.setattr(runtime_surface, "_mx_rows_for_query", lambda query: [])
    monkeypatch.setattr(runtime_surface, "_mx_api_key", lambda: "test-key")

    payload = runtime_surface._fetch_a_share_pledge(fake_a_share_equity)

    assert payload == {}
