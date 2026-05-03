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
    clean_public_mapping,
    clean_public_mapping_list,
)


_QUOTE_MEASUREMENT_FIELDS = {
    "last_price",
    "open",
    "high",
    "low",
    "prev_close",
    "volume_shares",
    "turnover_amount",
    "change_pct",
    "change_amount",
}
_QUOTE_ALLOWED_FIELDS = _QUOTE_MEASUREMENT_FIELDS | {"quote_timestamp", "trade_date", "currency"}
_ORDERBOOK_ALLOWED_FIELDS = {"bids", "asks", "best_bid", "best_ask"}
_TRADING_STATUS_ALLOWED_FIELDS = {"is_halted", "halt_reason", "tradable", "limit_state"}


D1_PUBLIC_ADAPTER = PublicDimensionAdapterStub(
    dimension_id="D1",
    route_name="quote_snapshot",
    provider_id="akshare",
    note="V3-frozen D1 quote snapshot route: akshare bid/ask + trading-status chain.",
)


def build_d1_from_public(
    target_context: TargetContext,
    *,
    run_id: str,
    as_of: datetime | None = None,
    snapshot: Mapping[str, Any] | None = None,
    source_providers: Sequence[str] | None = None,
) -> StructuredDimensionArtifact:
    return build_d1(
        target_context,
        run_id=run_id,
        as_of=as_of,
        snapshot=snapshot,
        source_providers=source_providers,
    )


def _normalize_quote(snapshot: Mapping[str, Any] | None) -> dict[str, Any]:
    quote = clean_public_mapping((snapshot or {}).get("quote"))
    return {
        key: value
        for key, value in quote.items()
        if key in _QUOTE_ALLOWED_FIELDS
    }


def _normalize_orderbook(snapshot: Mapping[str, Any] | None) -> dict[str, Any]:
    raw = clean_public_mapping((snapshot or {}).get("orderbook_lite"))
    bids = [
        {
            key: value
            for key, value in item.items()
            if key in {"level", "price", "volume_shares"}
        }
        for item in clean_public_mapping_list(raw.get("bids"))
    ]
    asks = [
        {
            key: value
            for key, value in item.items()
            if key in {"level", "price", "volume_shares"}
        }
        for item in clean_public_mapping_list(raw.get("asks"))
    ]
    payload = {
        "bids": [item for item in bids if item],
        "asks": [item for item in asks if item],
        "best_bid": raw.get("best_bid"),
        "best_ask": raw.get("best_ask"),
    }
    return {
        key: value
        for key, value in payload.items()
        if key in _ORDERBOOK_ALLOWED_FIELDS and value not in (None, [], {})
    }


def _normalize_trading_status(snapshot: Mapping[str, Any] | None) -> dict[str, Any]:
    trading_status = clean_public_mapping((snapshot or {}).get("trading_status"))
    return {
        key: value
        for key, value in trading_status.items()
        if key in _TRADING_STATUS_ALLOWED_FIELDS
    }


def build_d1(
    target_context: TargetContext,
    *,
    run_id: str,
    as_of: datetime | None = None,
    snapshot: Mapping[str, Any] | None = None,
    source_providers: Sequence[str] | None = None,
) -> StructuredDimensionArtifact:
    normalized_snapshot = clean_public_mapping(snapshot)
    quote = _normalize_quote(normalized_snapshot)
    orderbook_lite = _normalize_orderbook(normalized_snapshot)
    trading_status = _normalize_trading_status(normalized_snapshot)

    if not any(field in quote for field in _QUOTE_MEASUREMENT_FIELDS):
        quote = {}

    coverage_status = CoverageStatus.AVAILABLE if quote else CoverageStatus.SOURCE_GAP
    missing_reasons = []
    if coverage_status is CoverageStatus.SOURCE_GAP:
        missing_reasons = ["frozen D1 quote route did not return usable V3 quote fields"]

    return build_structured_artifact(
        dimension_id="D1",
        slug="quote_snapshot",
        title="Quote Snapshot",
        target_context=target_context,
        run_id=run_id,
        as_of=as_of,
        coverage_status=coverage_status,
        source_providers=source_providers or D1_PUBLIC_ADAPTER.source_providers,
        data={
            "quote": quote,
            "orderbook_lite": orderbook_lite,
            "trading_status": trading_status,
        },
        missing_reasons=missing_reasons,
    )
