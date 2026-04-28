from __future__ import annotations

from datetime import datetime
from typing import Any, Mapping, Sequence

from finance_data_collector.dimensions.base import (
    PublicDimensionAdapterStub,
    StructuredDimensionArtifact,
    build_structured_artifact,
)
from finance_data_collector.enums import AssetType, CoverageStatus, Market
from finance_data_collector.models.identity import TargetContext
from finance_data_collector.providers.ah_public import clean_public_mapping, clean_public_mapping_list


D7_PUBLIC_ADAPTER = PublicDimensionAdapterStub(
    dimension_id="D7",
    route_name="market_structure",
    provider_id="akshare",
    note="Task-10 public-first adapter stub for market-structure coverage.",
)


def build_d7_from_public(
    target_context: TargetContext,
    *,
    run_id: str,
    as_of: datetime | None = None,
    northbound: Mapping[str, Any] | None = None,
    southbound: Mapping[str, Any] | None = None,
    margin: Mapping[str, Any] | None = None,
    dragon_tiger: Sequence[Mapping[str, Any]] | None = None,
    shareholder_changes: Sequence[Mapping[str, Any]] | None = None,
    pledge: Mapping[str, Any] | None = None,
    seat_or_structure_meta: Mapping[str, Any] | None = None,
    derived_metrics: Mapping[str, Any] | None = None,
) -> StructuredDimensionArtifact:
    return build_d7(
        target_context,
        run_id=run_id,
        as_of=as_of,
        northbound=northbound,
        southbound=southbound,
        margin=margin,
        dragon_tiger=dragon_tiger,
        shareholder_changes=shareholder_changes,
        pledge=pledge,
        seat_or_structure_meta=seat_or_structure_meta,
        derived_metrics=derived_metrics,
    )


def _d7_is_applicable(target_context: TargetContext) -> bool:
    return target_context.asset_type in {AssetType.EQUITY, AssetType.FUND}


def _d7_northbound_boundary(
    target_context: TargetContext,
    northbound: Mapping[str, Any] | None,
) -> dict[str, Any]:
    cleaned = clean_public_mapping(northbound)
    if target_context.market is Market.CN_A and _d7_is_applicable(target_context):
        return {"applicable": True, **cleaned}
    if cleaned:
        return cleaned
    return {}


def _d7_southbound_boundary(
    target_context: TargetContext,
    southbound: Mapping[str, Any] | None,
) -> dict[str, Any]:
    cleaned = clean_public_mapping(southbound)
    if cleaned:
        return cleaned
    if target_context.market is Market.CN_A and _d7_is_applicable(target_context):
        return {
            "applicable": False,
            "reason": "southbound holdings apply to Hong Kong targets only",
            "current_target_market": target_context.market.value,
        }
    if target_context.market is Market.HK and _d7_is_applicable(target_context):
        return {
            "applicable": True,
            "status": "deferred_runtime",
            "reason": "southbound holdings remain in scope for Hong Kong targets, but the live route is not rebuilt in the current phase",
            "current_target_market": target_context.market.value,
        }
    return {}


def _normalize_seat_or_structure_meta(value: Mapping[str, Any] | None) -> dict[str, Any]:
    cleaned = clean_public_mapping(value)
    return cleaned if cleaned else {}


def _has_provider_backed_d7_block(block: Any) -> bool:
    if isinstance(block, list):
        return bool(block)
    if not isinstance(block, Mapping) or not block:
        return False
    local_only_keys = {"applicable", "reason", "current_target_market", "status"}
    return bool(set(block) - local_only_keys)


def build_d7(
    target_context: TargetContext,
    *,
    run_id: str,
    as_of: datetime | None = None,
    northbound: Mapping[str, Any] | None = None,
    southbound: Mapping[str, Any] | None = None,
    margin: Mapping[str, Any] | None = None,
    dragon_tiger: Sequence[Mapping[str, Any]] | None = None,
    shareholder_changes: Sequence[Mapping[str, Any]] | None = None,
    pledge: Mapping[str, Any] | None = None,
    seat_or_structure_meta: Mapping[str, Any] | None = None,
    derived_metrics: Mapping[str, Any] | None = None,
) -> StructuredDimensionArtifact:
    empty_shape = {
        "northbound": {},
        "southbound": {},
        "margin": {},
        "dragon_tiger": [],
        "shareholder_changes": [],
        "pledge": {},
        "seat_or_structure_meta": {},
    }
    if not _d7_is_applicable(target_context):
        return build_structured_artifact(
            dimension_id="D7",
            slug="market_structure",
            title="Market Structure",
            target_context=target_context,
            run_id=run_id,
            as_of=as_of,
            coverage_status=CoverageStatus.NOT_APPLICABLE,
            data=empty_shape,
            missing_reasons=["market-structure baseline is not applicable for this target asset type"],
        )

    projected = {
        "northbound": _d7_northbound_boundary(target_context, northbound),
        "southbound": _d7_southbound_boundary(target_context, southbound),
        "margin": clean_public_mapping(margin),
        "dragon_tiger": clean_public_mapping_list(dragon_tiger),
        "shareholder_changes": clean_public_mapping_list(shareholder_changes),
        "pledge": clean_public_mapping(pledge),
        "seat_or_structure_meta": _normalize_seat_or_structure_meta(seat_or_structure_meta),
    }
    provider_backed_blocks = [
        block_name
        for block_name in ("northbound", "margin", "dragon_tiger", "shareholder_changes", "pledge", "seat_or_structure_meta")
        if _has_provider_backed_d7_block(projected[block_name])
    ]
    coverage_status = CoverageStatus.SOURCE_GAP
    missing_reasons: list[str] = []
    uncertainty_flags: list[str] = []
    if len(provider_backed_blocks) == 6:
        coverage_status = CoverageStatus.AVAILABLE
    elif provider_backed_blocks:
        missing_blocks = [
            block_name
            for block_name in ("northbound", "margin", "dragon_tiger", "shareholder_changes", "pledge", "seat_or_structure_meta")
            if block_name not in provider_backed_blocks
        ]
        missing_reasons = ["public market-structure retained path is only partially rebuilt"]
        missing_reasons.extend([f"missing_block:{block_name}" for block_name in missing_blocks])
        delivery_governance = clean_public_mapping((derived_metrics or {}).get("delivery_governance"))
        block_delivery = clean_public_mapping(delivery_governance.get("block_delivery"))
        for block_name in missing_blocks:
            block_meta = clean_public_mapping(block_delivery.get(block_name))
            if block_meta.get("enrich_pending"):
                uncertainty_flags.append(f"enrich_pending:{block_name}")
    else:
        missing_reasons = ["public market-structure route did not return usable data"]

    return build_structured_artifact(
        dimension_id="D7",
        slug="market_structure",
        title="Market Structure",
        target_context=target_context,
        run_id=run_id,
        as_of=as_of,
        coverage_status=coverage_status,
        source_providers=D7_PUBLIC_ADAPTER.source_providers,
        data=projected,
        derived_metrics=clean_public_mapping(derived_metrics),
        missing_reasons=missing_reasons,
        uncertainty_flags=uncertainty_flags,
    )
