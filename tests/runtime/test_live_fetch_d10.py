from __future__ import annotations

from datetime import datetime, timezone

import pandas as pd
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
    class StubAkshare:
        @staticmethod
        def stock_research_report_em(symbol: str) -> pd.DataFrame:
            assert symbol == "600519"
            return pd.DataFrame(
                [
                    {
                        "报告名称": "维持买入评级：主动调整释放压力，2026年改善趋势明确",
                        "东财评级": "买入",
                        "机构": "开源证券",
                        "近一月个股研报数": 12,
                        "2025-盈利预测-收益": None,
                        "2025-盈利预测-市盈率": None,
                        "2026-盈利预测-收益": 68.02,
                        "2026-盈利预测-市盈率": 21.5,
                        "2027-盈利预测-收益": 71.6,
                        "2027-盈利预测-市盈率": 20.4,
                        "行业": "白酒Ⅱ",
                        "日期": datetime(2026, 4, 21, 9, 30, tzinfo=timezone.utc),
                        "报告PDF链接": "https://pdf.dfcfw.com/pdf/H3_AP202604211821393446_1.pdf",
                    },
                    {
                        "报告名称": "首次覆盖：改革破局后的稳增长路径",
                        "东财评级": "增持",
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
                    },
                ]
            )

    monkeypatch.setattr(live_fetch, "_akshare_module", lambda: StubAkshare)

    entries = live_fetch._fetch_a_share_research_digest_entries(fake_a_share_equity)

    assert len(entries) == 2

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
    assert first["derived_metrics"]["forecast_2026_profit"] == 68.02
    assert first["derived_metrics"]["forecast_2026_pe"] == 21.5
    assert first["derived_metrics"]["importance"] == 12
    assert "近一月个股研报数=12" in first["summary"]

    second = entries[1]
    assert second["report_id"].startswith("em-report-")
    assert second["rating_action"] == "initiate"
