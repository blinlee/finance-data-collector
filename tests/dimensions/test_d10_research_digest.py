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


def test_d10_outputs_available_digest_with_frozen_research_meta(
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
                "source": "Eastmoney Data Center / 个股研报",
                "institution": "CICC",
                "rating": "Outperform",
                "rating_action": "maintain",
                "summary": "Analysts retained the positive view after distributor checks.",
                "evidence_refs": ["reports/moutai/cicc-2026-04-19.pdf"],
                "target_price": 1920.0,
                "eps_fy1": 74.2,
                "eps_fy2": 81.5,
                "forecast_revision_direction": "up",
                "derived_metrics": {"importance": 0.91},
            },
            {
                "report_id": "rpt-002",
                "date": "2026-04-18",
                "title": "Kweichow Moutai earnings visibility still strong",
                "source": "Eastmoney Data Center / 个股研报",
                "institution": "Citi",
                "rating": "Buy",
                "rating_action": "retained",
                "summary": "The retained report highlights stable sell-through and pricing discipline.",
                "evidence_refs": ["reports/moutai/citi-2026-04-18.pdf"],
                "eps_fy1": 72.3,
                "eps_fy2": 79.8,
                "forecast_revision_direction": "flat",
                "derived_metrics": {"importance": 0.76},
            },
        ],
        source_breakdown=[
            {
                "source": "Eastmoney Data Center / 个股研报",
                "type": "research_report",
                "item_count": 2,
                "effective_item_count": 2,
            }
        ],
        top_topics=[
            {
                "topic": "渠道动销",
                "topic_scope": "target_linked",
                "stance": "bullish",
                "mention_count": 2,
            }
        ],
        linked_d9_event_ids=[],
        coverage_window={"start": "2026-04-18", "end": "2026-04-19"},
        derived_metrics={"report_count": 2},
        attempted_providers=["akshare"],
        uncertainty_flags=["linked_d9_event_ids_unavailable"],
    )

    assert digest_path.name == "D10_research_digest.md"
    assert sidecar.coverage_status is CoverageStatus.AVAILABLE
    assert sidecar.derived_metrics["report_count"] == 2
    assert sidecar.coverage_window == {"start": "2026-04-18", "end": "2026-04-19"}
    assert [entry.entry_id for entry in sidecar.entries] == ["rpt-001", "rpt-002"]
    assert sidecar.entries[0].institution == "CICC"
    assert sidecar.entries[0].target_price == 1920.0
    assert sidecar.entries[0].eps_fy1 == 74.2
    assert sidecar.entries[0].eps_fy2 == 81.5
    assert sidecar.entries[0].forecast_revision_direction == "up"
    assert sidecar.entries[1].rating_action == "retained"
    assert sidecar.source_breakdown[0].item_count == 2
    assert sidecar.top_topics[0].topic == "渠道动销"
    assert sidecar.uncertainty_flags == ["linked_d9_event_ids_unavailable"]
    assert sidecar.fallback_used is False
    assert sidecar.provider_governance["akshare"]["activation_policy"] == "default_enabled"

    sidecar_path = tmp_path / sidecar.metadata.path
    sidecar_payload = json.loads(sidecar_path.read_text(encoding="utf-8"))
    assert sidecar_payload["coverage_status"] == CoverageStatus.AVAILABLE.value
    assert sidecar_payload["coverage_window"] == {"start": "2026-04-18", "end": "2026-04-19"}
    assert sidecar_payload["source_breakdown"] == [
        {
            "source": "Eastmoney Data Center / 个股研报",
            "type": "research_report",
            "item_count": 2,
            "effective_item_count": 2,
        }
    ]
    assert sidecar_payload["entries"][0]["target_price"] == 1920.0
    assert sidecar_payload["entries"][0]["eps_fy1"] == 74.2
    assert sidecar_payload["entries"][0]["eps_fy2"] == 81.5
    assert sidecar_payload["entries"][0]["forecast_revision_direction"] == "up"
    assert sidecar_payload["entries"][0]["derived_metrics"] == {"importance": 0.91}
    assert sidecar_payload["fallback_used"] is False
    assert sidecar_payload["provider_governance"]["akshare"]["provenance"] == "public_api"

    digest_text = digest_path.read_text(encoding="utf-8")
    assert "Retained 2 research/rating item(s) with evidence refs for drill-down." in digest_text
    assert "## Coverage window" in digest_text
    assert "2026-04-18 → 2026-04-19" in digest_text
    assert "## Source breakdown" in digest_text
    assert "## Retained reports" in digest_text
    assert "Target price: 1920.0" in digest_text
    assert "Forecast revision: up" in digest_text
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
    assert sidecar.fallback_used is False
    assert sidecar.provider_governance["wind_public_backup"]["notes"] == "provider is intentionally retained without formal registry metadata"

    sidecar_path = tmp_path / sidecar.metadata.path
    sidecar_payload = json.loads(sidecar_path.read_text(encoding="utf-8"))
    assert [source["provider_id"] for source in sidecar_payload["sources"]] == ["wind_public_backup"]
    assert sidecar_payload["provider_governance"]["wind_public_backup"]["provenance"] is None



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


def test_d10_build_dedupes_duplicate_md_anchors(
    fake_a_share_equity: TargetContext,
    as_of: datetime,
    tmp_path,
):
    _, sidecar = build_d10(
        fake_a_share_equity,
        run_id="run_demo_001",
        output_dir=tmp_path,
        as_of=as_of,
        entries=[
            {
                "report_id": "duplicate-report",
                "date": "2026-04-19",
                "title": "First duplicate report",
                "source": "Eastmoney Data Center / 个股研报",
                "institution": "CICC",
                "rating": "Outperform",
            },
            {
                "report_id": "duplicate-report",
                "date": "2026-04-18",
                "title": "Second duplicate report",
                "source": "Eastmoney Data Center / 个股研报",
                "institution": "Citi",
                "rating": "Buy",
            },
        ],
    )

    assert [entry.md_anchor for entry in sidecar.entries] == ["#duplicate-report", "#duplicate-report-2"]
