from __future__ import annotations

from datetime import datetime, timezone
import json

import pytest

from finance_data_collector.dimensions import d16_external_context as dimension_module
from finance_data_collector.dimensions import d16_external_context_runtime as runtime_surface
from finance_data_collector.dimensions.d16_external_context import (
    build_d16,
    enrich_d16_fast_context,
    fetch_d16_fast_context,
    rehydrate_d16_macro_bundle,
    representative_d16_macro_bundle,
)
from finance_data_collector.enums import AssetType, CoverageStatus, Market
from finance_data_collector.models.identity import TargetContext
from finance_data_collector.runtime import orchestrator as runtime_orchestrator
from finance_data_collector.runtime.orchestrator import run_collection
from finance_data_collector.runtime.support import payloads as runtime_payloads
from finance_data_collector.runtime.support.governance import reset_runtime_route_failure_memory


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



def test_d16_keeps_key_upcoming_holiday_context_within_lookahead_window(
    fake_target_context: TargetContext,
    as_of: datetime,
    tmp_path,
):
    digest_path, sidecar = build_d16(
        {
            "target_context": fake_target_context,
            "events": [
                {
                    "event_id": "holiday-near",
                    "event_time": "2026-04-20",
                    "region": "CN",
                    "category": "holiday",
                    "title": "中国 沪深及北交所 劳动节 | 休市",
                    "source": "jin10_holiday",
                },
                {
                    "event_id": "holiday-far",
                    "event_time": "2026-04-23",
                    "region": "US",
                    "category": "holiday",
                    "title": "美国 市场假日 | should stay out",
                    "source": "jin10_holiday",
                },
            ],
            "holiday_context": [
                {"text": "中国 沪深及北交所 劳动节 | 休市", "event_time": "2026-04-20"},
                {"text": "美国 市场假日 | should stay out", "event_time": "2026-04-23"},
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
    assert [entry.event_id for entry in sidecar.entries] == ["holiday-near"]
    assert sidecar.derived_metrics["section_coverage"]["holiday_time_context"] == "available"

    digest_text = digest_path.read_text(encoding="utf-8")
    assert "中国 沪深及北交所 劳动节 | 休市" in digest_text
    assert "should stay out" not in digest_text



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


def test_d16_surfaces_enrich_pending_and_provider_governance(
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
                    "title": "US CPI cools modestly",
                    "source": "jin10_calendar",
                }
            ],
            "macro_releases": [{"text": "US CPI cools modestly", "event_time": "2026-04-19T02:00:00+00:00"}],
            "enrich_pending": ["jin10_jiedu", "jin10_xnews_detail"],
            "fallback_used": False,
            "provider_governance": {
                "jin10_public_macro": {
                    "provider_id": "jin10_public_macro",
                    "provenance": "mixed",
                    "activation_policy": "default_enabled",
                }
            },
            "source_providers": ["jin10_public_macro"],
            "attempted_providers": ["jin10_public_macro"],
        },
        run_id="run_demo_001",
        output_dir=tmp_path,
        as_of=as_of,
    )

    assert sidecar.enrich_pending == ["jin10_jiedu", "jin10_xnews_detail"]
    assert sidecar.fallback_used is False
    assert sidecar.provider_governance["jin10_public_macro"]["activation_policy"] == "default_enabled"

    sidecar_payload = json.loads((tmp_path / sidecar.metadata.path).read_text(encoding="utf-8"))
    assert sidecar_payload["enrich_pending"] == ["jin10_jiedu", "jin10_xnews_detail"]
    assert sidecar_payload["fallback_used"] is False
    assert sidecar_payload["provider_governance"]["jin10_public_macro"]["provenance"] == "mixed"

    digest_text = (tmp_path / sidecar.metadata.digest_ref).read_text(encoding="utf-8")
    assert "enrich_pending: jin10_jiedu, jin10_xnews_detail" in digest_text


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


def test_d16_dimension_owned_fetch_entrypoint_preserves_macro_bundle_contract(
    monkeypatch: pytest.MonkeyPatch,
    fake_target_context: TargetContext,
) -> None:
    reset_runtime_route_failure_memory()
    recent_time = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
    macro_bundle = {
        "target_context": fake_target_context,
        "events": [
            {
                "event_id": "macro-001",
                "event_time": recent_time,
                "region": "US",
                "category": "macro_release",
                "title": "Federal Reserve speakers reinforce data dependence",
                "source": "jin10_calendar",
            }
        ],
        "macro_releases": [{"text": "Fed speakers stressed patience and data dependence.", "event_time": recent_time}],
        "policy_risk_events": [],
        "holiday_context": [],
        "background_explainers": [],
        "source_breakdown": [],
        "top_topics": [],
        "linked_d9_event_ids": [],
        "coverage_window": {
            "start": "2026-04-16T00:00:00+00:00",
            "end": "2026-04-30T08:00:00+00:00",
        },
        "derived_metrics": {"global_risk_bias": "mixed", "urgency_score": 0.71},
        "enrich_pending": ["jin10_jiedu"],
        "fallback_used": False,
        "provider_governance": {"jin10_public_macro": {"activation_policy": "default_enabled"}},
        "attempted_providers": ["jin10_public_macro"],
    }
    monkeypatch.setattr(runtime_surface, "_fetch_jin10_macro_bundle", lambda _target: macro_bundle)

    payload = fetch_d16_fast_context(fake_target_context)

    assert payload.macro_bundle["events"][0]["event_id"] == "macro-001"
    assert payload.macro_bundle["enrich_pending"] == ["jin10_jiedu"]
    assert payload.source_providers == ["jin10_public_macro"]
    assert payload.provider_attempts[0].provider == "jin10_public_macro"


def test_d16_dimension_owned_rehydrate_entrypoint_restores_digest_semantics(
    fake_target_context: TargetContext,
) -> None:
    payload = {
        "metadata": {"target_context": fake_target_context.model_dump(mode="json")},
        "entries": [
            {
                "event_id": "macro-001",
                "title": "US CPI",
                "summary": "actual=3.1% forecast=3.2%",
                "event_time": "2026-04-19T02:00:00+00:00",
                "category": "macro_release",
            },
            {
                "event_id": "policy-001",
                "title": "Tariff headline",
                "summary": "Risk sentiment turns cautious",
                "event_time": "2026-04-19T05:00:00+00:00",
                "category": "policy_shock",
            },
        ],
        "source_breakdown": [{"source": "jin10_calendar", "type": "macro_release", "item_count": 1, "effective_item_count": 1}],
        "top_topics": [{"topic": "inflation", "topic_scope": "macro_release", "stance": "hawkish", "mention_count": 1}],
        "linked_d9_event_ids": ["d9-001"],
        "coverage_window": {"start": "2026-04-16T00:00:00+00:00", "end": "2026-04-19T08:00:00+00:00"},
        "derived_metrics": {"global_risk_bias": "mixed"},
        "uncertainty_flags": ["jin10_jiedu_enrich_pending"],
        "enrich_pending": ["jin10_jiedu"],
        "fallback_used": False,
        "provider_governance": {"jin10_public_macro": {"activation_policy": "default_enabled"}},
        "sources": [{"provider_id": "jin10_public_macro"}],
        "attempted_providers": ["jin10_public_macro"],
    }

    macro_bundle = rehydrate_d16_macro_bundle(payload)

    assert macro_bundle["target_context"] == fake_target_context
    assert macro_bundle["macro_releases"] == [{"text": "US CPI | actual=3.1% forecast=3.2%", "event_time": "2026-04-19T02:00:00+00:00"}]
    assert macro_bundle["policy_risk_events"] == [{"text": "Tariff headline | Risk sentiment turns cautious", "event_time": "2026-04-19T05:00:00+00:00"}]
    assert macro_bundle["source_providers"] == ["jin10_public_macro"]
    assert macro_bundle["attempted_providers"] == ["jin10_public_macro"]


def test_d16_dimension_owned_representative_bundle_keeps_owner_shape(
    fake_target_context: TargetContext,
) -> None:
    assert representative_d16_macro_bundle(fake_target_context) == {
        "target_context": fake_target_context,
        "events": [],
        "macro_releases": [],
        "policy_risk_events": [],
        "holiday_context": [],
        "background_explainers": [],
        "source_breakdown": [],
        "top_topics": [],
        "linked_d9_event_ids": [],
        "coverage_window": None,
        "derived_metrics": {},
        "enrich_pending": [],
        "fallback_used": False,
        "provider_governance": {},
    }


def test_d16_dimension_scoped_run_filters_entries_to_coverage_window_before_section_honesty(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path,
) -> None:
    def available_attempt(provider: str, detail: str):
        return runtime_orchestrator.ProviderAttempt(
            provider=provider,
            route_role="mainline_public",
            attempted=True,
            outcome="available",
            detail=detail,
        )

    monkeypatch.setattr(
        dimension_module,
        "fetch_d16_fast_context",
        lambda target_context: runtime_payloads.D16RuntimePayload(
            macro_bundle={
                "target_context": target_context,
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
                    {"text": "Fed speakers stressed patience and data dependence.", "event_time": "2026-04-19T02:00:00+00:00"}
                ],
                "policy_risk_events": [{"text": "Old tariff headline should be excluded.", "event_time": "2026-04-15T08:00:00+00:00"}],
                "holiday_context": [],
                "background_explainers": [],
                "coverage_window": {
                    "start": "2026-04-16T09:30:00+00:00",
                    "end": "2026-04-19T09:30:00+00:00",
                },
            },
            provider_attempts=[available_attempt("jin10_public_macro", "Jin10 D16 route executed")],
            source_providers=["jin10_public_macro"],
        ),
    )

    result = run_collection("600519", root=tmp_path, selected_dimensions=["D16"])
    payload = json.loads((tmp_path / f"runs/{result['run_id']}/dimensions/D16_external_macro_events_index.json").read_text(encoding="utf-8"))

    assert payload["coverage_status"] == "partial"
    assert [entry["event_id"] for entry in payload["entries"]] == ["macro-001"]
    assert payload["derived_metrics"]["section_coverage"]["policy_or_geopolitical"] == "source_gap"
    assert payload["source_breakdown"] == [
        {"source": "jin10_calendar", "type": "macro_release", "item_count": 1, "effective_item_count": 1},
        {"source": "jin10_flash", "type": "policy_or_geopolitical", "item_count": 1, "effective_item_count": 0},
    ]
    assert payload["enrich_pending"] == []
    assert payload["fallback_used"] is False
    assert payload["provider_governance"]["jin10_public_macro"]["activation_policy"] == "default_enabled"


def test_d16_dimension_scoped_run_persists_route_breakdown_topics_and_window(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path,
) -> None:
    monkeypatch.setattr(
        dimension_module,
        "fetch_d16_fast_context",
        lambda target_context: runtime_payloads.D16RuntimePayload(
            macro_bundle={
                "target_context": target_context,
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
                        "event_id": "policy-001",
                        "event_time": "2026-04-19T05:00:00+00:00",
                        "region": "Global",
                        "category": "policy",
                        "title": "Tariff rhetoric may keep export-sensitive sectors volatile",
                        "source": "macro_note",
                    },
                ],
                "macro_releases": [
                    {"text": "Fed speakers stressed patience and data dependence.", "event_time": "2026-04-19T02:00:00+00:00"}
                ],
                "policy_risk_events": [
                    {
                        "text": "Tariff rhetoric may keep export-sensitive sectors volatile.",
                        "event_time": "2026-04-19T05:00:00+00:00",
                    }
                ],
                "holiday_context": [],
                "background_explainers": [],
                "source_breakdown": [
                    {"source": "jin10_calendar", "type": "macro_release", "item_count": 1, "effective_item_count": 1},
                    {"source": "macro_note", "type": "policy_or_geopolitical", "item_count": 1, "effective_item_count": 1},
                ],
                "top_topics": [
                    {
                        "topic": "Fed guidance",
                        "topic_scope": "market_wide",
                        "stance": "neutral_or_mixed",
                        "mention_count": 1,
                    }
                ],
                "linked_d9_event_ids": [],
                "uncertainty_flags": ["linked_d9_event_ids_unavailable_d9_digest"],
                "coverage_window": {
                    "start": "2026-04-16T09:30:00+00:00",
                    "end": "2026-04-19T09:30:00+00:00",
                },
            },
            provider_attempts=[],
            source_providers=["jin10_public_macro"],
        ),
    )

    result = run_collection("600519", root=tmp_path, selected_dimensions=["D16"])
    payload = json.loads((tmp_path / f"runs/{result['run_id']}/dimensions/D16_external_macro_events_index.json").read_text(encoding="utf-8"))

    assert payload["coverage_window"] == {"start": "2026-04-16T09:30:00+00:00", "end": "2026-04-19T09:30:00+00:00"}
    assert payload["source_breakdown"] == [
        {"source": "jin10_calendar", "type": "macro_release", "item_count": 1, "effective_item_count": 1},
        {"source": "macro_note", "type": "policy_or_geopolitical", "item_count": 1, "effective_item_count": 1},
    ]
    assert payload["top_topics"] == [
        {
            "topic": "Fed guidance",
            "topic_scope": "market_wide",
            "stance": "neutral_or_mixed",
            "mention_count": 1,
            "llm_digest": None,
        }
    ]
    assert payload["linked_d9_event_ids"] == []


def test_d16_dimension_owned_enrich_entrypoint_preserves_pending_semantics(
    monkeypatch: pytest.MonkeyPatch,
    fake_target_context: TargetContext,
) -> None:
    reset_runtime_route_failure_memory()
    recent_time = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
    macro_bundle = {
        "target_context": fake_target_context,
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
    monkeypatch.setattr(runtime_surface, "fetch_jin10_xnews_detail", lambda _article_id: {})

    payload = enrich_d16_fast_context(fake_target_context, macro_bundle)

    assert payload.macro_bundle["enrich_pending"] == []
    assert "jin10_xnews_detail_enrich_pending" not in payload.macro_bundle["uncertainty_flags"]
    assert "jin10_xnews_detail_source_gap" in payload.macro_bundle["uncertainty_flags"]
    assert [attempt.outcome for attempt in payload.provider_attempts] == ["insufficient"]


def test_d16_runtime_surface_keeps_local_holiday_closure_context_for_a_share_targets(
    monkeypatch: pytest.MonkeyPatch,
    fake_target_context: TargetContext,
) -> None:
    monkeypatch.setattr(runtime_surface, "_jin10_window_dates", lambda **_: ["2026-04-19"])
    monkeypatch.setattr(runtime_surface, "fetch_jin10_calendar", lambda _date: [])
    monkeypatch.setattr(runtime_surface, "fetch_jin10_events", lambda _date: [])
    monkeypatch.setattr(runtime_surface, "fetch_jin10_flash", lambda page=1: [])
    monkeypatch.setattr(
        runtime_surface,
        "fetch_jin10_holidays",
        lambda: {
            "data": [
                {
                    "id": 1,
                    "country": "中国",
                    "exchange_name": "沪深及北交所",
                    "name": "劳动节",
                    "rest_note": "5月1日至5月5日休市，5月6日起照常开市。",
                    "date": "2026-04-20",
                },
                {
                    "id": 2,
                    "country": "英国",
                    "exchange_name": "伦敦证券交易所",
                    "name": "银行假日",
                    "rest_note": "休市一日。",
                    "date": "2026-04-20",
                },
            ]
        },
    )
    monkeypatch.setattr(runtime_surface, "fetch_jin10_xnews_listing", lambda section_id=53, page=1: [])

    bundle = runtime_surface._fetch_jin10_macro_bundle(fake_target_context)

    assert any("沪深及北交所" in item["text"] for item in bundle["holiday_context"])
    holiday_events = [event for event in bundle["events"] if event.get("category") == "holiday"]
    assert any("沪深及北交所" in str(event.get("title")) for event in holiday_events)
    assert any("休市" in str(event.get("summary") or "") for event in holiday_events)



def test_d16_runtime_surface_keeps_xnews_enrich_pending_when_listing_already_has_metadata(
    monkeypatch: pytest.MonkeyPatch,
    fake_target_context: TargetContext,
) -> None:
    monkeypatch.setattr(runtime_surface, "_jin10_window_dates", lambda **_: ["2026-04-19"])
    monkeypatch.setattr(
        runtime_surface,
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
    monkeypatch.setattr(runtime_surface, "fetch_jin10_events", lambda _date: [])
    monkeypatch.setattr(runtime_surface, "fetch_jin10_flash", lambda page=1: [])
    monkeypatch.setattr(runtime_surface, "fetch_jin10_holidays", lambda: {})
    monkeypatch.setattr(
        runtime_surface,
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
    monkeypatch.setattr(runtime_surface, "fetch_jin10_jiedu", lambda _data_id: pytest.fail("sync jiedu enrich should not run"))
    monkeypatch.setattr(runtime_surface, "fetch_jin10_xnews_detail", lambda _article_id: pytest.fail("sync xnews detail enrich should not run"))

    bundle = runtime_surface._fetch_jin10_macro_bundle(fake_target_context)

    assert bundle["background_explainers"][0]["text"].startswith("Macro explainer title")
    assert "jin10_xnews_detail_enrich_pending" in bundle["uncertainty_flags"]
    assert bundle["enrich_pending"] == ["jin10_jiedu", "jin10_xnews_detail"]



def test_d16_runtime_surface_hydrates_titleless_xnews_listing_via_sync_detail_fallback(
    monkeypatch: pytest.MonkeyPatch,
    fake_target_context: TargetContext,
) -> None:
    monkeypatch.setattr(runtime_surface, "_jin10_window_dates", lambda **_: ["2026-04-19"])
    monkeypatch.setattr(
        runtime_surface,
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
    monkeypatch.setattr(runtime_surface, "fetch_jin10_events", lambda _date: [])
    monkeypatch.setattr(runtime_surface, "fetch_jin10_flash", lambda page=1: [])
    monkeypatch.setattr(runtime_surface, "fetch_jin10_holidays", lambda: {})
    monkeypatch.setattr(
        runtime_surface,
        "fetch_jin10_xnews_listing",
        lambda section_id=53, page=1: [
            {"article_id": "1001", "title": None, "url": "https://example.test/xnews-1001"},
            {"article_id": "1002", "title": None, "url": "https://example.test/xnews-1002"},
        ],
    )
    monkeypatch.setattr(
        runtime_surface,
        "fetch_jin10_xnews_detail",
        lambda article_id: {
            "article_id": str(article_id),
            "title": f"Macro explainer {article_id}",
            "summary": f"Detail summary for {article_id}",
            "published_at": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
            "url": f"https://example.test/details/{article_id}",
        },
    )

    bundle = runtime_surface._fetch_jin10_macro_bundle(fake_target_context)

    assert [item["text"] for item in bundle["background_explainers"]] == [
        "Macro explainer 1001 | Detail summary for 1001",
        "Macro explainer 1002 | Detail summary for 1002",
    ]
    assert all(item["event_time"] for item in bundle["background_explainers"])
    assert "jin10_xnews_detail_enrich_pending" not in bundle["uncertainty_flags"]
    assert bundle["enrich_pending"] == ["jin10_jiedu"]
