from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any, Mapping

from finance_data_collector.dimensions.decontaminated import build_decontaminated_digest, decontamination_reason
from finance_data_collector.models.identity import TargetContext


def build_d11(
    target_context: TargetContext,
    *,
    run_id: str,
    output_dir: Path | str,
    as_of: datetime | None = None,
    derived_metrics: Mapping[str, Any] | None = None,
    overview: str | None = None,
):
    return build_decontaminated_digest(
        dimension_id="D11",
        artifact_slug="sentiment_digest",
        title="Sentiment Digest",
        digest_filename="D11_sentiment_digest.md",
        sidecar_filename="D11_sentiment_scores.json",
        target_context=target_context,
        run_id=run_id,
        output_dir=output_dir,
        as_of=as_of,
        derived_metrics=derived_metrics,
        missing_reasons=[
            decontamination_reason(
                "D11",
                detail="Task 3 reserves the canonical D11 owner slot without re-expanding live sentiment acquisition.",
            )
        ],
        overview=overview,
    )

def execute_d11_owner(context):
    from finance_data_collector.dimensions.contracts import DimensionOwnerResult

    _, sidecar = build_d11(
        context.target_context,
        run_id=context.run_id,
        output_dir=context.output_dir,
        as_of=context.as_of,
    )
    return DimensionOwnerResult(artifact=sidecar)

