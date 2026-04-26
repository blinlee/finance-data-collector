from __future__ import annotations

from datetime import datetime
import json

import pytest

from finance_data_collector.dimensions.base import DigestSourceBreakdown
from finance_data_collector.dimensions.d10_research_digest import build_d10
from finance_data_collector.enums import CoverageStatus
from finance_data_collector.models.identity import TargetContext


def test_d10_index_target_is_not_applicable(fake_index_target: TargetContext, as_of: datetime, tmp_path):
    digest_path, sidecar = build_d10(
        fake_index_target,
        run_id="run_demo_001",
        output_dir=tmp_path,
        as_of=as_of,
    )

    assert digest_path.name == "D10_research_digest.md"
    assert sidecar.coverage_status is CoverageStatus.NOT_APPLICABLE
    assert sidecar.missing_reasons == ["research/rating digest is not a P1 artifact for this target class"]
    assert sidecar.entries == []

    sidecar_path = tmp_path / sidecar.metadata.path
    assert sidecar_path == tmp_path / "dimensions" / "D10_research_index.json"
    assert sidecar_path.exists()
    sidecar_payload = json.loads(sidecar_path.read_text(encoding="utf-8"))
    assert sidecar_payload["coverage_status"] == CoverageStatus.NOT_APPLICABLE.value


def test_d10_outputs_available_digest_with_retained_reports(
    fake_a_share_equity: TargetContext,
    as_of: datetime,
    tmp_path,
):
    digest_path, sidecar = build_d10(
        fake_a_share_equity,
        run_id="run_demo_001",
        output_dir=tmp_path,
        as_of=as_of,
        entries=[
            {
                "report_id": "rpt-001",
                "date": "2026-04-19",
                "title": "Moutai channel checks support premium resilience",
                "source": "cicc_research",
                "institution": "CICC",
                "rating": "Outperform",
                "rating_action": "maintained",
                "summary": "Analysts retained the positive view after distributor checks.",
                "evidence_refs": ["reports/moutai/cicc-2026-04-19.pdf"],
                "derived_metrics": {"importance": 0.91},
            },
            {
                "report_id": "rpt-002",
                "date": "2026-04-18",
                "title": "Kweichow Moutai earnings visibility still strong",
                "source": "citi_research",
                "institution": "Citi",
                "rating": "Buy",
                "rating_action": "retained",
                "summary": "The retained report highlights stable sell-through and pricing discipline.",
                "evidence_refs": ["reports/moutai/citi-2026-04-18.pdf"],
                "derived_metrics": {"importance": 0.76},
            },
        ],
        derived_metrics={"coverage_window_days": 7},
    )

    assert digest_path.name == "D10_research_digest.md"
    assert sidecar.coverage_status is CoverageStatus.AVAILABLE
    assert sidecar.derived_metrics["report_count"] == 2
    assert sidecar.derived_metrics["coverage_window_days"] == 7
    assert [entry.entry_id for entry in sidecar.entries] == ["rpt-001", "rpt-002"]
    assert sidecar.entries[0].institution == "CICC"
    assert sidecar.entries[1].rating_action == "retained"
    assert sidecar.entries[1].evidence_refs == ["reports/moutai/citi-2026-04-18.pdf"]

    sidecar_path = tmp_path / sidecar.metadata.path
    sidecar_payload = json.loads(sidecar_path.read_text(encoding="utf-8"))
    assert sidecar_payload["coverage_status"] == CoverageStatus.AVAILABLE.value
    assert sidecar_payload["derived_metrics"]["report_count"] == 2
    assert sidecar_payload["entries"][1]["rating_action"] == "retained"
    assert sidecar_payload["entries"][1]["evidence_refs"] == ["reports/moutai/citi-2026-04-18.pdf"]

    digest_text = digest_path.read_text(encoding="utf-8")
    assert "Retained 2 research/rating item(s) with evidence refs for drill-down." in digest_text
    assert "## Retained reports" in digest_text
    assert "Moutai channel checks support premium resilience" in digest_text
    assert "Rating action: retained" in digest_text
    assert "Evidence refs: reports/moutai/citi-2026-04-18.pdf" in digest_text



def test_d10_source_gap_keeps_attempted_provider_trace(
    fake_hk_equity: TargetContext,
    as_of: datetime,
    tmp_path,
):
    _, sidecar = build_d10(
        fake_hk_equity,
        run_id="run_demo_001",
        output_dir=tmp_path,
        as_of=as_of,
        entries=[],
        attempted_providers=["wind_public_backup"],
    )

    assert sidecar.coverage_status is CoverageStatus.SOURCE_GAP
    assert [source.provider_id for source in sidecar.sources] == ["wind_public_backup"]

    sidecar_path = tmp_path / sidecar.metadata.path
    sidecar_payload = json.loads(sidecar_path.read_text(encoding="utf-8"))
    assert [source["provider_id"] for source in sidecar_payload["sources"]] == ["wind_public_backup"]


def test_digest_source_breakdown_rejects_negative_counts() -> None:
    with pytest.raises(ValueError, match="non-negative"):
        DigestSourceBreakdown(
            source="jin10_flash",
            type="macro_news",
            item_count=-1,
            effective_item_count=0,
        )

    with pytest.raises(ValueError, match="non-negative"):
        DigestSourceBreakdown(
            source="jin10_flash",
            type="macro_news",
            item_count=0,
            effective_item_count=-1,
        )
