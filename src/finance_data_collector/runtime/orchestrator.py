from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass, replace
from datetime import datetime, timedelta, timezone
from pathlib import Path
import re
import secrets
from typing import Any

from finance_data_collector.dimensions.d10_research_digest import build_d10, fetch_a_share_d10_runtime_payload
from finance_data_collector.dimensions.d12_event_rule_metadata import build_d12, fetch_a_share_d12_runtime_payload
from finance_data_collector.dimensions.d13_commodity_special import build_d13
from finance_data_collector.dimensions.d14_index_benchmark import build_d14
from finance_data_collector.dimensions.d15_convertible_linkage import build_d15
from finance_data_collector.dimensions.d16_external_context import (
    build_d16,
    enrich_d16_fast_context,
    fetch_d16_fast_context,
    rehydrate_d16_macro_bundle,
    representative_d16_macro_bundle,
)
from finance_data_collector.dimensions.d17_global_regime_factor_board import (
    build_d17,
    enrich_d17_global_core,
    fetch_d17_global_core,
    rehydrate_d17_global_inputs,
    representative_d17_global_inputs,
)
from finance_data_collector.dimensions.d1_quote_snapshot import build_d1, fetch_d1_runtime_payload
from finance_data_collector.dimensions.d2_price_window import build_d2, fetch_d2_runtime_payload
from finance_data_collector.dimensions.d3_fundamentals import build_d3
from finance_data_collector.dimensions.d4_valuation_ratios import build_d4
from finance_data_collector.dimensions.d5_industry_board_concept import build_d5
from finance_data_collector.dimensions.d6_fund_flow import build_d6
from finance_data_collector.dimensions.d7_market_structure import build_d7, fetch_a_share_d7_runtime_payload
from finance_data_collector.dimensions.d8_market_heat import build_d8
from finance_data_collector.dimensions.d9_news_digest import build_d9
from finance_data_collector.dimensions.contracts import DimensionExecutionTruth, DimensionOwnerContext, DimensionOutputKind
from finance_data_collector.dimensions.registry import DIMENSION_REGISTRY, load_owner_binding
from finance_data_collector.enums import (
    ArtifactFormat,
    AssetType,
    CoverageStatus,
    ExecutionRole,
    Market,
    RuntimeMode,
    TargetHandleType,
)
from finance_data_collector.models.artifact_index import ArtifactDimensionEntry, ArtifactIndex, ArtifactIndexEntry
from finance_data_collector.models.common import ProviderAttempt, TimeRange, validate_runtime_identifier
from finance_data_collector.models.identity import (
    CanonicalIdentity,
    SharedCanonicalIdentityRegistry,
    SharedCanonicalIdentityRegistryEntry,
    TargetContext,
)
from finance_data_collector.models.request import Request, RequestedTargetHandle
from finance_data_collector.models.rule_packet import RulePacket, RulePacketInputRefs
from finance_data_collector.models.shared_snapshot import (
    SharedSnapshot,
    SharedSnapshotCoverage,
    SharedSnapshotMetadata,
    SnapshotArtifactRef,
)
from finance_data_collector.providers.base import ProviderAttemptEvidence
from finance_data_collector.providers.governance import (
    attempted_providers as attempted_provider_ids,
    build_provider_attempts_from_execution,
    derive_runtime_state,
)
from finance_data_collector.providers.registry import resolve_runtime_routes
from finance_data_collector.resolve.catalog import identity_registry_hints_for
from finance_data_collector.resolve.normalizer import NormalizedTarget, normalize_target
from finance_data_collector.runtime.explain import explain_identifier_resolution, explain_runtime_state, explain_status
from finance_data_collector.runtime.live_support import (
    runtime_governance_budget_targets,
    runtime_provider_budget_targets,
    runtime_profile_sink,
)
from finance_data_collector.runtime.rule_packet import build_rule_packet_truth
from finance_data_collector.runtime.shared_snapshot import dataset_coverage_from_dimensions
from finance_data_collector.runtime.paths import (
    ArtifactLocation,
    RuntimeLayout,
    build_runtime_layout,
    latest_run_pointer_location,
    locate_from_ref,
)
from finance_data_collector.runtime.storage import (
    exclusive_artifact_lock,
    load_json,
    load_json_if_exists,
    load_model_if_exists,
    persist_json,
)
from finance_data_collector.settings import ARTIFACTS_ROOT

SCHEMA_VERSION = "2026-04-19.shared-runtime-v1"
_RUNTIME_PROFILE_BUDGETS_MS = {
    "full_run_profiled_provider_elapsed_ms": 120000,
    "dimensions": {
        "D1": 3000,
        "D7": 15000,
        "D10": 20000,
        "D12": 8000,
        "D16": 20000,
        "D17": 10000,
    },
}

_DELIVERY_MATRIX = {
    "D1": "must_implement",
    "D2": "must_implement",
    "D3": "must_implement",
    "D4": "must_implement",
    "D5": "must_implement",
    "D6": "must_implement",
    "D7": "conditional_must_implement",
    "D8": "must_implement",
    "D9": "must_implement",
    "D10": "must_implement",
    "D11": "must_implement",
    "D12": "must_implement",
    "D13": "conditional_must_implement",
    "D14": "must_implement",
    "D15": "conditional_must_implement",
    "D16": "must_implement",
    "D17": "must_implement",
}

_APPLICABILITY_MATRIX = {
    "a_share_equity": {
        "D1": "A",
        "D2": "A",
        "D3": "A",
        "D4": "A",
        "D5": "A",
        "D6": "A",
        "D7": "A",
        "D8": "A",
        "D9": "A",
        "D10": "A",
        "D11": "A",
        "D12": "A",
        "D13": "D",
        "D14": "A",
        "D15": "C",
        "D16": "A",
        "D17": "A",
    },
    "hk_equity": {
        "D1": "A",
        "D2": "A",
        "D3": "A",
        "D4": "A",
        "D5": "A",
        "D6": "G",
        "D7": "N",
        "D8": "A",
        "D9": "A",
        "D10": "G",
        "D11": "A",
        "D12": "A",
        "D13": "D",
        "D14": "A",
        "D15": "N",
        "D16": "A",
        "D17": "A",
    },
    "index": {
        "D1": "A",
        "D2": "A",
        "D3": "N",
        "D4": "G",
        "D5": "A",
        "D6": "N",
        "D7": "N",
        "D8": "A",
        "D9": "A",
        "D10": "N",
        "D11": "A",
        "D12": "A",
        "D13": "D",
        "D14": "A",
        "D15": "N",
        "D16": "A",
        "D17": "A",
    },
    "etf": {
        "D1": "A",
        "D2": "A",
        "D3": "A",
        "D4": "G",
        "D5": "A",
        "D6": "A",
        "D7": "G",
        "D8": "A",
        "D9": "A",
        "D10": "G",
        "D11": "A",
        "D12": "A",
        "D13": "D",
        "D14": "A",
        "D15": "N",
        "D16": "A",
        "D17": "A",
    },
}


_DIMENSION_ORDER = (
    "D1",
    "D2",
    "D3",
    "D4",
    "D5",
    "D6",
    "D7",
    "D8",
    "D9",
    "D10",
    "D11",
    "D12",
    "D13",
    "D14",
    "D15",
    "D16",
    "D17",
)

_DIGEST_DIMENSIONS = {"D9", "D10", "D11", "D16"}
_TARGET_SCOPE_PREFIX = "scope_"
_LEGACY_RUN_PREFIX = "run_"
_SHARED_REGISTRY_ARTIFACT_ID = "shared_canonical_identity_registry"
_SHARED_REGISTRY_ARTIFACT_ALIASES = {_SHARED_REGISTRY_ARTIFACT_ID, "shared_registry"}
_REPRESENTATIVE_CONVERTIBLE_MAPPINGS: dict[str, dict[str, Any]] = {}


class RuntimeProviderRegistry:
    def lookup_convertible_mapping(self, target_context: TargetContext) -> dict[str, Any] | None:
        candidate_keys = {
            target_context.canonical_id,
            target_context.symbol,
        }
        symbol_code = re.search(r"(\d{6})$", target_context.symbol)
        if symbol_code is not None:
            candidate_keys.add(symbol_code.group(1))

        for key in candidate_keys:
            mapping = _REPRESENTATIVE_CONVERTIBLE_MAPPINGS.get(key)
            if mapping:
                return deepcopy(mapping)
        return None


_RUNTIME_PROVIDER_REGISTRY = RuntimeProviderRegistry()


@dataclass(frozen=True)
class DimensionRecord:
    dimension_id: str
    artifact_id: str
    title: str
    format: ArtifactFormat
    run_relative_path: str
    root_ref: str
    absolute_path: Path
    coverage_status: CoverageStatus | None
    runtime_mode: RuntimeMode
    runtime_state: str
    delivery_class: str
    applicability_code: str
    source_providers: list[str]
    fixture_source_providers: list[str]
    attempted_providers: list[str]
    provider_attempts: list[ProviderAttempt]
    missing_reasons: list[str]
    uncertainty_flags: list[str]
    enrich_pending: list[str]
    provider_governance: dict[str, Any]
    message: str
    included_in_shared_snapshot: bool = True
    locator_run_relative_path: str | None = None
    locator_format: ArtifactFormat | None = None



@dataclass(frozen=True)
class ResolvedArtifact:
    location: ArtifactLocation | None
    dimension_id: str | None
    matrix_entry: dict[str, Any] | None


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _handle_type_for(normalized: NormalizedTarget) -> TargetHandleType:
    if normalized.input_style == "alias":
        return TargetHandleType.ALIAS
    return TargetHandleType.TICKER


def _market_for(normalized: NormalizedTarget) -> Market:
    mapping = {
        "cn": Market.CN_A,
        "hk": Market.HK,
    }
    return mapping[normalized.market]


def _asset_type_for(normalized: NormalizedTarget) -> AssetType:
    mapping = {
        "equity": AssetType.EQUITY,
        "index": AssetType.INDEX,
        "etf": AssetType.FUND,
    }
    return mapping.get(normalized.target_family, AssetType.EQUITY)


def _exchange_name(exchange: str | None) -> str | None:
    mapping = {
        "SH": "SSE",
        "SZ": "SZSE",
        "HK": "HKEX",
    }
    if exchange is None:
        return None
    return mapping.get(exchange, exchange)


def _currency_for_market(normalized: NormalizedTarget) -> str | None:
    if normalized.market == "cn":
        return "CNY"
    if normalized.market == "hk":
        return "HKD"
    return None


def _timezone_for_market(normalized: NormalizedTarget) -> str | None:
    if normalized.market == "cn":
        return "Asia/Shanghai"
    if normalized.market == "hk":
        return "Asia/Hong_Kong"
    return None


def _scope_slug_for(normalized: NormalizedTarget) -> str:
    slug = f"{normalized.market}_{normalized.target_family}_{normalized.normalized_code}".lower()
    return re.sub(r"[^a-z0-9._-]+", "_", slug).strip("_")


def derive_target_scope_id(target: str) -> str:
    normalized = normalize_target(target)
    return derive_target_scope_id_from_normalized(normalized)


def derive_target_scope_id_from_normalized(normalized: NormalizedTarget) -> str:
    return f"{_TARGET_SCOPE_PREFIX}{_scope_slug_for(normalized)}"


def derive_execution_run_id(normalized: NormalizedTarget, clock: str, nonce: str) -> str:
    safe_clock = re.sub(r"[^0-9A-Za-z_-]+", "", clock).strip("_")
    safe_nonce = re.sub(r"[^0-9A-Za-z_-]+", "", nonce).strip("_")
    if not safe_clock:
        msg = "clock must contribute a non-empty execution token"
        raise ValueError(msg)
    if not safe_nonce:
        msg = "nonce must contribute a non-empty execution token"
        raise ValueError(msg)
    return (
        f"run_{normalized.market}_{normalized.target_family}_{normalized.normalized_code}_"
        f"{safe_clock}_{safe_nonce}"
    )


def derive_run_id(target: str) -> str:
    normalized = normalize_target(target)
    return derive_run_id_from_normalized(normalized)


def derive_run_id_from_normalized(normalized: NormalizedTarget) -> str:
    return f"{_LEGACY_RUN_PREFIX}{_scope_slug_for(normalized)}"


def _execution_clock_token(moment: datetime) -> str:
    return moment.astimezone(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")


def _execution_nonce() -> str:
    return secrets.token_hex(4)


def _latest_run_pointer(root: Path | str, *, target_scope_id: str) -> ArtifactLocation:
    return latest_run_pointer_location(root, target_scope_id=target_scope_id)


def _load_latest_run_id(root: Path | str, *, target_scope_id: str) -> str | None:
    pointer = _latest_run_pointer(root, target_scope_id=target_scope_id)
    payload = load_json_if_exists(pointer)
    if not isinstance(payload, dict):
        return None

    latest_run_id = payload.get("latest_run_id")
    if not isinstance(latest_run_id, str):
        return None

    try:
        safe_latest_run_id = validate_runtime_identifier(latest_run_id, field_name="latest_run_id")
    except ValueError:
        return None

    candidate = Path(root) / "runs" / safe_latest_run_id
    if candidate.is_dir():
        return safe_latest_run_id
    return None


def _persist_latest_run_id(
    root: Path | str,
    *,
    target_scope_id: str,
    run_id: str,
    generated_at: datetime,
) -> None:
    persist_json(
        _latest_run_pointer(root, target_scope_id=target_scope_id),
        {
            "schema_version": SCHEMA_VERSION,
            "target_scope_id": target_scope_id,
            "latest_run_id": run_id,
            "updated_at": generated_at,
        },
    )


def _target_class_for(normalized: NormalizedTarget) -> str:
    if normalized.market == "cn" and normalized.target_family == "equity":
        return "a_share_equity"
    if normalized.market == "hk" and normalized.target_family == "equity":
        return "hk_equity"
    if normalized.target_family == "index":
        return "index"
    if normalized.target_family == "etf":
        return "etf"
    msg = f"unsupported target class for runtime orchestration: {normalized.market}/{normalized.target_family}"
    raise ValueError(msg)


def resolve_convertible_mapping(
    target_context: TargetContext,
    provider_registry: Any = _RUNTIME_PROVIDER_REGISTRY,
) -> dict[str, Any] | None:
    if target_context.asset_type is not AssetType.EQUITY or target_context.market is not Market.CN_A:
        return None
    return provider_registry.lookup_convertible_mapping(target_context)


def resolve_target_payload(target: str) -> dict[str, Any]:
    normalized = normalize_target(target)
    target_context = _build_target_context(normalized)
    return {
        "action": "resolve",
        "ok": True,
        "target_context": target_context.model_dump(mode="json"),
        "normalized_target": normalized.model_dump(mode="json"),
        "target_scope_id": derive_target_scope_id_from_normalized(normalized),
    }


def resolve_run_id(identifier: str, *, root: Path | str = ARTIFACTS_ROOT) -> str:
    root_path = Path(root)

    try:
        safe_identifier = validate_runtime_identifier(identifier, field_name="run_id")
    except ValueError:
        safe_identifier = None

    if safe_identifier is not None:
        if safe_identifier.startswith(_TARGET_SCOPE_PREFIX):
            latest_run_id = _load_latest_run_id(root_path, target_scope_id=safe_identifier)
            if latest_run_id is not None:
                return latest_run_id
            return safe_identifier

        candidate = root_path / "runs" / safe_identifier
        if candidate.exists() and candidate.is_dir():
            return safe_identifier

        if safe_identifier.startswith(_LEGACY_RUN_PREFIX):
            return safe_identifier

    target_scope_id = derive_target_scope_id(identifier)
    latest_run_id = _load_latest_run_id(root_path, target_scope_id=target_scope_id)
    if latest_run_id is not None:
        return latest_run_id

    legacy_run_id = derive_run_id(identifier)
    legacy_candidate = root_path / "runs" / legacy_run_id
    if legacy_candidate.exists() and legacy_candidate.is_dir():
        return legacy_run_id

    return legacy_run_id


def _build_request(target: str, normalized: NormalizedTarget, *, generated_at: datetime) -> Request:
    as_of_date = generated_at.date()
    return Request(
        schema_version=SCHEMA_VERSION,
        target=RequestedTargetHandle(
            handle_type=_handle_type_for(normalized),
            value=target.strip(),
            market_hint=_market_for(normalized),
        ),
        start_date=as_of_date - timedelta(days=90),
        end_date=as_of_date,
        as_of=as_of_date,
    )


def _build_target_context(normalized: NormalizedTarget) -> TargetContext:
    symbol = normalized.symbol
    return TargetContext(
        canonical_id=normalized.canonical_id,
        symbol=symbol,
        display_name=symbol,
        asset_type=_asset_type_for(normalized),
        market=_market_for(normalized),
        exchange=_exchange_name(normalized.exchange),
        currency=_currency_for_market(normalized),
        timezone=_timezone_for_market(normalized),
    )


def _build_canonical_identity(normalized: NormalizedTarget, target_context: TargetContext) -> CanonicalIdentity:
    return CanonicalIdentity(
        canonical_id=target_context.canonical_id,
        normalized_code=normalized.normalized_code,
        symbol=target_context.symbol,
        display_name=target_context.display_name,
        asset_type=target_context.asset_type,
        market=target_context.market,
        exchange=target_context.exchange,
        currency=target_context.currency,
        timezone=target_context.timezone,
    )


def _load_shared_registry_or_empty(
    layout: RuntimeLayout,
    *,
    generated_at: datetime,
) -> SharedCanonicalIdentityRegistry:
    registry = load_model_if_exists(layout.shared_registry, SharedCanonicalIdentityRegistry)
    if registry is not None:
        return registry
    return SharedCanonicalIdentityRegistry(
        schema_version=SCHEMA_VERSION,
        generated_at=generated_at,
        entries=[],
    )


def _build_shared_registry_entry(
    normalized: NormalizedTarget,
    *,
    target_context: TargetContext,
    updated_at: datetime,
) -> SharedCanonicalIdentityRegistryEntry:
    hints = identity_registry_hints_for(
        market=normalized.market,
        target_family=normalized.target_family,
        normalized_code=normalized.normalized_code,
        symbol=normalized.symbol,
    )
    return SharedCanonicalIdentityRegistryEntry(
        canonical_identity=_build_canonical_identity(normalized, target_context),
        provider_symbols=hints.provider_symbols,
        primary_source=hints.primary_source,
        fallback_sources=hints.fallback_sources,
        snapshot_capability=hints.snapshot_capability,
        history_capability=hints.history_capability,
        updated_at=updated_at,
    )


def persist_shared_registry(
    layout: RuntimeLayout,
    normalized: NormalizedTarget,
    *,
    target_context: TargetContext,
    generated_at: datetime,
) -> SharedCanonicalIdentityRegistry:
    with exclusive_artifact_lock(layout.shared_registry):
        registry = _load_shared_registry_or_empty(layout, generated_at=generated_at)
        entry = _build_shared_registry_entry(
            normalized,
            target_context=target_context,
            updated_at=generated_at,
        )
        updated_registry = registry.upsert(entry, generated_at=generated_at)
        persist_json(layout.shared_registry, updated_registry)
        return updated_registry


def _safe_status_message(
    status: CoverageStatus,
    *,
    runtime_state: str,
    attempted_providers: list[str],
    provider_attempts: list[ProviderAttempt],
    primary_provider: str | None,
    fallback_provider: str | None,
    missing_reasons: list[str],
) -> str:
    try:
        return explain_runtime_state(
            runtime_state=runtime_state,
            coverage_status=status,
            attempted_providers=attempted_providers,
            provider_attempts=provider_attempts,
            primary_provider=primary_provider,
            fallback_provider=fallback_provider,
            missing_reasons=missing_reasons,
        )
    except KeyError:
        try:
            return explain_status(
                status,
                primary_provider,
                fallback_provider,
                missing_reasons=missing_reasons,
            )
        except KeyError:
            if status is CoverageStatus.AVAILABLE:
                return f"available via {primary_provider}" if primary_provider else "available"
            return runtime_state


def _root_ref(layout: RuntimeLayout, run_relative_path: str) -> str:
    return f"runs/{layout.run_id}/{run_relative_path}"


def _provider_attempt_values(attempts: list[ProviderAttempt]) -> list[dict[str, Any]]:
    return [attempt.model_dump(mode="json") for attempt in attempts]


def _runtime_routes(*, dimension_id: str, target_class: str):
    return resolve_runtime_routes(dimension_id, target_class)


def _surfaced_coverage_status(coverage_status: CoverageStatus | None, *, runtime_state: str) -> str | None:
    if coverage_status is None:
        return None
    if runtime_state in {"not_attempted_yet", "gated_before_enablement"}:
        return runtime_state
    return coverage_status.value


def _surfaced_dimension_state_lists(
    *,
    runtime_state: str,
    provider_attempts: list[ProviderAttempt],
    missing_reasons: list[str],
    uncertainty_flags: list[str],
) -> tuple[list[str], list[str]]:
    if runtime_state in {"not_attempted_yet", "gated_before_enablement"} and not any(
        attempt.attempted for attempt in provider_attempts
    ):
        return [], []
    return list(missing_reasons), list(uncertainty_flags)


def _normalized_string_list(values: Any) -> list[str]:
    if not isinstance(values, list):
        return []
    return [str(value) for value in values if isinstance(value, str) and value.strip()]


def _normalized_mapping(values: Any) -> dict[str, Any]:
    if not isinstance(values, dict):
        return {}
    return deepcopy(values)


def _dimension_enrich_pending(payload_like: Any) -> list[str]:
    direct = getattr(payload_like, "enrich_pending", None)
    if direct is None and isinstance(payload_like, dict):
        direct = payload_like.get("enrich_pending")
    if direct is not None:
        return _normalized_string_list(direct)

    derived_metrics = getattr(payload_like, "derived_metrics", None)
    if derived_metrics is None and isinstance(payload_like, dict):
        derived_metrics = payload_like.get("derived_metrics")
    if isinstance(derived_metrics, dict):
        return _normalized_string_list(derived_metrics.get("enrich_pending"))
    return []


def _dimension_provider_governance(payload_like: Any) -> dict[str, Any]:
    direct = getattr(payload_like, "provider_governance", None)
    if direct is None and isinstance(payload_like, dict):
        direct = payload_like.get("provider_governance")
    if direct is not None:
        return _normalized_mapping(direct)

    data = getattr(payload_like, "data", None)
    if isinstance(data, dict) and isinstance(data.get("provider_governance"), dict):
        return _normalized_mapping(data.get("provider_governance"))

    derived_metrics = getattr(payload_like, "derived_metrics", None)
    if derived_metrics is None and isinstance(payload_like, dict):
        derived_metrics = payload_like.get("derived_metrics")
    if isinstance(derived_metrics, dict):
        return _normalized_mapping(derived_metrics.get("provider_governance"))
    return {}


def _surfaced_dimension_payload(payload: dict[str, Any], record: DimensionRecord) -> dict[str, Any]:
    surfaced = _surfaced_coverage_status(record.coverage_status, runtime_state=record.runtime_state)
    normalized = deepcopy(payload)
    if surfaced is not None:
        normalized["coverage_status"] = surfaced
    normalized["runtime_mode"] = record.runtime_mode.value
    normalized["runtime_state"] = record.runtime_state
    normalized["source_providers"] = list(record.source_providers)
    normalized["fixture_source_providers"] = list(record.fixture_source_providers)
    normalized["attempted_providers"] = list(record.attempted_providers)
    normalized["provider_attempts"] = _provider_attempt_values(record.provider_attempts)
    normalized["message"] = record.message

    if "sources" in normalized:
        retained_providers = set(record.source_providers)
        normalized["sources"] = [
            source
            for source in normalized.get("sources", [])
            if isinstance(source, dict) and source.get("provider_id") in retained_providers
        ]

    if "state" in normalized and isinstance(normalized["state"], dict):
        if surfaced is not None:
            normalized["state"]["coverage_status"] = surfaced
        normalized["state"]["missing_reasons"] = list(record.missing_reasons)
        normalized["state"]["uncertainty_flags"] = list(record.uncertainty_flags)
    else:
        normalized["missing_reasons"] = list(record.missing_reasons)
        normalized["uncertainty_flags"] = list(record.uncertainty_flags)

    return normalized


def _persist_dimension_payload(record: DimensionRecord, payload: dict[str, Any]) -> dict[str, Any]:
    persisted_payload = _surfaced_dimension_payload(payload, record)
    persist_json(
        ArtifactLocation(
            artifact_id=record.artifact_id,
            ref=record.root_ref,
            path=record.absolute_path,
            format="json",
        ),
        persisted_payload,
    )
    return persisted_payload


def _shared_snapshot_dimension_coverage(records: list[DimensionRecord]) -> dict[str, str]:
    coverage: dict[str, str] = {}
    for record in records:
        if not record.included_in_shared_snapshot:
            continue
        surfaced = _surfaced_coverage_status(record.coverage_status, runtime_state=record.runtime_state)
        if surfaced is not None:
            coverage[record.dimension_id] = surfaced
    return coverage


def _shared_snapshot_section_coverage_status(
    dimension_id: str,
    payload: dict[str, Any],
    *,
    surfaced_dimension_coverage: dict[str, str],
) -> str | None:
    return surfaced_dimension_coverage.get(dimension_id, payload.get("coverage_status"))


def _source_provider_ids(sources: list[Any]) -> list[str]:
    return [source.provider_id for source in sources]


def _real_fetch_execution_truth(
    *,
    source_providers: list[str],
    provider_attempts: list[ProviderAttempt],
) -> DimensionExecutionTruth:
    return DimensionExecutionTruth(
        source_providers=list(source_providers),
        fixture_source_providers=[],
        provider_attempts=list(provider_attempts),
        runtime_mode=RuntimeMode.REAL_FETCH,
    )


def _dimension_execution_truth(
    *,
    dimension_id: str,
    target_class: str,
    coverage_status: CoverageStatus | None,
    raw_source_providers: list[str],
) -> DimensionExecutionTruth:
    if coverage_status is None:
        return DimensionExecutionTruth(
            source_providers=list(raw_source_providers),
            fixture_source_providers=[],
            provider_attempts=[],
            runtime_mode=RuntimeMode.DEFERRED_RUNTIME,
        )

    routes = _runtime_routes(dimension_id=dimension_id, target_class=target_class)
    evidence = {ProviderAttemptEvidence(route.attempt_evidence) for route in routes}
    provider_attempts = build_provider_attempts_from_execution(
        routes,
        coverage_status=coverage_status,
        mainline_executed=False,
    )

    if evidence == {ProviderAttemptEvidence.DEMO_FIXTURE}:
        return DimensionExecutionTruth(
            source_providers=[],
            fixture_source_providers=list(raw_source_providers),
            provider_attempts=provider_attempts,
            runtime_mode=RuntimeMode.REPRESENTATIVE_FIXTURE,
        )

    return DimensionExecutionTruth(
        source_providers=[],
        fixture_source_providers=[],
        provider_attempts=provider_attempts,
        runtime_mode=RuntimeMode.DEFERRED_RUNTIME,
    )


def _structured_dimension_record(
    layout: RuntimeLayout,
    artifact,
    *,
    target_class: str,
    applicability_code: str,
    execution_truth: DimensionExecutionTruth | None = None,
) -> DimensionRecord:
    root_ref = _root_ref(layout, artifact.metadata.ref)
    absolute_path = layout.run_dir / artifact.metadata.path
    fallback = artifact.fallback
    truth = execution_truth or _dimension_execution_truth(
        dimension_id=artifact.metadata.dimension_id,
        target_class=target_class,
        coverage_status=artifact.coverage_status,
        raw_source_providers=_source_provider_ids(artifact.sources),
    )
    runtime_state = derive_runtime_state(artifact.coverage_status, truth.provider_attempts)
    attempted_providers = attempted_provider_ids(truth.provider_attempts)
    missing_reasons, uncertainty_flags = _surfaced_dimension_state_lists(
        runtime_state=runtime_state,
        provider_attempts=truth.provider_attempts,
        missing_reasons=list(artifact.state.missing_reasons),
        uncertainty_flags=list(artifact.state.uncertainty_flags),
    )
    return DimensionRecord(
        dimension_id=artifact.metadata.dimension_id,
        artifact_id=artifact.metadata.artifact_id,
        title=artifact.metadata.title,
        format=ArtifactFormat.JSON,
        run_relative_path=artifact.metadata.path,
        root_ref=root_ref,
        absolute_path=absolute_path,
        coverage_status=artifact.coverage_status,
        runtime_mode=truth.runtime_mode,
        runtime_state=runtime_state,
        delivery_class=_DELIVERY_MATRIX[artifact.metadata.dimension_id],
        applicability_code=applicability_code,
        source_providers=truth.source_providers,
        fixture_source_providers=truth.fixture_source_providers,
        attempted_providers=attempted_providers,
        provider_attempts=truth.provider_attempts,
        missing_reasons=missing_reasons,
        uncertainty_flags=uncertainty_flags,
        enrich_pending=_dimension_enrich_pending(artifact),
        provider_governance=_dimension_provider_governance(artifact),
        message=_safe_status_message(
            artifact.coverage_status,
            runtime_state=runtime_state,
            attempted_providers=attempted_providers,
            provider_attempts=truth.provider_attempts,
            primary_provider=truth.source_providers[0] if truth.source_providers else None,
            fallback_provider=fallback.fallback_provider if fallback is not None else None,
            missing_reasons=missing_reasons,
        ),
    )


def _digest_dimension_record(
    layout: RuntimeLayout,
    sidecar,
    *,
    target_class: str,
    applicability_code: str,
    execution_truth: DimensionExecutionTruth | None = None,
) -> DimensionRecord:
    root_ref = _root_ref(layout, sidecar.metadata.ref)
    fallback = sidecar.fallback
    truth = execution_truth or _dimension_execution_truth(
        dimension_id=sidecar.metadata.dimension_id,
        target_class=target_class,
        coverage_status=sidecar.coverage_status,
        raw_source_providers=_source_provider_ids(sidecar.sources),
    )
    runtime_state = derive_runtime_state(sidecar.coverage_status, truth.provider_attempts)
    attempted_providers = attempted_provider_ids(truth.provider_attempts)
    missing_reasons, uncertainty_flags = _surfaced_dimension_state_lists(
        runtime_state=runtime_state,
        provider_attempts=truth.provider_attempts,
        missing_reasons=list(sidecar.missing_reasons),
        uncertainty_flags=list(sidecar.uncertainty_flags),
    )
    return DimensionRecord(
        dimension_id=sidecar.metadata.dimension_id,
        artifact_id=sidecar.metadata.artifact_id,
        title=sidecar.metadata.title,
        format=ArtifactFormat.JSON,
        run_relative_path=sidecar.metadata.path,
        root_ref=root_ref,
        absolute_path=layout.run_dir / sidecar.metadata.path,
        coverage_status=sidecar.coverage_status,
        runtime_mode=truth.runtime_mode,
        runtime_state=runtime_state,
        delivery_class=_DELIVERY_MATRIX[sidecar.metadata.dimension_id],
        applicability_code=applicability_code,
        source_providers=truth.source_providers,
        fixture_source_providers=truth.fixture_source_providers,
        attempted_providers=attempted_providers,
        provider_attempts=truth.provider_attempts,
        missing_reasons=missing_reasons,
        uncertainty_flags=uncertainty_flags,
        enrich_pending=_dimension_enrich_pending(sidecar),
        provider_governance=_dimension_provider_governance(sidecar),
        message=_safe_status_message(
            sidecar.coverage_status,
            runtime_state=runtime_state,
            attempted_providers=attempted_providers,
            provider_attempts=truth.provider_attempts,
            primary_provider=truth.source_providers[0] if truth.source_providers else None,
            fallback_provider=fallback.fallback_provider if fallback is not None else None,
            missing_reasons=missing_reasons,
        ),
        locator_run_relative_path=sidecar.metadata.digest_ref,
        locator_format=ArtifactFormat.MARKDOWN,
    )


def _build_d13_artifact(
    target_context: TargetContext,
    *,
    run_id: str,
    as_of: datetime,
) -> Any:
    return build_d13(
        target_context,
        run_id=run_id,
        as_of=as_of,
    )


def _artifact_index_entry(record: DimensionRecord, *, packet_master_ids: list[str], as_of: datetime) -> ArtifactIndexEntry:
    role = ExecutionRole.LLM_READY_CONTEXT if record.dimension_id in _DIGEST_DIMENSIONS else ExecutionRole.SHARED_VIEW_SOURCE
    surfaced_coverage = _surfaced_coverage_status(record.coverage_status, runtime_state=record.runtime_state)
    return ArtifactIndexEntry(
        artifact_id=record.artifact_id,
        dimension_id=record.dimension_id,
        title=record.title,
        format=record.locator_format or record.format,
        path=record.locator_run_relative_path or record.run_relative_path,
        execution_role=role,
        as_of=as_of,
        coverage_status=surfaced_coverage or CoverageStatus.REQUIREMENT_GAP,
        runtime_mode=record.runtime_mode,
        included_in_shared_snapshot=record.included_in_shared_snapshot,
        included_in_rule_packets=list(packet_master_ids),
        sources=record.source_providers,
    )


def _artifact_index_dimension_entry(record: DimensionRecord) -> ArtifactDimensionEntry:
    return ArtifactDimensionEntry(
        artifact_id=record.artifact_id,
        dimension_id=record.dimension_id,
        title=record.title,
        delivery_class=record.delivery_class,
        applicability_code=record.applicability_code,
        runtime_state=record.runtime_state,
        runtime_mode=record.runtime_mode,
        coverage_status=_surfaced_coverage_status(record.coverage_status, runtime_state=record.runtime_state),
        format=record.locator_format or record.format,
        path=(record.locator_run_relative_path or record.run_relative_path) if record.runtime_state != "deferred_runtime" else None,
        planned_path=record.run_relative_path if record.runtime_state == "deferred_runtime" else None,
        source_providers=record.source_providers,
        fixture_source_providers=record.fixture_source_providers,
        attempted_providers=record.attempted_providers,
        provider_attempts=record.provider_attempts,
        missing_reasons=record.missing_reasons,
        uncertainty_flags=record.uncertainty_flags,
        enrich_pending=record.enrich_pending,
        provider_governance=record.provider_governance,
        message=record.message,
        included_in_shared_snapshot=record.included_in_shared_snapshot,
    )


def _run_relative_ref(run_id: str, artifact_path: str | None) -> str | None:
    if artifact_path is None:
        return None
    return f"runs/{run_id}/{artifact_path}"


def _surface_index_dimension_entry(layout: RuntimeLayout, entry: dict[str, Any]) -> dict[str, Any]:
    dimension = ArtifactDimensionEntry.model_validate(entry)
    surfaced = {
        "dimension_id": dimension.dimension_id,
        "artifact_id": dimension.artifact_id,
        "title": dimension.title,
        "delivery_class": dimension.delivery_class,
        "applicability_code": dimension.applicability_code,
        "runtime_state": dimension.runtime_state,
        "runtime_mode": dimension.runtime_mode.value,
        "coverage_status": (dimension.coverage_status.value if hasattr(dimension.coverage_status, "value") else dimension.coverage_status),
        "format": dimension.format.value,
        "source_providers": list(dimension.source_providers),
        "fixture_source_providers": list(dimension.fixture_source_providers),
        "attempted_providers": list(dimension.attempted_providers),
        "provider_attempts": _provider_attempt_values(dimension.provider_attempts),
        "missing_reasons": list(dimension.missing_reasons),
        "uncertainty_flags": list(dimension.uncertainty_flags),
        "enrich_pending": list(dimension.enrich_pending),
        "provider_governance": deepcopy(dimension.provider_governance),
        "message": dimension.message,
        "included_in_shared_snapshot": dimension.included_in_shared_snapshot,
    }

    if dimension.path is not None:
        surfaced.update(
            {
                "path": dimension.path,
                "ref": _run_relative_ref(layout.run_id, dimension.path),
                "exists": (layout.run_dir / dimension.path).exists(),
            }
        )
    else:
        surfaced.update({"path": None, "ref": None, "exists": False})

    if dimension.planned_path is not None:
        surfaced.update(
            {
                "planned_path": dimension.planned_path,
                "planned_ref": _run_relative_ref(layout.run_id, dimension.planned_path),
            }
        )

    return surfaced


def _snapshot_ref(record: DimensionRecord) -> SnapshotArtifactRef:
    return SnapshotArtifactRef(
        dimension_id=record.dimension_id,
        artifact_id=record.artifact_id,
        path=record.locator_run_relative_path or record.run_relative_path,
        format=record.locator_format or record.format,
    )


def _planned_artifact_metadata(record: DimensionRecord) -> dict[str, Any]:
    return {
        "planned_path": record.run_relative_path,
        "planned_ref": record.root_ref,
    }


def _record_locator_path(record: DimensionRecord) -> str:
    return record.locator_run_relative_path or record.run_relative_path


def _record_locator_ref(record: DimensionRecord) -> str:
    if record.locator_run_relative_path is None:
        return record.root_ref
    run_id = record.root_ref.split("/", 2)[1]
    return _run_relative_ref(run_id, _record_locator_path(record)) or record.root_ref


def _record_locator_exists(record: DimensionRecord) -> bool:
    return (record.absolute_path.parents[1] / _record_locator_path(record)).exists()


def _status_dimension_records(
    records: list[DimensionRecord],
    *,
    include_in_shared_snapshot: bool,
) -> list[DimensionRecord]:
    if include_in_shared_snapshot:
        return list(records)
    return [replace(record, included_in_shared_snapshot=False) for record in records]


def _dimension_matrix_entry(record: DimensionRecord) -> dict[str, Any]:
    entry = {
        "dimension_id": record.dimension_id,
        "artifact_id": record.artifact_id,
        "title": record.title,
        "delivery_class": record.delivery_class,
        "applicability_code": record.applicability_code,
        "runtime_state": record.runtime_state,
        "runtime_mode": record.runtime_mode.value,
        "coverage_status": _surfaced_coverage_status(record.coverage_status, runtime_state=record.runtime_state),
        "path": _record_locator_path(record),
        "ref": _record_locator_ref(record),
        "format": (record.locator_format or record.format).value,
        "exists": _record_locator_exists(record),
        "source_providers": record.source_providers,
        "fixture_source_providers": record.fixture_source_providers,
        "attempted_providers": record.attempted_providers,
        "provider_attempts": _provider_attempt_values(record.provider_attempts),
        "missing_reasons": record.missing_reasons,
        "uncertainty_flags": record.uncertainty_flags,
        "enrich_pending": list(record.enrich_pending),
        "provider_governance": deepcopy(record.provider_governance),
        "message": record.message,
        "included_in_shared_snapshot": record.included_in_shared_snapshot,
    }
    if record.runtime_state == "deferred_runtime":
        entry.update(
            {
                "path": None,
                "ref": None,
                **_planned_artifact_metadata(record),
            }
        )
    return entry


def _dimension_matrix(records: list[DimensionRecord]) -> dict[str, dict[str, Any]]:
    return {record.dimension_id: _dimension_matrix_entry(record) for record in records}



def _normalize_selected_dimensions(selected_dimensions: list[str] | tuple[str, ...] | None) -> list[str] | None:
    if selected_dimensions is None:
        return None

    normalized: list[str] = []
    seen: set[str] = set()
    for dimension_id in _DIMENSION_ORDER:
        if dimension_id in selected_dimensions and dimension_id not in seen:
            normalized.append(dimension_id)
            seen.add(dimension_id)

    unknown = [dimension_id for dimension_id in selected_dimensions if dimension_id not in seen]
    if unknown:
        msg = f"unknown selected_dimensions: {', '.join(unknown)}"
        raise ValueError(msg)
    if not normalized:
        raise ValueError("selected_dimensions must not be empty")
    return normalized


def _packet_master_ids(layout: RuntimeLayout) -> list[str]:
    return sorted(packet_path.stem for packet_path in layout.rule_packets_dir.glob("*.json"))


def _coverage_status_for_record(value: Any) -> CoverageStatus | None:
    normalized = value.value if hasattr(value, "value") else value
    if not isinstance(normalized, str):
        return None
    try:
        return CoverageStatus(normalized)
    except ValueError:
        return None


def _dimension_payload_location_index(layout: RuntimeLayout) -> dict[tuple[str, str], ArtifactLocation]:
    locations: dict[tuple[str, str], ArtifactLocation] = {}
    for path in sorted(layout.dimensions_dir.glob("*.json")):
        location = ArtifactLocation(
            artifact_id=path.stem,
            ref=path.relative_to(layout.root).as_posix(),
            path=path,
            format="json",
        )
        payload = load_json(location)
        metadata = payload.get("metadata") or {}
        artifact_id = metadata.get("artifact_id")
        dimension_id = metadata.get("dimension_id")
        if not isinstance(artifact_id, str) or not artifact_id:
            continue
        if not isinstance(dimension_id, str) or not dimension_id:
            continue
        locations[(dimension_id, artifact_id)] = location
    return locations


def _record_from_dimension_entry(
    layout: RuntimeLayout,
    entry: ArtifactDimensionEntry,
    *,
    payload_location: ArtifactLocation,
) -> DimensionRecord:
    run_relative_path = payload_location.path.relative_to(layout.run_dir).as_posix()
    locator_run_relative_path = entry.path if entry.path != run_relative_path else None
    locator_format = entry.format if locator_run_relative_path is not None else None
    return DimensionRecord(
        dimension_id=entry.dimension_id,
        artifact_id=entry.artifact_id,
        title=entry.title,
        format=ArtifactFormat.JSON,
        run_relative_path=run_relative_path,
        root_ref=payload_location.ref,
        absolute_path=payload_location.path,
        coverage_status=_coverage_status_for_record(entry.coverage_status),
        runtime_mode=entry.runtime_mode,
        runtime_state=entry.runtime_state,
        delivery_class=entry.delivery_class,
        applicability_code=entry.applicability_code,
        source_providers=list(entry.source_providers),
        fixture_source_providers=list(entry.fixture_source_providers),
        attempted_providers=list(entry.attempted_providers),
        provider_attempts=list(entry.provider_attempts),
        missing_reasons=list(entry.missing_reasons),
        uncertainty_flags=list(entry.uncertainty_flags),
        enrich_pending=list(entry.enrich_pending),
        provider_governance=deepcopy(entry.provider_governance),
        message=entry.message,
        included_in_shared_snapshot=entry.included_in_shared_snapshot,
        locator_run_relative_path=locator_run_relative_path,
        locator_format=locator_format,
    )


def _load_run_records_and_payloads(
    layout: RuntimeLayout,
) -> tuple[ArtifactIndex, list[DimensionRecord], dict[str, dict[str, Any]]]:
    artifact_index = ArtifactIndex.model_validate(load_json(layout.artifact_index))
    payload_locations = _dimension_payload_location_index(layout)
    records: list[DimensionRecord] = []
    payloads: dict[str, dict[str, Any]] = {}
    ordered_dimension_ids = [
        *[dimension_id for dimension_id in _DIMENSION_ORDER if dimension_id in artifact_index.dimensions],
        *[dimension_id for dimension_id in artifact_index.dimensions if dimension_id not in _DIMENSION_ORDER],
    ]

    for dimension_id in ordered_dimension_ids:
        entry = artifact_index.dimensions[dimension_id]
        payload_location = payload_locations.get((dimension_id, entry.artifact_id))
        if payload_location is None:
            if isinstance(entry.planned_path, str) and entry.planned_path:
                payload_path = layout.run_dir / entry.planned_path
                payload_location = ArtifactLocation(
                    artifact_id=entry.artifact_id,
                    ref=f"runs/{layout.run_id}/{entry.planned_path}",
                    path=payload_path,
                    format="json",
                )
            else:
                msg = f"payload file not found for run {layout.run_id} dimension {dimension_id}"
                raise FileNotFoundError(msg)
        payloads[dimension_id] = load_json(payload_location)
        records.append(_record_from_dimension_entry(layout, entry, payload_location=payload_location))

    return artifact_index, records, payloads


def _combined_provider_attempts(
    current_attempts: list[ProviderAttempt],
    new_attempts: list[ProviderAttempt],
) -> list[ProviderAttempt]:
    combined: list[ProviderAttempt] = []
    seen: set[str] = set()
    for attempt in [*current_attempts, *new_attempts]:
        signature = repr(attempt.model_dump(mode="json"))
        if signature in seen:
            continue
        seen.add(signature)
        combined.append(attempt)
    return combined


def _d17_has_sync_deferred_etf_truth(payload: dict[str, Any]) -> bool:
    derived_metrics = payload.get("derived_metrics") or {}
    state = payload.get("state") or {}
    sync_deferred_blocks = {
        block_name
        for block_name in derived_metrics.get("sync_deferred_blocks", [])
        if isinstance(block_name, str)
    }
    uncertainty_flags = {
        flag
        for flag in state.get("uncertainty_flags", [])
        if isinstance(flag, str)
    }
    missing_reasons = {
        reason
        for reason in state.get("missing_reasons", [])
        if isinstance(reason, str)
    }
    return (
        "etf_flows" in sync_deferred_blocks
        or "sync_deferred_block:etf_flows" in uncertainty_flags
        or "sync_deferred_block:etf_flows" in missing_reasons
    )


def _normalize_enrich_dimensions(
    dimensions: list[str] | tuple[str, ...] | None,
    *,
    payloads: dict[str, dict[str, Any]],
) -> list[str]:
    if dimensions is not None:
        normalized = _normalize_selected_dimensions(dimensions)
        assert normalized is not None
        unsupported = [dimension_id for dimension_id in normalized if dimension_id not in {"D16", "D17"}]
        if unsupported:
            msg = f"staged enrich only supports D16/D17: {', '.join(unsupported)}"
            raise ValueError(msg)
        return normalized

    pending: list[str] = []
    d16_payload = payloads.get("D16") or {}
    if list(d16_payload.get("enrich_pending") or []):
        pending.append("D16")
    d17_payload = payloads.get("D17") or {}
    if _d17_has_sync_deferred_etf_truth(d17_payload):
        pending.append("D17")
    if not pending:
        raise ValueError("no staged enrichable dimensions are pending for this run")
    return pending



def _persist_runtime_profile(
    layout: RuntimeLayout,
    *,
    generated_at: datetime,
    selected_dimensions: list[str] | None,
    events: list[dict[str, Any]],
    execution_stage: str = "sync_run",
) -> None:
    events = _retained_runtime_profile_events(events)
    budget_targets = _runtime_profile_budget_targets()
    execution_record = _runtime_profile_execution_record(
        generated_at=generated_at,
        selected_dimensions=selected_dimensions,
        events=events,
        budget_targets=budget_targets,
        execution_stage=execution_stage,
    )
    persist_json(
        layout.runtime_profile,
        {
            "schema_version": SCHEMA_VERSION,
            "run_id": layout.run_id,
            "generated_at": generated_at,
            "selected_dimensions": selected_dimensions,
            "budget_targets": budget_targets,
            "budget_summary": _runtime_profile_budget_summary(events, budget_targets=budget_targets),
            "events": events,
            "execution_history": [execution_record],
            "latest_execution": execution_record,
        },
    )


def _runtime_profile_budget_targets() -> dict[str, Any]:
    return {
        "latency_budgets_ms": deepcopy(_RUNTIME_PROFILE_BUDGETS_MS),
        "route_governance": runtime_governance_budget_targets(),
        "provider_governance": runtime_provider_budget_targets(),
    }


def _budget_status(*, actual_ms: int, target_ms: int | None) -> str:
    if target_ms is None:
        return "no_budget_defined"
    return "within_budget" if actual_ms <= target_ms else "over_budget"


def _retained_runtime_profile_events(events: list[dict[str, Any]]) -> list[dict[str, Any]]:
    dimensions_with_available_truth = {
        str(event.get("dimension_id"))
        for event in events
        if event.get("dimension_id") is not None and event.get("outcome") == "available"
    }
    if not dimensions_with_available_truth:
        return list(events)

    retained: list[dict[str, Any]] = []
    for event in events:
        dimension_id = event.get("dimension_id")
        if dimension_id in dimensions_with_available_truth and event.get("outcome") != "available":
            continue
        retained.append(event)
    return retained


def _budget_sample_kind(events: list[dict[str, Any]]) -> str:
    if not events:
        return "no_profile_events"

    outcomes = {str(event.get("outcome")) for event in events if event.get("outcome") is not None}
    if "available" in outcomes:
        return "live_success_observed"
    if "runtime_failed" in outcomes:
        return "failure_or_gated_only"
    if "insufficient" in outcomes:
        return "degraded_without_live_success"
    return "failure_or_gated_only"


def _budget_summary_entry(
    events: list[dict[str, Any]],
    *,
    target_ms: int | None,
) -> dict[str, Any]:
    actual_ms = sum(
        int(event.get("elapsed_ms", 0))
        for event in events
        if isinstance(event.get("elapsed_ms"), int)
    )
    sample_kind = _budget_sample_kind(events)
    status = _budget_status(actual_ms=actual_ms, target_ms=target_ms)
    if sample_kind in {"failure_or_gated_only", "no_profile_events"}:
        status = "not_evaluable"
    return {
        "metric": "profiled_provider_elapsed_ms",
        "target_ms": target_ms,
        "actual_ms": actual_ms,
        "status": status,
        "event_count": len(events),
        "sample_kind": sample_kind,
    }


def _runtime_profile_budget_summary(
    events: list[dict[str, Any]],
    *,
    budget_targets: dict[str, Any],
) -> dict[str, Any]:
    latency_budgets = budget_targets.get("latency_budgets_ms") or {}
    full_run_target = latency_budgets.get("full_run_profiled_provider_elapsed_ms")
    dimensions: dict[str, dict[str, Any]] = {}
    dimension_targets = latency_budgets.get("dimensions") or {}
    for dimension_id, target_ms in dimension_targets.items():
        dimension_events = [event for event in events if event.get("dimension_id") == dimension_id]
        if not dimension_events:
            continue
        dimensions[dimension_id] = _budget_summary_entry(dimension_events, target_ms=target_ms)

    return {
        "full_run": _budget_summary_entry(events, target_ms=full_run_target),
        "dimensions": dimensions,
    }


def _runtime_profile_execution_record(
    *,
    generated_at: Any,
    selected_dimensions: list[str] | None,
    events: list[dict[str, Any]],
    budget_targets: dict[str, Any],
    execution_stage: str,
) -> dict[str, Any]:
    return {
        "execution_stage": execution_stage,
        "generated_at": generated_at,
        "selected_dimensions": selected_dimensions,
        "event_count": len(events),
        "budget_summary": _runtime_profile_budget_summary(events, budget_targets=budget_targets),
        "events": events,
    }


def _runtime_profile_history(
    profile: dict[str, Any] | None,
    *,
    budget_targets: dict[str, Any],
) -> list[dict[str, Any]]:
    if not profile:
        return []

    history = profile.get("execution_history")
    if isinstance(history, list) and history:
        return list(history)

    events = profile.get("events")
    if not isinstance(events, list):
        return []

    return [
        _runtime_profile_execution_record(
            generated_at=profile.get("generated_at"),
            selected_dimensions=profile.get("selected_dimensions"),
            events=events,
            budget_targets=budget_targets,
            execution_stage="sync_run",
        )
    ]


def _append_runtime_profile_execution(
    layout: RuntimeLayout,
    *,
    generated_at: datetime,
    selected_dimensions: list[str] | None,
    events: list[dict[str, Any]],
    execution_stage: str,
) -> None:
    events = _retained_runtime_profile_events(events)
    budget_targets = _runtime_profile_budget_targets()
    execution_record = _runtime_profile_execution_record(
        generated_at=generated_at,
        selected_dimensions=selected_dimensions,
        events=events,
        budget_targets=budget_targets,
        execution_stage=execution_stage,
    )
    existing_profile = load_json_if_exists(layout.runtime_profile) or {}
    if not existing_profile:
        persist_json(
            layout.runtime_profile,
            {
                "schema_version": SCHEMA_VERSION,
                "run_id": layout.run_id,
                "generated_at": generated_at,
                "selected_dimensions": selected_dimensions,
                "budget_targets": budget_targets,
                "budget_summary": execution_record["budget_summary"],
                "events": events,
                "execution_history": [execution_record],
                "latest_execution": execution_record,
            },
        )
        return

    persist_json(
        layout.runtime_profile,
        {
            **existing_profile,
            "schema_version": SCHEMA_VERSION,
            "run_id": layout.run_id,
            "budget_targets": budget_targets,
            "execution_history": [
                *_runtime_profile_history(existing_profile, budget_targets=budget_targets),
                execution_record,
            ],
            "latest_execution": execution_record,
        },
    )



def _dataset_coverage_from_dimensions(*dimension_statuses: str | None) -> CoverageStatus:
    return dataset_coverage_from_dimensions(*dimension_statuses)



def _shared_snapshot_sections(
    payloads: dict[str, dict[str, Any]], *, surfaced_dimension_coverage: dict[str, str]
) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
    d1 = payloads["D1"]
    d2 = payloads["D2"]
    d3 = payloads["D3"]
    d4 = payloads["D4"]
    d5 = payloads["D5"]
    d6 = payloads["D6"]
    d7 = payloads["D7"]
    d8 = payloads["D8"]
    d9 = payloads["D9"]
    d10 = payloads["D10"]
    d12 = payloads["D12"]
    d14 = payloads["D14"]
    d15 = payloads["D15"]
    d16 = payloads["D16"]
    d17 = payloads["D17"]

    def section_surface(dimension_id: str, payload: dict[str, Any], **content: Any) -> dict[str, Any]:
        return {
            "coverage_status": _shared_snapshot_section_coverage_status(
                dimension_id,
                payload,
                surfaced_dimension_coverage=surfaced_dimension_coverage,
            ),
            "runtime_mode": payload.get("runtime_mode"),
            **content,
        }

    market_data = {
        "quote": section_surface(
            "D1",
            d1,
            snapshot=d1["data"].get("quote", {}),
        ),
        "price_window": section_surface(
            "D2",
            d2,
            recent_bar_count=len((d2["data"].get("recent_bars") or {}).get("bars", [])),
            intraday_bar_count=len((d2["data"].get("intraday_window") or {}).get("bars", [])),
        ),
        "market_heat": section_surface(
            "D8",
            d8,
            snapshot=d8["data"].get("heat_rank", {}),
        ),
        "global_regime": section_surface(
            "D17",
            d17,
            relative_value_factors=d17["data"]["relative_value_factors"],
            volatility_source_resolution=((d17["data"].get("volatility") or {}).get("source_resolution") or {}),
            fx_source_resolution=((d17["data"].get("fx") or {}).get("source_resolution") or {}),
            block_coverage=d17["data"].get("block_coverage", {}),
            etf_flows_status=(d17["data"].get("block_coverage", {}) or {}).get("etf_flows"),
            unresolved_items=d17["data"].get("unresolved_items", {}),
        ),
    }
    financial_data = {
        "fundamentals": section_surface(
            "D3",
            d3,
            issuer_profile=d3["data"].get("issuer_profile", {}),
        ),
        "valuation": section_surface(
            "D4",
            d4,
            data=d4["data"],
        ),
        "industry_context": section_surface(
            "D5",
            d5,
            data=d5["data"],
        ),
        "fund_flow": section_surface(
            "D6",
            d6,
            missing_reasons=d6["state"]["missing_reasons"],
        ),
        "market_structure": section_surface(
            "D7",
            d7,
            missing_reasons=d7["state"]["missing_reasons"],
        ),
        "event_rule_metadata": section_surface(
            "D12",
            d12,
            actions_count=len(d12["data"]["actions"]),
            has_earnings_calendar=bool(d12["data"]["earnings_calendar"]),
            has_trading_rules=bool(d12["data"]["trading_rules"]),
        ),
        "index_benchmark": section_surface(
            "D14",
            d14,
            benchmark_count=len(d14["data"].get("broad_market_benchmarks", [])),
        ),
        "convertible_linkage": section_surface(
            "D15",
            d15,
            missing_reasons=d15["state"]["missing_reasons"],
        ),
    }
    news_or_sentiment = {
        "news_digest": section_surface(
            "D9",
            d9,
            entry_count=len(d9["entries"]),
        ),
        "research_digest": section_surface(
            "D10",
            d10,
            entry_count=len(d10["entries"]),
        ),
        "external_context": section_surface(
            "D16",
            d16,
            entry_count=len(d16["entries"]),
        ),
    }
    return market_data, financial_data, news_or_sentiment


def _build_artifact_index(
    layout: RuntimeLayout,
    artifacts: list[ArtifactIndexEntry],
    dimensions: dict[str, ArtifactDimensionEntry],
    generated_at: datetime,
    *,
    shared_snapshot_ref: str | None,
) -> ArtifactIndex:
    return ArtifactIndex(
        schema_version=SCHEMA_VERSION,
        run_id=layout.run_id,
        generated_at=generated_at,
        request_ref=layout.request.ref,
        shared_snapshot_ref=shared_snapshot_ref,
        artifacts=artifacts,
        dimensions=dimensions,
    )


def _registry_backed_target_context(layout: RuntimeLayout, *, canonical_id: str) -> TargetContext:
    registry = load_model_if_exists(layout.shared_registry, SharedCanonicalIdentityRegistry)
    if registry is None:
        msg = f"shared registry must exist before shared snapshot build: {layout.shared_registry.ref}"
        raise FileNotFoundError(msg)

    for entry in registry.entries:
        if entry.canonical_identity.canonical_id == canonical_id:
            return TargetContext.model_validate(
                entry.canonical_identity.model_dump(mode="python", exclude={"normalized_code"})
            )

    msg = f"shared registry missing canonical identity for snapshot target: {canonical_id}"
    raise ValueError(msg)



def request_target_handle(target_context: TargetContext) -> str:
    return target_context.symbol

def _build_shared_snapshot(
    layout: RuntimeLayout,
    *,
    target_context: TargetContext,
    records: list[DimensionRecord],
    payloads: dict[str, dict[str, Any]],
    generated_at: datetime,
    request_as_of: datetime | None,
) -> SharedSnapshot:
    dimension_matrix = _dimension_matrix(records)
    surfaced_dimension_coverage = _shared_snapshot_dimension_coverage(records)
    market_data, financial_data, news_or_sentiment = _shared_snapshot_sections(
        payloads,
        surfaced_dimension_coverage=surfaced_dimension_coverage,
    )
    built_records = [record for record in records if record.included_in_shared_snapshot]
    registry_target_context = _registry_backed_target_context(
        layout,
        canonical_id=target_context.canonical_id,
    )

    datasets = {
        "market_data": dataset_coverage_from_dimensions(
            *(surfaced_dimension_coverage.get(dimension_id) for dimension_id in ["D1", "D2", "D8", "D17"])
        ),
        "financial_data": dataset_coverage_from_dimensions(
            *(surfaced_dimension_coverage.get(dimension_id) for dimension_id in ["D3", "D4", "D5", "D6", "D7", "D12", "D14", "D15"])
        ),
        "news_or_sentiment": dataset_coverage_from_dimensions(
            *(surfaced_dimension_coverage.get(dimension_id) for dimension_id in ["D9", "D10", "D16"])
        ),
    }

    return SharedSnapshot(
        schema_version=SCHEMA_VERSION,
        run_id=layout.run_id,
        request_ref=layout.request.ref,
        generated_at=generated_at,
        market_data=market_data,
        financial_data=financial_data,
        news_or_sentiment=news_or_sentiment,
        metadata=SharedSnapshotMetadata(
            target_context=registry_target_context,
            ticker=request_target_handle(target_context),
            dimension_artifacts=[_snapshot_ref(record) for record in built_records],
            dimension_matrix=dimension_matrix,
            identity_registry_ref=layout.shared_registry.ref,
            selected_analysts=[],
            snapshot_immutable=True,
            shared_inputs_precomputed=True,
            packet_builders_must_remain_snapshot_only=True,
        ),
        data_sources={
            "dimensions": {record.dimension_id: record.source_providers for record in records},
            "fixture_dimensions": {
                record.dimension_id: record.fixture_source_providers
                for record in records
                if record.fixture_source_providers
            },
            "runtime_modes": {record.dimension_id: record.runtime_mode.value for record in records},
            "delivery_matrix": _DELIVERY_MATRIX,
        },
        coverage=SharedSnapshotCoverage(
            ticker=request_target_handle(target_context),
            request_window=(request_as_of or generated_at).isoformat(),
            datasets=datasets,
            dimensions=surfaced_dimension_coverage,
        ),
    )


def _rule_packet_input_refs(records: list[DimensionRecord]) -> list[str]:
    return [
        record.locator_run_relative_path or record.run_relative_path
        for record in records
        if record.included_in_shared_snapshot
        and record.runtime_state not in {"not_attempted_yet", "gated_before_enablement", "not_applicable"}
    ]


def _rule_packet_payloads(payloads: dict[str, dict[str, Any]]) -> dict[str, dict[str, Any]]:
    return deepcopy(payloads)


def _build_rule_packet(
    *,
    layout: RuntimeLayout,
    request: Request,
    generated_at: datetime,
    packet_master_id: str,
    records: list[DimensionRecord],
    payloads: dict[str, dict[str, Any]],
) -> RulePacket:
    truth = build_rule_packet_truth(records, _rule_packet_payloads(payloads))
    return RulePacket(
        schema_version=SCHEMA_VERSION,
        master_id=packet_master_id,
        ticker=request.target.value,
        time_range=TimeRange(
            start_date=request.start_date or generated_at.date(),
            end_date=request.end_date or generated_at.date(),
            as_of=generated_at,
        ),
        input_refs=RulePacketInputRefs(
            request=layout.request.ref,
            shared_snapshot=layout.shared_snapshot.ref,
            artifacts=_rule_packet_input_refs(records),
        ),
        sub_analyses=truth["sub_analyses"],
        score=truth["score"],
        max_score=truth["max_score"],
        preliminary_signal=truth["preliminary_signal"],
        key_metrics=truth["key_metrics"],
        dimension_states=truth["dimension_states"],
        dimension_coverages=truth["dimension_coverages"],
        dimension_messages=truth["dimension_messages"],
        uncertainty_flags=truth["uncertainty_flags"],
        missing_data_flags=truth["missing_data_flags"],
    )


def _representative_basics(target_context: TargetContext) -> dict[str, Any]:
    return {}


def _representative_context(target_context: TargetContext) -> dict[str, Any]:
    return {}


def _representative_d9_entries(target_context: TargetContext) -> list[dict[str, Any]]:
    return []


def _representative_d10_entries(target_context: TargetContext) -> list[dict[str, Any]]:
    return []


def _build_dimension_records(
    layout: RuntimeLayout,
    *,
    normalized: NormalizedTarget,
    target_context: TargetContext,
    generated_at: datetime,
    include_packet: bool,
    packet_master_id: str,
    selected_dimensions: list[str] | None,
    profile_events: list[dict[str, Any]] | None = None,
) -> tuple[list[DimensionRecord], dict[str, dict[str, Any]]]:
    del include_packet, packet_master_id
    target_class = _target_class_for(normalized)
    applicability = _APPLICABILITY_MATRIX[target_class]
    records: list[DimensionRecord] = []
    payloads: dict[str, dict[str, Any]] = {}
    selected_set = set(selected_dimensions or _DIMENSION_ORDER)
    active_dimension_id: str | None = None
    upstream_dimension_status: dict[str, CoverageStatus] = {}

    def should_build(dimension_id: str) -> bool:
        return dimension_id in selected_set

    def collect_profile_event(event: dict[str, Any]) -> None:
        if profile_events is None:
            return
        profile_events.append(
            {
                **event,
                "dimension_id": active_dimension_id,
                "execution_stage": "sync_run",
            }
        )

    def profiled_owner_execution(dimension_id: str, executor):
        nonlocal active_dimension_id
        previous_dimension_id = active_dimension_id
        active_dimension_id = dimension_id
        try:
            return executor()
        finally:
            active_dimension_id = previous_dimension_id

    def persist_owner_result(entry, owner_result):
        artifact = owner_result.artifact
        execution_truth = owner_result.execution_truth
        if entry.canonical_output_kind is DimensionOutputKind.DIGEST_MARKDOWN_SIDECAR:
            record = _digest_dimension_record(
                layout,
                artifact,
                target_class=target_class,
                applicability_code=applicability[entry.dimension],
                execution_truth=execution_truth,
            )
        else:
            record = _structured_dimension_record(
                layout,
                artifact,
                target_class=target_class,
                applicability_code=applicability[entry.dimension],
                execution_truth=execution_truth,
            )
        records.append(record)
        payloads[record.dimension_id] = _persist_dimension_payload(record, artifact.model_dump(mode="json"))
        if record.coverage_status is not None:
            upstream_dimension_status[record.dimension_id] = record.coverage_status

    with runtime_profile_sink(collect_profile_event):
        for entry in DIMENSION_REGISTRY:
            if not should_build(entry.dimension):
                continue
            owner = load_owner_binding(entry.owner_binding)
            owner_context = DimensionOwnerContext(
                target_context=target_context,
                run_id=layout.run_id,
                as_of=generated_at,
                output_dir=layout.run_dir,
                upstream_dimension_status=dict(upstream_dimension_status),
            )
            owner_result = profiled_owner_execution(
                entry.dimension,
                lambda owner=owner, owner_context=owner_context: owner(owner_context),
            )
            persist_owner_result(entry, owner_result)

    return records, payloads


def run_collection(
    target: str,
    *,
    root: Path | str = ARTIFACTS_ROOT,
    include_packet: bool = False,
    packet_master_id: str = "default.packet",
    selected_dimensions: list[str] | tuple[str, ...] | None = None,
) -> dict[str, Any]:
    normalized_selected_dimensions = _normalize_selected_dimensions(selected_dimensions)
    if normalized_selected_dimensions is not None and (
        include_packet or packet_master_id != "default.packet"
    ):
        raise ValueError("selected_dimensions runs do not support packet generation")

    normalized = normalize_target(target)
    target_scope_id = derive_target_scope_id_from_normalized(normalized)
    generated_at = _utcnow()
    run_id = derive_execution_run_id(
        normalized,
        clock=_execution_clock_token(generated_at),
        nonce=_execution_nonce(),
    )
    layout = build_runtime_layout(root, run_id=run_id)
    stage_order: list[str] = []
    runtime_profile_events: list[dict[str, Any]] = []

    request = _build_request(target, normalized, generated_at=generated_at)
    persist_json(layout.request, request)
    stage_order.append("request")

    target_context = _build_target_context(normalized)
    stage_order.append("resolve")

    records, payloads = _build_dimension_records(
        layout,
        normalized=normalized,
        target_context=target_context,
        generated_at=generated_at,
        include_packet=include_packet,
        packet_master_id=packet_master_id,
        selected_dimensions=normalized_selected_dimensions,
        profile_events=runtime_profile_events,
    )
    built_records = list(records)
    status_records = _status_dimension_records(
        records,
        include_in_shared_snapshot=normalized_selected_dimensions is None,
    )
    stage_order.append("build")
    packet_master_ids = [packet_master_id] if include_packet else []

    artifact_index = _build_artifact_index(
        layout,
        [_artifact_index_entry(record, packet_master_ids=packet_master_ids, as_of=generated_at) for record in status_records],
        {record.dimension_id: _artifact_index_dimension_entry(record) for record in status_records},
        generated_at,
        shared_snapshot_ref=layout.shared_snapshot.ref if normalized_selected_dimensions is None else None,
    )
    persist_json(layout.artifact_index, artifact_index)
    stage_order.append("index")

    persist_shared_registry(
        layout,
        normalized,
        target_context=target_context,
        generated_at=generated_at,
    )
    stage_order.append("shared_registry")

    shared_snapshot_ref: str | None = None
    if normalized_selected_dimensions is None:
        shared_snapshot = _build_shared_snapshot(
            layout,
            target_context=target_context,
            records=records,
            payloads=payloads,
            generated_at=generated_at,
            request_as_of=request.as_of,
        )
        persist_json(layout.shared_snapshot, shared_snapshot)
        shared_snapshot_ref = layout.shared_snapshot.ref
        stage_order.append("snapshot")

    _persist_runtime_profile(
        layout,
        generated_at=generated_at,
        selected_dimensions=normalized_selected_dimensions,
        events=runtime_profile_events,
    )

    packet_ref: str | None = None
    if include_packet:
        packet_location = layout.rule_packet_location(packet_master_id)
        packet = _build_rule_packet(
            layout=layout,
            request=request,
            generated_at=generated_at,
            packet_master_id=packet_master_id,
            records=records,
            payloads=payloads,
        )
        persist_json(packet_location, packet)
        packet_ref = packet_location.ref
        stage_order.append("packet")

    _persist_latest_run_id(
        root,
        target_scope_id=target_scope_id,
        run_id=layout.run_id,
        generated_at=generated_at,
    )

    return {
        "action": "run",
        "ok": True,
        "run_id": layout.run_id,
        "target_scope_id": target_scope_id,
        "target_context": target_context.model_dump(mode="json"),
        "request_ref": layout.request.ref,
        "artifact_index_ref": layout.artifact_index.ref,
        "shared_registry_ref": layout.shared_registry.ref,
        "shared_snapshot_ref": shared_snapshot_ref,
        "runtime_profile_ref": layout.runtime_profile.ref,
        "packet_ref": packet_ref,
        "artifact_count": len(built_records),
        "artifact_refs": [_record_locator_ref(record) for record in built_records],
        "selected_dimensions": normalized_selected_dimensions,
        "stage_order": stage_order,
    }


def enrich_run(
    identifier: str,
    *,
    root: Path | str = ARTIFACTS_ROOT,
    dimensions: list[str] | tuple[str, ...] | None = None,
) -> dict[str, Any]:
    layout = _layout_for(identifier, root=root)
    generated_at = _utcnow()
    stage_order = ["load"]
    runtime_profile_events: list[dict[str, Any]] = []

    def collect_profile_event(event: dict[str, Any]) -> None:
        if active_dimension_id is None:
            return
        runtime_profile_events.append(
            {
                **event,
                "dimension_id": active_dimension_id,
                "execution_stage": "staged_enrich",
            }
        )

    active_dimension_id: str | None = None

    def profiled_enrich(dimension_id: str, enricher):
        nonlocal active_dimension_id
        previous_dimension_id = active_dimension_id
        active_dimension_id = dimension_id
        try:
            return enricher()
        finally:
            active_dimension_id = previous_dimension_id

    with exclusive_artifact_lock(layout.artifact_index):
        artifact_index, records, payloads = _load_run_records_and_payloads(layout)
        request = Request.model_validate(load_json(layout.request))
        normalized = normalize_target(request.target.value)
        target_context = _build_target_context(normalized)
        target_class = _target_class_for(normalized)
        selected_dimensions = _normalize_enrich_dimensions(dimensions, payloads=payloads)
        record_map = {record.dimension_id: record for record in records}

        with runtime_profile_sink(collect_profile_event):
            for dimension_id in selected_dimensions:
                current_record = record_map.get(dimension_id)
                current_payload = payloads.get(dimension_id)
                if current_record is None or current_payload is None:
                    msg = f"run {layout.run_id} does not contain an enrichable payload for {dimension_id}"
                    raise ValueError(msg)

                if dimension_id == "D16":
                    enriched_payload = profiled_enrich(
                        "D16",
                        lambda: enrich_d16_fast_context(
                            target_context,
                            rehydrate_d16_macro_bundle(current_payload),
                        ),
                    )
                    source_providers = list(dict.fromkeys([
                        *current_record.source_providers,
                        *enriched_payload.source_providers,
                    ]))
                    provider_attempts = _combined_provider_attempts(
                        current_record.provider_attempts,
                        enriched_payload.provider_attempts,
                    )
                    enriched_payload.macro_bundle["source_providers"] = source_providers
                    enriched_payload.macro_bundle["attempted_providers"] = list(dict.fromkeys([
                        *current_record.attempted_providers,
                        *[attempt.provider for attempt in provider_attempts if getattr(attempt, "provider", None)],
                    ]))
                    _, sidecar = build_d16(
                        enriched_payload.macro_bundle,
                        run_id=layout.run_id,
                        output_dir=layout.run_dir,
                        as_of=generated_at,
                    )
                    updated_record = _digest_dimension_record(
                        layout,
                        sidecar,
                        target_class=target_class,
                        applicability_code=current_record.applicability_code,
                        execution_truth=_real_fetch_execution_truth(
                            source_providers=source_providers,
                            provider_attempts=provider_attempts,
                        ),
                    )
                    updated_record = replace(
                        updated_record,
                        included_in_shared_snapshot=current_record.included_in_shared_snapshot,
                    )
                    payloads["D16"] = _persist_dimension_payload(
                        updated_record,
                        sidecar.model_dump(mode="json"),
                    )
                    record_map["D16"] = updated_record
                    continue

                if dimension_id == "D17":
                    enriched_payload = profiled_enrich(
                        "D17",
                        lambda: enrich_d17_global_core(
                            target_context,
                            rehydrate_d17_global_inputs(current_payload),
                        ),
                    )
                    provider_attempts = _combined_provider_attempts(
                        current_record.provider_attempts,
                        enriched_payload.provider_attempts,
                    )
                    updated_artifact = build_d17(
                        enriched_payload.global_inputs,
                        run_id=layout.run_id,
                        as_of=generated_at,
                    )
                    updated_record = _structured_dimension_record(
                        layout,
                        updated_artifact,
                        target_class=target_class,
                        applicability_code=current_record.applicability_code,
                        execution_truth=_real_fetch_execution_truth(
                            source_providers=enriched_payload.source_providers,
                            provider_attempts=provider_attempts,
                        ),
                    )
                    updated_record = replace(
                        updated_record,
                        included_in_shared_snapshot=current_record.included_in_shared_snapshot,
                    )
                    payloads["D17"] = _persist_dimension_payload(
                        updated_record,
                        updated_artifact.model_dump(mode="json"),
                    )
                    record_map["D17"] = updated_record
                    continue

                msg = f"unsupported enrich dimension: {dimension_id}"
                raise ValueError(msg)

        stage_order.append("enrich")
        records = [record_map.get(record.dimension_id, record) for record in records]
        packet_master_ids = _packet_master_ids(layout)
        shared_snapshot_enabled = artifact_index.shared_snapshot_ref is not None

        refreshed_artifact_index = _build_artifact_index(
            layout,
            [_artifact_index_entry(record, packet_master_ids=packet_master_ids, as_of=generated_at) for record in records],
            {record.dimension_id: _artifact_index_dimension_entry(record) for record in records},
            generated_at,
            shared_snapshot_ref=layout.shared_snapshot.ref if shared_snapshot_enabled else None,
        )
        persist_json(layout.artifact_index, refreshed_artifact_index)
        stage_order.append("index")

        shared_snapshot_ref: str | None = None
        if shared_snapshot_enabled:
            shared_snapshot = _build_shared_snapshot(
                layout,
                target_context=target_context,
                records=records,
                payloads=payloads,
                generated_at=generated_at,
                request_as_of=request.as_of,
            )
            persist_json(layout.shared_snapshot, shared_snapshot)
            shared_snapshot_ref = layout.shared_snapshot.ref
            stage_order.append("snapshot")

        packet_refs: list[str] = []
        for master_id in packet_master_ids:
            packet_location = layout.rule_packet_location(master_id)
            packet = _build_rule_packet(
                layout=layout,
                request=request,
                generated_at=generated_at,
                packet_master_id=master_id,
                records=records,
                payloads=payloads,
            )
            persist_json(packet_location, packet)
            packet_refs.append(packet_location.ref)
        if packet_refs:
            stage_order.append("packet")

    _append_runtime_profile_execution(
        layout,
        generated_at=generated_at,
        selected_dimensions=selected_dimensions,
        events=runtime_profile_events,
        execution_stage="staged_enrich",
    )

    return {
        "action": "enrich",
        "ok": True,
        "run_id": layout.run_id,
        "target_scope_id": derive_target_scope_id(request.target.value),
        "selected_dimensions": selected_dimensions,
        "artifact_index_ref": layout.artifact_index.ref,
        "shared_snapshot_ref": shared_snapshot_ref,
        "packet_refs": packet_refs,
        "updated_artifact_refs": [
            _record_locator_ref(record_map[dimension_id])
            for dimension_id in selected_dimensions
        ],
        "provider_attempts": {
            dimension_id: _provider_attempt_values(record_map[dimension_id].provider_attempts)
            for dimension_id in selected_dimensions
        },
        "runtime_profile_ref": layout.runtime_profile.ref,
        "runtime_profile_events": runtime_profile_events,
        "stage_order": stage_order,
    }


def _layout_for(identifier: str, *, root: Path | str = ARTIFACTS_ROOT) -> RuntimeLayout:
    run_id = resolve_run_id(identifier, root=root)
    return build_runtime_layout(root, run_id=run_id, create=False)


def _rule_packet_location(layout: RuntimeLayout, artifact_id: str) -> ArtifactLocation:
    if artifact_id == "rule_packet":
        packet_files = sorted(layout.rule_packets_dir.glob("*.json"))
        if not packet_files:
            msg = "no rule packet has been generated for this run"
            raise FileNotFoundError(msg)
        if len(packet_files) > 1:
            available_packet_ids = ", ".join(packet_path.stem for packet_path in packet_files)
            msg = (
                f"ambiguous rule_packet for run {layout.run_id}; "
                f"available packet ids: {available_packet_ids}"
            )
            raise ValueError(msg)
        packet_path = packet_files[0]
        return ArtifactLocation(
            artifact_id=packet_path.stem,
            ref=packet_path.relative_to(layout.root).as_posix(),
            path=packet_path,
            format="json",
        )

    if artifact_id.startswith("rule_packet:"):
        master_id = artifact_id.split(":", 1)[1]
        location = layout.rule_packet_location(master_id)
        return ArtifactLocation(
            artifact_id=f"rule_packet:{master_id}",
            ref=location.ref,
            path=location.path,
            format=location.format,
        )

    msg = f"unsupported artifact_id: {artifact_id}"
    raise KeyError(msg)


def _rule_packet_refs(layout: RuntimeLayout) -> list[str]:
    return sorted(packet_path.relative_to(layout.root).as_posix() for packet_path in layout.rule_packets_dir.glob("*.json"))


def _status_available_artifacts(
    artifact_index: dict[str, Any],
    *,
    shared_snapshot_ref: str | None,
    packet_refs: list[str],
) -> list[str]:
    artifacts = [
        "request",
        "artifact_index",
        "runtime_profile",
        "shared_registry",
    ]
    if shared_snapshot_ref is not None:
        artifacts.append("shared_snapshot")
    artifacts.extend(artifact["artifact_id"] for artifact in artifact_index.get("artifacts", []))
    artifacts.extend(f"rule_packet:{Path(ref).stem}" for ref in packet_refs)
    return artifacts


def _load_dimension_matrix(layout: RuntimeLayout) -> dict[str, dict[str, Any]]:
    artifact_index = load_json(layout.artifact_index)
    dimensions = artifact_index.get("dimensions", {})
    if isinstance(dimensions, dict) and dimensions:
        surfaced_dimensions: dict[str, dict[str, Any]] = {}
        for dimension_id, entry in dimensions.items():
            if not isinstance(entry, dict):
                continue
            surfaced_dimensions[dimension_id] = _surface_index_dimension_entry(layout, entry)
        if surfaced_dimensions:
            return surfaced_dimensions

    shared_snapshot = load_json_if_exists(layout.shared_snapshot)
    if not isinstance(shared_snapshot, dict):
        return {}

    metadata = shared_snapshot.get("metadata", {})
    dimension_matrix = metadata.get("dimension_matrix", {})
    if not isinstance(dimension_matrix, dict):
        return {}
    return dimension_matrix


def _resolve_dimension_entry(layout: RuntimeLayout, artifact_id: str) -> dict[str, Any] | None:
    dimension_matrix = _load_dimension_matrix(layout)
    entry = dimension_matrix.get(artifact_id)
    if isinstance(entry, dict):
        return entry

    for candidate in dimension_matrix.values():
        if not isinstance(candidate, dict):
            continue
        if artifact_id == candidate.get("artifact_id"):
            return candidate
    return None


def _resolve_artifact(identifier: str, artifact_id: str, *, root: Path | str = ARTIFACTS_ROOT) -> ResolvedArtifact:
    layout = _layout_for(identifier, root=root)
    if artifact_id == "request":
        return ResolvedArtifact(location=layout.request, dimension_id=None, matrix_entry=None)
    if artifact_id == "artifact_index":
        return ResolvedArtifact(location=layout.artifact_index, dimension_id=None, matrix_entry=None)
    if artifact_id == "runtime_profile":
        return ResolvedArtifact(location=layout.runtime_profile, dimension_id=None, matrix_entry=None)
    if artifact_id == "shared_snapshot":
        return ResolvedArtifact(location=layout.shared_snapshot, dimension_id=None, matrix_entry=None)
    if artifact_id in _SHARED_REGISTRY_ARTIFACT_ALIASES:
        return ResolvedArtifact(location=layout.shared_registry, dimension_id=None, matrix_entry=None)
    if artifact_id.startswith("rule_packet"):
        return ResolvedArtifact(location=_rule_packet_location(layout, artifact_id), dimension_id=None, matrix_entry=None)

    entry = _resolve_dimension_entry(layout, artifact_id)
    if entry is None:
        msg = f"unsupported artifact_id: {artifact_id}"
        raise KeyError(msg)

    if entry.get("runtime_state") == "deferred_runtime":
        return ResolvedArtifact(location=None, dimension_id=entry.get("dimension_id"), matrix_entry=entry)

    location = locate_from_ref(root, entry["ref"], artifact_id=entry["artifact_id"])
    return ResolvedArtifact(location=location, dimension_id=entry.get("dimension_id"), matrix_entry=entry)


def locate_artifact(root: Path | str, identifier: str, artifact_id: str) -> dict[str, Any]:
    resolved = _resolve_artifact(identifier, artifact_id, root=root)
    run_id = resolve_run_id(identifier, root=root)

    if resolved.matrix_entry is not None and resolved.location is None:
        entry = resolved.matrix_entry
        return {
            "action": "locate",
            "ok": True,
            "run_id": run_id,
            "artifact_id": entry["artifact_id"],
            "dimension_id": entry["dimension_id"],
            "ref": None,
            "path": None,
            "format": entry["format"],
            "exists": False,
            "runtime_state": entry["runtime_state"],
            "runtime_mode": entry.get("runtime_mode"),
            "applicability_code": entry["applicability_code"],
            "planned_ref": entry.get("planned_ref"),
            "planned_path": entry.get("planned_path"),
        }

    location = resolved.location
    assert location is not None
    payload = {
        "action": "locate",
        "ok": True,
        "run_id": run_id,
        "artifact_id": location.artifact_id,
        "ref": location.ref,
        "path": location.path.as_posix(),
        "format": location.format,
        "exists": location.path.exists(),
    }
    if resolved.dimension_id is not None and resolved.matrix_entry is not None:
        payload.update(
            {
                "dimension_id": resolved.dimension_id,
                "runtime_state": resolved.matrix_entry["runtime_state"],
                "runtime_mode": resolved.matrix_entry.get("runtime_mode"),
                "applicability_code": resolved.matrix_entry["applicability_code"],
            }
        )
    return payload


def _request_preview(payload: dict[str, Any]) -> dict[str, Any]:
    return {
        "target": payload["target"],
        "as_of": payload.get("as_of"),
        "runtime_hints": payload.get("runtime_hints", {}),
    }


def _artifact_index_preview(payload: dict[str, Any]) -> dict[str, Any]:
    return {
        "request_ref": payload["request_ref"],
        "shared_snapshot_ref": payload["shared_snapshot_ref"],
        "artifact_count": len(payload.get("artifacts", [])),
        "artifacts": [
            {
                "artifact_id": artifact["artifact_id"],
                "coverage_status": artifact["coverage_status"],
                "runtime_mode": artifact.get("runtime_mode"),
                "path": artifact["path"],
            }
            for artifact in payload.get("artifacts", [])
        ],
    }


def _shared_snapshot_preview(payload: dict[str, Any]) -> dict[str, Any]:
    metadata = payload["metadata"]
    dimension_matrix = metadata.get("dimension_matrix", {})
    coverage = dict(payload.get("coverage", {}))
    coverage_dimensions = dict(coverage.get("dimensions", {}))
    for dimension_id, entry in dimension_matrix.items():
        if not isinstance(entry, dict):
            continue
        surfaced = entry.get("coverage_status")
        if surfaced is not None:
            coverage_dimensions[dimension_id] = surfaced
    coverage["dimensions"] = coverage_dimensions
    return {
        "target_context": metadata["target_context"],
        "identity_registry_ref": metadata.get("identity_registry_ref"),
        "coverage": coverage,
        "dimension_refs": metadata.get("dimension_artifacts", []),
        "dimension_matrix": dimension_matrix,
    }


def _shared_registry_preview(payload: dict[str, Any]) -> dict[str, Any]:
    registry = SharedCanonicalIdentityRegistry.model_validate(payload)
    return {
        "generated_at": registry.generated_at.isoformat(),
        "entry_count": len(registry.entries),
        "entries": [
            {
                "canonical_id": entry.canonical_identity.canonical_id,
                "normalized_code": entry.canonical_identity.normalized_code,
                "symbol": entry.canonical_identity.symbol,
                "primary_source": entry.primary_source,
                "provider_symbols": dict(entry.provider_symbols),
                "fallback_sources": list(entry.fallback_sources),
                "snapshot_capability": entry.snapshot_capability,
                "history_capability": entry.history_capability,
            }
            for entry in registry.entries
        ],
    }


def _runtime_profile_preview(payload: dict[str, Any]) -> dict[str, Any]:
    latest_execution = payload.get("latest_execution") or {}
    return {
        "selected_dimensions": payload.get("selected_dimensions"),
        "execution_count": len(payload.get("execution_history") or []),
        "top_level_event_count": len(payload.get("events") or []),
        "latest_execution": {
            "execution_stage": latest_execution.get("execution_stage"),
            "generated_at": latest_execution.get("generated_at"),
            "selected_dimensions": latest_execution.get("selected_dimensions"),
            "event_count": latest_execution.get("event_count"),
            "budget_summary": latest_execution.get("budget_summary") or {},
        },
    }


def _rule_packet_preview(payload: dict[str, Any]) -> dict[str, Any]:
    return {
        "master_id": payload["master_id"],
        "run_scope_ref": payload.get("run_scope_ref"),
        "input_refs": payload["input_refs"],
        "dimension_states": payload.get("dimension_states", {}),
        "uncertainty_flags": payload.get("uncertainty_flags", []),
        "missing_data_flags": payload.get("missing_data_flags", []),
    }


def _dimension_preview(payload: dict[str, Any], entry: dict[str, Any]) -> dict[str, Any]:
    if "state" in payload:
        return {
            "title": entry["title"],
            "coverage_status": entry["coverage_status"],
            "runtime_state": entry.get("runtime_state"),
            "runtime_mode": entry.get("runtime_mode"),
            "missing_reasons": entry.get("missing_reasons", []),
            "uncertainty_flags": entry.get("uncertainty_flags", []),
            "enrich_pending": entry.get("enrich_pending", []),
            "provider_governance": entry.get("provider_governance", {}),
            "source_providers": entry["source_providers"],
            "fixture_source_providers": entry.get("fixture_source_providers", []),
            "attempted_providers": entry.get("attempted_providers", []),
            "provider_attempts": entry.get("provider_attempts", []),
            "data_keys": sorted(payload.get("data", {}).keys()),
        }
    return {
        "title": entry["title"],
        "coverage_status": entry["coverage_status"],
        "runtime_state": entry.get("runtime_state"),
        "runtime_mode": entry.get("runtime_mode"),
        "missing_reasons": entry.get("missing_reasons", []),
        "uncertainty_flags": entry.get("uncertainty_flags", []),
        "enrich_pending": entry.get("enrich_pending", []),
        "provider_governance": entry.get("provider_governance", {}),
        "source_providers": entry["source_providers"],
        "fixture_source_providers": entry.get("fixture_source_providers", []),
        "attempted_providers": entry.get("attempted_providers", []),
        "provider_attempts": entry.get("provider_attempts", []),
        "digest_ref": payload["metadata"].get("digest_ref"),
        "entry_count": len(payload.get("entries", [])),
        "top_topic_count": len(payload.get("top_topics", [])),
    }


def read_artifact(root: Path | str, identifier: str, artifact_id: str) -> dict[str, Any]:
    resolved = _resolve_artifact(identifier, artifact_id, root=root)
    run_id = resolve_run_id(identifier, root=root)

    if resolved.matrix_entry is not None and resolved.location is None:
        entry = resolved.matrix_entry
        return {
            "action": "read",
            "ok": True,
            "run_id": run_id,
            "artifact_id": entry["artifact_id"],
            "dimension_id": entry["dimension_id"],
            "ref": None,
            "preview": {
            "runtime_state": entry["runtime_state"],
            "runtime_mode": entry.get("runtime_mode"),
            "delivery_class": entry["delivery_class"],
            "applicability_code": entry["applicability_code"],
            "planned_ref": entry.get("planned_ref"),
            "planned_path": entry.get("planned_path"),
            "message": entry["message"],
            "enrich_pending": entry.get("enrich_pending", []),
            "provider_governance": entry.get("provider_governance", {}),
            "attempted_providers": entry.get("attempted_providers", []),
            "provider_attempts": entry.get("provider_attempts", []),
        },
        }

    location = resolved.location
    assert location is not None

    if resolved.dimension_id is not None and resolved.matrix_entry is not None and location.format in {"markdown", "md"}:
        preview = {
            "title": resolved.matrix_entry["title"],
            "coverage_status": resolved.matrix_entry["coverage_status"],
            "runtime_state": resolved.matrix_entry.get("runtime_state"),
            "runtime_mode": resolved.matrix_entry.get("runtime_mode"),
            "missing_reasons": resolved.matrix_entry.get("missing_reasons", []),
            "uncertainty_flags": resolved.matrix_entry.get("uncertainty_flags", []),
            "enrich_pending": resolved.matrix_entry.get("enrich_pending", []),
            "provider_governance": resolved.matrix_entry.get("provider_governance", {}),
            "source_providers": resolved.matrix_entry["source_providers"],
            "fixture_source_providers": resolved.matrix_entry.get("fixture_source_providers", []),
            "attempted_providers": resolved.matrix_entry.get("attempted_providers", []),
            "provider_attempts": resolved.matrix_entry.get("provider_attempts", []),
            "digest_ref": location.ref,
        }
        return {
            "action": "read",
            "ok": True,
            "run_id": run_id,
            "artifact_id": location.artifact_id,
            "dimension_id": resolved.dimension_id,
            "ref": location.ref,
            "preview": preview,
        }

    payload = load_json(location)

    if resolved.dimension_id is not None and resolved.matrix_entry is not None:
        preview = _dimension_preview(payload, resolved.matrix_entry)
        return {
            "action": "read",
            "ok": True,
            "run_id": run_id,
            "artifact_id": location.artifact_id,
            "dimension_id": resolved.dimension_id,
            "ref": location.ref,
            "preview": preview,
        }

    preview_builders = {
        "request": _request_preview,
        "artifact_index": _artifact_index_preview,
        "runtime_profile": _runtime_profile_preview,
        "shared_snapshot": _shared_snapshot_preview,
        _SHARED_REGISTRY_ARTIFACT_ID: _shared_registry_preview,
        "shared_registry": _shared_registry_preview,
    }
    preview_builder = preview_builders.get(artifact_id, _rule_packet_preview)
    response_artifact_id = location.artifact_id if artifact_id in _SHARED_REGISTRY_ARTIFACT_ALIASES else artifact_id

    return {
        "action": "read",
        "ok": True,
        "run_id": run_id,
        "artifact_id": response_artifact_id,
        "ref": location.ref,
        "preview": preview_builder(payload),
    }


def explain_artifact(root: Path | str, identifier: str, artifact_id: str) -> dict[str, Any]:
    resolved = _resolve_artifact(identifier, artifact_id, root=root)
    run_id = resolve_run_id(identifier, root=root)

    if resolved.matrix_entry is not None:
        entry = resolved.matrix_entry
        return {
            "action": "explain",
            "ok": True,
            "run_id": run_id,
            "artifact_id": entry["artifact_id"],
            "dimension_id": entry["dimension_id"],
            "ref": entry["ref"] if entry["runtime_state"] != "deferred_runtime" else None,
            "planned_ref": entry.get("planned_ref"),
            "planned_path": entry.get("planned_path"),
            "message": entry["message"],
            "runtime_state": entry["runtime_state"],
            "runtime_mode": entry.get("runtime_mode"),
            "applicability_code": entry["applicability_code"],
            "delivery_class": entry["delivery_class"],
            "enrich_pending": entry.get("enrich_pending", []),
            "provider_governance": entry.get("provider_governance", {}),
            "attempted_providers": entry.get("attempted_providers", []),
            "provider_attempts": entry.get("provider_attempts", []),
        }

    location = resolved.location
    assert location is not None
    resolution_note = explain_identifier_resolution()
    messages = {
        "request": (
            "request captures the fail-fast run input before resolution and should remain small and explicit; "
            f"{resolution_note}"
        ),
        "artifact_index": (
            "artifact_index is the primary control-plane lookup surface for locate/status flows rather than the default analysis payload; "
            f"{resolution_note}"
        ),
        "runtime_profile": (
            "runtime_profile records route-level timing and outcome evidence for sync runs and staged enrich executions; "
            "use it to inspect the latest execution separately from the original run without mixing execution layers; "
            f"{resolution_note}"
        ),
        "shared_snapshot": (
            "shared_snapshot is a compact cross-dimension view; use locate/read for deeper drill-down instead of turning CLI stdout into the data plane; "
            f"{resolution_note}"
        ),
        _SHARED_REGISTRY_ARTIFACT_ID: (
            "shared canonical identity registry is the shared cross-run identity map for registry-backed readers and downstream snapshots; "
            f"{resolution_note}"
        ),
        "shared_registry": (
            "shared canonical identity registry is the shared cross-run identity map for registry-backed readers and downstream snapshots; "
            f"{resolution_note}"
        ),
    }
    response_artifact_id = location.artifact_id if artifact_id in _SHARED_REGISTRY_ARTIFACT_ALIASES else artifact_id
    message = messages.get(
        artifact_id,
        "rule_packet is an optional downstream handoff artifact with explicit allowlisted refs; "
        f"{resolution_note}",
    )

    return {
        "action": "explain",
        "ok": True,
        "run_id": run_id,
        "artifact_id": response_artifact_id,
        "ref": location.ref,
        "message": message,
    }


def status_for_run(identifier: str, *, root: Path | str = ARTIFACTS_ROOT) -> dict[str, Any]:
    layout = _layout_for(identifier, root=root)
    artifact_index = load_json(layout.artifact_index)
    shared_snapshot = load_json_if_exists(layout.shared_snapshot) or {}
    packet_refs = _rule_packet_refs(layout)
    if "shared_snapshot_ref" in artifact_index:
        shared_snapshot_ref = artifact_index["shared_snapshot_ref"]
    else:
        shared_snapshot_ref = layout.shared_snapshot.ref if layout.shared_snapshot.path.exists() else None

    coverage = shared_snapshot.get("coverage", {})
    dimension_matrix = _load_dimension_matrix(layout)
    surfaced_dimension_coverage = {
        dimension_id: entry.get("coverage_status")
        for dimension_id, entry in dimension_matrix.items()
        if isinstance(entry, dict) and entry.get("coverage_status") is not None
    }
    return {
        "action": "status",
        "ok": True,
        "run_id": layout.run_id,
        "request_ref": artifact_index.get("request_ref", layout.request.ref),
        "runtime_profile_ref": layout.runtime_profile.ref,
        "shared_registry_ref": layout.shared_registry.ref,
        "shared_snapshot_ref": shared_snapshot_ref,
        "artifact_count": len(artifact_index.get("artifacts", [])),
        "coverage_summary": {
            "datasets": coverage.get("datasets", {}),
            "dimensions": surfaced_dimension_coverage or coverage.get("dimensions", {}),
        },
        "dimension_matrix": dimension_matrix,
        "available_artifacts": _status_available_artifacts(
            artifact_index,
            shared_snapshot_ref=shared_snapshot_ref,
            packet_refs=packet_refs,
        ),
        "rule_packet": packet_refs[0] if len(packet_refs) == 1 else None,
        "rule_packets": packet_refs,
    }
