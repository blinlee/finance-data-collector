from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any, Mapping, Sequence

from finance_data_collector.dimensions.base import DigestDimensionSidecar
from finance_data_collector.dimensions.decontaminated import build_decontaminated_digest, decontamination_reason
from finance_data_collector.models.identity import TargetContext


def build_d9(
    target_context: TargetContext,
    *,
    run_id: str,
    output_dir: Path | str,
    as_of: datetime | None = None,
    entries: Sequence[Mapping[str, Any]] | None = None,
    derived_metrics: Mapping[str, Any] | None = None,
    overview: str | None = None,
) -> tuple[Path, DigestDimensionSidecar]:
    return build_decontaminated_digest(
        dimension_id='D9',
        artifact_slug='news_events',
        title='News / Announcements / Events Digest',
        digest_filename='D9_news_events.md',
        sidecar_filename='D9_news_events_index.json',
        target_context=target_context,
        run_id=run_id,
        output_dir=output_dir,
        as_of=as_of,
        derived_metrics=derived_metrics,
        missing_reasons=[
            decontamination_reason(
                'D9',
                detail='Legacy digest and sidecar content were removed before the D9 digest rebuild starts.',
            )
        ],
        overview=overview,
    )
