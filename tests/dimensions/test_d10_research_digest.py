from __future__ import annotations

from datetime import datetime
import json

import pytest

from finance_data_collector.dimensions import d10_research_digest_runtime as runtime_surface
from finance_data_collector.dimensions.base import DigestSourceBreakdown
from finance_data_collector.dimensions.d10_research_digest import build_d10, fetch_a_share_d10_runtime_payload
from finance_data_collector.enums import CoverageStatus
from finance_data_collector.models.identity import TargetContext
from finance_data_collector.runtime import live_fetch as runtime_live_fetch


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


def test_d10_dimension_owned_runtime_entrypoint_preserves_fetch_contract(
    monkeypatch,
    fake_a_share_equity: TargetContext,
):
    runtime_live_fetch._ROUTE_FAILURE_MEMORY.clear()
    entries = [
        {
            "report_id": "rpt-001",
            "date": "2026-04-19",
            "institution": "CICC",
            "rating": "Buy",
            "rating_action": "maintain",
            "title": "Moutai 买入评级 continues after channel checks",
            "source": "Eastmoney Data Center / 个股研报",
            "summary": "Analysts retained the positive view after distributor checks.",
            "target_price": 1920.0,
            "eps_fy1": 74.2,
            "eps_fy2": 81.5,
            "forecast_revision_direction": "up",
            "derived_metrics": {"importance": 0.91},
            "provider_id": "akshare",
        }
    ]
    monkeypatch.setattr(runtime_surface, "_fetch_a_share_research_digest_entries", lambda _target_context: entries)

    payload = fetch_a_share_d10_runtime_payload(fake_a_share_equity)

    assert payload.entries == entries
    assert payload.coverage_window == {"start": "2026-04-19", "end": "2026-04-19"}
    assert payload.top_topics == [
        {
            "topic": "买入评级",
            "topic_scope": "target_linked",
            "stance": "bullish",
            "mention_count": 1,
        }
    ]
    assert payload.uncertainty_flags == ["linked_d9_event_ids_unavailable"]
    assert payload.source_providers == ["akshare"]
    assert [attempt.provider for attempt in payload.provider_attempts] == ["akshare"]
    runtime_live_fetch._ROUTE_FAILURE_MEMORY.clear()


def test_d10_runtime_surface_maps_real_runtime_fields(
    monkeypatch: pytest.MonkeyPatch,
    fake_a_share_equity: TargetContext,
) -> None:
    def stub_report_page(symbol: str, *, page_number: int, page_size: int = 100):
        assert symbol == "600519"
        assert page_size == 100
        assert page_number == 1
        return (
            [
                {
                    "报告名称": "维持买入评级：主动调整释放压力，2026年改善趋势明确",
                    "东财评级": "买入",
                    "前次东财评级": "买入",
                    "机构": "开源证券",
                    "目标价上限": 1920.0,
                    "近一月个股研报数": 12,
                    "2026-盈利预测-收益": 68.02,
                    "2026-盈利预测-市盈率": 21.5,
                    "2027-盈利预测-收益": 71.6,
                    "2027-盈利预测-市盈率": 20.4,
                    "行业": "白酒Ⅱ",
                    "日期": "2026-04-21 09:30:00",
                    "报告PDF链接": "https://pdf.dfcfw.com/pdf/H3_AP202604211821393446_1.pdf",
                    "ratingChangeRaw": 3,
                    "infoCode": "AP202604211821393446",
                },
                {
                    "报告名称": "维持买入评级：渠道价盘维持稳定",
                    "东财评级": "买入",
                    "前次东财评级": "买入",
                    "机构": "开源证券",
                    "目标价上限": 1880.0,
                    "近一月个股研报数": 11,
                    "2026-盈利预测-收益": 66.8,
                    "2026-盈利预测-市盈率": 21.9,
                    "2027-盈利预测-收益": 70.4,
                    "2027-盈利预测-市盈率": 20.7,
                    "行业": "白酒Ⅱ",
                    "日期": "2026-04-15",
                    "报告PDF链接": "https://pdf.dfcfw.com/pdf/H3_AP202604151111111111_1.pdf",
                    "ratingChangeRaw": 3,
                    "infoCode": "AP202604151111111111",
                },
                {
                    "报告名称": "首次覆盖：改革破局后的稳增长路径",
                    "东财评级": "增持",
                    "前次东财评级": "",
                    "机构": "国信证券",
                    "近一月个股研报数": 12,
                    "2025-盈利预测-收益": 65.2,
                    "2025-盈利预测-市盈率": 22.1,
                    "2026-盈利预测-收益": 67.6,
                    "2026-盈利预测-市盈率": 21.6,
                    "2027-盈利预测-收益": 72.15,
                    "2027-盈利预测-市盈率": 20.3,
                    "行业": "白酒Ⅱ",
                    "日期": "2026-04-19",
                    "报告PDF链接": None,
                    "ratingChangeRaw": 2,
                    "infoCode": "AP202604191234567890",
                },
            ],
            2026,
            1,
        )

    monkeypatch.setattr(runtime_surface, "_fetch_eastmoney_research_report_page", stub_report_page)

    entries = runtime_surface._fetch_a_share_research_digest_entries(fake_a_share_equity)

    assert len(entries) == 3
    assert entries[0]["report_id"] == "H3_AP202604211821393446_1"
    assert entries[0]["forecast_revision_direction"] == "up"
    assert entries[1]["forecast_revision_direction"] is None
    assert entries[2]["rating_action"] == "initiate"
    assert "近一月个股研报数=12" in entries[0]["summary"]


def test_d10_runtime_surface_keeps_rolled_forward_forecast_years(
    monkeypatch: pytest.MonkeyPatch,
    fake_a_share_equity: TargetContext,
) -> None:
    monkeypatch.setattr(
        runtime_surface,
        "_fetch_eastmoney_research_report_page",
        lambda symbol, *, page_number, page_size=100: (
            [
                {
                    "报告名称": "维持买入评级：滚动年份预测更新",
                    "东财评级": "买入",
                    "前次东财评级": "买入",
                    "机构": "开源证券",
                    "目标价上限": 1920.0,
                    "近一月个股研报数": 12,
                    "2027-盈利预测-收益": 68.02,
                    "2027-盈利预测-市盈率": 21.5,
                    "2028-盈利预测-收益": 71.6,
                    "2028-盈利预测-市盈率": 20.4,
                    "2029-盈利预测-收益": 74.8,
                    "2029-盈利预测-市盈率": 19.6,
                    "行业": "白酒Ⅱ",
                    "日期": "2026-04-21",
                    "报告PDF链接": "https://pdf.dfcfw.com/pdf/H3_AP202604211821393446_1.pdf",
                    "ratingChangeRaw": 3,
                    "infoCode": "AP202604211821393446",
                }
            ],
            2027,
            1,
        ),
    )

    entries = runtime_surface._fetch_a_share_research_digest_entries(fake_a_share_equity)

    assert entries[0]["eps_fy1"] == 68.02
    assert entries[0]["eps_fy1_year"] == "2027"
    assert entries[0]["eps_fy2"] == 71.6
    assert entries[0]["eps_fy2_year"] == "2028"
    assert "2029收益=74.8" in (entries[0]["summary"] or "")


def test_d10_forecast_revision_direction_uses_overlapping_fiscal_years_only() -> None:
    assert (
        runtime_surface._forecast_revision_direction(
            {
                "eps_fy1": 64.0,
                "eps_fy1_year": "2026",
                "eps_fy2": 70.0,
                "eps_fy2_year": "2027",
            },
            {
                "eps_fy1": 60.0,
                "eps_fy1_year": "2025",
                "eps_fy2": 66.0,
                "eps_fy2_year": "2026",
            },
        )
        == "down"
    )

    assert (
        runtime_surface._forecast_revision_direction(
            {
                "eps_fy1": 64.0,
                "eps_fy1_year": "2027",
                "eps_fy2": 70.0,
                "eps_fy2_year": "2028",
            },
            {
                "eps_fy1": 60.0,
                "eps_fy1_year": "2025",
                "eps_fy2": 66.0,
                "eps_fy2_year": "2026",
            },
        )
        is None
    )
