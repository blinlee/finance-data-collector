from __future__ import annotations

from datetime import datetime

import pytest

from finance_data_collector.dimensions.d7_market_structure import D7_PUBLIC_ADAPTER, build_d7, build_d7_from_public
from finance_data_collector.enums import CoverageStatus
from finance_data_collector.models.identity import TargetContext
from finance_data_collector.providers.base import ActivationPolicy, ProviderRole, ProvenanceClass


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
        northbound={"holding_value": 12000000000, "holding_change_value_1d": 300000000},
        margin={"financing_balance": 2800000000, "financing_change_1d": 120000000, "securities_lending_change_1d": -1000000},
        dragon_tiger=[{"trade_date": "2026-04-17", "reason": "日涨幅偏离值达7%", "net_buy": 95000000}],
        shareholder_changes=[{"holder_name": "Test Holder", "action_type": "减持", "shares_changed": 1200000}],
        pledge={"pledged_share_pct_of_total": 0.0},
        seat_or_structure_meta={"free_float_shares": 987654321, "top10_shareholders": [{"holder_name": "机构专用", "holding_pct": 1.23}]},
    )

    assert artifact.coverage_status is CoverageStatus.AVAILABLE
    assert artifact.data["northbound"]["applicable"] is True
    assert artifact.data["northbound"]["holding_value"] == 12000000000
    assert artifact.data["southbound"] == {
        "applicable": False,
        "reason": "southbound holdings apply to Hong Kong targets only",
        "current_target_market": "cn_a",
    }
    assert artifact.data["margin"]["financing_balance"] == 2800000000
    assert artifact.data["margin"]["financing_change_1d"] == 120000000
    assert artifact.data["margin"]["securities_lending_change_1d"] == -1000000
    assert "balance_change" not in artifact.data["margin"]
    assert artifact.data["dragon_tiger"][0]["reason"] == "日涨幅偏离值达7%"
    assert artifact.data["shareholder_changes"][0]["holder_name"] == "Test Holder"
    assert artifact.data["shareholder_changes"][0]["action_type"] == "减持"
    assert "change_type" not in artifact.data["shareholder_changes"][0]
    assert artifact.data["pledge"]["pledged_share_pct_of_total"] == 0.0
    assert "pledged_ratio" not in artifact.data["pledge"]
    assert artifact.data["seat_or_structure_meta"]["free_float_shares"] == 987654321
    assert artifact.data["seat_or_structure_meta"]["top10_shareholders"][0]["holder_name"] == "机构专用"


def test_d7_hk_equity_surfaces_deferred_shell(fake_hk_equity: TargetContext, as_of: datetime):
    artifact = build_d7(fake_hk_equity, run_id="run_demo_001", as_of=as_of)

    assert artifact.coverage_status is CoverageStatus.SOURCE_GAP
    assert artifact.state.missing_reasons == ["public market-structure route did not return usable data"]
    assert artifact.data == {
        "northbound": {},
        "southbound": {
            "applicable": True,
            "status": "deferred_runtime",
            "reason": "southbound holdings remain in scope for Hong Kong targets, but the live route is not rebuilt in the current phase",
            "current_target_market": "hk",
        },
        "margin": {},
        "dragon_tiger": [],
        "shareholder_changes": [],
        "pledge": {},
        "seat_or_structure_meta": {},
    }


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


def test_d7_partial_sync_payload_stays_contract_honest_and_marks_enrich_pending(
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
        pledge={"pledged_share_pct_of_total": 0.0},
        derived_metrics={
            "delivery_governance": {
                "block_delivery": {
                    "shareholder_changes": {"enrich_pending": True},
                    "seat_or_structure_meta": {"enrich_pending": True},
                }
            }
        },
    )

    assert artifact.coverage_status is CoverageStatus.SOURCE_GAP
    assert "missing_block:shareholder_changes" in artifact.state.missing_reasons
    assert "missing_block:seat_or_structure_meta" in artifact.state.missing_reasons
    assert artifact.state.uncertainty_flags == [
        "enrich_pending:shareholder_changes",
        "enrich_pending:seat_or_structure_meta",
    ]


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
        "northbound": {"applicable": True},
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
        "northbound": {"applicable": True},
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
