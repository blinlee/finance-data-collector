from __future__ import annotations

from dataclasses import dataclass
from typing import Any

@dataclass(frozen=True)
class ExternalRuntimeBundle:
    macro_bundle: dict[str, Any]
    global_inputs: dict[str, Any]
    dimension_attempts: dict[str, list[ProviderAttempt]]
    dimension_sources: dict[str, list[str]]

@dataclass(frozen=True)
class D16RuntimePayload:
    macro_bundle: dict[str, Any]
    provider_attempts: list[ProviderAttempt]
    source_providers: list[str]

@dataclass(frozen=True)
class D17RuntimePayload:
    global_inputs: dict[str, Any]
    provider_attempts: list[ProviderAttempt]
    source_providers: list[str]

@dataclass(frozen=True)
class D1RuntimePayload:
    quote: dict[str, Any]
    orderbook_lite: dict[str, Any]
    trading_status: dict[str, Any]
    meta: dict[str, Any]
    provider_attempts: list[ProviderAttempt]
    source_providers: list[str]

@dataclass(frozen=True)
class D2RuntimePayload:
    recent_bars: dict[str, Any]
    intraday_window: dict[str, Any]
    derived_metrics: dict[str, Any]
    provider_attempts: list[ProviderAttempt]
    source_providers: list[str]

@dataclass(frozen=True)
class D12RuntimePayload:
    actions: list[dict[str, Any]]
    buybacks: list[dict[str, Any]]
    share_unlocks: list[dict[str, Any]]
    other_corporate_actions: list[dict[str, Any]]
    earnings_calendar: dict[str, Any]
    contract_specs: dict[str, Any]
    rolling_schedule: dict[str, Any]
    delivery_rules: dict[str, Any]
    trading_rules: dict[str, Any]
    derived_metrics: dict[str, Any]
    provider_attempts: list[ProviderAttempt]
    source_providers: list[str]

@dataclass(frozen=True)
class D10RuntimePayload:
    entries: list[dict[str, Any]]
    source_breakdown: list[dict[str, Any]]
    top_topics: list[dict[str, Any]]
    linked_d9_event_ids: list[str]
    coverage_window: dict[str, str] | None
    uncertainty_flags: list[str]
    provider_attempts: list[ProviderAttempt]
    source_providers: list[str]

@dataclass(frozen=True)
class D7RuntimePayload:
    northbound: dict[str, Any]
    southbound: dict[str, Any]
    margin: dict[str, Any]
    dragon_tiger: list[dict[str, Any]]
    shareholder_changes: list[dict[str, Any]]
    pledge: dict[str, Any]
    seat_or_structure_meta: dict[str, Any]
    derived_metrics: dict[str, Any]
    provider_attempts: list[ProviderAttempt]
    source_providers: list[str]

__all__ = [
    'ExternalRuntimeBundle',
    'D1RuntimePayload',
    'D2RuntimePayload',
    'D7RuntimePayload',
    'D10RuntimePayload',
    'D12RuntimePayload',
    'D16RuntimePayload',
    'D17RuntimePayload',
]
