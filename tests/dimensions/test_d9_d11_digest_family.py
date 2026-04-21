from __future__ import annotations

from datetime import datetime, timezone
import json

import pytest

from finance_data_collector.dimensions.base import DigestSourceBreakdown
from finance_data_collector.dimensions.d9_news_digest import build_d9
from finance_data_collector.dimensions.d10_research_digest import build_d10
from finance_data_collector.dimensions.d11_sentiment_digest import (
    build_d11,
    derive_d11_runtime_payload_from_research_entries,
)
from finance_data_collector.enums import AssetType, CoverageStatus, Market
from finance_data_collector.models.identity import TargetContext
from finance_data_collector.providers.jin10 import clean_jin10_text


@pytest.fixture
def as_of() -> datetime:
    return datetime(2026, 4, 19, 9, 30, tzinfo=timezone.utc)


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


@pytest.fixture
def fake_hk_equity() -> TargetContext:
    return TargetContext(
        canonical_id="equity.hk.00700",
        symbol="00700.HK",
        display_name="Tencent Holdings",
        asset_type=AssetType.EQUITY,
        market=Market.HK,
        exchange="HK",
        currency="HKD",
        timezone="Asia/Hong_Kong",
    )


@pytest.fixture
def fake_index_target() -> TargetContext:
    return TargetContext(
        canonical_id="index.cn_a.000300",
        symbol="SH000300",
        display_name="CSI 300",
        asset_type=AssetType.INDEX,
        market=Market.CN_A,
        exchange="SH",
        currency="CNY",
        timezone="Asia/Shanghai",
    )


def test_d9_outputs_digest_markdown_and_sidecar_with_evidence_refs(
    fake_a_share_equity: TargetContext,
    as_of: datetime,
    tmp_path,
):
    digest_path, sidecar = build_d9(
        fake_a_share_equity,
        run_id="run_demo_001",
        output_dir=tmp_path,
        as_of=as_of,
        entries=[
            {
                "event_id": "evt-001",
                "date": "2026-04-19",
                "event_type": "announcement",
                "title": "Moutai guides stable channel inventory",
                "source": "Exchange filing",
                "summary": "Management reiterated channel discipline and stable wholesale pricing.",
                "raw_body": "Full raw filing body should not be dumped into the digest output.",
                "evidence_refs": ["evidence/filings/moutai_q1.pdf"],
                "derived_metrics": {"importance": 0.82},
            },
            {
                "event_id": "evt-002",
                "date": "2026-04-19",
                "event_type": "announcement",
                "title": "Moutai guides stable channel inventory",
                "source": "Company call",
                "summary": "A second retained item intentionally reuses the same title to verify unique anchors.",
                "evidence_refs": ["evidence/calls/moutai_channel_check.txt"],
            },
        ],
    )

    assert digest_path.name == "D9_news_events.md"
    assert digest_path.suffix == ".md"
    assert sidecar.metadata.dimension_id == "D9"
    assert sidecar.metadata.digest_ref == "dimensions/D9_news_events.md"
    assert sidecar.coverage_status is CoverageStatus.AVAILABLE
    assert sidecar.entries[0].entry_id == "evt-001"
    assert sidecar.entries[0].evidence_refs == ["evidence/filings/moutai_q1.pdf"]
    assert sidecar.entries[0].md_anchor.startswith("#")
    assert len({entry.md_anchor for entry in sidecar.entries}) == 2

    sidecar_path = tmp_path / sidecar.metadata.path
    assert sidecar_path == tmp_path / "dimensions" / "D9_news_events_index.json"
    assert sidecar_path.exists()
    sidecar_payload = json.loads(sidecar_path.read_text(encoding="utf-8"))
    assert sidecar_payload["metadata"]["ref"] == sidecar.metadata.ref
    assert [entry["md_anchor"] for entry in sidecar_payload["entries"]] == [
        entry.md_anchor for entry in sidecar.entries
    ]

    digest_text = digest_path.read_text(encoding="utf-8")
    assert "Moutai guides stable channel inventory" in digest_text
    assert "Full raw filing body should not be dumped" not in digest_text
    for entry in sidecar.entries:
        assert f'<a id="{entry.md_anchor.lstrip("#")}"></a>' in digest_text


def test_d10_preserves_research_sidecar_without_dumping_raw_payload(
    fake_hk_equity: TargetContext,
    as_of: datetime,
    tmp_path,
):
    digest_path, sidecar = build_d10(
        fake_hk_equity,
        run_id="run_demo_001",
        output_dir=tmp_path,
        as_of=as_of,
        entries=[
            {
                "report_id": "rpt-001",
                "date": "2026-04-18",
                "institution": "Global Broker",
                "rating": "buy",
                "rating_action": "maintain",
                "title": "Tencent ad recovery remains intact",
                "source": "Broker portal",
                "summary": "The broker kept its constructive view on ads and mini-game monetization.",
                "raw_excerpt": "A very long excerpt from the original report should stay out of the digest-first CLI surface.",
                "evidence_refs": ["research/tencent-20260418.pdf"],
            }
        ],
    )

    assert digest_path.name == "D10_research_digest.md"
    assert sidecar.coverage_status is CoverageStatus.AVAILABLE
    assert sidecar.entries[0].institution == "Global Broker"
    assert sidecar.entries[0].rating == "buy"
    assert sidecar.entries[0].rating_action == "maintain"
    assert sidecar.entries[0].evidence_refs == ["research/tencent-20260418.pdf"]
    assert sidecar.entries[0].derived_metrics["importance"] is None

    sidecar_path = tmp_path / sidecar.metadata.path
    assert sidecar_path == tmp_path / "dimensions" / "D10_research_index.json"
    assert sidecar_path.exists()
    sidecar_payload = json.loads(sidecar_path.read_text(encoding="utf-8"))
    assert sidecar_payload["metadata"]["digest_ref"] == sidecar.metadata.digest_ref
    assert sidecar_payload["entries"][0]["entry_id"] == "rpt-001"

    assert "A very long excerpt" not in digest_path.read_text(encoding="utf-8")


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


@pytest.mark.parametrize(
    ("builder", "kwargs", "expected_missing_reason"),
    [
        (
            build_d9,
            {
                "entries": [
                    {
                        "event_id": "evt-demo-001",
                        "date": "2026-04-19",
                        "event_type": "announcement",
                        "title": "Representative filing headline",
                        "source": "sample/demo source",
                        "summary": "demo placeholder summary should not survive as retained news",
                    }
                ]
            },
            "news/event digest route did not return usable items",
        ),
        (
            build_d10,
            {
                "entries": [
                    {
                        "report_id": "rpt-demo-001",
                        "date": "2026-04-18",
                        "institution": "Representative broker",
                        "rating": "buy",
                        "title": "Representative rating report",
                        "source": "sample/demo portal",
                        "summary": "demo placeholder excerpt should not survive as retained research",
                    }
                ]
            },
            "research/rating digest route did not return usable items",
        ),
    ],
)
def test_d9_d10_representative_literals_degrade_to_honest_source_gap(
    builder,
    kwargs: dict[str, object],
    expected_missing_reason: str,
    fake_hk_equity: TargetContext,
    as_of: datetime,
    tmp_path,
):
    digest_path, sidecar = builder(
        fake_hk_equity,
        run_id="run_demo_001",
        output_dir=tmp_path,
        as_of=as_of,
        **kwargs,
    )

    assert sidecar.coverage_status is CoverageStatus.SOURCE_GAP
    assert sidecar.entries == []
    assert sidecar.missing_reasons == [expected_missing_reason]

    digest_text = digest_path.read_text(encoding="utf-8").lower()
    assert "representative" not in digest_text
    assert "sample/demo" not in digest_text
    assert "demo placeholder" not in digest_text


def test_derive_d11_runtime_payload_from_research_entries_builds_real_topic_first_inputs(
    fake_a_share_equity: TargetContext,
):
    payload = derive_d11_runtime_payload_from_research_entries(
        fake_a_share_equity,
        research_entries=[
            {
                "report_id": "rp-001",
                "date": "2026-04-18",
                "title": "Kweichow Moutai: Demand remains resilient after holiday sell-through",
                "source": "Eastmoney Data Center / 个股研报",
                "rating": "买入",
                "rating_action": "maintain_buy",
                "summary": "行业=食品饮料 | 渠道动销和宴席需求维持韧性。",
                "derived_metrics": {"monthly_report_count": 8, "importance": 8},
                "evidence_refs": ["https://example.com/rp-001.pdf"],
            },
            {
                "report_id": "rp-002",
                "date": "2026-04-20",
                "title": "Kweichow Moutai: Earnings forecast lifted on stronger margin outlook",
                "source": "Eastmoney Data Center / 个股研报",
                "rating": "增持",
                "rating_action": "raise",
                "summary": "行业=食品饮料 | 盈利预测上修，利润率弹性继续释放。",
                "derived_metrics": {"monthly_report_count": 6, "importance": 6},
                "evidence_refs": ["https://example.com/rp-002.pdf"],
            },
            {
                "report_id": "rp-003",
                "date": "2026-04-21",
                "title": "Kweichow Moutai: Valuation reset remains limited after rally",
                "source": "Eastmoney Data Center / 个股研报",
                "rating": "中性",
                "rating_action": "hold",
                "summary": "行业=食品饮料 | 估值扩张后需要更多业绩兑现。",
                "derived_metrics": {"monthly_report_count": 4, "importance": 4},
                "evidence_refs": ["https://example.com/rp-003.pdf"],
            },
        ],
        linked_d9_event_ids=["evt-042"],
    )

    assert payload["source_breakdown"] == [
        {
            "source": "Eastmoney Data Center / 个股研报",
            "type": "news",
            "item_count": 3,
            "effective_item_count": 3,
        }
    ]
    assert payload["coverage_window"] == "2026-04-18 → 2026-04-21"
    assert payload["linked_d9_event_ids"] == ["evt-042"]
    assert payload["top_topics"]
    assert payload["top_topics"][0]["topic_scope"] == "target_linked"
    assert any(topic["topic_scope"] == "market_wide" for topic in payload["top_topics"])
    assert payload["representative_items"][0]["entry_id"].startswith("sent-rp-")
    assert payload["representative_items"][0]["topic_scope"] == "target_linked"
    assert payload["derived_metrics"]["overall_sentiment"] > 0
    assert payload["derived_metrics"]["news_sentiment"] > 0
    assert payload["derived_metrics"]["linked_event_count"] == 1
    assert payload["derived_metrics"]["confidence"] > 0
    assert payload["uncertainty_flags"] == ["analyst_research_proxy_only", "social_sentiment_unavailable"]



def test_d11_remains_topic_first_with_source_breakdown_and_llm_digest(
    fake_a_share_equity: TargetContext,
    as_of: datetime,
    tmp_path,
):
    digest_path, sidecar = build_d11(
        fake_a_share_equity,
        run_id="run_demo_001",
        output_dir=tmp_path,
        as_of=as_of,
        coverage_window="72h rolling",
        source_breakdown=[
            {
                "source": "jin10_flash",
                "type": "macro_news",
                "item_count": 8,
                "effective_item_count": 5,
            }
        ],
        top_topics=[
            {
                "topic": "Baijiu demand resilience",
                "topic_scope": "target_linked",
                "stance": "bullish",
                "mention_count": 12,
                "llm_digest": "Coverage stays constructive because channel sell-through remains stable.",
            },
            {
                "topic": "Northbound rotation",
                "topic_scope": "market_wide",
                "stance": "neutral_or_mixed",
                "mention_count": 9,
                "llm_digest": "Foreign flow discussion is mixed after a strong quarter-to-date run.",
            },
        ],
        representative_items=[
            {
                "entry_id": "sent-001",
                "title": "Discussion clustered around demand resilience",
                "source": "jin10_flash",
                "topic": "Baijiu demand resilience",
                "topic_scope": "target_linked",
                "stance": "bullish",
                "summary": "Representative narrative points to resilient banquet demand and pricing power.",
            }
        ],
        linked_d9_event_ids=["evt-001"],
        derived_metrics={"bullish_topic_share": 0.5},
    )

    assert digest_path.name == "D11_sentiment_digest.md"
    assert sidecar.coverage_status is CoverageStatus.AVAILABLE
    assert sidecar.coverage_window == "72h rolling"
    assert sidecar.source_breakdown[0].effective_item_count == 5
    assert sidecar.top_topics[0].topic_scope == "target_linked"
    assert sidecar.top_topics[0].llm_digest.startswith("Coverage stays constructive")
    assert sidecar.linked_d9_event_ids == ["evt-001"]

    sidecar_path = tmp_path / sidecar.metadata.path
    assert sidecar_path == tmp_path / "dimensions" / "D11_sentiment_scores.json"
    assert sidecar_path.exists()
    sidecar_payload = json.loads(sidecar_path.read_text(encoding="utf-8"))
    assert sidecar_payload["metadata"]["ref"] == sidecar.metadata.ref
    assert sidecar_payload["coverage_window"] == "72h rolling"

    digest_text = digest_path.read_text(encoding="utf-8")
    assert "## Target-linked topics" in digest_text
    assert "## Source coverage / source breakdown" in digest_text


def test_d11_clamps_negative_source_breakdown_counts_to_zero(
    fake_a_share_equity: TargetContext,
    as_of: datetime,
    tmp_path,
):
    digest_path, sidecar = build_d11(
        fake_a_share_equity,
        run_id="run_demo_001",
        output_dir=tmp_path,
        as_of=as_of,
        source_breakdown=[
            {
                "source": "jin10_flash",
                "type": "macro_news",
                "item_count": -8,
                "effective_item_count": -5,
            }
        ],
    )

    assert sidecar.coverage_status is CoverageStatus.SOURCE_GAP
    assert sidecar.source_breakdown[0].item_count == 0
    assert sidecar.source_breakdown[0].effective_item_count == 0
    assert sidecar.missing_reasons == ["sentiment digest route did not return usable coverage"]

    sidecar_path = tmp_path / sidecar.metadata.path
    sidecar_payload = json.loads(sidecar_path.read_text(encoding="utf-8"))
    assert sidecar_payload["source_breakdown"][0]["item_count"] == 0
    assert sidecar_payload["source_breakdown"][0]["effective_item_count"] == 0

    digest_text = digest_path.read_text(encoding="utf-8")
    assert "- jin10_flash (macro_news): 0/0 effective items" in digest_text


def test_d11_representative_topics_and_zero_effective_coverage_degrade_to_honest_source_gap(
    fake_a_share_equity: TargetContext,
    as_of: datetime,
    tmp_path,
):
    digest_path, sidecar = build_d11(
        fake_a_share_equity,
        run_id="run_demo_001",
        output_dir=tmp_path,
        as_of=as_of,
        coverage_window="72h rolling",
        source_breakdown=[
            {
                "source": "jin10_flash",
                "type": "macro_news",
                "item_count": 8,
                "effective_item_count": 0,
            }
        ],
        top_topics=[
            {
                "topic": "Representative sentiment topic",
                "topic_scope": "target_linked",
                "stance": "bullish",
                "mention_count": 8,
                "llm_digest": "demo placeholder topic digest",
            }
        ],
        representative_items=[
            {
                "entry_id": "sent-demo-001",
                "title": "sample/demo sentiment item",
                "source": "jin10_flash",
                "topic": "Representative sentiment topic",
                "topic_scope": "target_linked",
                "stance": "bullish",
                "summary": "demo placeholder summary",
            }
        ],
    )

    assert sidecar.coverage_status is CoverageStatus.SOURCE_GAP
    assert sidecar.source_breakdown[0].item_count == 8
    assert sidecar.source_breakdown[0].effective_item_count == 0
    assert sidecar.top_topics == []
    assert sidecar.entries == []
    assert sidecar.missing_reasons == ["sentiment digest route did not return usable coverage"]

    digest_text = digest_path.read_text(encoding="utf-8").lower()
    assert "sample/demo" not in digest_text
    assert "demo placeholder" not in digest_text


def test_d11_zero_effective_source_breakdown_overrides_real_looking_topics_and_items(
    fake_a_share_equity: TargetContext,
    as_of: datetime,
    tmp_path,
):
    digest_path, sidecar = build_d11(
        fake_a_share_equity,
        run_id="run_demo_001",
        output_dir=tmp_path,
        as_of=as_of,
        coverage_window="72h rolling",
        source_breakdown=[
            {
                "source": "jin10_flash",
                "type": "macro_news",
                "item_count": 8,
                "effective_item_count": 0,
            }
        ],
        top_topics=[
            {
                "topic": "Tariff rhetoric intensifies",
                "topic_scope": "market_wide",
                "stance": "bearish",
                "mention_count": 6,
                "llm_digest": "Trade headlines turned more cautious after overnight comments.",
            }
        ],
        representative_items=[
            {
                "entry_id": "sent-002",
                "title": "U.S. Representative proposes tariff bill",
                "source": "jin10_flash",
                "topic": "Tariff rhetoric intensifies",
                "topic_scope": "market_wide",
                "stance": "bearish",
                "summary": "Markets weighed a tougher trade stance despite thin usable source coverage.",
            }
        ],
    )

    assert sidecar.coverage_status is CoverageStatus.SOURCE_GAP
    assert sidecar.top_topics == []
    assert sidecar.entries == []
    assert sidecar.missing_reasons == ["sentiment digest route did not return usable coverage"]

    digest_text = digest_path.read_text(encoding="utf-8")
    assert "U.S. Representative proposes tariff bill" not in digest_text
    assert "Tariff rhetoric intensifies" not in digest_text


@pytest.mark.parametrize(
    "headline",
    [
        "U.S. Representative proposes tariff bill",
        "Representative Smith questions oil price spike",
        "Representative Smith warns tech sector faces pressure",
    ],
)
def test_clean_jin10_text_keeps_legitimate_representative_news_titles(headline: str):
    assert clean_jin10_text(headline) == headline


def test_clean_jin10_text_rejects_explicit_representative_placeholder_scaffold():
    assert clean_jin10_text("Representative filing headline") is None


def test_digest_source_breakdown_rejects_negative_counts():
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
