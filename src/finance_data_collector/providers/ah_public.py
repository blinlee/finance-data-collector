from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from typing import Any

from finance_data_collector.models.common import ProviderAttempt
from finance_data_collector.providers.base import (
    ProviderAttemptEvidence,
    ProviderAttemptOutcome,
    ProviderRouteRole,
    ProviderRuntimeRoute,
)


_DIRECT_PLACEHOLDER_LITERAL_RE = re.compile(
    r"(?:\bfor[\s/_-]*demo\b|示例|样例|仅供演示)",
    re.IGNORECASE,
)
_PLACEHOLDER_TOKEN_SPLIT_RE = re.compile(r"[\s/_-]+")
_REPRESENTATIVE_PLACEHOLDER_LITERALS = {
    "representative",
    "representative benchmark",
    "representative broker",
    "representative close",
    "representative event metadata",
    "representative etf flow",
    "representative explainer",
    "representative filing headline",
    "representative fund flow",
    "representative futures block",
    "representative holiday context",
    "representative industry",
    "representative macro release",
    "representative note",
    "representative order book",
    "representative pe",
    "representative peer",
    "representative quote color",
    "representative quote snapshot",
    "representative rating report",
    "representative sector",
    "representative sentiment topic",
    "representative turnover",
    "representative volatility block",
}
_DEMO_CONTEXT_TOKENS = {
    "benchmark",
    "board",
    "breadth",
    "close",
    "concept",
    "data",
    "headcount",
    "industry",
    "pb",
    "pe",
    "placeholder",
    "price",
    "quote",
    "ratio",
    "sector",
    "sentiment",
    "strength",
    "turnover",
    "value",
    "volume",
}
_META_ONLY_PUBLIC_KEYS = {
    "detail",
    "message",
    "note",
    "reason",
    "status",
}

AKSHARE_D1_QUOTE_SOURCE_FAMILY = "akshare.stock_bid_ask_em"
AKSHARE_D1_TRADING_STATUS_SOURCE_FAMILY = "akshare.stock_bid_ask_em+stock_tfp_em"
EASTMONEY_D1_QUOTE_SOURCE_FAMILY = "eastmoney.push2delay.stock.get"
EASTMONEY_D1_TRADING_STATUS_SOURCE_FAMILY = "eastmoney.push2delay.stock.get+stock_tfp_em"
TENCENT_D1_QUOTE_SOURCE_FAMILY = "tencent.qt.gtimg.cn"
TENCENT_D1_TRADING_STATUS_SOURCE_FAMILY = "tencent.qt.gtimg.cn+stock_tfp_em"


def build_ah_public_route(
    *,
    dimension_id: str,
    target_class: str,
    provider: str = "akshare",
    detail: str | None = None,
) -> ProviderRuntimeRoute:
    return ProviderRuntimeRoute(
        dimension_id=dimension_id,
        target_class=target_class,
        provider=provider,
        route_role=ProviderRouteRole.MAINLINE_PUBLIC,
        attempt_evidence=ProviderAttemptEvidence.COVERAGE_STATUS,
        detail=detail,
    )


def build_ah_public_attempt(
    *,
    provider: str = "akshare",
    attempted: bool,
    outcome: ProviderAttemptOutcome | str,
    detail: str | None = None,
) -> ProviderAttempt:
    return ProviderAttempt(
        provider=provider,
        route_role=ProviderRouteRole.MAINLINE_PUBLIC,
        attempted=attempted,
        outcome=outcome,
        detail=detail,
    )


def clean_public_mapping(value: Any) -> dict[str, Any]:
    cleaned = _clean_public_value(value)
    return cleaned if isinstance(cleaned, dict) else {}


def clean_public_mapping_list(value: Any) -> list[dict[str, Any]]:
    cleaned = _clean_public_value(value)
    if not isinstance(cleaned, list):
        return []
    return [item for item in cleaned if isinstance(item, dict) and item]


def clean_public_string_list(value: Any) -> list[str]:
    cleaned = _clean_public_value(value)
    if not isinstance(cleaned, list):
        return []
    return [item for item in cleaned if isinstance(item, str) and item]


def clean_public_scalar(value: Any) -> Any | None:
    cleaned = _clean_public_value(value)
    if isinstance(cleaned, (dict, list)):
        return None
    return cleaned


def has_placeholder_literal(value: Any) -> bool:
    if not isinstance(value, str):
        return False
    normalized = " ".join(value.strip().split())
    if not normalized:
        return False
    if _DIRECT_PLACEHOLDER_LITERAL_RE.search(normalized):
        return True

    normalized_lower = normalized.lower()
    if normalized_lower in _REPRESENTATIVE_PLACEHOLDER_LITERALS:
        return True

    tokens = [token for token in _PLACEHOLDER_TOKEN_SPLIT_RE.split(normalized_lower) if token]
    token_set = set(tokens)
    if "placeholder" in token_set:
        return True
    if {"sample", "demo"} <= token_set:
        return True
    if "demo" in token_set and token_set & _DEMO_CONTEXT_TOKENS:
        return True
    return False


def _clean_public_value(value: Any) -> Any | None:
    if value is None:
        return None

    if isinstance(value, str):
        normalized = " ".join(value.strip().split())
        if not normalized or has_placeholder_literal(normalized):
            return None
        return normalized

    if isinstance(value, Mapping):
        cleaned: dict[str, Any] = {}
        for key, item in value.items():
            normalized_item = _clean_public_value(item)
            if normalized_item in (None, {}, []):
                continue
            cleaned[str(key)] = normalized_item
        if cleaned and set(cleaned).issubset(_META_ONLY_PUBLIC_KEYS):
            return None
        return cleaned or None

    if isinstance(value, Sequence) and not isinstance(value, (str, bytes, bytearray)):
        cleaned_items: list[Any] = []
        for item in value:
            normalized_item = _clean_public_value(item)
            if normalized_item in (None, {}, []):
                continue
            cleaned_items.append(normalized_item)
        return cleaned_items or None

    return value
