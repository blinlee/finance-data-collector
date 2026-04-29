from __future__ import annotations

from datetime import datetime, timezone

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


def test_fetch_jin10_macro_bundle_keeps_xnews_enrich_pending_when_listing_already_has_metadata(
    monkeypatch,
    fake_a_share_equity: TargetContext,
) -> None:
    monkeypatch.setattr(live_fetch, "_jin10_window_dates", lambda **_: ["2026-04-19"])
    monkeypatch.setattr(
        live_fetch,
        "fetch_jin10_calendar",
        lambda _date: [
            {
                "data_id": "cal-001",
                "country": "美国",
                "indicator_name": "CPI",
                "actual": "3.1%",
                "forecast": "3.2%",
                "pub_time": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
            }
        ],
    )
    monkeypatch.setattr(live_fetch, "fetch_jin10_events", lambda _date: [])
    monkeypatch.setattr(live_fetch, "fetch_jin10_flash", lambda page=1: [])
    monkeypatch.setattr(live_fetch, "fetch_jin10_holidays", lambda: {})
    monkeypatch.setattr(
        live_fetch,
        "fetch_jin10_xnews_listing",
        lambda section_id=53, page=1: [
            {
                "article_id": "xnews-001",
                "title": "Macro explainer title",
                "summary": "Short explainer summary",
                "published_at": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
                "url": "https://example.test/xnews-001",
            }
        ],
    )
    monkeypatch.setattr(live_fetch, "fetch_jin10_jiedu", lambda _data_id: pytest.fail("sync jiedu enrich should not run"))
    monkeypatch.setattr(live_fetch, "fetch_jin10_xnews_detail", lambda _article_id: pytest.fail("sync xnews detail enrich should not run"))

    bundle = live_fetch._fetch_jin10_macro_bundle(fake_a_share_equity)

    assert bundle["background_explainers"][0]["text"].startswith("Macro explainer title")
    assert "jin10_xnews_detail_enrich_pending" in bundle["uncertainty_flags"]
    assert bundle["enrich_pending"] == ["jin10_jiedu", "jin10_xnews_detail"]


def test_fetch_jin10_macro_bundle_hydrates_titleless_xnews_listing_via_sync_detail_fallback(
    monkeypatch,
    fake_a_share_equity: TargetContext,
) -> None:
    monkeypatch.setattr(live_fetch, "_jin10_window_dates", lambda **_: ["2026-04-19"])
    monkeypatch.setattr(
        live_fetch,
        "fetch_jin10_calendar",
        lambda _date: [
            {
                "data_id": "cal-001",
                "country": "美国",
                "indicator_name": "CPI",
                "actual": "3.1%",
                "forecast": "3.2%",
                "pub_time": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
            }
        ],
    )
    monkeypatch.setattr(live_fetch, "fetch_jin10_events", lambda _date: [])
    monkeypatch.setattr(live_fetch, "fetch_jin10_flash", lambda page=1: [])
    monkeypatch.setattr(live_fetch, "fetch_jin10_holidays", lambda: {})
    monkeypatch.setattr(
        live_fetch,
        "fetch_jin10_xnews_listing",
        lambda section_id=53, page=1: [
            {"article_id": "1001", "title": None, "url": "https://example.test/xnews-1001"},
            {"article_id": "1002", "title": None, "url": "https://example.test/xnews-1002"},
        ],
    )
    monkeypatch.setattr(
        live_fetch,
        "fetch_jin10_xnews_detail",
        lambda article_id: {
            "article_id": str(article_id),
            "title": f"Macro explainer {article_id}",
            "summary": f"Detail summary for {article_id}",
            "published_at": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
            "url": f"https://example.test/details/{article_id}",
        },
    )

    bundle = live_fetch._fetch_jin10_macro_bundle(fake_a_share_equity)

    assert [item["text"] for item in bundle["background_explainers"]] == [
        "Macro explainer 1001 | Detail summary for 1001",
        "Macro explainer 1002 | Detail summary for 1002",
    ]
    assert all(item["event_time"] for item in bundle["background_explainers"])
    assert "jin10_xnews_detail_enrich_pending" not in bundle["uncertainty_flags"]
    assert bundle["enrich_pending"] == ["jin10_jiedu"]


def test_enrich_d16_fast_context_marks_empty_xnews_detail_attempt_as_source_gap(
    monkeypatch,
    fake_a_share_equity: TargetContext,
) -> None:
    live_fetch._ROUTE_FAILURE_MEMORY.clear()
    recent_time = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
    macro_bundle = {
        "target_context": fake_a_share_equity,
        "events": [
            {
                "event_id": "jin10-xnews-1001",
                "title": "Macro explainer title",
                "source": "jin10_xnews",
                "event_time": recent_time,
                "category": "background_explainer",
                "summary": "Short explainer summary",
                "evidence_refs": ["https://example.test/xnews-1001"],
            }
        ],
        "macro_releases": [],
        "policy_risk_events": [],
        "holiday_context": [],
        "background_explainers": [{"text": "Macro explainer title | Short explainer summary", "event_time": recent_time}],
        "source_breakdown": [],
        "top_topics": [],
        "linked_d9_event_ids": [],
        "coverage_window": {
            "start": "2026-04-16T00:00:00+00:00",
            "end": "2026-04-30T08:00:00+00:00",
        },
        "derived_metrics": {"global_risk_bias": "mixed", "urgency_score": 0.71},
        "uncertainty_flags": ["jin10_xnews_detail_enrich_pending"],
        "enrich_pending": ["jin10_xnews_detail"],
        "provider_governance": {"jin10_public_macro": {"activation_policy": "default_enabled"}},
        "source_providers": ["jin10_public_macro"],
        "attempted_providers": ["jin10_public_macro"],
    }

    monkeypatch.setattr(live_fetch, "fetch_jin10_xnews_detail", lambda _article_id: {})

    payload = live_fetch.enrich_d16_fast_context(fake_a_share_equity, macro_bundle)

    assert payload.macro_bundle["enrich_pending"] == []
    assert "jin10_xnews_detail_enrich_pending" not in payload.macro_bundle["uncertainty_flags"]
    assert "jin10_xnews_detail_source_gap" in payload.macro_bundle["uncertainty_flags"]
    assert [attempt.outcome for attempt in payload.provider_attempts] == ["insufficient"]
    live_fetch._ROUTE_FAILURE_MEMORY.clear()
