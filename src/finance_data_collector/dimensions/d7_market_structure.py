from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from contextvars import copy_context
from datetime import datetime
from typing import TYPE_CHECKING, Any, Mapping, Sequence

from finance_data_collector.dimensions.base import (
    PublicDimensionAdapterStub,
    StructuredDimensionArtifact,
    build_structured_artifact,
    list_of_non_empty_strings_or_empty,
)
from finance_data_collector.enums import AssetType, CoverageStatus, Market
from finance_data_collector.models.identity import TargetContext
from finance_data_collector.providers.ah_public import clean_public_mapping, clean_public_mapping_list
from finance_data_collector.providers.governance import provider_governance_details

if TYPE_CHECKING:
    from finance_data_collector.runtime.support.payloads import D7RuntimePayload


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
    return target_context.market is Market.CN_A and target_context.asset_type in {AssetType.EQUITY, AssetType.FUND}


def _d7_southbound_boundary(
    target_context: TargetContext,
    southbound: Mapping[str, Any] | None,
) -> dict[str, Any]:
    cleaned = clean_public_mapping(southbound)
    if cleaned:
        return cleaned
    if _d7_is_applicable(target_context):
        return {
            "applicable": False,
            "reason": "southbound holdings apply to Hong Kong targets only",
            "current_target_market": target_context.market.value,
        }
    return {}


def _normalize_seat_or_structure_meta(value: Mapping[str, Any] | None) -> dict[str, Any]:
    cleaned = clean_public_mapping(value)
    if not cleaned:
        return {}
    if "trading_seats" in cleaned and "source_family" not in cleaned:
        cleaned = {
            **cleaned,
            "source_family": "dragon_tiger_public_seat_stats",
        }
    return cleaned


def _d7_governance_metrics(
    *,
    projected: Mapping[str, Any],
    derived_metrics: Mapping[str, Any] | None,
) -> dict[str, Any]:
    normalized = clean_public_mapping(derived_metrics)
    sync_deferred_blocks = list_of_non_empty_strings_or_empty(normalized.get("sync_deferred_blocks"))
    sync_partial_blocks = list_of_non_empty_strings_or_empty(normalized.get("sync_partial_blocks"))
    normalized["enrich_pending"] = list(dict.fromkeys(sync_deferred_blocks + sync_partial_blocks))
    normalized["block_coverage"] = {
        block_name: (
            CoverageStatus.PARTIAL.value
            if projected[block_name] and block_name in sync_partial_blocks
            else (CoverageStatus.AVAILABLE.value if projected[block_name] else CoverageStatus.SOURCE_GAP.value)
        )
        for block_name in (
            "northbound",
            "southbound",
            "margin",
            "dragon_tiger",
            "shareholder_changes",
            "pledge",
            "seat_or_structure_meta",
        )
    }
    normalized["block_sources"] = {
        "northbound": ["akshare"] if projected["northbound"] else [],
        "southbound": ["local_market_boundary"] if projected["southbound"] else [],
        "margin": ["akshare"] if projected["margin"] else [],
        "dragon_tiger": ["akshare"] if projected["dragon_tiger"] else [],
        "shareholder_changes": ["akshare"] if projected["shareholder_changes"] else [],
        "pledge": ["akshare"] if projected["pledge"] else [],
        "seat_or_structure_meta": ["akshare"] if projected["seat_or_structure_meta"] else [],
    }
    normalized["fallback_used"] = bool(normalized.get("fallback_used"))
    normalized["provider_governance"] = {
        "akshare": provider_governance_details("akshare")
    }
    return normalized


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
            missing_reasons=["market-structure baseline is not a P1 artifact for this target class"],
        )

    projected = {
        "northbound": clean_public_mapping(northbound),
        "southbound": _d7_southbound_boundary(target_context, southbound),
        "margin": clean_public_mapping(margin),
        "dragon_tiger": clean_public_mapping_list(dragon_tiger),
        "shareholder_changes": clean_public_mapping_list(shareholder_changes),
        "pledge": clean_public_mapping(pledge),
        "seat_or_structure_meta": _normalize_seat_or_structure_meta(seat_or_structure_meta),
    }
    normalized_derived_metrics = _d7_governance_metrics(projected=projected, derived_metrics=derived_metrics)
    sync_deferred_blocks = list_of_non_empty_strings_or_empty(normalized_derived_metrics.get("sync_deferred_blocks"))
    sync_partial_blocks = list_of_non_empty_strings_or_empty(normalized_derived_metrics.get("sync_partial_blocks"))
    provider_backed_blocks = [
        block_name
        for block_name in ("northbound", "margin", "dragon_tiger", "shareholder_changes", "pledge", "seat_or_structure_meta")
        if projected[block_name] and block_name not in sync_partial_blocks
    ]
    partial_blocks = [
        block_name
        for block_name in ("northbound", "margin", "dragon_tiger", "shareholder_changes", "pledge", "seat_or_structure_meta")
        if projected[block_name] and block_name in sync_partial_blocks
    ]
    coverage_status = CoverageStatus.SOURCE_GAP
    missing_reasons: list[str] = []
    uncertainty_flags: list[str] = []
    if len(provider_backed_blocks) == 6 and not partial_blocks:
        coverage_status = CoverageStatus.AVAILABLE
    elif provider_backed_blocks or partial_blocks:
        coverage_status = CoverageStatus.PARTIAL
        missing_blocks = [
            block_name
            for block_name in ("northbound", "margin", "dragon_tiger", "shareholder_changes", "pledge", "seat_or_structure_meta")
            if block_name not in provider_backed_blocks and block_name not in partial_blocks
        ]
        if not (
            partial_blocks == ["northbound"] and not missing_blocks
        ) and not (
            not partial_blocks and missing_blocks == ["northbound"]
        ):
            missing_reasons = ["public market-structure retained path is only partially rebuilt"]
        for block_name in partial_blocks:
            missing_reasons.append(f"sync_partial_block:{block_name}")
            uncertainty_flags.append(f"sync_partial_block:{block_name}")
        for block_name in missing_blocks:
            if block_name in sync_deferred_blocks:
                missing_reasons.append(f"sync_deferred_block:{block_name}")
                uncertainty_flags.append(f"sync_deferred_block:{block_name}")
            else:
                missing_reasons.append(f"missing_block:{block_name}")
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
        derived_metrics=normalized_derived_metrics,
        missing_reasons=missing_reasons,
        uncertainty_flags=uncertainty_flags,
    )


def fetch_a_share_d7_runtime_payload(target_context: TargetContext) -> "D7RuntimePayload":
    from finance_data_collector.dimensions import d7_market_structure_runtime as runtime_surface
    from finance_data_collector.runtime.support.governance import _attempt
    from finance_data_collector.runtime.support.parse import _to_float
    from finance_data_collector.runtime.support.payloads import D7RuntimePayload

    if target_context.market is not Market.CN_A or target_context.asset_type is not AssetType.EQUITY:
        return D7RuntimePayload(
            northbound={},
            southbound=_d7_southbound_boundary(target_context, None),
            margin={},
            dragon_tiger=[],
            shareholder_changes=[],
            pledge={},
            seat_or_structure_meta={},
            derived_metrics={},
            provider_attempts=[],
            source_providers=[],
        )

    def submit_with_context(executor: ThreadPoolExecutor, fetcher):
        context = copy_context()
        return executor.submit(context.run, fetcher)

    with ThreadPoolExecutor(max_workers=5, thread_name_prefix="fdc-d7") as executor:
        northbound_future = submit_with_context(
            executor,
            lambda: _attempt(
                "akshare",
                lambda: runtime_surface._fetch_a_share_northbound(target_context),
                detail="AKShare A-share northbound route executed",
                route="_fetch_a_share_northbound",
            ),
        )
        margin_future = submit_with_context(
            executor,
            lambda: _attempt(
                "akshare",
                lambda: runtime_surface._fetch_a_share_margin(target_context),
                detail="AKShare A-share margin route executed",
                route="_fetch_a_share_margin",
            ),
        )
        dragon_tiger_future = submit_with_context(
            executor,
            lambda: _attempt(
                "akshare",
                lambda: runtime_surface._fetch_a_share_dragon_tiger(target_context, include_structure_meta=True),
                detail="AKShare A-share dragon-tiger route executed",
                route="_fetch_a_share_dragon_tiger",
            ),
        )
        shareholder_future = submit_with_context(
            executor,
            lambda: _attempt(
                "akshare",
                lambda: runtime_surface._fetch_a_share_shareholder_changes(target_context),
                detail="AKShare A-share shareholder-change route executed",
                route="_fetch_a_share_shareholder_changes",
            ),
        )
        pledge_future = submit_with_context(
            executor,
            lambda: _attempt(
                "akshare",
                lambda: runtime_surface._fetch_a_share_pledge(target_context),
                detail="AKShare A-share pledge route executed",
                route="_fetch_a_share_pledge",
            ),
        )

        northbound, northbound_attempt = northbound_future.result()
        margin, margin_attempt = margin_future.result()
        dragon_tiger_bundle, dragon_tiger_attempt = dragon_tiger_future.result()
        shareholder_changes, shareholder_attempt = shareholder_future.result()
        pledge, pledge_attempt = pledge_future.result()

    dragon_tiger: list[dict[str, Any]] = []
    seat_or_structure_meta: dict[str, Any] = {}
    if isinstance(dragon_tiger_bundle, tuple) and len(dragon_tiger_bundle) == 2:
        dragon_tiger, seat_or_structure_meta = dragon_tiger_bundle
    elif isinstance(dragon_tiger_bundle, list):
        dragon_tiger = dragon_tiger_bundle

    top10_shareholders, holder_disclosure_date = runtime_surface._fetch_a_share_top10_shareholders(target_context)
    restricted_unlock_calendar = runtime_surface._fetch_a_share_restricted_unlock_calendar(target_context)
    if not northbound:
        northbound = runtime_surface._northbound_anchor_from_top10_shareholders(
            target_context,
            top10_shareholders,
            holder_disclosure_date,
        )

    southbound = _d7_southbound_boundary(target_context, None)
    seat_or_structure_meta = _normalize_seat_or_structure_meta(seat_or_structure_meta)
    if top10_shareholders:
        seat_or_structure_meta = {
            **seat_or_structure_meta,
            "top10_shareholders": top10_shareholders,
        }
    if restricted_unlock_calendar:
        seat_or_structure_meta = {
            **seat_or_structure_meta,
            "restricted_unlock_calendar": restricted_unlock_calendar,
        }
    if holder_disclosure_date:
        seat_or_structure_meta = {
            **seat_or_structure_meta,
            "latest_disclosure_date": holder_disclosure_date,
        }
    if not seat_or_structure_meta.get("free_float_shares"):
        holding_shares = _to_float((northbound or {}).get("holding_shares"))
        holding_ratio = _to_float((northbound or {}).get("holding_ratio"))
        if holding_shares not in (None, 0) and holding_ratio not in (None, 0):
            seat_or_structure_meta = {
                **seat_or_structure_meta,
                "free_float_shares": round(holding_shares / holding_ratio, 4),
            }

    provider_backed_block_count = sum(
        1
        for block in (
            northbound or {},
            margin or {},
            dragon_tiger or [],
            shareholder_changes or [],
            pledge or {},
            seat_or_structure_meta or {},
        )
        if block
    )
    block_count = provider_backed_block_count + (1 if southbound else 0)

    northbound_partial = bool(northbound) and (northbound or {}).get("data_basis") == "latest_disclosed_holder_anchor"

    derived_metrics = {
        "populated_block_count": block_count,
        "expected_block_count": 7,
        "provider_backed_block_count": provider_backed_block_count,
        "sync_deferred_blocks": [],
        "sync_partial_blocks": ["northbound"] if northbound_partial else [],
        "enrich_pending": ["northbound"] if northbound_partial else [],
        "block_coverage": {
            "northbound": "partial" if northbound_partial else ("available" if northbound else "source_gap"),
            "southbound": "available" if southbound else "source_gap",
            "margin": "available" if margin else "source_gap",
            "dragon_tiger": "available" if dragon_tiger else "source_gap",
            "shareholder_changes": "available" if shareholder_changes else "source_gap",
            "pledge": "available" if pledge else "source_gap",
            "seat_or_structure_meta": "available" if seat_or_structure_meta else "source_gap",
        },
        "block_sources": {
            "northbound": ["akshare"] if northbound else [],
            "southbound": ["local_market_boundary"] if southbound else [],
            "margin": ["akshare"] if margin else [],
            "dragon_tiger": ["akshare"] if dragon_tiger else [],
            "shareholder_changes": ["akshare"] if shareholder_changes else [],
            "pledge": ["akshare"] if pledge else [],
            "seat_or_structure_meta": ["akshare"] if seat_or_structure_meta else [],
        },
        "fallback_used": northbound_partial,
        "provider_governance": {
            "akshare": provider_governance_details("akshare")
        },
    }

    has_provider_payload = provider_backed_block_count > 0
    return D7RuntimePayload(
        northbound=northbound or {},
        southbound=southbound,
        margin=margin or {},
        dragon_tiger=dragon_tiger or [],
        shareholder_changes=shareholder_changes or [],
        pledge=pledge or {},
        seat_or_structure_meta=seat_or_structure_meta or {},
        derived_metrics=derived_metrics,
        provider_attempts=[
            northbound_attempt,
            margin_attempt,
            dragon_tiger_attempt,
            shareholder_attempt,
            pledge_attempt,
        ],
        source_providers=["akshare"] if has_provider_payload else [],
    )

def execute_d7_owner(context):
    from finance_data_collector.dimensions.contracts import DimensionExecutionTruth, DimensionOwnerResult
    from finance_data_collector.enums import RuntimeMode

    payload = fetch_a_share_d7_runtime_payload(context.target_context)
    artifact = build_d7(
        context.target_context,
        run_id=context.run_id,
        as_of=context.as_of,
        northbound=payload.northbound,
        southbound=payload.southbound,
        margin=payload.margin,
        dragon_tiger=payload.dragon_tiger,
        shareholder_changes=payload.shareholder_changes,
        pledge=payload.pledge,
        seat_or_structure_meta=payload.seat_or_structure_meta,
        derived_metrics=payload.derived_metrics,
    )
    return DimensionOwnerResult(
        artifact=artifact,
        execution_truth=DimensionExecutionTruth(
            source_providers=list(payload.source_providers),
            provider_attempts=list(payload.provider_attempts),
            runtime_mode=RuntimeMode.REAL_FETCH,
        ),
    )
