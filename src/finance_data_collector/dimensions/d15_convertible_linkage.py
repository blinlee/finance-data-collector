from __future__ import annotations

from datetime import datetime
from typing import Any, Mapping

from finance_data_collector.dimensions.base import PublicDimensionAdapterStub, StructuredDimensionArtifact
from finance_data_collector.dimensions.decontaminated import (
    build_decontaminated_structured_artifact,
    build_not_applicable_decontaminated_artifact,
    decontamination_reason,
)
from finance_data_collector.enums import AssetType, Market
from finance_data_collector.models.identity import TargetContext
from finance_data_collector.providers.ah_public import clean_public_mapping


D15_PUBLIC_ADAPTER = PublicDimensionAdapterStub(
    dimension_id='D15',
    route_name='convertible_linkage',
    provider_id='decontaminated',
    note='Task-6 decontaminated placeholder for the D15 rebuild entry point.',
)


_D15_EMPTY_DATA = {
    'mapping': {},
    'convertible_snapshot': {},
    'premium_metrics': {},
    'linkage_summary': {},
}


def build_d15_from_public(
    target_context: TargetContext,
    *,
    run_id: str,
    as_of: datetime | None = None,
    convertible_mapping: Mapping[str, Any] | None = None,
    linkage_snapshot: Mapping[str, Any] | None = None,
    arbitrage_context: Mapping[str, Any] | None = None,
    derived_metrics: Mapping[str, Any] | None = None,
) -> StructuredDimensionArtifact:
    return build_d15(
        target_context,
        run_id=run_id,
        as_of=as_of,
        convertible_mapping=convertible_mapping,
    )


def build_d15(
    target_context: TargetContext,
    *,
    run_id: str,
    as_of: datetime | None = None,
    convertible_mapping: Mapping[str, Any] | None = None,
    linkage_snapshot: Mapping[str, Any] | None = None,
    arbitrage_context: Mapping[str, Any] | None = None,
    derived_metrics: Mapping[str, Any] | None = None,
) -> StructuredDimensionArtifact:
    if target_context.asset_type is not AssetType.EQUITY or target_context.market is not Market.CN_A:
        return build_not_applicable_decontaminated_artifact(
            dimension_id='D15',
            slug='convertible_bond_linkage',
            title='Convertible Bond Linkage',
            target_context=target_context,
            run_id=run_id,
            as_of=as_of,
            data=_D15_EMPTY_DATA,
            missing_reason='D15 convertible linkage remains not applicable outside CN A-share equity targets during the V3 decontamination baseline.',
        )

    mapping_payload = clean_public_mapping(convertible_mapping)
    if not mapping_payload:
        return build_not_applicable_decontaminated_artifact(
            dimension_id='D15',
            slug='convertible_bond_linkage',
            title='Convertible Bond Linkage',
            target_context=target_context,
            run_id=run_id,
            as_of=as_of,
            data=_D15_EMPTY_DATA,
            missing_reason='D15 convertible linkage remains not applicable when no trusted CN A-share convertible mapping is available in the decontaminated baseline.',
        )

    return build_decontaminated_structured_artifact(
        dimension_id='D15',
        slug='convertible_bond_linkage',
        title='Convertible Bond Linkage',
        target_context=target_context,
        run_id=run_id,
        as_of=as_of,
        data={
            'mapping': mapping_payload,
            'convertible_snapshot': {},
            'premium_metrics': {},
            'linkage_summary': {},
        },
        missing_reasons=[
            decontamination_reason(
                'D15',
                detail='Only the safe convertible mapping survived Task 6; linkage payloads were removed before the D15 rebuild starts.',
            )
        ],
    )

def execute_d15_owner(context):
    from finance_data_collector.dimensions.contracts import DimensionOwnerResult

    return DimensionOwnerResult(artifact=build_d15(context.target_context, run_id=context.run_id, as_of=context.as_of))

