from __future__ import annotations

from datetime import datetime
from typing import Any, Mapping

from finance_data_collector.dimensions.base import StructuredDimensionArtifact, build_structured_artifact
from finance_data_collector.models.identity import TargetContext
from finance_data_collector.providers.global_regime import build_global_regime_board


def build_d17(
    global_inputs: Mapping[str, Any],
    *,
    run_id: str,
    as_of: datetime | None = None,
) -> StructuredDimensionArtifact:
    target_context = global_inputs.get("target_context")
    if not isinstance(target_context, TargetContext):
        msg = "global_inputs must include a TargetContext under 'target_context'"
        raise TypeError(msg)

    board = build_global_regime_board(global_inputs)

    return build_structured_artifact(
        dimension_id="D17",
        slug="global_regime_factor_board",
        title="Global Regime / Factor Board",
        target_context=target_context,
        run_id=run_id,
        as_of=as_of,
        coverage_status=board.coverage_status,
        source_providers=board.source_providers,
        data=board.data,
        derived_metrics=board.derived_metrics,
        missing_reasons=board.missing_reasons,
        uncertainty_flags=board.uncertainty_flags,
    )
