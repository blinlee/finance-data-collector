from __future__ import annotations

from datetime import datetime
from typing import Any, Mapping, Sequence

from finance_data_collector.dimensions.base import (
    PublicDimensionAdapterStub,
    StructuredDimensionArtifact,
    build_structured_artifact,
)
from finance_data_collector.enums import CoverageStatus
from finance_data_collector.models.identity import TargetContext
from finance_data_collector.providers.ah_public import (
    AKSHARE_D1_QUOTE_SOURCE_FAMILY,
    AKSHARE_D1_TRADING_STATUS_SOURCE_FAMILY,
    clean_public_mapping,
    clean_public_mapping_list,
    clean_public_scalar,
)


D1_PUBLIC_ADAPTER = PublicDimensionAdapterStub(
    dimension_id="D1",
    route_name="quote_snapshot",
    provider_id="akshare",
    note="Task-12 public-first adapter stub for the frozen AKShare D1 quote snapshot path.",
)

assert AKSHARE_D1_QUOTE_SOURCE_FAMILY
assert AKSHARE_D1_TRADING_STATUS_SOURCE_FAMILY


_QUOTE_FIELDS = (
    "last_price",
    "prev_close",
    "open",
    "high",
    "low",
    "change_amount",
    "change_pct",
    "volume_shares",
    "turnover_amount",
    "quote_timestamp",
    "trade_date",
    "currency",
)
_META_FIELDS = (
    "provider_observed_at",
    "quote_source_family",
    "orderbook_lite_source_family",
    "trading_status_source_family",
    "quote_capture_policy",
    "quote_capture_state",
)
_STATUS_FIELDS = (
    "is_halted",
    "halt_reason",
    "tradable",
    "limit_state",
)


def _normalize_quote(value: Mapping[str, Any] | None) -> dict[str, Any]:
    cleaned = clean_public_mapping(value)
    normalized: dict[str, Any] = {}
    for field in _QUOTE_FIELDS:
        scalar = clean_public_scalar(cleaned.get(field))
        if scalar is not None:
            normalized[field] = scalar
    return normalized



def _normalize_orderbook_lite(value: Mapping[str, Any] | None) -> dict[str, Any]:
    cleaned = clean_public_mapping(value)
    normalized: dict[str, Any] = {}

    for side in ("bids", "asks"):
        rows = []
        for item in clean_public_mapping_list(cleaned.get(side)):
            row: dict[str, Any] = {}
            for field in ("level", "price", "volume_shares"):
                scalar = clean_public_scalar(item.get(field))
                if scalar is not None:
                    row[field] = scalar
            if row:
                rows.append(row)
        if rows:
            normalized[side] = rows

    for field in ("best_bid", "best_ask"):
        scalar = clean_public_scalar(cleaned.get(field))
        if scalar is not None:
            normalized[field] = scalar

    return normalized



def _normalize_trading_status(value: Mapping[str, Any] | None) -> dict[str, Any]:
    cleaned = clean_public_mapping(value)
    normalized: dict[str, Any] = {}
    for field in _STATUS_FIELDS:
        scalar = clean_public_scalar(cleaned.get(field))
        if scalar is not None:
            normalized[field] = scalar
    return normalized



def _normalize_meta(value: Mapping[str, Any] | None) -> dict[str, Any]:
    cleaned = clean_public_mapping(value)
    normalized: dict[str, Any] = {}
    for field in _META_FIELDS:
        scalar = clean_public_scalar(cleaned.get(field))
        if scalar is not None:
            normalized[field] = scalar
    return normalized



def build_d1_from_public(
    target_context: TargetContext,
    *,
    run_id: str,
    as_of: datetime | None = None,
    quote: Mapping[str, Any] | None = None,
    orderbook_lite: Mapping[str, Any] | None = None,
    trading_status: Mapping[str, Any] | None = None,
    meta: Mapping[str, Any] | None = None,
    source_providers: Sequence[str] | None = None,
) -> StructuredDimensionArtifact:
    return build_d1(
        target_context,
        run_id=run_id,
        as_of=as_of,
        quote=quote,
        orderbook_lite=orderbook_lite,
        trading_status=trading_status,
        meta=meta,
        source_providers=source_providers,
    )



def build_d1(
    target_context: TargetContext,
    *,
    run_id: str,
    as_of: datetime | None = None,
    quote: Mapping[str, Any] | None = None,
    orderbook_lite: Mapping[str, Any] | None = None,
    trading_status: Mapping[str, Any] | None = None,
    meta: Mapping[str, Any] | None = None,
    source_providers: Sequence[str] | None = None,
) -> StructuredDimensionArtifact:
    projected_quote = _normalize_quote(quote)
    projected_orderbook_lite = _normalize_orderbook_lite(orderbook_lite)
    projected_trading_status = _normalize_trading_status(trading_status)
    projected_meta = _normalize_meta(meta)

    missing_reasons: list[str] = []
    if not projected_quote:
        coverage_status = CoverageStatus.SOURCE_GAP
        missing_reasons.append("missing_block:quote")
    else:
        if not projected_orderbook_lite:
            missing_reasons.append("missing_block:orderbook_lite")
        if not projected_trading_status:
            missing_reasons.append("missing_block:trading_status")
        if not projected_meta:
            missing_reasons.append("missing_block:meta")
        coverage_status = CoverageStatus.AVAILABLE if not missing_reasons else CoverageStatus.PARTIAL

    return build_structured_artifact(
        dimension_id="D1",
        slug="quote_snapshot",
        title="Quote Snapshot",
        target_context=target_context,
        run_id=run_id,
        as_of=as_of,
        coverage_status=coverage_status,
        source_providers=D1_PUBLIC_ADAPTER.source_providers if source_providers is None else source_providers,
        data={
            "quote": projected_quote,
            "orderbook_lite": projected_orderbook_lite,
            "trading_status": projected_trading_status,
            "meta": projected_meta,
        },
        missing_reasons=missing_reasons,
    )
