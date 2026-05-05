from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any, Mapping

from finance_data_collector.dimensions.base import (
    DigestDimensionSidecar,
    StructuredDimensionArtifact,
    build_digest_sidecar,
    build_structured_artifact,
    mapping_or_empty,
    write_digest_markdown,
    write_digest_sidecar,
)
from finance_data_collector.enums import CoverageStatus
from finance_data_collector.models.identity import TargetContext

DECONTAMINATION_REASON = (
    "Task 6 decontamination removed the legacy implementation; this dimension remains unavailable "
    "until its dedicated V3 rebuild lands."
)


def decontamination_reason(dimension_id: str, detail: str | None = None) -> str:
    message = f"{dimension_id} is intentionally withheld after Phase-1 decontamination. {DECONTAMINATION_REASON}"
    if detail:
        return f"{message} {detail}"
    return message


def build_decontaminated_structured_artifact(
    *,
    dimension_id: str,
    slug: str,
    title: str,
    target_context: TargetContext,
    run_id: str,
    as_of: datetime | None = None,
    data: Mapping[str, Any] | None = None,
    missing_reasons: list[str] | None = None,
) -> StructuredDimensionArtifact:
    return build_structured_artifact(
        dimension_id=dimension_id,
        slug=slug,
        title=title,
        target_context=target_context,
        run_id=run_id,
        as_of=as_of,
        coverage_status=CoverageStatus.SOURCE_GAP,
        data=mapping_or_empty(data),
        missing_reasons=missing_reasons or [decontamination_reason(dimension_id)],
    )


def build_not_applicable_decontaminated_artifact(
    *,
    dimension_id: str,
    slug: str,
    title: str,
    target_context: TargetContext,
    run_id: str,
    as_of: datetime | None = None,
    data: Mapping[str, Any] | None = None,
    missing_reason: str,
) -> StructuredDimensionArtifact:
    return build_structured_artifact(
        dimension_id=dimension_id,
        slug=slug,
        title=title,
        target_context=target_context,
        run_id=run_id,
        as_of=as_of,
        coverage_status=CoverageStatus.NOT_APPLICABLE,
        data=mapping_or_empty(data),
        missing_reasons=[missing_reason],
    )


def build_decontaminated_digest(
    *,
    dimension_id: str,
    artifact_slug: str,
    title: str,
    digest_filename: str,
    sidecar_filename: str,
    target_context: TargetContext,
    run_id: str,
    output_dir: Path | str,
    as_of: datetime | None = None,
    derived_metrics: Mapping[str, Any] | None = None,
    missing_reasons: list[str] | None = None,
    overview: str | None = None,
) -> tuple[Path, DigestDimensionSidecar]:
    reasons = missing_reasons or [decontamination_reason(dimension_id)]
    metrics = dict(mapping_or_empty(derived_metrics))
    metrics.setdefault('retained_entry_count', 0)
    sidecar = build_digest_sidecar(
        dimension_id=dimension_id,
        artifact_slug=artifact_slug,
        title=title,
        digest_filename=digest_filename,
        sidecar_filename=sidecar_filename,
        target_context=target_context,
        run_id=run_id,
        as_of=as_of,
        coverage_status=CoverageStatus.SOURCE_GAP,
        source_providers=(),
        entries=(),
        derived_metrics=metrics,
        missing_reasons=reasons,
    )
    digest_path = write_digest_markdown(
        output_dir,
        artifact_id=sidecar.metadata.artifact_id,
        digest_ref=sidecar.metadata.digest_ref,
        title=sidecar.metadata.title,
        as_of=as_of,
        overview=overview or reasons[0],
        sections=[('Retained items', ['No retained items.'])],
    )
    write_digest_sidecar(output_dir, sidecar=sidecar)
    return digest_path, sidecar
