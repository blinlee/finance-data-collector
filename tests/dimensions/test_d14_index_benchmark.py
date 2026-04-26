from __future__ import annotations

from datetime import datetime

import pytest

from finance_data_collector.dimensions.d14_index_benchmark import D14_PUBLIC_ADAPTER, build_d14, build_d14_from_public
from finance_data_collector.enums import CoverageStatus
from finance_data_collector.models.identity import TargetContext


def test_d14_public_adapter_stub_is_explicit(fake_a_share_equity: TargetContext, as_of: datetime):
    artifact = build_d14_from_public(
        fake_a_share_equity,
        run_id="run_demo_001",
        as_of=as_of,
        benchmark_snapshot={"benchmark_symbol": "SH000300"},
    )

    assert D14_PUBLIC_ADAPTER.provider_id == "akshare"
    assert D14_PUBLIC_ADAPTER.dimension_id == artifact.metadata.dimension_id
    assert artifact.sources[0].provider_id == D14_PUBLIC_ADAPTER.provider_id


def test_d14_keeps_internal_benchmark_and_breadth_blocks(fake_index_target: TargetContext, as_of: datetime):
    artifact = build_d14(
        fake_index_target,
        run_id="run_demo_001",
        as_of=as_of,
        benchmark_snapshot={"benchmark_symbol": "SH000300", "relative_return_20d": 0.02},
        breadth_snapshot={"advancers": 2800, "decliners": 1700},
    )

    assert artifact.coverage_status is CoverageStatus.AVAILABLE
    assert artifact.data["target_market"] == "cn_a"
    assert artifact.data["benchmark_snapshot"]["benchmark_symbol"] == "SH000300"
    assert artifact.data["breadth_snapshot"]["advancers"] == 2800


@pytest.mark.parametrize(
    "payload",
    [
        {"benchmark_snapshot": {"note": "temporarily unavailable"}},
        {"benchmark_snapshot": {"status": "temporarily unavailable"}},
    ],
)
def test_d14_note_or_status_only_payloads_do_not_report_available(
    fake_index_target: TargetContext,
    as_of: datetime,
    payload: dict[str, object],
):
    artifact = build_d14(fake_index_target, run_id="run_demo_001", as_of=as_of, **payload)

    assert artifact.coverage_status is CoverageStatus.SOURCE_GAP
    assert artifact.state.missing_reasons == ["public internal benchmark route did not return usable data"]
    assert artifact.data == {
        "target_market": "cn_a",
        "benchmark_snapshot": {},
        "breadth_snapshot": {},
        "relative_strength": {},
    }


def test_d14_representative_literals_degrade_to_honest_source_gap(
    fake_index_target: TargetContext,
    as_of: datetime,
):
    artifact = build_d14(
        fake_index_target,
        run_id="run_demo_001",
        as_of=as_of,
        benchmark_snapshot={"benchmark_symbol": "Representative benchmark"},
        breadth_snapshot={"advancers": "sample/demo breadth"},
        relative_strength={"vs_benchmark_20d": "demo placeholder strength"},
    )

    assert artifact.coverage_status is CoverageStatus.SOURCE_GAP
    assert artifact.state.missing_reasons == ["public internal benchmark route did not return usable data"]
    assert artifact.data == {
        "target_market": "cn_a",
        "benchmark_snapshot": {},
        "breadth_snapshot": {},
        "relative_strength": {},
    }
