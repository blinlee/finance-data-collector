from __future__ import annotations

from datetime import datetime

import pytest

from finance_data_collector.dimensions.d5_industry_board_concept import D5_PUBLIC_ADAPTER, build_d5, build_d5_from_public
from finance_data_collector.enums import CoverageStatus
from finance_data_collector.models.identity import TargetContext
from finance_data_collector.providers.base import ActivationPolicy, ProviderRole, ProvenanceClass


def test_d5_public_adapter_stub_is_explicit(fake_a_share_equity: TargetContext, as_of: datetime):
    artifact = build_d5_from_public(
        fake_a_share_equity,
        run_id="run_demo_001",
        as_of=as_of,
        context={"industry": {"level_2": "Liquor"}},
    )

    assert D5_PUBLIC_ADAPTER.provider_id == "akshare"
    assert D5_PUBLIC_ADAPTER.dimension_id == artifact.metadata.dimension_id
    assert artifact.sources[0].provider_id == D5_PUBLIC_ADAPTER.provider_id
    assert artifact.sources[0].role is ProviderRole.PRIMARY
    assert artifact.sources[0].activation_policy is ActivationPolicy.DEFAULT_ENABLED
    assert artifact.sources[0].provenance is ProvenanceClass.PUBLIC_API


def test_d5_builder_retains_context_blocks_and_peer_metrics(
    fake_a_share_equity: TargetContext,
    as_of: datetime,
):
    artifact = build_d5(
        fake_a_share_equity,
        run_id="run_demo_001",
        as_of=as_of,
        context={
            "industry": {"level_1": "Food & Beverage", "level_2": "Liquor"},
            "board": {"name": "SSE Main Board"},
            "concepts": ["Consumer upgrade", "Northbound favorites"],
            "peers": [
                {"symbol": "SZ000858", "display_name": "Wuliangye"},
                {"symbol": "SH600809", "display_name": "Shanxi Fenjiu"},
            ],
        },
        derived_metrics={"peer_count": 2},
    )

    assert artifact.metadata.dimension_id == "D5"
    assert artifact.coverage_status is CoverageStatus.AVAILABLE
    assert artifact.data["industry"]["level_2"] == "Liquor"
    assert artifact.data["concepts"][0] == "Consumer upgrade"
    assert artifact.derived_metrics["peer_count"] == 2


def test_d5_noncanonical_payload_does_not_report_available(
    fake_a_share_equity: TargetContext,
    as_of: datetime,
):
    artifact = build_d5(
        fake_a_share_equity,
        run_id="run_demo_001",
        as_of=as_of,
        context={"unrelated": "value"},
    )

    assert artifact.coverage_status is CoverageStatus.SOURCE_GAP
    assert artifact.state.missing_reasons == ["public industry/context route did not return usable data"]
    assert artifact.data == {
        "industry": {},
        "board": {},
        "concepts": [],
        "peers": [],
    }


@pytest.mark.parametrize(
    "context",
    [
        {"industry": "Liquor"},
        {"concepts": "AI"},
        {"peers": {"symbol": "SZ000858"}},
        {"concepts": [1, True, None]},
        {"peers": [{}]},
    ],
)
def test_d5_malformed_payload_types_do_not_report_available(
    fake_a_share_equity: TargetContext,
    as_of: datetime,
    context: dict[str, object],
):
    artifact = build_d5(
        fake_a_share_equity,
        run_id="run_demo_001",
        as_of=as_of,
        context=context,
    )

    assert artifact.coverage_status is CoverageStatus.SOURCE_GAP
    assert artifact.state.missing_reasons == ["public industry/context route did not return usable data"]
    assert artifact.data == {
        "industry": {},
        "board": {},
        "concepts": [],
        "peers": [],
    }


@pytest.mark.parametrize("builder_kwargs", [{"derived_metrics": "bad-shape"}, {"derived_metrics": [1, 2, 3]}])
def test_d5_malformed_derived_metrics_are_normalized_without_crashing(
    fake_a_share_equity: TargetContext,
    as_of: datetime,
    builder_kwargs: dict[str, object],
):
    artifact = build_d5(
        fake_a_share_equity,
        run_id="run_demo_001",
        as_of=as_of,
        context={"industry": {"level_2": "Liquor"}},
        **builder_kwargs,
    )

    assert artifact.coverage_status is CoverageStatus.AVAILABLE
    assert artifact.derived_metrics == {}


def test_d5_representative_literals_degrade_to_honest_source_gap(
    fake_a_share_equity: TargetContext,
    as_of: datetime,
):
    artifact = build_d5(
        fake_a_share_equity,
        run_id="run_demo_001",
        as_of=as_of,
        context={
            "industry": {"level_2": "Representative industry"},
            "board": {"name": "demo placeholder board"},
            "concepts": ["sample/demo concept"],
            "peers": [{"display_name": "Representative peer"}],
        },
    )

    assert artifact.coverage_status is CoverageStatus.SOURCE_GAP
    assert artifact.state.missing_reasons == ["public industry/context route did not return usable data"]
    assert artifact.data == {
        "industry": {},
        "board": {},
        "concepts": [],
        "peers": [],
    }


def test_d5_keeps_real_context_but_prunes_representative_literals(
    fake_a_share_equity: TargetContext,
    as_of: datetime,
):
    artifact = build_d5(
        fake_a_share_equity,
        run_id="run_demo_001",
        as_of=as_of,
        context={
            "industry": {"level_2": "Liquor", "note": "Representative note"},
            "concepts": ["Consumer upgrade", "sample/demo concept"],
            "peers": [
                {"symbol": "SZ000858", "display_name": "Wuliangye"},
                {"display_name": "Representative peer"},
            ],
        },
    )

    assert artifact.coverage_status is CoverageStatus.AVAILABLE
    assert artifact.data == {
        "industry": {"level_2": "Liquor"},
        "board": {},
        "concepts": ["Consumer upgrade"],
        "peers": [{"symbol": "SZ000858", "display_name": "Wuliangye"}],
    }
