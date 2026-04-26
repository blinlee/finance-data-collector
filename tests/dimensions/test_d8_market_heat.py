from __future__ import annotations

from datetime import datetime

import pytest

from finance_data_collector.dimensions.d8_market_heat import D8_PUBLIC_ADAPTER, build_d8, build_d8_from_public
from finance_data_collector.enums import CoverageStatus
from finance_data_collector.models.identity import TargetContext
from finance_data_collector.providers.base import ActivationPolicy, ProviderRole, ProvenanceClass


def test_d8_public_adapter_stub_is_explicit(fake_index_target: TargetContext, as_of: datetime):
    artifact = build_d8_from_public(
        fake_index_target,
        run_id="run_demo_001",
        as_of=as_of,
        heat_snapshot={"turnover_ratio": 0.03},
        breadth_snapshot={"advancers": 2800},
    )

    assert D8_PUBLIC_ADAPTER.provider_id == "akshare"
    assert D8_PUBLIC_ADAPTER.dimension_id == artifact.metadata.dimension_id
    assert artifact.sources[0].provider_id == D8_PUBLIC_ADAPTER.provider_id
    assert artifact.sources[0].role is ProviderRole.PRIMARY
    assert artifact.sources[0].activation_policy is ActivationPolicy.DEFAULT_ENABLED
    assert artifact.sources[0].provenance is ProvenanceClass.PUBLIC_API


def test_d8_retains_heat_blocks_and_derived_metrics(
    fake_index_target: TargetContext,
    as_of: datetime,
):
    artifact = build_d8(
        fake_index_target,
        run_id="run_demo_001",
        as_of=as_of,
        heat_snapshot={"turnover_ratio": 0.03, "limit_up_count": 82},
        breadth_snapshot={"advancers": 2800, "decliners": 1700},
        sentiment_proxies={"margin_balance_change": 1200000000},
        derived_metrics={"advance_decline_ratio": 1.65},
    )

    assert artifact.coverage_status is CoverageStatus.AVAILABLE
    assert artifact.data["heat_snapshot"]["limit_up_count"] == 82
    assert artifact.data["breadth_snapshot"]["decliners"] == 1700
    assert artifact.data["sentiment_proxies"]["margin_balance_change"] == 1200000000
    assert artifact.derived_metrics == {"advance_decline_ratio": 1.65}


def test_d8_malformed_payload_degrades_to_honest_source_gap(
    fake_a_share_equity: TargetContext,
    as_of: datetime,
):
    artifact = build_d8(
        fake_a_share_equity,
        run_id="run_demo_001",
        as_of=as_of,
        heat_snapshot="bad-shape",
        breadth_snapshot=[1, 2, 3],
        sentiment_proxies="bad-shape",
    )

    assert artifact.coverage_status is CoverageStatus.SOURCE_GAP
    assert artifact.state.missing_reasons == ["public market heat route did not return usable data"]
    assert artifact.data == {
        "heat_snapshot": {},
        "breadth_snapshot": {},
        "sentiment_proxies": {},
    }


@pytest.mark.parametrize(
    "payload",
    [
        {"heat_snapshot": {"note": "temporarily unavailable"}},
        {"heat_snapshot": {"status": "temporarily unavailable"}},
    ],
)
def test_d8_note_or_status_only_payloads_do_not_report_available(
    fake_index_target: TargetContext,
    as_of: datetime,
    payload: dict[str, object],
):
    artifact = build_d8(fake_index_target, run_id="run_demo_001", as_of=as_of, **payload)

    assert artifact.coverage_status is CoverageStatus.SOURCE_GAP
    assert artifact.state.missing_reasons == ["public market heat route did not return usable data"]
    assert artifact.data == {
        "heat_snapshot": {},
        "breadth_snapshot": {},
        "sentiment_proxies": {},
    }


def test_d8_representative_literals_degrade_to_honest_source_gap(
    fake_index_target: TargetContext,
    as_of: datetime,
):
    artifact = build_d8(
        fake_index_target,
        run_id="run_demo_001",
        as_of=as_of,
        heat_snapshot={"turnover_ratio": "Representative turnover"},
        breadth_snapshot={"advancers": "sample/demo breadth"},
        sentiment_proxies={"margin_balance_change": "demo placeholder sentiment"},
    )

    assert artifact.coverage_status is CoverageStatus.SOURCE_GAP
    assert artifact.state.missing_reasons == ["public market heat route did not return usable data"]
    assert artifact.data == {
        "heat_snapshot": {},
        "breadth_snapshot": {},
        "sentiment_proxies": {},
    }
