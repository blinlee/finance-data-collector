from __future__ import annotations

from datetime import datetime, timezone
import json

import pytest

from finance_data_collector.dimensions.d16_external_context import build_d16
from finance_data_collector.enums import AssetType, CoverageStatus, Market
from finance_data_collector.models.identity import TargetContext


@pytest.fixture
def as_of() -> datetime:
    return datetime(2026, 4, 19, 9, 30, tzinfo=timezone.utc)


@pytest.fixture
def fake_target_context() -> TargetContext:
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
def fake_macro_bundle(fake_target_context: TargetContext) -> dict[str, object]:
    return {
        "target_context": fake_target_context,
        "overview": "Fed guidance, a softer USD tone, and a tariff headline jointly shaped risk appetite.",
        "events": [
            {
                "event_id": "macro-001",
                "event_time": "2026-04-19T02:00:00+00:00",
                "region": "US",
                "category": "macro_release",
                "title": "Federal Reserve speakers reinforce data dependence",
                "source": "jin10_flash",
                "summary": "Officials pushed back on near-term easing expectations but emphasized incoming data.",
                "impact_channels": ["rates", "fx"],
                "affected_markets": ["us", "hk", "cn"],
                "derived_metrics": {"global_risk_bias": "mixed", "urgency_score": 0.64},
                "evidence_refs": ["macro/fed-20260419.json"],
            },
            {
                "event_id": "macro-002",
                "event_time": "2026-04-19T05:00:00+00:00",
                "region": "Global",
                "category": "policy",
                "title": "Fresh tariff headline raises supply-chain concerns",
                "source": "macro_note",
                "summary": "The headline mainly matters through shipping cost and export-demand expectations.",
                "impact_channels": ["equities", "commodities"],
                "affected_markets": ["cn", "hk"],
                "evidence_refs": ["macro/tariff-note.md"],
            },
        ],
        "macro_releases": [{"text": "Fed speakers stressed patience and data dependence.", "event_time": "2026-04-19T02:00:00+00:00"}],
        "policy_risk_events": [{"text": "Tariff rhetoric may keep export-sensitive sectors volatile.", "event_time": "2026-04-19T05:00:00+00:00"}],
        "holiday_context": [{"text": "No major market holiday mismatch today.", "event_time": "2026-04-19T00:00:00+00:00"}],
        "background_explainers": [{"text": "A softer dollar impulse can partially offset tariff-driven pressure for Hong Kong risk assets.", "event_time": "2026-04-19T06:00:00+00:00"}],
        "source_breakdown": [
            {"source": "jin10_calendar", "type": "macro_release", "item_count": 1, "effective_item_count": 1},
            {"source": "macro_note", "type": "policy_or_geopolitical", "item_count": 1, "effective_item_count": 1},
        ],
        "top_topics": [
            {"topic": "Fed guidance", "topic_scope": "market_wide", "stance": "neutral_or_mixed", "mention_count": 1},
            {"topic": "Tariff pressure", "topic_scope": "market_wide", "stance": "bearish", "mention_count": 1},
        ],
        "linked_d9_event_ids": [],
        "coverage_window": {
            "start": "2026-04-16T09:30:00+00:00",
            "end": "2026-04-19T09:30:00+00:00",
        },
        "derived_metrics": {"global_risk_bias": "mixed", "urgency_score": 0.71},
        "uncertainty_flags": ["cross-market transmission_still_evolving"],
    }


def test_d16_outputs_digest_and_sidecar(fake_macro_bundle: dict[str, object], as_of: datetime, tmp_path):
    digest_path, sidecar = build_d16(
        fake_macro_bundle,
        run_id="run_demo_001",
        output_dir=tmp_path,
        as_of=as_of,
    )

    assert digest_path.name == "D16_external_macro_geopolitical_context.md"
    assert digest_path.suffix == ".md"
    assert sidecar.coverage_status is CoverageStatus.AVAILABLE
    assert sidecar.derived_metrics is not None
    assert sidecar.entries[0].md_anchor
    assert sidecar.entries[0].impact_channels == ["rates", "fx"]
    assert sidecar.entries[0].affected_markets == ["us", "hk", "cn"]
    assert sidecar.metadata.digest_ref == "dimensions/D16_external_macro_geopolitical_context.md"

    sidecar_path = tmp_path / sidecar.metadata.path
    assert sidecar_path == tmp_path / "dimensions" / "D16_external_macro_events_index.json"
    assert sidecar_path.exists()
    sidecar_payload = json.loads(sidecar_path.read_text(encoding="utf-8"))
    assert sidecar_payload["metadata"]["ref"] == sidecar.metadata.ref
    assert sidecar_payload["entries"][0]["affected_markets"] == ["us", "hk", "cn"]
    assert sidecar.coverage_window == {"start": "2026-04-16T09:30:00+00:00", "end": "2026-04-19T09:30:00+00:00"}
    assert [(item.source, item.type, item.effective_item_count) for item in sidecar.source_breakdown] == [
        ("jin10_calendar", "macro_release", 1),
        ("macro_note", "policy_or_geopolitical", 1),
    ]
    assert [topic.topic for topic in sidecar.top_topics] == ["Fed guidance", "Tariff pressure"]
    assert sidecar.linked_d9_event_ids == []
    assert sidecar_payload["coverage_window"] == {"start": "2026-04-16T09:30:00+00:00", "end": "2026-04-19T09:30:00+00:00"}
    assert sidecar_payload["source_breakdown"][0] == {
        "source": "jin10_calendar",
        "type": "macro_release",
        "item_count": 1,
        "effective_item_count": 1,
    }
    assert sidecar_payload["top_topics"][0]["topic"] == "Fed guidance"
    assert sidecar_payload["linked_d9_event_ids"] == []

    digest_text = digest_path.read_text(encoding="utf-8")
    assert "## 宏观发布与 jiedu" in digest_text
    assert "## 政策 / 地缘 / 风险事件" in digest_text


def test_d16_enforces_coverage_window_on_entries_section_honesty_and_breakdown(
    fake_target_context: TargetContext,
    as_of: datetime,
    tmp_path,
):
    digest_path, sidecar = build_d16(
        {
            "target_context": fake_target_context,
            "events": [
                {
                    "event_id": "macro-001",
                    "event_time": "2026-04-19T02:00:00+00:00",
                    "region": "US",
                    "category": "macro_release",
                    "title": "Federal Reserve speakers reinforce data dependence",
                    "source": "jin10_calendar",
                },
                {
                    "event_id": "macro-002",
                    "event_time": "2026-04-15T08:00:00+00:00",
                    "region": "Global",
                    "category": "policy",
                    "title": "Old tariff headline should be excluded",
                    "source": "jin10_flash",
                },
            ],
            "macro_releases": [
                {
                    "text": "Fed speakers stressed patience and data dependence.",
                    "event_time": "2026-04-19T02:00:00+00:00",
                }
            ],
            "policy_risk_events": [
                {
                    "text": "Old tariff headline should be excluded.",
                    "event_time": "2026-04-15T08:00:00+00:00",
                }
            ],
            "coverage_window": {
                "start": "2026-04-16T09:30:00+00:00",
                "end": "2026-04-19T09:30:00+00:00",
            },
        },
        run_id="run_demo_001",
        output_dir=tmp_path,
        as_of=as_of,
    )

    assert sidecar.coverage_status is CoverageStatus.PARTIAL
    assert [entry.event_id for entry in sidecar.entries] == ["macro-001"]
    assert sidecar.derived_metrics["section_coverage"] == {
        "macro_releases": "available",
        "policy_or_geopolitical": "source_gap",
        "holiday_time_context": "source_gap",
        "background_explainers": "source_gap",
    }
    assert [(item.source, item.type, item.item_count, item.effective_item_count) for item in sidecar.source_breakdown] == [
        ("jin10_calendar", "macro_release", 1, 1),
        ("jin10_flash", "policy_or_geopolitical", 1, 0),
    ]

    digest_text = digest_path.read_text(encoding="utf-8")
    assert "Federal Reserve speakers reinforce data dependence" in digest_text
    assert "Old tariff headline should be excluded" not in digest_text



def test_d16_surfaces_explicit_d9_linkage_unavailability_without_faking_links(
    fake_target_context: TargetContext,
    as_of: datetime,
    tmp_path,
):
    _, sidecar = build_d16(
        {
            "target_context": fake_target_context,
            "events": [
                {
                    "event_id": "macro-001",
                    "event_time": "2026-04-19T02:00:00+00:00",
                    "region": "US",
                    "category": "macro_release",
                    "title": "Federal Reserve speakers reinforce data dependence",
                    "source": "jin10_calendar",
                }
            ],
            "macro_releases": [
                {
                    "text": "Fed speakers stressed patience and data dependence.",
                    "event_time": "2026-04-19T02:00:00+00:00",
                }
            ],
            "linked_d9_event_ids": [],
            "linked_d9_event_ids_status": "d9_digest_unavailable",
        },
        run_id="run_demo_001",
        output_dir=tmp_path,
        as_of=as_of,
    )

    assert sidecar.linked_d9_event_ids == []
    assert "linked_d9_event_ids_unavailable_d9_digest" in sidecar.uncertainty_flags



def test_d16_source_gap_still_preserves_derived_metrics_reserve(
    fake_target_context: TargetContext,
    as_of: datetime,
    tmp_path,
):
    digest_path, sidecar = build_d16(
        {"target_context": fake_target_context},
        run_id="run_demo_001",
        output_dir=tmp_path,
        as_of=as_of,
    )

    assert digest_path.exists()
    assert sidecar.coverage_status is CoverageStatus.SOURCE_GAP
    assert sidecar.entries == []
    assert sidecar.derived_metrics == {"global_risk_bias": None, "urgency_score": None, "section_coverage": {"macro_releases": "source_gap", "policy_or_geopolitical": "source_gap", "holiday_time_context": "source_gap", "background_explainers": "source_gap"}}
    assert sidecar.missing_reasons == ["external macro/policy route did not return usable context"]

    sidecar_path = tmp_path / sidecar.metadata.path
    assert sidecar_path == tmp_path / "dimensions" / "D16_external_macro_events_index.json"
    assert sidecar_path.exists()
    sidecar_payload = json.loads(sidecar_path.read_text(encoding="utf-8"))
    assert sidecar_payload["coverage_status"] == CoverageStatus.SOURCE_GAP.value
    assert sidecar_payload["missing_reasons"] == ["external macro/policy route did not return usable context"]


def test_d16_omits_empty_section_fallbacks_when_retained_event_entries_exist(
    fake_target_context: TargetContext,
    as_of: datetime,
    tmp_path,
):
    digest_path, sidecar = build_d16(
        {
            "target_context": fake_target_context,
            "events": [
                {
                    "event_id": "macro-001",
                    "event_time": "2026-04-19T02:00:00+00:00",
                    "region": "US",
                    "category": "macro_release",
                    "title": "US CPI cools modestly",
                    "source": "jin10_flash",
                },
                {
                    "event_id": "macro-002",
                    "event_time": "2026-04-19T05:00:00+00:00",
                    "region": "Global",
                    "category": "policy",
                    "title": "Tariff headline sparks supply chain caution",
                    "source": "macro_note",
                },
            ],
            "macro_releases": [],
            "policy_risk_events": [],
        },
        run_id="run_demo_001",
        output_dir=tmp_path,
        as_of=as_of,
    )

    assert sidecar.coverage_status is CoverageStatus.PARTIAL

    digest_text = digest_path.read_text(encoding="utf-8")
    assert "US CPI cools modestly" in digest_text
    assert "Tariff headline sparks supply chain caution" in digest_text
    assert "暂无保留宏观发布条目" not in digest_text
    assert "暂无保留政策 / 地缘 / 风险事件" not in digest_text


def test_d16_source_gap_keeps_attempted_provider_trace(
    fake_target_context: TargetContext,
    as_of: datetime,
    tmp_path,
):
    _, sidecar = build_d16(
        {
            "target_context": fake_target_context,
            "attempted_providers": ["fred_public_backup"],
        },
        run_id="run_demo_001",
        output_dir=tmp_path,
        as_of=as_of,
    )

    assert sidecar.coverage_status is CoverageStatus.SOURCE_GAP
    assert [source.provider_id for source in sidecar.sources] == ["fred_public_backup"]

    sidecar_path = tmp_path / sidecar.metadata.path
    sidecar_payload = json.loads(sidecar_path.read_text(encoding="utf-8"))
    assert [source["provider_id"] for source in sidecar_payload["sources"]] == ["fred_public_backup"]


def test_d16_representative_literals_degrade_to_honest_source_gap(
    fake_target_context: TargetContext,
    as_of: datetime,
    tmp_path,
):
    digest_path, sidecar = build_d16(
        {
            "target_context": fake_target_context,
            "events": [
                {
                    "event_id": "macro-demo-001",
                    "event_time": "2026-04-19T02:00:00+00:00",
                    "region": "US",
                    "category": "macro_release",
                    "title": "Representative macro release",
                    "source": "jin10_flash",
                    "summary": "demo placeholder summary",
                }
            ],
            "macro_releases": ["sample/demo release note"],
            "policy_risk_events": ["demo placeholder policy note"],
            "holiday_context": ["Representative holiday context"],
            "background_explainers": ["Representative explainer"],
            "derived_metrics": {"global_risk_bias": "mixed"},
        },
        run_id="run_demo_001",
        output_dir=tmp_path,
        as_of=as_of,
    )

    assert sidecar.coverage_status is CoverageStatus.SOURCE_GAP
    assert sidecar.entries == []
    assert sidecar.missing_reasons == ["external macro/policy route did not return usable context"]
    assert sidecar.derived_metrics == {"global_risk_bias": "mixed", "urgency_score": None, "section_coverage": {"macro_releases": "source_gap", "policy_or_geopolitical": "source_gap", "holiday_time_context": "source_gap", "background_explainers": "source_gap"}}

    digest_text = digest_path.read_text(encoding="utf-8").lower()
    assert "representative" not in digest_text
    assert "sample/demo" not in digest_text
    assert "demo placeholder" not in digest_text
