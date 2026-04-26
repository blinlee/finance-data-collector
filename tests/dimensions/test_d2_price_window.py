from __future__ import annotations

from datetime import datetime

from finance_data_collector.dimensions.d2_price_window import D2_PUBLIC_ADAPTER, build_d2, build_d2_from_public
from finance_data_collector.enums import CoverageStatus
from finance_data_collector.models.identity import TargetContext


def test_d2_public_adapter_stub_is_explicit(fake_a_share_equity: TargetContext, as_of: datetime):
    artifact = build_d2_from_public(
        fake_a_share_equity,
        run_id="run_demo_001",
        as_of=as_of,
        recent_bars=[{"date": "2026-04-18", "close": 1668.0}],
    )

    assert D2_PUBLIC_ADAPTER.provider_id == "akshare"
    assert D2_PUBLIC_ADAPTER.dimension_id == artifact.metadata.dimension_id
    assert artifact.sources[0].provider_id == D2_PUBLIC_ADAPTER.provider_id


def test_d2_builder_keeps_window_shape_and_derived_metrics_reserve(
    fake_a_share_equity: TargetContext,
    as_of: datetime,
):
    artifact = build_d2(
        fake_a_share_equity,
        run_id="run_demo_001",
        as_of=as_of,
        recent_bars=[
            {"date": "2026-04-17", "close": 1660.0, "volume": 1000},
            {"date": "2026-04-18", "close": 1668.0, "volume": 1200},
        ],
        derived_metrics={"pct_change_2d": 0.48, "average_volume_2d": 1100},
    )

    assert artifact.metadata.dimension_id == "D2"
    assert artifact.coverage_status is CoverageStatus.AVAILABLE
    assert artifact.data["recent_window"]["bars"][1]["close"] == 1668.0
    assert artifact.data["history_window"]["bars"] == []
    assert artifact.derived_metrics["pct_change_2d"] == 0.48
    assert artifact.sources[0].provider_id == "akshare"


def test_d2_malformed_public_payloads_degrade_to_honest_source_gap(
    fake_a_share_equity: TargetContext,
    as_of: datetime,
):
    artifact = build_d2(
        fake_a_share_equity,
        run_id="run_demo_001",
        as_of=as_of,
        recent_bars="bad-shape",
        history_bars={"date": "2026-04-18"},
    )

    assert artifact.coverage_status is CoverageStatus.SOURCE_GAP
    assert artifact.state.missing_reasons == ["public price window route did not return usable data"]
    assert artifact.data == {
        "recent_window": {"bars": []},
        "history_window": {"bars": []},
    }


def test_d2_malformed_derived_metrics_are_normalized_without_crashing(
    fake_a_share_equity: TargetContext,
    as_of: datetime,
):
    artifact = build_d2(
        fake_a_share_equity,
        run_id="run_demo_001",
        as_of=as_of,
        recent_bars=[{}],
        derived_metrics="bad-shape",
    )

    assert artifact.coverage_status is CoverageStatus.SOURCE_GAP
    assert artifact.derived_metrics == {}


def test_d2_semantically_empty_bar_entries_do_not_report_available(
    fake_a_share_equity: TargetContext,
    as_of: datetime,
):
    artifact = build_d2(
        fake_a_share_equity,
        run_id="run_demo_001",
        as_of=as_of,
        recent_bars=[{}],
    )

    assert artifact.coverage_status is CoverageStatus.SOURCE_GAP
    assert artifact.state.missing_reasons == ["public price window route did not return usable data"]
    assert artifact.data == {
        "recent_window": {"bars": []},
        "history_window": {"bars": []},
    }


def test_d2_representative_literals_degrade_to_honest_source_gap(
    fake_a_share_equity: TargetContext,
    as_of: datetime,
):
    artifact = build_d2(
        fake_a_share_equity,
        run_id="run_demo_001",
        as_of=as_of,
        recent_bars=[
            {
                "date": "2026-04-18",
                "close": "Representative close",
                "volume": "demo placeholder volume",
            }
        ],
        history_bars=[
            {
                "date": "2026-03-18",
                "close": "sample/demo close",
            }
        ],
    )

    assert artifact.coverage_status is CoverageStatus.SOURCE_GAP
    assert artifact.state.missing_reasons == ["public price window route did not return usable data"]
    assert artifact.data == {
        "recent_window": {"bars": []},
        "history_window": {"bars": []},
    }


def test_d2_placeholder_variants_degrade_to_honest_source_gap(
    fake_a_share_equity: TargetContext,
    as_of: datetime,
):
    artifact = build_d2(
        fake_a_share_equity,
        run_id="run_demo_001",
        as_of=as_of,
        recent_bars=[{"date": "2026-04-18", "close": "sample / demo close"}],
        history_bars=[{"date": "2026-03-18", "close": "仅供演示"}],
    )

    assert artifact.coverage_status is CoverageStatus.SOURCE_GAP
    assert artifact.state.missing_reasons == ["public price window route did not return usable data"]
    assert artifact.data == {
        "recent_window": {"bars": []},
        "history_window": {"bars": []},
    }
