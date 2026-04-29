from __future__ import annotations

import pytest

from finance_data_collector.enums import AssetType, Market
from finance_data_collector.models.identity import TargetContext
from finance_data_collector.runtime import live_fetch


@pytest.fixture
def fake_a_share_equity() -> TargetContext:
    return TargetContext(
        canonical_id="equity.cn_a.600519",
        symbol="SH600519",
        display_name="Kweichow Moutai",
        asset_type=AssetType.EQUITY,
        market=Market.CN_A,
        exchange="SH",
        currency="CNY",
        timezone="Asia/Shanghai",
    )


def test_fetch_a_share_research_digest_entries_maps_real_runtime_fields(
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

    monkeypatch.setattr(live_fetch, "_fetch_eastmoney_research_report_page", stub_report_page)

    entries = live_fetch._fetch_a_share_research_digest_entries(fake_a_share_equity)

    assert len(entries) == 3

    first = entries[0]
    assert first["report_id"] == "H3_AP202604211821393446_1"
    assert first["date"] == "2026-04-21"
    assert first["institution"] == "开源证券"
    assert first["rating"] == "买入"
    assert first["rating_action"] == "maintain"
    assert first["title"] == "维持买入评级：主动调整释放压力，2026年改善趋势明确"
    assert first["source"] == "Eastmoney Data Center / 个股研报"
    assert first["provider_id"] == "akshare"
    assert first["evidence_refs"] == ["https://pdf.dfcfw.com/pdf/H3_AP202604211821393446_1.pdf"]
    assert first["target_price"] == 1920.0
    assert first["eps_fy1"] == 68.02
    assert first["eps_fy2"] == 71.6
    assert first["forecast_revision_direction"] == "up"
    assert first["derived_metrics"]["importance"] == 12
    assert set(first["derived_metrics"].keys()) == {"importance"}
    assert "近一月个股研报数=12" in first["summary"]

    second = entries[1]
    assert second["report_id"] == "H3_AP202604151111111111_1"
    assert second["forecast_revision_direction"] is None

    third = entries[2]
    assert third["report_id"] == "H3_AP202604191234567890_1"
    assert third["rating_action"] == "initiate"


def test_fetch_a_share_d10_runtime_payload_adds_coverage_window_and_digest_meta(
    monkeypatch: pytest.MonkeyPatch,
    fake_a_share_equity: TargetContext,
) -> None:
    entries = [
        {
            "report_id": "rpt-001",
            "date": "2026-04-21",
            "institution": "开源证券",
            "rating": "买入",
            "rating_action": "maintain",
            "title": "维持买入评级：主动调整释放压力，2026年改善趋势明确",
            "source": "Eastmoney Data Center / 个股研报",
            "summary": "最新报告仍强调渠道改善趋势。",
            "eps_fy1": 68.02,
            "eps_fy2": 71.6,
            "forecast_revision_direction": "up",
            "provider_id": "akshare",
        },
        {
            "report_id": "rpt-002",
            "date": "2026-04-18",
            "institution": "国信证券",
            "rating": "增持",
            "rating_action": "initiate",
            "title": "首次覆盖：改革破局后的稳增长路径",
            "source": "Eastmoney Data Center / 个股研报",
            "summary": "首次覆盖聚焦利润弹性。",
            "eps_fy1": 67.6,
            "eps_fy2": 72.15,
            "provider_id": "akshare",
        },
    ]

    monkeypatch.setattr(live_fetch, "_fetch_a_share_research_digest_entries", lambda _target_context: entries)

    payload = live_fetch.fetch_a_share_d10_runtime_payload(fake_a_share_equity)

    assert payload.coverage_window == {"start": "2026-04-18", "end": "2026-04-21"}
    assert payload.source_breakdown == [
        {
            "source": "Eastmoney Data Center / 个股研报",
            "type": "research_report",
            "item_count": 2,
            "effective_item_count": 2,
        }
    ]
    assert payload.top_topics == [
        {
            "topic": "买入评级",
            "topic_scope": "target_linked",
            "stance": "bullish",
            "mention_count": 1,
        },
        {
            "topic": "首次覆盖",
            "topic_scope": "target_linked",
            "stance": "neutral_or_mixed",
            "mention_count": 1,
        },
    ]
    assert payload.linked_d9_event_ids == []
    assert payload.uncertainty_flags == ["linked_d9_event_ids_unavailable"]


def test_fetch_a_share_research_digest_entries_keeps_rolled_forward_forecast_years(
    monkeypatch: pytest.MonkeyPatch,
    fake_a_share_equity: TargetContext,
) -> None:
    monkeypatch.setattr(
        live_fetch,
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

    entries = live_fetch._fetch_a_share_research_digest_entries(fake_a_share_equity)

    assert len(entries) == 1
    assert entries[0]["eps_fy1"] == 68.02
    assert entries[0]["eps_fy1_year"] == "2027"
    assert entries[0]["eps_fy2"] == 71.6
    assert entries[0]["eps_fy2_year"] == "2028"
    assert "2029收益=74.8" in (entries[0]["summary"] or "")


def test_forecast_revision_direction_uses_overlapping_fiscal_years_only() -> None:
    assert (
        live_fetch._forecast_revision_direction(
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
        live_fetch._forecast_revision_direction(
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


def test_fetch_a_share_d10_runtime_payload_uses_generic_d9_link_uncertainty(
    monkeypatch: pytest.MonkeyPatch,
    fake_a_share_equity: TargetContext,
) -> None:
    monkeypatch.setattr(
        live_fetch,
        "_fetch_a_share_research_digest_entries",
        lambda _target_context: [
            {
                "report_id": "rpt-001",
                "date": "2026-04-21",
                "institution": "开源证券",
                "rating": "买入",
                "title": "维持买入评级",
                "source": "Eastmoney Data Center / 个股研报",
                "provider_id": "akshare",
            }
        ],
    )

    payload = live_fetch.fetch_a_share_d10_runtime_payload(fake_a_share_equity)

    assert payload.linked_d9_event_ids == []
    assert payload.uncertainty_flags == ["linked_d9_event_ids_unavailable"]
