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
