from __future__ import annotations

from copy import deepcopy
from datetime import datetime, timedelta, timezone
from pathlib import Path
import re
from typing import TYPE_CHECKING, Any, Mapping, Sequence

from pydantic import Field, field_validator, model_validator

from finance_data_collector.dimensions.base import (
    ArtifactSource,
    DigestSidecarMetadata,
    DigestSourceBreakdown,
    DigestTopTopic,
    digest_artifact_naming,
    ensure_derived_metrics_reserve,
    list_of_mappings_or_empty,
    list_of_non_empty_strings_or_empty,
    mapping_or_empty,
    merge_provider_ids,
    retain_sources,
    write_digest_markdown,
    write_digest_sidecar,
)
from finance_data_collector.enums import CoverageStatus
from finance_data_collector.models.common import ContractModel
from finance_data_collector.models.identity import TargetContext
from finance_data_collector.providers.base import FallbackContext
from finance_data_collector.providers.governance import provider_governance_details
from finance_data_collector.providers.jin10 import clean_jin10_string_list, clean_jin10_text

if TYPE_CHECKING:
    from finance_data_collector.runtime.support.payloads import D16RuntimePayload

SCHEMA_VERSION = "2026-04-19.shared-runtime-v1"
CANONICAL_DIGEST_FILENAME = "D16_external_macro_geopolitical_context.md"
CANONICAL_SIDECAR_FILENAME = "D16_external_macro_events_index.json"
D16_DERIVED_KEYS = ["global_risk_bias", "urgency_score"]
D16_KEY_UPCOMING_LOOKAHEAD = timedelta(hours=72)


class D16SidecarEntry(ContractModel):
    event_id: str
    title: str
    source: str
    md_anchor: str
    event_time: str | None = None
    region: str | None = None
    category: str | None = None
    summary: str | None = None
    impact_channels: list[str] = Field(default_factory=list)
    affected_markets: list[str] = Field(default_factory=list)
    evidence_refs: list[str] = Field(default_factory=list)
    derived_metrics: dict[str, Any] = Field(default_factory=dict)
    uncertainty_flags: list[str] = Field(default_factory=list)

    @field_validator("event_id", "title", "source")
    @classmethod
    def validate_non_blank(cls, value: str) -> str:
        if not value:
            raise ValueError("D16 sidecar entry fields must not be blank")
        return value

    @field_validator("md_anchor")
    @classmethod
    def validate_anchor(cls, value: str) -> str:
        if not value or not value.startswith("#"):
            raise ValueError("D16 md_anchor must be a markdown/hash anchor")
        return value


class D16ExternalContextSidecar(ContractModel):
    schema_version: str = SCHEMA_VERSION
    run_id: str
    artifact_id: str
    dimension_id: str = "D16"
    metadata: DigestSidecarMetadata
    coverage_status: CoverageStatus
    sources: list[ArtifactSource] = Field(default_factory=list)
    entries: list[D16SidecarEntry] = Field(default_factory=list)
    source_breakdown: list[DigestSourceBreakdown] = Field(default_factory=list)
    top_topics: list[DigestTopTopic] = Field(default_factory=list)
    linked_d9_event_ids: list[str] = Field(default_factory=list)
    coverage_window: dict[str, str] | None = None
    derived_metrics: dict[str, Any] = Field(default_factory=dict)
    missing_reasons: list[str] = Field(default_factory=list)
    uncertainty_flags: list[str] = Field(default_factory=list)
    enrich_pending: list[str] = Field(default_factory=list)
    fallback_used: bool = False
    provider_governance: dict[str, dict[str, Any]] = Field(default_factory=dict)
    fallback: FallbackContext | None = None

    @model_validator(mode="after")
    def validate_alignment(self) -> "D16ExternalContextSidecar":
        if self.run_id != self.metadata.run_id:
            raise ValueError("run_id must align with metadata.run_id")
        if self.artifact_id != self.metadata.artifact_id:
            raise ValueError("artifact_id must align with metadata.artifact_id")
        if self.dimension_id != self.metadata.dimension_id:
            raise ValueError("dimension_id must align with metadata.dimension_id")
        return self


def _string_or_none(value: Any) -> str | None:
    return clean_jin10_text(value)


def _normalize_string_list(value: Any) -> list[str]:
    return clean_jin10_string_list(value)


def _anchor_name(value: str) -> str:
    anchor = re.sub(r"[^a-zA-Z0-9_-]+", "-", value).strip("-").lower()
    return anchor or "d16-entry"


def _event_anchor(event_id: str, title: str) -> str:
    base = _string_or_none(event_id) or _string_or_none(title) or "d16-entry"
    return f"#{_anchor_name(base)}"


def _entry_summary(value: Any, *, title: str | None) -> str | None:
    summary = _string_or_none(value)
    if summary is not None:
        return summary
    return _string_or_none(title)


def _metrics(value: Any) -> dict[str, Any]:
    return ensure_derived_metrics_reserve(mapping_or_empty(value), reserve_keys=D16_DERIVED_KEYS)


def _neutral_holiday_context_item(
    *,
    target_context: TargetContext,
    coverage_window: Mapping[str, Any] | None,
) -> dict[str, str | None]:
    return {
        "text": (
            "未来72小时未观察到影响A/H交易时段的主要节假日休市安排。"
            if target_context.market.value in {"cn_a", "hk"}
            else "No major market-holiday timing mismatch was observed within the next 72 hours."
        ),
        "event_time": _string_or_none((coverage_window or {}).get("end")),
    }


def _non_negative_int(value: Any) -> int:
    try:
        parsed = int(value)
    except (TypeError, ValueError):
        return 0
    return max(parsed, 0)


def _normalize_source_breakdown(value: Any) -> list[DigestSourceBreakdown]:
    normalized: list[DigestSourceBreakdown] = []
    for item in list_of_mappings_or_empty(value):
        source = _string_or_none(item.get("source"))
        entry_type = _string_or_none(item.get("type"))
        if source is None or entry_type is None:
            continue
        normalized.append(
            DigestSourceBreakdown(
                source=source,
                type=entry_type,
                item_count=_non_negative_int(item.get("item_count")),
                effective_item_count=_non_negative_int(item.get("effective_item_count")),
            )
        )
    return normalized


def _normalize_top_topics(value: Any) -> list[DigestTopTopic]:
    normalized: list[DigestTopTopic] = []
    for item in list_of_mappings_or_empty(value):
        topic = _string_or_none(item.get("topic"))
        topic_scope = _string_or_none(item.get("topic_scope"))
        if topic is None or topic_scope is None:
            continue
        normalized.append(
            DigestTopTopic(
                topic=topic,
                topic_scope=topic_scope,
                stance=_string_or_none(item.get("stance")) or "neutral_or_mixed",
                mention_count=_non_negative_int(item.get("mention_count")),
                llm_digest=_string_or_none(item.get("llm_digest")),
            )
        )
    return normalized


def _normalize_provider_governance(value: Any) -> dict[str, dict[str, Any]]:
    if not isinstance(value, Mapping):
        return {}
    normalized: dict[str, dict[str, Any]] = {}
    for provider_id, payload in value.items():
        if not isinstance(provider_id, str) or not provider_id.strip() or not isinstance(payload, Mapping):
            continue
        normalized[provider_id.strip()] = dict(payload)
    return normalized


def _normalize_coverage_window(value: Any, *, as_of: datetime | None = None) -> dict[str, str] | None:
    payload = mapping_or_empty(value)
    start = _string_or_none(payload.get("start"))
    end = _string_or_none(payload.get("end"))
    if start and end:
        return {"start": start, "end": end}
    if as_of is None:
        return None
    return {
        "start": (as_of - timedelta(hours=72)).isoformat(),
        "end": as_of.isoformat(),
    }


def _parse_datetime_like(value: Any) -> datetime | None:
    text = _string_or_none(value)
    if text is None:
        return None
    try:
        parsed = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def _coverage_bounds(coverage_window: Mapping[str, Any] | None) -> tuple[datetime, datetime] | None:
    if not coverage_window:
        return None
    start = _parse_datetime_like(coverage_window.get("start"))
    end = _parse_datetime_like(coverage_window.get("end"))
    if start is None or end is None or start > end:
        return None
    return start, end


def _is_within_coverage_window(
    event_time: Any,
    coverage_window: Mapping[str, Any] | None,
    *,
    lookahead: timedelta | None = None,
) -> bool:
    bounds = _coverage_bounds(coverage_window)
    if bounds is None:
        return True
    observed_at = _parse_datetime_like(event_time)
    if observed_at is None:
        return False
    if bounds[0] <= observed_at <= bounds[1]:
        return True
    if lookahead is not None and observed_at > bounds[1]:
        return observed_at <= bounds[1] + lookahead
    return False


def _section_entry_counts(entries: Sequence[D16SidecarEntry]) -> dict[str, int]:
    counts = {
        "macro_releases": 0,
        "policy_or_geopolitical": 0,
        "holiday_time_context": 0,
        "background_explainers": 0,
    }
    for entry in entries:
        if entry.category == "macro_release":
            counts["macro_releases"] += 1
        elif entry.category == "holiday":
            counts["holiday_time_context"] += 1
        elif entry.category == "background_explainer":
            counts["background_explainers"] += 1
        else:
            counts["policy_or_geopolitical"] += 1
    return counts


def _normalize_section_items(value: Any) -> list[dict[str, str | None]]:
    normalized: list[dict[str, str | None]] = []
    if not isinstance(value, Sequence) or isinstance(value, (str, bytes, bytearray)):
        return normalized
    for item in value:
        if isinstance(item, Mapping):
            text = (
                _string_or_none(item.get("text"))
                or _string_or_none(item.get("title"))
                or _string_or_none(item.get("summary"))
            )
            event_time = (
                _string_or_none(item.get("event_time"))
                or _string_or_none(item.get("time"))
                or _string_or_none(item.get("date"))
            )
        else:
            text = _string_or_none(item)
            event_time = None
        if text is None:
            continue
        normalized.append({"text": text, "event_time": event_time})
    return normalized



def _filter_section_items(
    items: Sequence[Mapping[str, str | None]],
    *,
    coverage_window: Mapping[str, Any] | None,
    include_key_upcoming: bool = False,
) -> list[dict[str, str | None]]:
    lookahead = D16_KEY_UPCOMING_LOOKAHEAD if include_key_upcoming else None
    return [
        {"text": item.get("text"), "event_time": item.get("event_time")}
        for item in items
        if _is_within_coverage_window(item.get("event_time"), coverage_window, lookahead=lookahead)
    ]



def _normalize_event_entries(events: Sequence[Mapping[str, Any]] | None) -> list[D16SidecarEntry]:
    normalized: list[D16SidecarEntry] = []
    seen_event_ids: set[str] = set()
    for idx, item in enumerate(list_of_mappings_or_empty(events), start=1):
        title = _string_or_none(item.get("title"))
        source = _string_or_none(item.get("source"))
        if title is None or source is None:
            continue
        event_id = _string_or_none(item.get("event_id")) or f"d16-event-{idx:03d}"
        if event_id in seen_event_ids:
            continue
        seen_event_ids.add(event_id)
        normalized.append(
            D16SidecarEntry(
                event_id=event_id,
                title=title,
                source=source,
                md_anchor=_event_anchor(event_id, title),
                event_time=_string_or_none(item.get("event_time")),
                region=_string_or_none(item.get("region")),
                category=_string_or_none(item.get("category")),
                summary=_entry_summary(item.get("summary"), title=title),
                impact_channels=_normalize_string_list(item.get("impact_channels")),
                affected_markets=_normalize_string_list(item.get("affected_markets")),
                evidence_refs=_normalize_string_list(item.get("evidence_refs")),
                derived_metrics=_metrics(item.get("derived_metrics")),
                uncertainty_flags=_normalize_string_list(item.get("uncertainty_flags")),
            )
        )
    return normalized


def _filter_event_entries(
    entries: Sequence[D16SidecarEntry],
    *,
    coverage_window: Mapping[str, Any] | None,
) -> list[D16SidecarEntry]:
    return [
        entry
        for entry in entries
        if _is_within_coverage_window(
            entry.event_time,
            coverage_window,
            lookahead=D16_KEY_UPCOMING_LOOKAHEAD if entry.category == "holiday" else None,
        )
    ]



def _source_breakdown_counts(entries: Sequence[D16SidecarEntry]) -> dict[tuple[str, str], int]:
    counts: dict[tuple[str, str], int] = {}
    for entry in entries:
        entry_type = "policy_or_geopolitical"
        if entry.category == "macro_release":
            entry_type = "macro_release"
        elif entry.category == "holiday":
            entry_type = "holiday_time_context"
        elif entry.category == "background_explainer":
            entry_type = "background_explainer"
        counts[(entry.source, entry_type)] = counts.get((entry.source, entry_type), 0) + 1
    return counts



def _reconcile_source_breakdown(
    provided: Sequence[DigestSourceBreakdown],
    *,
    raw_entries: Sequence[D16SidecarEntry],
    filtered_entries: Sequence[D16SidecarEntry],
) -> list[DigestSourceBreakdown]:
    if provided and len(raw_entries) == len(filtered_entries):
        return list(provided)

    raw_counts = _source_breakdown_counts(raw_entries)
    effective_counts = _source_breakdown_counts(filtered_entries)
    normalized: list[DigestSourceBreakdown] = []
    seen: set[tuple[str, str]] = set()

    for item in provided:
        key = (item.source, item.type)
        seen.add(key)
        normalized.append(
            DigestSourceBreakdown(
                source=item.source,
                type=item.type,
                item_count=item.item_count,
                effective_item_count=effective_counts.get(key, 0),
            )
        )

    for key, item_count in raw_counts.items():
        if key in seen:
            continue
        normalized.append(
            DigestSourceBreakdown(
                source=key[0],
                type=key[1],
                item_count=item_count,
                effective_item_count=effective_counts.get(key, 0),
            )
        )

    return sorted(normalized, key=lambda item: (-item.effective_item_count, item.source, item.type))



def _recompute_top_topics(entries: Sequence[D16SidecarEntry]) -> list[DigestTopTopic]:
    grouped: dict[str, dict[str, Any]] = {}
    for entry in entries:
        topic = {
            "macro_release": "Macro releases",
            "holiday": "Holiday timing",
            "background_explainer": "Background explainers",
        }.get(entry.category or "", "Policy / geopolitical shocks")
        bucket = grouped.setdefault(
            topic,
            {
                "topic": topic,
                "topic_scope": "market_wide",
                "stance": entry.derived_metrics.get("global_risk_bias") or "neutral_or_mixed",
                "mention_count": 0,
            },
        )
        bucket["mention_count"] += 1
    return [
        DigestTopTopic(**payload)
        for payload in sorted(grouped.values(), key=lambda item: (-item["mention_count"], item["topic"]))[:4]
    ]



def _linked_d9_uncertainty_flags(status: str | None, linked_ids: Sequence[str]) -> list[str]:
    if linked_ids:
        return []
    if status == "d9_digest_unavailable":
        return ["linked_d9_event_ids_unavailable_d9_digest"]
    if status == "linker_not_implemented":
        return ["linked_d9_event_ids_unavailable_linker_not_implemented"]
    return []



def _entry_source_providers(entries: Sequence[Any] | None) -> list[str]:
    providers: list[str] = []
    seen: set[str] = set()
    for item in entries or ():
        provider_id = None
        if isinstance(item, Mapping):
            provider_id = _string_or_none(item.get("provider_id")) or _string_or_none(item.get("source"))
        else:
            provider_id = _string_or_none(getattr(item, "source", None))
        if provider_id is None or provider_id in seen:
            continue
        seen.add(provider_id)
        providers.append(provider_id)
    return providers


def _section_lines(items: Sequence[Mapping[str, str | None]], *, fallback: str | None = "- 暂无保留条目。") -> list[str]:
    lines = [f"- {item['text']}" for item in items if item.get("text")]
    return lines or ([fallback] if fallback is not None else [])


def _render_entry(entry: D16SidecarEntry) -> list[str]:
    anchor = entry.md_anchor.lstrip("#")
    lines: list[str] = [f'<a id="{anchor}"></a>', f"- **{entry.title}**"]
    meta_bits = [bit for bit in [entry.event_time, entry.region, entry.source] if bit]
    if meta_bits:
        lines.append(f"  - 时间 / 区域 / 来源：{' | '.join(meta_bits)}")
    if entry.summary:
        lines.append(f"  - 摘要：{entry.summary}")
    if entry.impact_channels:
        lines.append(f"  - 影响通道：{', '.join(entry.impact_channels)}")
    if entry.affected_markets:
        lines.append(f"  - 影响市场：{', '.join(entry.affected_markets)}")
    if any(entry.derived_metrics.get(key) is not None for key in D16_DERIVED_KEYS):
        bits = []
        if entry.derived_metrics.get("global_risk_bias") is not None:
            bits.append(f"global_risk_bias={entry.derived_metrics['global_risk_bias']}")
        if entry.derived_metrics.get("urgency_score") is not None:
            bits.append(f"urgency_score={entry.derived_metrics['urgency_score']}")
        if bits:
            lines.append(f"  - 派生指标：{', '.join(bits)}")
    if entry.evidence_refs:
        lines.append(f"  - evidence_refs：{', '.join(entry.evidence_refs)}")
    if entry.uncertainty_flags:
        lines.append(f"  - uncertainty_flags：{', '.join(entry.uncertainty_flags)}")
    return lines


def build_d16(
    macro_bundle: Mapping[str, Any],
    *,
    run_id: str,
    output_dir: Path | str,
    as_of: datetime | None = None,
) -> tuple[Path, D16ExternalContextSidecar]:
    target_context = macro_bundle.get("target_context")
    if not isinstance(target_context, TargetContext):
        raise TypeError("macro_bundle must include a TargetContext under 'target_context'")

    coverage_window = _normalize_coverage_window(macro_bundle.get("coverage_window"), as_of=as_of)
    raw_entries = _normalize_event_entries(macro_bundle.get("events"))
    normalized_entries = _filter_event_entries(raw_entries, coverage_window=coverage_window)
    macro_releases = _filter_section_items(
        _normalize_section_items(macro_bundle.get("macro_releases")),
        coverage_window=coverage_window,
    )
    policy_risk_events = _filter_section_items(
        _normalize_section_items(macro_bundle.get("policy_risk_events")),
        coverage_window=coverage_window,
    )
    holiday_context = _filter_section_items(
        _normalize_section_items(macro_bundle.get("holiday_context")),
        coverage_window=coverage_window,
        include_key_upcoming=True,
    )
    if not holiday_context and _normalize_section_items(macro_bundle.get("holiday_context")):
        holiday_context = [_neutral_holiday_context_item(target_context=target_context, coverage_window=coverage_window)]
    background_explainers = _filter_section_items(
        _normalize_section_items(macro_bundle.get("background_explainers")),
        coverage_window=coverage_window,
    )
    section_entry_counts = _section_entry_counts(normalized_entries)
    section_coverage = {
        "macro_releases": CoverageStatus.AVAILABLE.value if (macro_releases or section_entry_counts["macro_releases"]) else CoverageStatus.SOURCE_GAP.value,
        "policy_or_geopolitical": CoverageStatus.AVAILABLE.value if (policy_risk_events or section_entry_counts["policy_or_geopolitical"]) else CoverageStatus.SOURCE_GAP.value,
        "holiday_time_context": CoverageStatus.AVAILABLE.value if (holiday_context or section_entry_counts["holiday_time_context"]) else CoverageStatus.SOURCE_GAP.value,
        "background_explainers": CoverageStatus.AVAILABLE.value if (background_explainers or section_entry_counts["background_explainers"]) else CoverageStatus.SOURCE_GAP.value,
    }
    available_sections = [name for name, status in section_coverage.items() if status == CoverageStatus.AVAILABLE.value]
    if available_sections and len(available_sections) == len(section_coverage):
        coverage_status = CoverageStatus.AVAILABLE
    elif available_sections:
        coverage_status = CoverageStatus.PARTIAL
    else:
        coverage_status = CoverageStatus.SOURCE_GAP

    missing_reasons = []
    if coverage_status is CoverageStatus.SOURCE_GAP:
        missing_reasons = ["external macro/policy route did not return usable context"]
    elif coverage_status is CoverageStatus.PARTIAL:
        missing_reasons = [
            f"{section_name} remains source_gap against the frozen D16 digest skeleton"
            for section_name, status in section_coverage.items()
            if status != CoverageStatus.AVAILABLE.value
        ]

    top_level_metrics = _metrics(macro_bundle.get("derived_metrics"))
    top_level_metrics["section_coverage"] = section_coverage
    source_breakdown = _reconcile_source_breakdown(
        _normalize_source_breakdown(macro_bundle.get("source_breakdown")),
        raw_entries=raw_entries,
        filtered_entries=normalized_entries,
    )
    top_topics = (
        _normalize_top_topics(macro_bundle.get("top_topics"))
        if len(raw_entries) == len(normalized_entries)
        else _recompute_top_topics(normalized_entries)
    )
    linked_d9_event_ids = list_of_non_empty_strings_or_empty(macro_bundle.get("linked_d9_event_ids"))
    uncertainty_flags = list_of_non_empty_strings_or_empty(macro_bundle.get("uncertainty_flags"))
    uncertainty_flags.extend(
        _linked_d9_uncertainty_flags(
            _string_or_none(macro_bundle.get("linked_d9_event_ids_status")),
            linked_d9_event_ids,
        )
    )
    uncertainty_flags = list(dict.fromkeys(uncertainty_flags))
    naming = digest_artifact_naming(
        "D16",
        artifact_slug="external_macro_geopolitical_context",
        digest_filename=CANONICAL_DIGEST_FILENAME,
        sidecar_filename=CANONICAL_SIDECAR_FILENAME,
    )
    metadata = DigestSidecarMetadata(
        artifact_id=naming.artifact_id,
        dimension_id="D16",
        title="External Macro / Geopolitical Context",
        path=naming.sidecar.path,
        ref=naming.sidecar.ref,
        digest_ref=naming.digest.ref,
        run_id=run_id,
        generated_at=as_of or datetime.utcnow(),
        as_of=as_of,
        target_context=target_context,
    )
    source_provider_ids = merge_provider_ids(
        _entry_source_providers(macro_bundle.get("events")),
        macro_bundle.get("source_providers"),
        macro_bundle.get("attempted_providers"),
    )
    provider_governance = _normalize_provider_governance(macro_bundle.get("provider_governance"))
    if not provider_governance:
        provider_governance = {
            provider_id: provider_governance_details(provider_id, allow_unknown=True)
            for provider_id in source_provider_ids
        }
    enrich_pending = list_of_non_empty_strings_or_empty(macro_bundle.get("enrich_pending"))
    sidecar = D16ExternalContextSidecar(
        run_id=run_id,
        artifact_id=naming.artifact_id,
        metadata=metadata,
        coverage_status=coverage_status,
        sources=retain_sources(source_provider_ids),
        entries=normalized_entries,
        source_breakdown=source_breakdown,
        top_topics=top_topics,
        linked_d9_event_ids=linked_d9_event_ids,
        coverage_window=coverage_window,
        derived_metrics=top_level_metrics,
        missing_reasons=missing_reasons,
        uncertainty_flags=uncertainty_flags,
        enrich_pending=enrich_pending,
        fallback_used=bool(macro_bundle.get("fallback_used")),
        provider_governance=provider_governance,
    )

    grouped = {
        "macro_release": [entry for entry in sidecar.entries if entry.category == "macro_release"],
        "policy": [entry for entry in sidecar.entries if entry.category not in {"macro_release", "holiday", "background_explainer"}],
        "holiday": [entry for entry in sidecar.entries if entry.category == "holiday"],
        "explainer": [entry for entry in sidecar.entries if entry.category == "background_explainer"],
    }
    overview_lines = [
        f"- coverage_status: {sidecar.coverage_status.value}",
        f"- global_risk_bias: {top_level_metrics['global_risk_bias']}",
        f"- urgency_score: {top_level_metrics['urgency_score']}",
    ]
    if sidecar.coverage_window:
        overview_lines.append(
            f"- coverage_window: {sidecar.coverage_window['start']} → {sidecar.coverage_window['end']}"
        )
    if sidecar.uncertainty_flags:
        overview_lines.append(f"- uncertainty_flags: {', '.join(sidecar.uncertainty_flags)}")
    if sidecar.enrich_pending:
        overview_lines.append(f"- enrich_pending: {', '.join(sidecar.enrich_pending)}")

    sections = []
    for bucket, text_items, fallback in [
        ("macro_release", macro_releases, "- 暂无保留宏观发布条目。"),
        ("policy", policy_risk_events, "- 暂无保留政策 / 地缘 / 风险事件。"),
        ("holiday", holiday_context, "- 暂无保留 holiday / 时间上下文。"),
        ("explainer", background_explainers, "- 暂无保留背景解释。"),
    ]:
        lines = _section_lines(text_items, fallback=None if grouped[bucket] else fallback)
        if grouped[bucket]:
            if lines:
                lines.append("")
            for idx, entry in enumerate(grouped[bucket]):
                lines.extend(_render_entry(entry))
                if idx != len(grouped[bucket]) - 1:
                    lines.append("")
        sections.append(lines)

    digest_path = write_digest_markdown(
        output_dir,
        artifact_id=sidecar.metadata.artifact_id,
        digest_ref=sidecar.metadata.digest_ref,
        title=sidecar.metadata.title,
        generated_at=sidecar.metadata.generated_at,
        as_of=as_of,
        overview=_string_or_none(macro_bundle.get("overview"))
        or "Digest-first external context captures macro releases, policy / geopolitical shocks, holiday timing, and background explainers for A/H runtime interpretation.",
        sections=[
            ("本轮外部冲击总览", overview_lines),
            ("宏观发布与 jiedu", sections[0]),
            ("政策 / 地缘 / 风险事件", sections[1]),
            ("holiday / 时间上下文", sections[2]),
            ("长文解释与背景补证", sections[3]),
        ],
    )
    write_digest_sidecar(output_dir, sidecar=sidecar)
    return digest_path, sidecar


def representative_d16_macro_bundle(target_context: TargetContext) -> dict[str, Any]:
    return {
        "target_context": target_context,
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


def rehydrate_d16_macro_bundle(payload: Mapping[str, Any]) -> dict[str, Any]:
    target_context = TargetContext.model_validate(payload["metadata"]["target_context"])
    entries = deepcopy(payload.get("entries") or [])

    def section_items(category: str | None) -> list[dict[str, Any]]:
        normalized: list[dict[str, Any]] = []
        for entry in entries:
            if not isinstance(entry, Mapping):
                continue
            entry_category = entry.get("category")
            if category is None:
                if entry_category in {"macro_release", "holiday", "background_explainer"}:
                    continue
            elif entry_category != category:
                continue
            text = entry.get("title")
            summary = entry.get("summary")
            if isinstance(summary, str) and summary:
                text = f"{text} | {summary}" if isinstance(text, str) and text else summary
            if not isinstance(text, str) or not text:
                continue
            normalized.append({"text": text, "event_time": entry.get("event_time")})
        return normalized

    return {
        "target_context": target_context,
        "overview": "Digest-first external context captures macro releases, policy / geopolitical shocks, holiday timing, and background explainers for A/H runtime interpretation.",
        "events": entries,
        "macro_releases": section_items("macro_release"),
        "policy_risk_events": section_items(None),
        "holiday_context": section_items("holiday"),
        "background_explainers": section_items("background_explainer"),
        "source_breakdown": deepcopy(payload.get("source_breakdown") or []),
        "top_topics": deepcopy(payload.get("top_topics") or []),
        "linked_d9_event_ids": list(payload.get("linked_d9_event_ids") or []),
        "coverage_window": deepcopy(payload.get("coverage_window")),
        "derived_metrics": deepcopy(payload.get("derived_metrics") or {}),
        "uncertainty_flags": list(payload.get("uncertainty_flags") or []),
        "enrich_pending": list(payload.get("enrich_pending") or []),
        "fallback_used": bool(payload.get("fallback_used")),
        "provider_governance": deepcopy(payload.get("provider_governance") or {}),
        "source_providers": [
            source.get("provider_id")
            for source in payload.get("sources") or []
            if isinstance(source, Mapping) and source.get("provider_id")
        ] or list(payload.get("source_providers") or []),
        "attempted_providers": list(payload.get("attempted_providers") or []),
    }


def fetch_d16_fast_context(target_context: TargetContext) -> "D16RuntimePayload":
    from finance_data_collector.dimensions import d16_external_context_runtime as runtime_surface
    from finance_data_collector.runtime.support.governance import _attempt
    from finance_data_collector.runtime.support.payloads import D16RuntimePayload

    macro_bundle, d16_attempt = _attempt(
        "jin10_public_macro",
        lambda: runtime_surface._fetch_jin10_macro_bundle(target_context),
        detail="Jin10 public-only macro context route executed",
        route="_fetch_jin10_macro_bundle",
        memory_scope=target_context.canonical_id,
    )
    macro_bundle = macro_bundle or {
        **representative_d16_macro_bundle(target_context),
        "coverage_window": {
            "start": (datetime.now(timezone.utc) - timedelta(hours=72)).isoformat(),
            "end": datetime.now(timezone.utc).isoformat(),
        },
        "provider_governance": {"jin10_public_macro": provider_governance_details("jin10_public_macro")},
        "attempted_providers": ["jin10_public_macro"],
    }
    source_providers = list(macro_bundle.get("source_providers") or [])
    if not source_providers and (
        macro_bundle.get("events")
        or macro_bundle.get("macro_releases")
        or macro_bundle.get("policy_risk_events")
        or macro_bundle.get("holiday_context")
        or macro_bundle.get("background_explainers")
    ):
        source_providers = ["jin10_public_macro"]
    return D16RuntimePayload(
        macro_bundle=macro_bundle,
        provider_attempts=[d16_attempt],
        source_providers=source_providers,
    )


def enrich_d16_fast_context(target_context: TargetContext, macro_bundle: dict[str, Any]) -> "D16RuntimePayload":
    from finance_data_collector.dimensions import d16_external_context_runtime as runtime_surface
    from finance_data_collector.models.common import ProviderAttemptOutcome
    from finance_data_collector.runtime.support.governance import _attempt
    from finance_data_collector.runtime.support.parse import (
        _provider_attempt_outcome_value,
        _remove_string_flag,
        _unique_non_empty_strings,
    )
    from finance_data_collector.runtime.support.payloads import D16RuntimePayload

    enriched_bundle = deepcopy(macro_bundle)
    pending = _unique_non_empty_strings(enriched_bundle.get("enrich_pending"))
    uncertainty_flags = _unique_non_empty_strings(enriched_bundle.get("uncertainty_flags"))
    provider_attempts: list[Any] = []

    if "jin10_jiedu" in pending:
        _, jiedu_attempt = _attempt(
            "jin10_public_macro",
            lambda: runtime_surface._apply_d16_jiedu_enrich(enriched_bundle),
            detail="Jin10 jiedu staged enrich route executed",
            route="_fetch_d16_jiedu_enrich",
            memory_scope=target_context.canonical_id,
        )
        provider_attempts.append(jiedu_attempt)
        if _provider_attempt_outcome_value(jiedu_attempt) in {
            ProviderAttemptOutcome.AVAILABLE.value,
            ProviderAttemptOutcome.INSUFFICIENT.value,
        }:
            pending = _remove_string_flag(pending, "jin10_jiedu")
            uncertainty_flags = _remove_string_flag(uncertainty_flags, "jin10_jiedu_enrich_pending")
            if _provider_attempt_outcome_value(jiedu_attempt) == ProviderAttemptOutcome.INSUFFICIENT.value:
                uncertainty_flags = _unique_non_empty_strings(uncertainty_flags, ["jin10_jiedu_source_gap"])

    if "jin10_xnews_detail" in pending:
        _, xnews_attempt = _attempt(
            "jin10_public_macro",
            lambda: runtime_surface._apply_d16_xnews_detail_enrich(enriched_bundle),
            detail="Jin10 xnews-detail staged enrich route executed",
            route="_fetch_d16_xnews_detail_enrich",
            memory_scope=target_context.canonical_id,
        )
        provider_attempts.append(xnews_attempt)
        if _provider_attempt_outcome_value(xnews_attempt) in {
            ProviderAttemptOutcome.AVAILABLE.value,
            ProviderAttemptOutcome.INSUFFICIENT.value,
        }:
            pending = _remove_string_flag(pending, "jin10_xnews_detail")
            uncertainty_flags = _remove_string_flag(uncertainty_flags, "jin10_xnews_detail_enrich_pending")
            if _provider_attempt_outcome_value(xnews_attempt) == ProviderAttemptOutcome.INSUFFICIENT.value:
                uncertainty_flags = _unique_non_empty_strings(uncertainty_flags, ["jin10_xnews_detail_source_gap"])

    enriched_bundle["target_context"] = target_context
    enriched_bundle["enrich_pending"] = pending
    enriched_bundle["uncertainty_flags"] = uncertainty_flags
    enriched_bundle["provider_governance"] = {
        "jin10_public_macro": provider_governance_details("jin10_public_macro")
    }
    enriched_bundle["source_providers"] = _unique_non_empty_strings(
        enriched_bundle.get("source_providers"),
        ["jin10_public_macro"],
    )
    enriched_bundle["attempted_providers"] = _unique_non_empty_strings(
        enriched_bundle.get("attempted_providers"),
        ["jin10_public_macro"],
    )

    return D16RuntimePayload(
        macro_bundle=enriched_bundle,
        provider_attempts=provider_attempts,
        source_providers=list(enriched_bundle.get("source_providers") or []),
    )

def execute_d16_owner(context):
    from finance_data_collector.dimensions.contracts import DimensionExecutionTruth, DimensionOwnerResult
    from finance_data_collector.enums import RuntimeMode

    payload = fetch_d16_fast_context(context.target_context)
    macro_bundle = dict(payload.macro_bundle)
    macro_bundle.setdefault('source_providers', list(payload.source_providers))
    macro_bundle.setdefault(
        'attempted_providers',
        [attempt.provider for attempt in payload.provider_attempts if getattr(attempt, 'provider', None)],
    )
    _, sidecar = build_d16(
        macro_bundle,
        run_id=context.run_id,
        output_dir=context.output_dir,
        as_of=context.as_of,
    )
    return DimensionOwnerResult(
        artifact=sidecar,
        execution_truth=DimensionExecutionTruth(
            source_providers=list(payload.source_providers),
            provider_attempts=list(payload.provider_attempts),
            runtime_mode=RuntimeMode.REAL_FETCH,
        ),
    )
