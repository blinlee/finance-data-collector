from __future__ import annotations

from collections.abc import Mapping, Sequence
from datetime import datetime
from typing import TYPE_CHECKING, Any

from finance_data_collector.dimensions.base import (
    PublicDimensionAdapterStub,
    StructuredDimensionArtifact,
    build_structured_artifact,
)
from finance_data_collector.enums import AssetType, CoverageStatus, Market
from finance_data_collector.models.identity import TargetContext
from finance_data_collector.providers.ah_public import clean_public_mapping, clean_public_mapping_list, clean_public_scalar

if TYPE_CHECKING:
    from finance_data_collector.runtime.support.payloads import D2RuntimePayload


D2_PUBLIC_ADAPTER = PublicDimensionAdapterStub(
    dimension_id="D2",
    route_name="price_window",
    provider_id="akshare",
    note="Task-13 public-first adapter stub for the rebuilt D2 price-window path.",
)

_RECENT_META_FIELDS = ("frequency", "adjustment")
_RECENT_BAR_FIELDS = ("date", "open", "high", "low", "close", "volume_shares", "turnover_amount", "change_pct")
_INTRADAY_META_FIELDS = ("frequency", "session_date", "coverage_note")
_INTRADAY_BAR_FIELDS = ("timestamp", "open", "high", "low", "close", "volume_shares", "turnover_amount")


def _normalize_bar_block(
    value: Mapping[str, Any] | Sequence[Mapping[str, Any]] | None,
    *,
    meta_fields: Sequence[str],
    bar_fields: Sequence[str],
) -> dict[str, Any]:
    normalized: dict[str, Any] = {}
    bars_input: list[dict[str, Any]] = []

    if isinstance(value, Mapping):
        cleaned = clean_public_mapping(value)
        for field in meta_fields:
            scalar = clean_public_scalar(cleaned.get(field))
            if scalar is not None:
                normalized[field] = scalar
        bars_input = clean_public_mapping_list(cleaned.get("bars"))
    else:
        bars_input = clean_public_mapping_list(value)

    bars: list[dict[str, Any]] = []
    for item in bars_input:
        row: dict[str, Any] = {}
        for field in bar_fields:
            raw_value = item.get(field)
            if raw_value is None and field == "turnover_amount":
                raw_value = item.get("turnover_cny")
            scalar = clean_public_scalar(raw_value)
            if scalar is not None:
                row[field] = scalar
        if row:
            bars.append(row)

    if bars:
        normalized["bars"] = bars
    return normalized


def _normalize_derived_metrics(value: Mapping[str, Any] | None) -> dict[str, Any]:
    if not isinstance(value, Mapping):
        return {}
    normalized: dict[str, Any] = {}
    for key, item in value.items():
        if isinstance(item, (dict, list, tuple, set)):
            continue
        if isinstance(item, str):
            cleaned = clean_public_scalar(item)
            if cleaned is None:
                continue
            normalized[str(key)] = cleaned
            continue
        normalized[str(key)] = item
    return normalized


def build_d2_from_public(
    target_context: TargetContext,
    *,
    run_id: str,
    as_of: datetime | None = None,
    recent_bars: Mapping[str, Any] | Sequence[Mapping[str, Any]] | None = None,
    intraday_window: Mapping[str, Any] | None = None,
    history_bars: Sequence[Mapping[str, Any]] | None = None,
    derived_metrics: Mapping[str, Any] | None = None,
    source_providers: Sequence[str] | None = None,
) -> StructuredDimensionArtifact:
    return build_d2(
        target_context,
        run_id=run_id,
        as_of=as_of,
        recent_bars=recent_bars,
        intraday_window=intraday_window,
        history_bars=history_bars,
        derived_metrics=derived_metrics,
        source_providers=source_providers,
    )


def build_d2(
    target_context: TargetContext,
    *,
    run_id: str,
    as_of: datetime | None = None,
    recent_bars: Mapping[str, Any] | Sequence[Mapping[str, Any]] | None = None,
    intraday_window: Mapping[str, Any] | None = None,
    history_bars: Sequence[Mapping[str, Any]] | None = None,
    derived_metrics: Mapping[str, Any] | None = None,
    source_providers: Sequence[str] | None = None,
) -> StructuredDimensionArtifact:
    projected_recent_bars = _normalize_bar_block(
        recent_bars,
        meta_fields=_RECENT_META_FIELDS,
        bar_fields=_RECENT_BAR_FIELDS,
    )
    projected_intraday_window = _normalize_bar_block(
        intraday_window,
        meta_fields=_INTRADAY_META_FIELDS,
        bar_fields=_INTRADAY_BAR_FIELDS,
    )
    projected_metrics = _normalize_derived_metrics(derived_metrics)

    missing_reasons: list[str] = []
    if not projected_recent_bars.get("bars"):
        coverage_status = CoverageStatus.SOURCE_GAP
        missing_reasons.append("missing_block:recent_bars")
    else:
        if not projected_intraday_window.get("bars"):
            missing_reasons.append("missing_block:intraday_window")
        if not projected_metrics:
            missing_reasons.append("missing_block:derived_metrics")
        coverage_status = CoverageStatus.AVAILABLE if not missing_reasons else CoverageStatus.PARTIAL

    _ = history_bars

    return build_structured_artifact(
        dimension_id="D2",
        slug="price_window",
        title="Price Window",
        target_context=target_context,
        run_id=run_id,
        as_of=as_of,
        coverage_status=coverage_status,
        source_providers=D2_PUBLIC_ADAPTER.source_providers if source_providers is None else source_providers,
        data={
            "recent_bars": projected_recent_bars,
            "intraday_window": projected_intraday_window,
        },
        derived_metrics=projected_metrics,
        missing_reasons=missing_reasons,
    )


def fetch_d2_runtime_payload(target_context: TargetContext) -> "D2RuntimePayload":
    from finance_data_collector.dimensions import d2_price_window_runtime as runtime_surface
    from finance_data_collector.runtime.support.governance import _attempt
    from finance_data_collector.runtime.support.payloads import D2RuntimePayload

    if target_context.market is not Market.CN_A or target_context.asset_type is not AssetType.EQUITY:
        return D2RuntimePayload(
            recent_bars={},
            intraday_window={},
            derived_metrics={},
            provider_attempts=[],
            source_providers=[],
        )

    recent_bars, daily_attempt = _attempt(
        "akshare",
        lambda: runtime_surface._fetch_akshare_cn_a_daily_price_window(target_context),
        detail="AKShare D2 daily price-window route executed",
        route="_fetch_akshare_cn_a_daily_price_window",
    )
    intraday_window, intraday_attempt = _attempt(
        "akshare",
        lambda: runtime_surface._fetch_akshare_cn_a_intraday_price_window(target_context),
        detail="AKShare D2 intraday price-window route executed",
        route="_fetch_akshare_cn_a_intraday_price_window",
    )

    recent_bars = recent_bars or {}
    intraday_window = intraday_window or {}
    bars = recent_bars.get("bars") or []
    source_providers = ["akshare"] if bars or (intraday_window.get("bars") or []) else []

    return D2RuntimePayload(
        recent_bars=recent_bars,
        intraday_window=intraday_window,
        derived_metrics=runtime_surface._price_window_metrics(bars) if bars else {},
        provider_attempts=[daily_attempt, intraday_attempt],
        source_providers=source_providers,
    )

def execute_d2_owner(context):
    from finance_data_collector.dimensions.contracts import DimensionExecutionTruth, DimensionOwnerResult
    from finance_data_collector.enums import RuntimeMode

    payload = fetch_d2_runtime_payload(context.target_context)
    artifact = build_d2(
        context.target_context,
        run_id=context.run_id,
        as_of=context.as_of,
        recent_bars=payload.recent_bars,
        intraday_window=payload.intraday_window,
        derived_metrics=payload.derived_metrics,
        source_providers=payload.source_providers,
    )
    return DimensionOwnerResult(
        artifact=artifact,
        execution_truth=DimensionExecutionTruth(
            source_providers=list(payload.source_providers),
            provider_attempts=list(payload.provider_attempts),
            runtime_mode=RuntimeMode.REAL_FETCH,
        ),
    )
