from __future__ import annotations

from datetime import datetime

from finance_data_collector.dimensions.base import StructuredDimensionArtifact, build_not_applicable_structured_artifact
from finance_data_collector.models.identity import TargetContext


def build_d13(
    target_context: TargetContext,
    *,
    run_id: str,
    as_of: datetime | None = None,
) -> StructuredDimensionArtifact:
    return build_not_applicable_structured_artifact(
        dimension_id="D13",
        slug="commodity_special",
        title="Commodity Special",
        target_context=target_context,
        run_id=run_id,
        as_of=as_of,
        data={
            "applicability_context": {
                "applicable": False,
                "reason": "Commodity-special coverage is outside the current A/H phase-1 scope.",
                "expected_asset_types": ["commodity", "commodity_fund", "resource_equity_proxy"],
                "current_target_asset_type": target_context.asset_type.value,
            }
        },
        missing_reasons=[
            "commodity-special semantics are intentionally limited to the applicability_context skeleton during Task 3 substrate setup"
        ],
    )

def execute_d13_owner(context):
    from finance_data_collector.dimensions.contracts import DimensionOwnerResult

    return DimensionOwnerResult(artifact=build_d13(context.target_context, run_id=context.run_id, as_of=context.as_of))

