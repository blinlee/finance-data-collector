from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any, Mapping, Sequence

from finance_data_collector.dimensions.base import (
    DigestDimensionSidecar,
    build_digest_entry,
    build_digest_sidecar,
    ensure_derived_metrics_reserve,
    list_of_mappings_or_empty,
    list_of_non_empty_strings_or_empty,
    mapping_or_empty,
    merge_provider_ids,
    render_digest_entry_markdown,
    write_digest_markdown,
    write_digest_sidecar,
)
from finance_data_collector.enums import CoverageStatus
from finance_data_collector.models.identity import TargetContext
from finance_data_collector.providers.jin10 import clean_jin10_string_list, clean_jin10_text


CANONICAL_DIGEST_FILENAME = "D16_external_macro_geopolitical_context.md"
CANONICAL_SIDECAR_FILENAME = "D16_external_macro_events_index.json"


def _string_or_none(value: Any) -> str | None:
    return clean_jin10_text(value)


def _normalize_string_list(value: Any) -> list[str]:
    return clean_jin10_string_list(value)


def _normalize_event_entries(events: Sequence[Mapping[str, Any]] | None) -> list:
    normalized = []
    for idx, item in enumerate(list_of_mappings_or_empty(events), start=1):
        title = _string_or_none(item.get("title"))
        source = _string_or_none(item.get("source"))
        if title is None or source is None:
            continue
        entry_id = _string_or_none(item.get("event_id")) or f"macro-event-{idx:03d}"
        normalized.append(
            build_digest_entry(
                entry_id=entry_id,
                title=title,
                source=source,
                event_time=_string_or_none(item.get("event_time")),
                region=_string_or_none(item.get("region")),
                category=_string_or_none(item.get("category")),
                summary=_string_or_none(item.get("summary")),
                impact_channels=_normalize_string_list(item.get("impact_channels")),
                affected_markets=_normalize_string_list(item.get("affected_markets")),
                evidence_refs=item.get("evidence_refs"),
                derived_metrics=item.get("derived_metrics"),
                reserve_metric_keys=["global_risk_bias", "urgency_score"],
            )
        )
    return normalized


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


def _section_lines(items: Sequence[str], *, fallback: str | None = "No retained items.") -> list[str]:
    normalized = [item for item in list_of_non_empty_strings_or_empty(items)]
    if normalized:
        return [f"- {item}" for item in normalized]
    if fallback is None:
        return []
    return [f"- {fallback}"]


def build_d16(
    macro_bundle: Mapping[str, Any],
    *,
    run_id: str,
    output_dir: Path | str,
    as_of: datetime | None = None,
) -> tuple[Path, DigestDimensionSidecar]:
    target_context = macro_bundle.get("target_context")
    if not isinstance(target_context, TargetContext):
        msg = "macro_bundle must include a TargetContext under 'target_context'"
        raise TypeError(msg)

    normalized_entries = _normalize_event_entries(macro_bundle.get("events"))
    macro_releases = _normalize_string_list(macro_bundle.get("macro_releases"))
    policy_risk_events = _normalize_string_list(macro_bundle.get("policy_risk_events"))
    holiday_context = _normalize_string_list(macro_bundle.get("holiday_context"))
    background_explainers = _normalize_string_list(macro_bundle.get("background_explainers"))

    section_coverage = {
        "macro_releases": CoverageStatus.AVAILABLE.value if (macro_releases or any(entry.category == "macro_release" for entry in normalized_entries)) else CoverageStatus.SOURCE_GAP.value,
        "policy_or_geopolitical": CoverageStatus.AVAILABLE.value if (policy_risk_events or any(entry.category != "macro_release" for entry in normalized_entries)) else CoverageStatus.SOURCE_GAP.value,
        "holiday_time_context": CoverageStatus.AVAILABLE.value if holiday_context else CoverageStatus.SOURCE_GAP.value,
        "background_explainers": CoverageStatus.AVAILABLE.value if background_explainers else CoverageStatus.SOURCE_GAP.value,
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

    top_level_metrics = ensure_derived_metrics_reserve(
        mapping_or_empty(macro_bundle.get("derived_metrics")),
        reserve_keys=["global_risk_bias", "urgency_score"],
    )
    top_level_metrics["section_coverage"] = section_coverage

    sidecar = build_digest_sidecar(
        dimension_id="D16",
        artifact_slug="external_macro_geopolitical_context",
        title="External Macro / Geopolitical Context",
        digest_filename=CANONICAL_DIGEST_FILENAME,
        sidecar_filename=CANONICAL_SIDECAR_FILENAME,
        target_context=target_context,
        run_id=run_id,
        as_of=as_of,
        coverage_status=coverage_status,
        source_providers=merge_provider_ids(
            _entry_source_providers(normalized_entries),
            macro_bundle.get("attempted_providers"),
        ),
        entries=normalized_entries,
        derived_metrics=top_level_metrics,
        missing_reasons=missing_reasons,
        uncertainty_flags=list_of_non_empty_strings_or_empty(macro_bundle.get("uncertainty_flags")),
    )

    macro_event_lines: list[str] = []
    for entry in sidecar.entries:
        if entry.category == "macro_release":
            macro_event_lines.extend(render_digest_entry_markdown(entry))
            macro_event_lines.append("")
    if macro_event_lines:
        macro_event_lines.pop()

    policy_event_lines: list[str] = []
    for entry in sidecar.entries:
        if entry.category != "macro_release":
            policy_event_lines.extend(render_digest_entry_markdown(entry))
            policy_event_lines.append("")
    if policy_event_lines:
        policy_event_lines.pop()

    digest_path = write_digest_markdown(
        output_dir,
        artifact_id=sidecar.metadata.artifact_id,
        digest_ref=sidecar.metadata.digest_ref,
        title=sidecar.metadata.title,
        as_of=as_of,
        overview=_string_or_none(macro_bundle.get("overview"))
        or "Digest-first external context summarises what happened, why it matters, and which markets it can hit.",
        sections=[
            (
                "External context overview",
                [f"- Coverage status: {sidecar.coverage_status.value}"]
                + [f"- Global risk bias: {top_level_metrics['global_risk_bias']}"]
                + [f"- Urgency score: {top_level_metrics['urgency_score']}"],
            ),
            (
                "Macro releases and interpretation",
                _section_lines(
                    macro_releases,
                    fallback=None if macro_event_lines else "No retained macro-release notes.",
                )
                + ([""] + macro_event_lines if macro_event_lines else []),
            ),
            (
                "Policy / geopolitical / risk events",
                _section_lines(
                    policy_risk_events,
                    fallback=None if policy_event_lines else "No retained policy/geopolitical notes.",
                )
                + ([""] + policy_event_lines if policy_event_lines else []),
            ),
            (
                "Holiday / time context",
                _section_lines(holiday_context, fallback="No special holiday/time context retained."),
            ),
            (
                "Background explainers",
                _section_lines(background_explainers, fallback="No long-form background explainers retained."),
            ),
        ],
    )
    write_digest_sidecar(output_dir, sidecar=sidecar)

    return digest_path, sidecar
