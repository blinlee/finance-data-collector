from __future__ import annotations

from datetime import datetime

import pytest

from finance_data_collector.dimensions.d15_convertible_linkage import D15_PUBLIC_ADAPTER, build_d15, build_d15_from_public
from finance_data_collector.enums import CoverageStatus
from finance_data_collector.models.identity import TargetContext


def test_d15_public_adapter_stub_is_explicit(fake_a_share_equity: TargetContext, as_of: datetime):
    artifact = build_d15_from_public(
        fake_a_share_equity,
        run_id="run_demo_001",
        as_of=as_of,
        convertible_mapping={"bond_symbol": "SH110059"},
        linkage_snapshot={"conversion_premium": 0.18},
    )

    assert D15_PUBLIC_ADAPTER.provider_id == "akshare"
    assert D15_PUBLIC_ADAPTER.dimension_id == artifact.metadata.dimension_id
    assert artifact.sources[0].provider_id == D15_PUBLIC_ADAPTER.provider_id


def test_d15_available_branch_cleans_public_payloads(
    fake_a_share_equity: TargetContext,
    as_of: datetime,
):
    artifact = build_d15(
        fake_a_share_equity,
        run_id="run_demo_001",
        as_of=as_of,
        convertible_mapping={
            "bond_code": "110000",
            "bond_symbol": "SH110059",
            "bond_name": "Moutai Convertible",
            "listing_board": "SSE",
            "placeholder_note": "Representative broker",
            "empty_value": "   ",
        },
        linkage_snapshot={
            "conversion_premium": 0.18,
            "double_low_score": 92.4,
            "status": "available",
            "comment": " ",
        },
        arbitrage_context={
            "carry_signal": "positive",
            "hedge_ratio": 0.73,
            "message": "representative benchmark",
        },
    )

    assert artifact.coverage_status is CoverageStatus.AVAILABLE
    assert artifact.data["convertible_mapping"] == {
        "bond_code": "110000",
        "bond_symbol": "SH110059",
        "bond_name": "Moutai Convertible",
        "listing_board": "SSE",
    }
    assert artifact.data["linkage_snapshot"] == {
        "conversion_premium": 0.18,
        "double_low_score": 92.4,
        "status": "available",
    }
    assert artifact.data["arbitrage_context"] == {
        "carry_signal": "positive",
        "hedge_ratio": 0.73,
    }
    assert [source.provider_id for source in artifact.sources] == [D15_PUBLIC_ADAPTER.provider_id]



def test_d15_without_mapping_for_cn_a_equity_is_not_applicable(
    fake_a_share_equity_without_cbond: TargetContext,
    as_of: datetime,
):
    artifact = build_d15(fake_a_share_equity_without_cbond, run_id="run_demo_001", as_of=as_of)

    assert artifact.coverage_status is CoverageStatus.NOT_APPLICABLE
    assert artifact.state.uncertainty_flags == []
    assert artifact.sources == []
    assert artifact.data == {
        "convertible_mapping": {},
        "linkage_snapshot": {},
        "arbitrage_context": {},
    }


def test_d15_with_mapping_but_missing_payload_is_source_gap(
    fake_a_share_equity: TargetContext,
    as_of: datetime,
):
    artifact = build_d15(
        fake_a_share_equity,
        run_id="run_demo_001",
        as_of=as_of,
        convertible_mapping={"bond_code": "110000", "bond_symbol": "SH110059", "bond_name": "茅台转债"},
    )

    assert artifact.coverage_status is CoverageStatus.SOURCE_GAP
    assert artifact.state.missing_reasons == ["public convertible linkage route did not return usable data"]
    assert artifact.data["convertible_mapping"]["bond_code"] == "110000"
    assert artifact.data["linkage_snapshot"] == {}


@pytest.mark.parametrize("target_name", ["fake_hk_equity", "fake_index_target"])
def test_d15_nonmatching_targets_are_not_applicable(
    request: pytest.FixtureRequest,
    as_of: datetime,
    target_name: str,
):
    target = request.getfixturevalue(target_name)
    artifact = build_d15(target, run_id="run_demo_001", as_of=as_of)

    assert artifact.coverage_status is CoverageStatus.NOT_APPLICABLE
    assert artifact.data == {
        "convertible_mapping": {},
        "linkage_snapshot": {},
        "arbitrage_context": {},
    }
    assert artifact.state.missing_reasons == [
        "convertible linkage semantics are not established for this target in P1"
    ]
