from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path
import re
import secrets
from typing import Any

from finance_data_collector.dimensions.d10_research_digest import build_d10
from finance_data_collector.dimensions.d12_event_rule_metadata import build_d12
from finance_data_collector.dimensions.d14_index_benchmark import build_d14
from finance_data_collector.dimensions.d15_convertible_linkage import build_d15
from finance_data_collector.dimensions.d16_external_context import build_d16
from finance_data_collector.dimensions.d17_global_regime_factor_board import build_d17
from finance_data_collector.dimensions.d1_quote_snapshot import build_d1
from finance_data_collector.dimensions.d2_price_window import build_d2
from finance_data_collector.dimensions.d3_fundamentals import build_d3
from finance_data_collector.dimensions.d4_valuation_ratios import build_d4
from finance_data_collector.dimensions.d5_industry_board_concept import build_d5
from finance_data_collector.dimensions.d6_fund_flow import build_d6
from finance_data_collector.dimensions.d7_market_structure import build_d7
from finance_data_collector.dimensions.d8_market_heat import build_d8
from finance_data_collector.dimensions.d9_news_digest import build_d9
from finance_data_collector.dimensions.base import build_not_applicable_structured_artifact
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
from finance_data_collector.runtime.live_fetch import (
    fetch_a_share_d10_runtime_payload,
    fetch_a_share_d12_runtime_payload,
    fetch_a_share_d7_runtime_payload,
    fetch_d1_runtime_payload,
    fetch_d16_runtime_bundle,
    fetch_d17_runtime_bundle,
    fetch_d2_runtime_payload,
    fetch_external_runtime_bundle,
    runtime_artifact_root,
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
        "D7": "A",
        "D8": "A",
        "D9": "A",
        "D10": "G",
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
    "D12",
    "D13",
    "D14",
    "D15",
    "D16",
    "D17",
)

_DIGEST_DIMENSIONS = {"D9", "D10", "D16"}
_TARGET_SCOPE_PREFIX = "scope_"
_LEGACY_RUN_PREFIX = "run_"
_SHARED_REGISTRY_ARTIFACT_ID = "shared_canonical_identity_registry"
_SHARED_REGISTRY_ARTIFACT_ALIASES = {_SHARED_REGISTRY_ARTIFACT_ID, "shared_registry"}
_CONTROL_PLANE_SIDECAR_PATHS = {
    "D10": "dimensions/D10_research_index.json",
    "D16": "dimensions/D16_external_macro_events_index.json",
}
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
    message: str
    governance: dict[str, Any] = field(default_factory=dict)
    included_in_shared_snapshot: bool = True
    locator_run_relative_path: str | None = None
    locator_format: ArtifactFormat | None = None


@dataclass(frozen=True)
class DimensionExecutionTruth:
    source_providers: list[str]
    fixture_source_providers: list[str]
    provider_attempts: list[ProviderAttempt]
    runtime_mode: RuntimeMode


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


def _delivery_governance_cache_hit(governance: dict[str, Any]) -> bool:
    delivery_governance = governance.get("delivery_governance")
    if not isinstance(delivery_governance, dict):
        return False

    direct_state = delivery_governance.get("state")
    if isinstance(direct_state, str) and direct_state.endswith("_hit"):
        return True

    blocks = delivery_governance.get("blocks")
    if not isinstance(blocks, dict):
        return False
    return any(
        isinstance(block, dict) and isinstance(block.get("state"), str) and block["state"].endswith("_hit")
        for block in blocks.values()
    )


def _d7_deferred_shell_reason(payload: dict[str, Any] | None) -> str | None:
    if not isinstance(payload, dict):
        return None
    data = payload.get("data")
    if not isinstance(data, dict):
        return None
    southbound = data.get("southbound")
    if not isinstance(southbound, dict) or southbound.get("status") != "deferred_runtime":
        return None
    reason = southbound.get("reason")
    return reason.strip() if isinstance(reason, str) and reason.strip() else None


def _surfaced_runtime_state(
    *,
    dimension_id: str,
    coverage_status: CoverageStatus | None,
    derived_runtime_state: str,
    governance: dict[str, Any],
    payload: dict[str, Any] | None,
) -> str:
    if coverage_status is None:
        return derived_runtime_state
    if derived_runtime_state == "not_attempted_yet" and _delivery_governance_cache_hit(governance):
        return coverage_status.value
    if (
        dimension_id == "D7"
        and coverage_status is CoverageStatus.SOURCE_GAP
        and derived_runtime_state == "not_attempted_yet"
        and _d7_deferred_shell_reason(payload) is not None
    ):
        return CoverageStatus.SOURCE_GAP.value
    return derived_runtime_state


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


def _artifact_governance(payload: dict[str, Any] | None) -> dict[str, Any]:
    if not isinstance(payload, dict):
        return {}
    derived_metrics = payload.get("derived_metrics")
    if not isinstance(derived_metrics, dict):
        return {}

    governance: dict[str, Any] = {}
    path_governance = derived_metrics.get("path_governance")
    if isinstance(path_governance, dict) and path_governance:
        governance["path_governance"] = path_governance
    delivery_governance = derived_metrics.get("delivery_governance")
    if isinstance(delivery_governance, dict) and delivery_governance:
        governance["delivery_governance"] = delivery_governance
    return governance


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
    artifact_payload = artifact.model_dump(mode="json")
    governance = _artifact_governance({"derived_metrics": artifact.derived_metrics})
    truth = execution_truth or _dimension_execution_truth(
        dimension_id=artifact.metadata.dimension_id,
        target_class=target_class,
        coverage_status=artifact.coverage_status,
        raw_source_providers=_source_provider_ids(artifact.sources),
    )
    raw_missing_reasons = list(artifact.state.missing_reasons)
    d7_shell_reason = _d7_deferred_shell_reason(artifact_payload)
    if d7_shell_reason is not None and d7_shell_reason not in raw_missing_reasons:
        raw_missing_reasons.insert(0, d7_shell_reason)
    runtime_state = _surfaced_runtime_state(
        dimension_id=artifact.metadata.dimension_id,
        coverage_status=artifact.coverage_status,
        derived_runtime_state=derive_runtime_state(
            artifact.coverage_status,
            truth.provider_attempts,
            missing_reasons=raw_missing_reasons,
        ),
        governance=governance,
        payload=artifact_payload,
    )
    attempted_providers = attempted_provider_ids(truth.provider_attempts)
    missing_reasons, uncertainty_flags = _surfaced_dimension_state_lists(
        runtime_state=runtime_state,
        provider_attempts=truth.provider_attempts,
        missing_reasons=raw_missing_reasons,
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
        message=_safe_status_message(
            artifact.coverage_status,
            runtime_state=runtime_state,
            attempted_providers=attempted_providers,
            provider_attempts=truth.provider_attempts,
            primary_provider=truth.source_providers[0] if truth.source_providers else None,
            fallback_provider=fallback.fallback_provider if fallback is not None else None,
            missing_reasons=missing_reasons,
        ),
        governance=governance,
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
    sidecar_payload = sidecar.model_dump(mode="json")
    governance = _artifact_governance({"derived_metrics": sidecar.derived_metrics})
    truth = execution_truth or _dimension_execution_truth(
        dimension_id=sidecar.metadata.dimension_id,
        target_class=target_class,
        coverage_status=sidecar.coverage_status,
        raw_source_providers=_source_provider_ids(sidecar.sources),
    )
    runtime_state = _surfaced_runtime_state(
        dimension_id=sidecar.metadata.dimension_id,
        coverage_status=sidecar.coverage_status,
        derived_runtime_state=derive_runtime_state(
            sidecar.coverage_status,
            truth.provider_attempts,
            missing_reasons=list(sidecar.missing_reasons),
        ),
        governance=governance,
        payload=sidecar_payload,
    )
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
        message=_safe_status_message(
            sidecar.coverage_status,
            runtime_state=runtime_state,
            attempted_providers=attempted_providers,
            provider_attempts=truth.provider_attempts,
            primary_provider=truth.source_providers[0] if truth.source_providers else None,
            fallback_provider=fallback.fallback_provider if fallback is not None else None,
            missing_reasons=missing_reasons,
        ),
        governance=governance,
        locator_run_relative_path=sidecar.metadata.digest_ref,
        locator_format=ArtifactFormat.MARKDOWN,
    )


def _build_d13_artifact(
    target_context: TargetContext,
    *,
    run_id: str,
    as_of: datetime,
) -> Any:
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
            "commodity-special semantics are intentionally limited to the applicability_context skeleton during Task 6 decontamination"
        ],
    )


def _artifact_index_entry(record: DimensionRecord, *, include_packet: bool, packet_master_id: str, as_of: datetime) -> ArtifactIndexEntry:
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
        included_in_rule_packets=[packet_master_id] if include_packet else [],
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
        message=record.message,
        governance=record.governance,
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
        "message": dimension.message,
        "governance": dict(dimension.governance),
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
        "message": record.message,
        "governance": dict(record.governance),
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



def _persist_runtime_profile(
    layout: RuntimeLayout,
    *,
    generated_at: datetime,
    selected_dimensions: list[str] | None,
    events: list[dict[str, Any]],
) -> None:
    persist_json(
        layout.runtime_profile,
        {
            "schema_version": SCHEMA_VERSION,
            "run_id": layout.run_id,
            "generated_at": generated_at,
            "selected_dimensions": selected_dimensions,
            "events": events,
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
            governance=(d7.get("derived_metrics", {}) or {}).get("delivery_governance", {}),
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
) -> ArtifactIndex:
    return ArtifactIndex(
        schema_version=SCHEMA_VERSION,
        run_id=layout.run_id,
        generated_at=generated_at,
        request_ref=layout.request.ref,
        shared_snapshot_ref=layout.shared_snapshot.ref,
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
        dimension_governance=truth["dimension_governance"],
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


def _representative_macro_bundle(target_context: TargetContext) -> dict[str, Any]:
    return {
        "target_context": target_context,
        "events": [],
        "macro_releases": [],
        "policy_risk_events": [],
        "holiday_context": [],
        "background_explainers": [],
        "source_breakdown": [],
        "top_topics": [],
        "linked_d9_event_ids": [],
        "coverage_window": None,
        "derived_metrics": {},
    }


def _representative_global_inputs(target_context: TargetContext) -> dict[str, Any]:
    return {"target_context": target_context}


def _build_dimension_records(
    layout: RuntimeLayout,
    *,
    normalized: NormalizedTarget,
    target_context: TargetContext,
    generated_at: datetime,
    include_packet: bool,
    packet_master_id: str,
    selected_dimensions: list[str] | None,
) -> tuple[list[DimensionRecord], dict[str, dict[str, Any]]]:
    del include_packet, packet_master_id
    target_class = _target_class_for(normalized)
    applicability = _APPLICABILITY_MATRIX[target_class]
    records: list[DimensionRecord] = []
    payloads: dict[str, dict[str, Any]] = {}
    selected_set = set(selected_dimensions or _DIMENSION_ORDER)

    def should_build(dimension_id: str) -> bool:
        return dimension_id in selected_set

    d1_payload = fetch_d1_runtime_payload(target_context) if should_build("D1") and target_class == "a_share_equity" else None
    d2_payload = fetch_d2_runtime_payload(target_context) if should_build("D2") and target_class == "a_share_equity" else None
    d7_payload = fetch_a_share_d7_runtime_payload(target_context) if should_build("D7") and target_class == "a_share_equity" else None
    d10_payload = fetch_a_share_d10_runtime_payload(target_context) if should_build("D10") and target_class == "a_share_equity" else None
    d12_payload = fetch_a_share_d12_runtime_payload(target_context) if should_build("D12") and target_class == "a_share_equity" else None
    build_d16_selected = should_build("D16")
    build_d17_selected = should_build("D17")
    external_bundle = fetch_external_runtime_bundle(target_context) if build_d16_selected and build_d17_selected else None
    d16_bundle = (
        fetch_d16_runtime_bundle(target_context)
        if build_d16_selected and external_bundle is None
        else None
    )
    d17_bundle = (
        fetch_d17_runtime_bundle(target_context)
        if build_d17_selected and external_bundle is None
        else None
    )

    def live_truth(*, sources: list[str], attempts: list[ProviderAttempt]) -> DimensionExecutionTruth:
        return _real_fetch_execution_truth(
            source_providers=sources,
            provider_attempts=attempts,
        )

    def add_structured(artifact, *, execution_truth: DimensionExecutionTruth | None = None) -> None:
        record = _structured_dimension_record(
            layout,
            artifact,
            target_class=target_class,
            applicability_code=applicability[artifact.metadata.dimension_id],
            execution_truth=execution_truth,
        )
        records.append(record)
        payloads[record.dimension_id] = _persist_dimension_payload(record, artifact.model_dump(mode="json"))

    def add_digest(sidecar, *, execution_truth: DimensionExecutionTruth | None = None) -> None:
        record = _digest_dimension_record(
            layout,
            sidecar,
            target_class=target_class,
            applicability_code=applicability[sidecar.metadata.dimension_id],
            execution_truth=execution_truth,
        )
        records.append(record)
        payloads[record.dimension_id] = _persist_dimension_payload(record, sidecar.model_dump(mode="json"))

    if should_build("D1"):
        d1_kwargs: dict[str, Any] = {}
        d1_execution_truth = None
        if d1_payload is not None:
            d1_kwargs = {
                "quote": d1_payload.quote,
                "orderbook_lite": d1_payload.orderbook_lite,
                "trading_status": d1_payload.trading_status,
                "meta": d1_payload.meta,
                "source_providers": d1_payload.source_providers,
            }
            d1_execution_truth = live_truth(
                sources=d1_payload.source_providers,
                attempts=d1_payload.provider_attempts,
            )
        add_structured(
            build_d1(target_context, run_id=layout.run_id, as_of=generated_at, **d1_kwargs),
            execution_truth=d1_execution_truth,
        )

    if should_build("D2"):
        d2_kwargs: dict[str, Any] = {}
        d2_execution_truth = None
        if d2_payload is not None:
            d2_kwargs = {
                "recent_bars": d2_payload.recent_bars,
                "intraday_window": d2_payload.intraday_window,
                "derived_metrics": d2_payload.derived_metrics,
                "source_providers": d2_payload.source_providers,
            }
            d2_execution_truth = live_truth(
                sources=d2_payload.source_providers,
                attempts=d2_payload.provider_attempts,
            )
        add_structured(
            build_d2(target_context, run_id=layout.run_id, as_of=generated_at, **d2_kwargs),
            execution_truth=d2_execution_truth,
        )

    if should_build("D3"):
        add_structured(build_d3(target_context, run_id=layout.run_id, as_of=generated_at))
    if should_build("D4"):
        add_structured(build_d4(target_context, run_id=layout.run_id, as_of=generated_at))
    if should_build("D5"):
        add_structured(build_d5(target_context, run_id=layout.run_id, as_of=generated_at))
    if should_build("D6"):
        add_structured(build_d6(target_context, run_id=layout.run_id, as_of=generated_at))

    if should_build("D7"):
        add_structured(
            build_d7(
                target_context,
                run_id=layout.run_id,
                as_of=generated_at,
                northbound=d7_payload.northbound if d7_payload is not None else None,
                southbound=d7_payload.southbound if d7_payload is not None else None,
                margin=d7_payload.margin if d7_payload is not None else None,
                dragon_tiger=d7_payload.dragon_tiger if d7_payload is not None else None,
                shareholder_changes=d7_payload.shareholder_changes if d7_payload is not None else None,
                pledge=d7_payload.pledge if d7_payload is not None else None,
                seat_or_structure_meta=d7_payload.seat_or_structure_meta if d7_payload is not None else None,
                derived_metrics=d7_payload.derived_metrics if d7_payload is not None else None,
            ),
            execution_truth=(
                live_truth(sources=d7_payload.source_providers, attempts=d7_payload.provider_attempts)
                if d7_payload is not None
                else None
            ),
        )

    if should_build("D8"):
        add_structured(build_d8(target_context, run_id=layout.run_id, as_of=generated_at))

    d9_coverage_status: CoverageStatus | None = None
    if should_build("D9"):
        _, d9_sidecar = build_d9(
            target_context,
            run_id=layout.run_id,
            output_dir=layout.run_dir,
            as_of=generated_at,
        )
        d9_coverage_status = d9_sidecar.coverage_status
        add_digest(d9_sidecar)

    if should_build("D10"):
        d10_entries = _representative_d10_entries(target_context) if target_class == "a_share_equity" else None
        d10_source_breakdown = None
        d10_top_topics = None
        d10_linked_d9_event_ids = None
        d10_coverage_window = None
        d10_uncertainty_flags = None
        d10_derived_metrics = None
        d10_attempted_providers = None
        d10_execution_truth = None
        if target_class == "a_share_equity" and d10_payload is not None:
            d10_entries = d10_payload.entries
            d10_source_breakdown = getattr(d10_payload, "source_breakdown", None)
            d10_top_topics = getattr(d10_payload, "top_topics", None)
            d10_linked_d9_event_ids = getattr(d10_payload, "linked_d9_event_ids", None)
            d10_coverage_window = getattr(d10_payload, "coverage_window", None)
            d10_uncertainty_flags = getattr(d10_payload, "uncertainty_flags", None)
            d10_derived_metrics = getattr(d10_payload, "derived_metrics", None)
            d10_attempted_providers = attempted_provider_ids(d10_payload.provider_attempts)
            d10_execution_truth = live_truth(
                sources=d10_payload.source_providers,
                attempts=d10_payload.provider_attempts,
            )
        _, d10_sidecar = build_d10(
            target_context,
            run_id=layout.run_id,
            output_dir=layout.run_dir,
            as_of=generated_at,
            entries=d10_entries,
            source_breakdown=d10_source_breakdown,
            top_topics=d10_top_topics,
            linked_d9_event_ids=d10_linked_d9_event_ids,
            coverage_window=d10_coverage_window,
            derived_metrics=d10_derived_metrics,
            attempted_providers=d10_attempted_providers,
            uncertainty_flags=d10_uncertainty_flags,
        )
        add_digest(d10_sidecar, execution_truth=d10_execution_truth)

    if should_build("D12"):
        d12_kwargs: dict[str, Any] = {}
        d12_execution_truth = None
        if d12_payload is not None:
            d12_kwargs = {
                "actions": d12_payload.actions,
                "buybacks": d12_payload.buybacks,
                "share_unlocks": d12_payload.share_unlocks,
                "other_corporate_actions": d12_payload.other_corporate_actions,
                "earnings_calendar": d12_payload.earnings_calendar,
                "trading_rules": d12_payload.trading_rules,
                "derived_metrics": d12_payload.derived_metrics,
                "source_providers": d12_payload.source_providers,
            }
            d12_execution_truth = _real_fetch_execution_truth(
                source_providers=d12_payload.source_providers,
                provider_attempts=d12_payload.provider_attempts,
            )
        add_structured(
            build_d12(target_context, run_id=layout.run_id, as_of=generated_at, **d12_kwargs),
            execution_truth=d12_execution_truth,
        )

    if should_build("D13"):
        add_structured(_build_d13_artifact(target_context, run_id=layout.run_id, as_of=generated_at))
    if should_build("D14"):
        add_structured(build_d14(target_context, run_id=layout.run_id, as_of=generated_at))
    if should_build("D15"):
        add_structured(
            build_d15(
                target_context,
                run_id=layout.run_id,
                as_of=generated_at,
                convertible_mapping=resolve_convertible_mapping(target_context, _RUNTIME_PROVIDER_REGISTRY),
            )
        )

    if build_d16_selected:
        macro_bundle = dict(
            external_bundle.macro_bundle
            if external_bundle is not None
            else (d16_bundle.macro_bundle if d16_bundle is not None else _representative_macro_bundle(target_context))
        )
        if not macro_bundle.get("linked_d9_event_ids") and not macro_bundle.get("linked_d9_event_ids_status"):
            macro_bundle["linked_d9_event_ids_status"] = (
                "d9_digest_unavailable"
                if d9_coverage_status is not CoverageStatus.AVAILABLE
                else "linker_not_implemented"
            )
        _, d16_sidecar = build_d16(
            macro_bundle,
            run_id=layout.run_id,
            output_dir=layout.run_dir,
            as_of=generated_at,
        )
        d16_sources = (
            external_bundle.dimension_sources.get("D16", [])
            if external_bundle is not None
            else (d16_bundle.source_providers if d16_bundle is not None else [])
        )
        d16_attempts = (
            external_bundle.dimension_attempts.get("D16", [])
            if external_bundle is not None
            else (d16_bundle.provider_attempts if d16_bundle is not None else [])
        )
        add_digest(
            d16_sidecar,
            execution_truth=live_truth(sources=d16_sources, attempts=d16_attempts),
        )

    if build_d17_selected:
        d17_inputs = (
            external_bundle.global_inputs
            if external_bundle is not None
            else (d17_bundle.global_inputs if d17_bundle is not None else _representative_global_inputs(target_context))
        )
        d17_sources = (
            external_bundle.dimension_sources.get("D17", [])
            if external_bundle is not None
            else (d17_bundle.source_providers if d17_bundle is not None else [])
        )
        d17_attempts = (
            external_bundle.dimension_attempts.get("D17", [])
            if external_bundle is not None
            else (d17_bundle.provider_attempts if d17_bundle is not None else [])
        )
        add_structured(
            build_d17(
                d17_inputs,
                run_id=layout.run_id,
                as_of=generated_at,
            ),
            execution_truth=live_truth(sources=d17_sources, attempts=d17_attempts),
        )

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

    with runtime_artifact_root(root):
        with runtime_profile_sink(
            lambda event: runtime_profile_events.append({"dimension_id": event.get("dimension_id"), **event})
        ):
            records, payloads = _build_dimension_records(
                layout,
                normalized=normalized,
                target_context=target_context,
                generated_at=generated_at,
                include_packet=include_packet,
                packet_master_id=packet_master_id,
                selected_dimensions=normalized_selected_dimensions,
            )
    built_records = list(records)
    built_dimensions = {record.dimension_id for record in built_records}
    for event in runtime_profile_events:
        if event["dimension_id"] is not None:
            continue
        detail = event["route"]
        if "jin10_macro" in detail:
            event["dimension_id"] = "D16"
        elif any(token in detail for token in ("yfinance", "fred", "etf", "global", "_fetch_akshare_bundle")):
            event["dimension_id"] = "D17"
        elif any(token in detail for token in ("bid_ask", "halt_rows", "spot_snapshot")):
            event["dimension_id"] = "D1"
        elif "price_window" in detail:
            event["dimension_id"] = "D2"
        elif detail.startswith("_fetch_a_share_") and "research" in detail:
            event["dimension_id"] = "D10"
        else:
            event["dimension_id"] = next(iter(built_dimensions), None)
    _persist_runtime_profile(
        layout,
        generated_at=generated_at,
        selected_dimensions=normalized_selected_dimensions,
        events=runtime_profile_events,
    )
    stage_order.append("build")

    artifact_index = _build_artifact_index(
        layout,
        [_artifact_index_entry(record, include_packet=include_packet, packet_master_id=packet_master_id, as_of=generated_at) for record in built_records],
        {record.dimension_id: _artifact_index_dimension_entry(record) for record in records},
        generated_at,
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
        "selected_dimensions": normalized_selected_dimensions,
        "request_ref": layout.request.ref,
        "artifact_index_ref": layout.artifact_index.ref,
        "shared_registry_ref": layout.shared_registry.ref,
        "shared_snapshot_ref": shared_snapshot_ref,
        "runtime_profile_ref": layout.runtime_profile.ref,
        "packet_ref": packet_ref,
        "artifact_count": len(built_records),
        "artifact_refs": [_record_locator_ref(record) for record in built_records],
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


def _control_plane_sidecar_location(
    root: Path | str,
    *,
    run_id: str,
    entry: dict[str, Any] | None,
) -> ArtifactLocation | None:
    if not isinstance(entry, dict):
        return None
    relative_path = _CONTROL_PLANE_SIDECAR_PATHS.get(entry.get("dimension_id"))
    if relative_path is None:
        return None
    ref = _run_relative_ref(run_id, relative_path)
    if ref is None:
        return None
    location = locate_from_ref(root, ref, artifact_id=entry["artifact_id"])
    return location if location.path.exists() else None


def _dimension_control_plane_location(
    root: Path | str,
    *,
    run_id: str,
    resolved: ResolvedArtifact,
) -> ArtifactLocation | None:
    if resolved.matrix_entry is None:
        return None
    location = _control_plane_sidecar_location(root, run_id=run_id, entry=resolved.matrix_entry)
    if location is not None:
        return location
    return resolved.location


def _resolve_artifact(identifier: str, artifact_id: str, *, root: Path | str = ARTIFACTS_ROOT) -> ResolvedArtifact:
    layout = _layout_for(identifier, root=root)
    if artifact_id == "request":
        return ResolvedArtifact(location=layout.request, dimension_id=None, matrix_entry=None)
    if artifact_id == "artifact_index":
        return ResolvedArtifact(location=layout.artifact_index, dimension_id=None, matrix_entry=None)
    if artifact_id == "shared_snapshot":
        return ResolvedArtifact(location=layout.shared_snapshot, dimension_id=None, matrix_entry=None)
    if artifact_id == "runtime_profile":
        return ResolvedArtifact(location=layout.runtime_profile, dimension_id=None, matrix_entry=None)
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
    control_plane_location = _dimension_control_plane_location(root, run_id=run_id, resolved=resolved)
    surfaced_location = control_plane_location or location
    payload = {
        "action": "locate",
        "ok": True,
        "run_id": run_id,
        "artifact_id": surfaced_location.artifact_id,
        "ref": surfaced_location.ref,
        "path": surfaced_location.path.as_posix(),
        "format": surfaced_location.format,
        "exists": surfaced_location.path.exists(),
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
        if control_plane_location is not None and control_plane_location.ref != location.ref:
            payload.update({"digest_ref": location.ref, "digest_path": location.path.as_posix()})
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
    events = payload.get("events", [])
    return {
        "selected_dimensions": payload.get("selected_dimensions"),
        "event_count": len(events) if isinstance(events, list) else 0,
        "providers": sorted(
            {
                event.get("provider")
                for event in events
                if isinstance(event, dict) and isinstance(event.get("provider"), str)
            }
        )
        if isinstance(events, list)
        else [],
        "dimensions": sorted(
            {
                event.get("dimension_id")
                for event in events
                if isinstance(event, dict) and isinstance(event.get("dimension_id"), str)
            }
        )
        if isinstance(events, list)
        else [],
    }


def _rule_packet_preview(payload: dict[str, Any]) -> dict[str, Any]:
    return {
        "master_id": payload["master_id"],
        "run_scope_ref": payload.get("run_scope_ref"),
        "input_refs": payload["input_refs"],
        "dimension_states": payload.get("dimension_states", {}),
        "dimension_coverages": payload.get("dimension_coverages", {}),
        "dimension_messages": payload.get("dimension_messages", {}),
        "dimension_governance": payload.get("dimension_governance", {}),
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
            "source_providers": entry["source_providers"],
            "fixture_source_providers": entry.get("fixture_source_providers", []),
            "attempted_providers": entry.get("attempted_providers", []),
            "provider_attempts": entry.get("provider_attempts", []),
            "governance": entry.get("governance", {}),
            "data_keys": sorted(payload.get("data", {}).keys()),
        }
    return {
        "title": entry["title"],
        "coverage_status": entry["coverage_status"],
        "runtime_state": entry.get("runtime_state"),
        "runtime_mode": entry.get("runtime_mode"),
        "missing_reasons": entry.get("missing_reasons", []),
        "uncertainty_flags": entry.get("uncertainty_flags", []),
        "source_providers": entry["source_providers"],
        "fixture_source_providers": entry.get("fixture_source_providers", []),
        "attempted_providers": entry.get("attempted_providers", []),
        "provider_attempts": entry.get("provider_attempts", []),
        "governance": entry.get("governance", {}),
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
                "coverage_status": entry.get("coverage_status"),
                "runtime_state": entry["runtime_state"],
                "runtime_mode": entry.get("runtime_mode"),
                "delivery_class": entry["delivery_class"],
                "applicability_code": entry["applicability_code"],
                "planned_ref": entry.get("planned_ref"),
                "planned_path": entry.get("planned_path"),
                "message": entry["message"],
                "attempted_providers": entry.get("attempted_providers", []),
                "provider_attempts": entry.get("provider_attempts", []),
                "governance": entry.get("governance", {}),
            },
        }

    location = resolved.location
    assert location is not None
    control_plane_location = _dimension_control_plane_location(root, run_id=run_id, resolved=resolved)

    if resolved.dimension_id is not None and resolved.matrix_entry is not None:
        surfaced_location = control_plane_location or location
        if surfaced_location.format in {"markdown", "md"}:
            preview = {
                "title": resolved.matrix_entry["title"],
                "coverage_status": resolved.matrix_entry["coverage_status"],
                "runtime_state": resolved.matrix_entry.get("runtime_state"),
                "runtime_mode": resolved.matrix_entry.get("runtime_mode"),
                "missing_reasons": resolved.matrix_entry.get("missing_reasons", []),
                "uncertainty_flags": resolved.matrix_entry.get("uncertainty_flags", []),
                "source_providers": resolved.matrix_entry["source_providers"],
                "fixture_source_providers": resolved.matrix_entry.get("fixture_source_providers", []),
                "attempted_providers": resolved.matrix_entry.get("attempted_providers", []),
                "provider_attempts": resolved.matrix_entry.get("provider_attempts", []),
                "governance": resolved.matrix_entry.get("governance", {}),
                "digest_ref": surfaced_location.ref,
            }
            return {
                "action": "read",
                "ok": True,
                "run_id": run_id,
                "artifact_id": surfaced_location.artifact_id,
                "dimension_id": resolved.dimension_id,
                "ref": surfaced_location.ref,
                "preview": preview,
            }

        payload = load_json(surfaced_location)
        preview = _dimension_preview(payload, resolved.matrix_entry)
        response = {
            "action": "read",
            "ok": True,
            "run_id": run_id,
            "artifact_id": surfaced_location.artifact_id,
            "dimension_id": resolved.dimension_id,
            "ref": surfaced_location.ref,
            "preview": preview,
        }
        if control_plane_location is not None and control_plane_location.ref != location.ref:
            response["digest_ref"] = location.ref
        return response

    payload = load_json(location)

    preview_builders = {
        "request": _request_preview,
        "artifact_index": _artifact_index_preview,
        "shared_snapshot": _shared_snapshot_preview,
        "runtime_profile": _runtime_profile_preview,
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
        control_plane_location = (
            _dimension_control_plane_location(root, run_id=run_id, resolved=resolved)
            if resolved.location is not None
            else None
        )
        response = {
            "action": "explain",
            "ok": True,
            "run_id": run_id,
            "artifact_id": entry["artifact_id"],
            "dimension_id": entry["dimension_id"],
            "ref": (
                control_plane_location.ref
                if control_plane_location is not None
                else (entry["ref"] if entry["runtime_state"] != "deferred_runtime" else None)
            ),
            "planned_ref": entry.get("planned_ref"),
            "planned_path": entry.get("planned_path"),
            "message": entry["message"],
            "coverage_status": entry.get("coverage_status"),
            "runtime_state": entry["runtime_state"],
            "runtime_mode": entry.get("runtime_mode"),
            "applicability_code": entry["applicability_code"],
            "delivery_class": entry["delivery_class"],
            "attempted_providers": entry.get("attempted_providers", []),
            "provider_attempts": entry.get("provider_attempts", []),
            "governance": entry.get("governance", {}),
        }
        if control_plane_location is not None and resolved.location is not None and control_plane_location.ref != resolved.location.ref:
            response["digest_ref"] = resolved.location.ref
            response["message"] = (
                f"{entry['message']} Control-plane read/locate/explain resolves through the structured sidecar first; "
                "markdown digest remains the companion narrative artifact."
            )
        return response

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
        "shared_snapshot": (
            "shared_snapshot is a compact cross-dimension view; use locate/read for deeper drill-down instead of turning CLI stdout into the data plane; "
            f"{resolution_note}"
        ),
        "runtime_profile": (
            "runtime_profile captures structured provider-route timing/governance events for this run, including dimension-scoped execution; "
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
        "shared_registry_ref": layout.shared_registry.ref,
        "shared_snapshot_ref": artifact_index.get("shared_snapshot_ref", layout.shared_snapshot.ref) if layout.shared_snapshot.path.exists() else None,
        "runtime_profile_ref": layout.runtime_profile.ref if layout.runtime_profile.path.exists() else None,
        "artifact_count": len(artifact_index.get("artifacts", [])),
        "coverage_summary": {
            "datasets": coverage.get("datasets", {}),
            "dimensions": surfaced_dimension_coverage or coverage.get("dimensions", {}),
        },
        "dimension_matrix": dimension_matrix,
        "available_artifacts": [artifact["artifact_id"] for artifact in artifact_index.get("artifacts", [])],
        "rule_packet": packet_refs[0] if len(packet_refs) == 1 else None,
        "rule_packets": packet_refs,
    }
