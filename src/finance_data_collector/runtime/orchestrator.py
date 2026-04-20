from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
import re
import secrets
from typing import Any

from finance_data_collector.dimensions.d10_research_digest import build_d10
from finance_data_collector.dimensions.d11_sentiment_digest import build_d11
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
from finance_data_collector.models.common import ArtifactRef, ProviderAttempt, validate_runtime_identifier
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
    "D11": "must_implement",
    "D12": "must_implement",
    "D13": "deferred_runtime",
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

_DEFERRED_DIMENSIONS = {
    "D13": {
        "artifact_id": "D13.commodity_special",
        "title": "Commodity Special",
        "filename": "dimensions/D13_commodity_special.json",
        "format": ArtifactFormat.JSON,
    }
}

_DIGEST_DIMENSIONS = {"D9", "D10", "D11", "D16"}
_TARGET_SCOPE_PREFIX = "scope_"
_LEGACY_RUN_PREFIX = "run_"
_SHARED_REGISTRY_ARTIFACT_ID = "shared_canonical_identity_registry"
_SHARED_REGISTRY_ARTIFACT_ALIASES = {_SHARED_REGISTRY_ARTIFACT_ID, "shared_registry"}
_REPRESENTATIVE_CONVERTIBLE_MAPPINGS: dict[str, dict[str, Any]] = {
    "600519": {
        "bond_code": "110059",
        "bond_symbol": "SH110059",
        "bond_name": "茅台转债",
    }
}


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
    included_in_shared_snapshot: bool = True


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


def _build_request(target: str, normalized: NormalizedTarget) -> Request:
    return Request(
        schema_version=SCHEMA_VERSION,
        target=RequestedTargetHandle(
            handle_type=_handle_type_for(normalized),
            value=target.strip(),
            market_hint=_market_for(normalized),
        ),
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
) -> str:
    try:
        return explain_runtime_state(
            runtime_state=runtime_state,
            coverage_status=status,
            attempted_providers=attempted_providers,
            provider_attempts=provider_attempts,
            primary_provider=primary_provider,
            fallback_provider=fallback_provider,
        )
    except KeyError:
        try:
            return explain_status(status, primary_provider, fallback_provider)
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
    fixture_source_providers: list[str] = []
    source_providers = list(raw_source_providers)
    runtime_mode = RuntimeMode.REAL_FETCH
    non_executed_surface_evidence = {
        ProviderAttemptEvidence.DEMO_FIXTURE,
        ProviderAttemptEvidence.GATED_BEFORE_ENABLEMENT,
    }

    if evidence and evidence <= non_executed_surface_evidence:
        if evidence == {ProviderAttemptEvidence.DEMO_FIXTURE}:
            fixture_source_providers = source_providers
            runtime_mode = RuntimeMode.REPRESENTATIVE_FIXTURE
        source_providers = []

    provider_attempts = build_provider_attempts_from_execution(
        routes,
        coverage_status=coverage_status,
        mainline_executed=True,
    )
    return DimensionExecutionTruth(
        source_providers=source_providers,
        fixture_source_providers=fixture_source_providers,
        provider_attempts=provider_attempts,
        runtime_mode=runtime_mode,
    )


def _structured_dimension_record(
    layout: RuntimeLayout,
    artifact,
    *,
    target_class: str,
    applicability_code: str,
) -> DimensionRecord:
    root_ref = _root_ref(layout, artifact.metadata.ref)
    absolute_path = layout.run_dir / artifact.metadata.path
    fallback = artifact.fallback
    truth = _dimension_execution_truth(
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
        message=_safe_status_message(
            artifact.coverage_status,
            runtime_state=runtime_state,
            attempted_providers=attempted_providers,
            provider_attempts=truth.provider_attempts,
            primary_provider=truth.source_providers[0] if truth.source_providers else None,
            fallback_provider=fallback.fallback_provider if fallback is not None else None,
        ),
    )


def _digest_dimension_record(
    layout: RuntimeLayout,
    sidecar,
    *,
    target_class: str,
    applicability_code: str,
) -> DimensionRecord:
    root_ref = _root_ref(layout, sidecar.metadata.ref)
    fallback = sidecar.fallback
    truth = _dimension_execution_truth(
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
        message=_safe_status_message(
            sidecar.coverage_status,
            runtime_state=runtime_state,
            attempted_providers=attempted_providers,
            provider_attempts=truth.provider_attempts,
            primary_provider=truth.source_providers[0] if truth.source_providers else None,
            fallback_provider=fallback.fallback_provider if fallback is not None else None,
        ),
    )


def _deferred_dimension_record(layout: RuntimeLayout, dimension_id: str, *, applicability_code: str) -> DimensionRecord:
    deferred = _DEFERRED_DIMENSIONS[dimension_id]
    root_ref = _root_ref(layout, deferred["filename"])
    return DimensionRecord(
        dimension_id=dimension_id,
        artifact_id=deferred["artifact_id"],
        title=deferred["title"],
        format=deferred["format"],
        run_relative_path=deferred["filename"],
        root_ref=root_ref,
        absolute_path=layout.run_dir / deferred["filename"],
        coverage_status=None,
        runtime_mode=RuntimeMode.DEFERRED_RUNTIME,
        runtime_state="deferred_runtime",
        delivery_class=_DELIVERY_MATRIX[dimension_id],
        applicability_code=applicability_code,
        source_providers=[],
        fixture_source_providers=[],
        attempted_providers=[],
        provider_attempts=[],
        missing_reasons=["runtime builder intentionally deferred in P1"],
        uncertainty_flags=[],
        message=(
            "deferred_runtime: the D13 commodity-special contract slot remains visible, "
            "but its runtime builder is intentionally deferred in P1"
        ),
        included_in_shared_snapshot=False,
    )


def _artifact_index_entry(record: DimensionRecord, *, include_packet: bool, packet_master_id: str) -> ArtifactIndexEntry:
    role = ExecutionRole.LLM_READY_CONTEXT if record.dimension_id in _DIGEST_DIMENSIONS else ExecutionRole.SHARED_VIEW_SOURCE
    surfaced_coverage = _surfaced_coverage_status(record.coverage_status, runtime_state=record.runtime_state)
    return ArtifactIndexEntry(
        artifact_id=record.artifact_id,
        dimension_id=record.dimension_id,
        title=record.title,
        format=record.format,
        path=record.run_relative_path,
        execution_role=role,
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
        format=record.format,
        path=record.run_relative_path if record.runtime_state != "deferred_runtime" else None,
        planned_path=record.run_relative_path if record.runtime_state == "deferred_runtime" else None,
        source_providers=record.source_providers,
        fixture_source_providers=record.fixture_source_providers,
        attempted_providers=record.attempted_providers,
        provider_attempts=record.provider_attempts,
        missing_reasons=record.missing_reasons,
        uncertainty_flags=record.uncertainty_flags,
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
        path=record.run_relative_path,
        format=record.format,
    )


def _planned_artifact_metadata(record: DimensionRecord) -> dict[str, Any]:
    return {
        "planned_path": record.run_relative_path,
        "planned_ref": record.root_ref,
    }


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
        "path": record.run_relative_path,
        "ref": record.root_ref,
        "format": record.format.value,
        "exists": record.absolute_path.exists(),
        "source_providers": record.source_providers,
        "fixture_source_providers": record.fixture_source_providers,
        "attempted_providers": record.attempted_providers,
        "provider_attempts": _provider_attempt_values(record.provider_attempts),
        "missing_reasons": record.missing_reasons,
        "uncertainty_flags": record.uncertainty_flags,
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
    d11 = payloads["D11"]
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
        "quote_snapshot": section_surface(
            "D1",
            d1,
            snapshot=d1["data"]["quote_snapshot"],
        ),
        "price_window": section_surface(
            "D2",
            d2,
            recent_bar_count=len(d2["data"]["recent_window"]["bars"]),
            history_bar_count=len(d2["data"]["history_window"]["bars"]),
        ),
        "market_heat": section_surface(
            "D8",
            d8,
            snapshot=d8["data"]["heat_snapshot"],
        ),
        "global_regime": section_surface(
            "D17",
            d17,
            relative_value_factors=d17["data"]["relative_value_factors"],
        ),
    }
    financial_data = {
        "fundamentals": section_surface(
            "D3",
            d3,
            profile_type=d3["data"]["profile_type"],
        ),
        "valuation": section_surface(
            "D4",
            d4,
            valuation_basis=d4["data"]["valuation_basis"],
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
            event_keys=sorted(d12["data"]["event_metadata"].keys()),
            rule_keys=sorted(d12["data"]["rule_metadata"].keys()),
        ),
        "index_benchmark": section_surface(
            "D14",
            d14,
            target_market=d14["data"]["target_market"],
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
        "sentiment_digest": section_surface(
            "D11",
            d11,
            topic_count=len(d11["top_topics"]),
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


def _build_shared_snapshot(
    layout: RuntimeLayout,
    *,
    target_context: TargetContext,
    records: list[DimensionRecord],
    payloads: dict[str, dict[str, Any]],
    generated_at: datetime,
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
        "market_data": CoverageStatus.AVAILABLE if market_data else CoverageStatus.SOURCE_GAP,
        "financial_data": CoverageStatus.AVAILABLE if financial_data else CoverageStatus.SOURCE_GAP,
        "news_or_sentiment": CoverageStatus.AVAILABLE if news_or_sentiment else CoverageStatus.SOURCE_GAP,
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
            dimension_artifacts=[_snapshot_ref(record) for record in built_records],
            dimension_matrix=dimension_matrix,
            identity_registry_ref=layout.shared_registry.ref,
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
            datasets=datasets,
            dimensions=surfaced_dimension_coverage,
        ),
    )


def _rule_packet_input_refs(records: list[DimensionRecord]) -> list[ArtifactRef]:
    return [
        ArtifactRef(artifact_id=record.artifact_id, path=record.run_relative_path)
        for record in records
        if record.included_in_shared_snapshot
    ]


def _build_rule_packet(
    *,
    layout: RuntimeLayout,
    request: Request,
    packet_master_id: str,
    records: list[DimensionRecord],
) -> RulePacket:
    return RulePacket(
        schema_version=SCHEMA_VERSION,
        master_id=packet_master_id,
        target_handle=request.target.value,
        run_scope_ref=f"run:{layout.run_id}",
        input_refs=RulePacketInputRefs(
            request=layout.request.ref,
            shared_snapshot=layout.shared_snapshot.ref,
            artifacts=_rule_packet_input_refs(records),
        ),
        sub_analyses={},
        key_metrics={},
        uncertainty_flags=["packet_builder_not_yet_integrated"],
        missing_data_flags=[],
    )


def _representative_basics(target_context: TargetContext) -> dict[str, Any]:
    if target_context.asset_type is AssetType.FUND:
        return {
            "fund_manager": "ChinaAMC",
            "tracking_index": "CSI 300",
            "aum": 123000000000,
        }
    return {
        "industry": "Consumer Staples" if target_context.market is Market.HK else "Liquor",
        "listing_board": target_context.exchange or "Main Board",
        "employees": 35000 if target_context.market is Market.CN_A else 108000,
    }


def _representative_context(target_context: TargetContext) -> dict[str, Any]:
    return {
        "industry": {"level_1": "Consumer", "level_2": "Platform" if target_context.market is Market.HK else "Liquor"},
        "board": {"name": target_context.exchange or "Primary"},
        "concepts": ["Benchmark constituent", "High liquidity"],
        "peers": [{"symbol": target_context.symbol, "display_name": target_context.display_name}],
    }


def _representative_d9_entries(target_context: TargetContext) -> list[dict[str, Any]]:
    return [
        {
            "event_id": f"{target_context.symbol.lower()}-evt-001",
            "date": "2026-04-19",
            "event_type": "announcement",
            "title": f"{target_context.symbol} retained in representative runtime sample",
            "source": "Market filing",
            "provider_id": "akshare",
            "summary": "Representative event retained to prove digest-first runtime persistence.",
            "evidence_refs": [f"evidence/{target_context.symbol.lower()}-event-001.json"],
        }
    ]


def _representative_d10_entries(target_context: TargetContext) -> list[dict[str, Any]]:
    return [
        {
            "report_id": f"{target_context.symbol.lower()}-rpt-001",
            "date": "2026-04-18",
            "institution": "Representative Broker",
            "rating": "buy",
            "rating_action": "maintain",
            "title": f"Representative coverage for {target_context.symbol}",
            "source": "Broker portal",
            "provider_id": "akshare",
            "summary": "Representative research item retained to prove digest-first coverage.",
            "evidence_refs": [f"research/{target_context.symbol.lower()}-coverage.pdf"],
        }
    ]


def _representative_macro_bundle(target_context: TargetContext) -> dict[str, Any]:
    return {
        "target_context": target_context,
        "overview": "Representative macro bundle retained to prove external-context delivery.",
        "events": [
            {
                "event_id": f"macro-{target_context.symbol.lower()}-001",
                "event_time": "2026-04-19T02:00:00+00:00",
                "region": "Global",
                "category": "macro_release",
                "title": "Representative macro release",
                "source": "Macro tape",
                "provider_id": "fred",
                "summary": "Representative macro event retained for runtime acceptance.",
                "impact_channels": ["rates", "fx"],
                "affected_markets": [target_context.market.value],
            }
        ],
        "macro_releases": ["Representative macro release note retained."],
        "policy_risk_events": ["Representative policy risk note retained."],
        "holiday_context": ["No representative holiday mismatch retained."],
        "background_explainers": ["Representative macro explainer retained."],
        "derived_metrics": {"global_risk_bias": "mixed", "urgency_score": 0.42},
    }


def _representative_global_inputs(target_context: TargetContext) -> dict[str, Any]:
    return {
        "target_context": target_context,
        "equity_indices": [
            {
                "canonical_id": "index.us.sp500",
                "symbol": "^GSPC",
                "display_name": "S&P 500",
                "target_market": "us",
                "region": "US",
                "provider": "yfinance",
                "price_like": {"latest_value": 5188.0, "change_5d": -0.82, "change_20d": 1.74},
            },
            {
                "canonical_id": "index.cn.csi300",
                "symbol": "SH000300",
                "display_name": "CSI 300",
                "target_market": "cn",
                "region": "CN",
                "provider": "akshare",
                "price_like": {"latest_value": 3642.2},
            },
            {
                "canonical_id": "index.hk.hsi",
                "symbol": "^HSI",
                "display_name": "Hang Seng Index",
                "target_market": "hk",
                "region": "HK",
                "provider": "yfinance",
                "price_like": {"latest_value": 17140.3},
            },
        ],
        "index_futures": [
            {
                "canonical_id": "futures.us.es_continuous",
                "symbol": "ES=F",
                "display_name": "E-mini S&P 500",
                "region": "US",
                "last": 5231.25,
                "change_pct": -0.64,
                "provider": "akshare",
            }
        ],
        "volatility": {
            "vix": {
                "canonical_id": "vol.us.vix",
                "symbol": "^VIX",
                "display_name": "CBOE Volatility Index",
                "last": 18.2,
                "change_pct": 1.4,
                "provider": "yfinance",
            },
            "vix_backup": {
                "canonical_id": "vol.us.vix.backup",
                "symbol": "VIX",
                "display_name": "VIX backup candidate",
                "last": 18.1,
                "provider": "finance_data_reader",
            },
        },
        "fx": {
            "dxy": {
                "canonical_id": "fx.us.dxy",
                "symbol": "DXY",
                "display_name": "US Dollar Index",
                "last": 104.6,
                "change_pct": 0.21,
                "provider": "akshare",
            },
            "broad_usd_proxy": {
                "canonical_id": "fx.us.broad_usd_proxy",
                "symbol": "DTWEXBGS",
                "display_name": "Broad USD Index Proxy",
                "series": "DTWEXBGS",
                "last": 123.4,
                "change_pct": 0.08,
                "is_proxy": True,
                "provider": "fred",
            },
        },
        "rates": {
            "us2y": {
                "canonical_id": "rate.us.2y",
                "symbol": "UST2Y",
                "display_name": "US 2Y Treasury Yield",
                "series": "DGS2",
                "last": 4.71,
                "unit": "pct",
                "provider": "fred",
            },
            "us10y": {
                "canonical_id": "rate.us.10y",
                "symbol": "UST10Y",
                "display_name": "US 10Y Treasury Yield",
                "series": "DGS10",
                "last": 4.32,
                "unit": "pct",
                "provider": "fred",
            },
        },
        "commodities": [
            {
                "canonical_id": "commodity.xauusd.futures",
                "symbol": "GC=F",
                "display_name": "Gold",
                "category": "precious_metal",
                "last": 2388.2,
                "change_pct": 0.45,
                "provider": "akshare",
            },
            {
                "canonical_id": "commodity.xagusd.futures",
                "symbol": "SI=F",
                "display_name": "Silver",
                "category": "precious_metal",
                "last": 29.9,
                "change_pct": 0.61,
                "provider": "akshare",
            },
            {
                "canonical_id": "commodity.brent.futures",
                "symbol": "BZ=F",
                "display_name": "Brent",
                "category": "energy",
                "last": 84.6,
                "change_pct": -0.37,
                "provider": "akshare",
            },
            {
                "canonical_id": "commodity.wti.futures",
                "symbol": "CL=F",
                "display_name": "WTI",
                "category": "energy",
                "last": 81.3,
                "change_pct": -0.41,
                "provider": "akshare",
                "history_status": "partial",
            },
        ],
        "etf_flows": [
            {
                "canonical_id": "etf.us.gld",
                "symbol": "GLD",
                "display_name": "SPDR Gold Shares",
                "metric": "holdings_ton",
                "latest_value": 874.3,
                "change_1d": -1.2,
                "as_of_date": "2026-04-17",
                "provider": "jin10_etf_flows",
            }
        ],
        "derived_metrics": {"global_risk_mode": "mixed", "asia_open_pressure": "watch_usd_and_rates"},
        "uncertainty_flags": ["cross_market_linkage_requires_human_synthesis"],
    }


def _build_dimension_records(
    layout: RuntimeLayout,
    *,
    normalized: NormalizedTarget,
    target_context: TargetContext,
    generated_at: datetime,
    include_packet: bool,
    packet_master_id: str,
) -> tuple[list[DimensionRecord], dict[str, dict[str, Any]]]:
    target_class = _target_class_for(normalized)
    applicability = _APPLICABILITY_MATRIX[target_class]
    records: list[DimensionRecord] = []
    payloads: dict[str, dict[str, Any]] = {}

    def add_structured(artifact) -> None:
        record = _structured_dimension_record(
            layout,
            artifact,
            target_class=target_class,
            applicability_code=applicability[artifact.metadata.dimension_id],
        )
        records.append(record)
        payloads[record.dimension_id] = _persist_dimension_payload(record, artifact.model_dump(mode="json"))

    def add_digest(sidecar) -> None:
        record = _digest_dimension_record(
            layout,
            sidecar,
            target_class=target_class,
            applicability_code=applicability[sidecar.metadata.dimension_id],
        )
        records.append(record)
        payloads[record.dimension_id] = _persist_dimension_payload(record, sidecar.model_dump(mode="json"))

    add_structured(
        build_d1(
            target_context,
            run_id=layout.run_id,
            as_of=generated_at,
            snapshot={"last_price": 100.0, "open": 99.5, "high": 101.2, "low": 98.9},
        )
    )
    add_structured(
        build_d2(
            target_context,
            run_id=layout.run_id,
            as_of=generated_at,
            recent_bars=[{"date": "2026-04-18", "close": 100.0, "volume": 1200}],
            history_bars=[{"date": "2026-03-31", "close": 96.4, "volume": 980}],
            derived_metrics={"recent_bar_count": 1},
        )
    )

    d3_basics = None if target_class == "index" else _representative_basics(target_context)
    add_structured(build_d3(target_context, run_id=layout.run_id, as_of=generated_at, basics=d3_basics))

    d4_ratios = None
    if target_class in {"a_share_equity", "hk_equity"}:
        d4_ratios = {"pe_ttm": 28.5, "pb": 4.1}
    add_structured(build_d4(target_context, run_id=layout.run_id, as_of=generated_at, ratios=d4_ratios))

    add_structured(
        build_d5(
            target_context,
            run_id=layout.run_id,
            as_of=generated_at,
            context=_representative_context(target_context),
            derived_metrics={"peer_count": 1},
        )
    )

    d6_kwargs: dict[str, Any] = {}
    if target_class in {"a_share_equity", "etf"}:
        d6_kwargs = {
            "flow_snapshot": {"main_force_net_inflow": 98000000},
            "period_flows": {"5d": 123000000},
        }
    add_structured(build_d6(target_context, run_id=layout.run_id, as_of=generated_at, **d6_kwargs))

    d7_kwargs: dict[str, Any] = {}
    if target_class == "a_share_equity":
        d7_kwargs = {
            "order_book": {"bid_1": 99.9, "ask_1": 100.0},
            "auction_snapshot": {"phase": "continuous"},
            "microstructure_signals": {"spread_bps": 0.8},
        }
    add_structured(build_d7(target_context, run_id=layout.run_id, as_of=generated_at, **d7_kwargs))

    add_structured(
        build_d8(
            target_context,
            run_id=layout.run_id,
            as_of=generated_at,
            heat_snapshot={"turnover_ratio": 0.03},
            breadth_snapshot={"advancers": 2800, "decliners": 1700},
            sentiment_proxies={"margin_balance_change": 1200000000},
            derived_metrics={"advance_decline_ratio": 1.65},
        )
    )

    _, d9_sidecar = build_d9(
        target_context,
        run_id=layout.run_id,
        output_dir=layout.run_dir,
        as_of=generated_at,
        entries=_representative_d9_entries(target_context),
        overview=(
            "Representative fixture mode: retained items below are sample/demo placeholders and must not be "
            "read as live fetched news coverage for this run."
        ),
    )
    add_digest(d9_sidecar)

    d10_entries = _representative_d10_entries(target_context) if target_class == "a_share_equity" else None
    _, d10_sidecar = build_d10(
        target_context,
        run_id=layout.run_id,
        output_dir=layout.run_dir,
        as_of=generated_at,
        entries=d10_entries,
        overview=(
            "Representative fixture mode: retained research items below are sample/demo placeholders and must "
            "not be read as live fetched analyst coverage for this run."
        ),
    )
    add_digest(d10_sidecar)

    _, d11_sidecar = build_d11(
        target_context,
        run_id=layout.run_id,
        output_dir=layout.run_dir,
        as_of=generated_at,
        coverage_window="72h rolling",
        source_breakdown=[{"source": "akshare", "type": "news", "item_count": 4, "effective_item_count": 2}],
        overview=(
            "Representative fixture mode: topic summaries and representative items below are sample/demo "
            "placeholders and must not be read as live fetched sentiment coverage for this run."
        ),
        top_topics=[
            {
                "topic": f"Representative narrative for {target_context.symbol}",
                "topic_scope": "target_linked",
                "stance": "neutral_or_mixed",
                "mention_count": 6,
                "llm_digest": "Representative topic retained for runtime coverage.",
            }
        ],
        representative_items=[
            {
                "entry_id": f"sent-{target_context.symbol.lower()}-001",
                "title": f"Representative sentiment item for {target_context.symbol}",
                "source": "akshare",
                "topic": f"Representative narrative for {target_context.symbol}",
                "topic_scope": "target_linked",
                "summary": "Representative sentiment item retained.",
            }
        ],
    )
    add_digest(d11_sidecar)

    add_structured(
        build_d12(
            target_context,
            run_id=layout.run_id,
            as_of=generated_at,
            event_metadata={"earnings_window": "2026Q1"},
            rule_metadata={"lot_size": 100},
        )
    )

    records.append(_deferred_dimension_record(layout, "D13", applicability_code=applicability["D13"]))

    add_structured(
        build_d14(
            target_context,
            run_id=layout.run_id,
            as_of=generated_at,
            benchmark_snapshot={"benchmark_symbol": "SH000300"},
            breadth_snapshot={"advancers": 2800},
            relative_strength={"relative_return_20d": 0.02},
        )
    )

    add_structured(
        build_d15(
            target_context,
            run_id=layout.run_id,
            as_of=generated_at,
            convertible_mapping=resolve_convertible_mapping(target_context, _RUNTIME_PROVIDER_REGISTRY),
        )
    )

    _, d16_sidecar = build_d16(
        _representative_macro_bundle(target_context),
        run_id=layout.run_id,
        output_dir=layout.run_dir,
        as_of=generated_at,
    )
    add_digest(d16_sidecar)

    add_structured(
        build_d17(
            _representative_global_inputs(target_context),
            run_id=layout.run_id,
            as_of=generated_at,
        )
    )

    return records, payloads


def run_collection(
    target: str,
    *,
    root: Path | str = ARTIFACTS_ROOT,
    include_packet: bool = False,
    packet_master_id: str = "default.packet",
) -> dict[str, Any]:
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

    request = _build_request(target, normalized)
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
    )
    built_records = [record for record in records if record.coverage_status is not None]
    stage_order.append("build")

    artifact_index = _build_artifact_index(
        layout,
        [_artifact_index_entry(record, include_packet=include_packet, packet_master_id=packet_master_id) for record in built_records],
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

    shared_snapshot = _build_shared_snapshot(
        layout,
        target_context=target_context,
        records=records,
        payloads=payloads,
        generated_at=generated_at,
    )
    persist_json(layout.shared_snapshot, shared_snapshot)
    stage_order.append("snapshot")

    packet_ref: str | None = None
    if include_packet:
        packet_location = layout.rule_packet_location(packet_master_id)
        packet = _build_rule_packet(
            layout=layout,
            request=request,
            packet_master_id=packet_master_id,
            records=records,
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
        "shared_snapshot_ref": layout.shared_snapshot.ref,
        "packet_ref": packet_ref,
        "artifact_count": len(built_records),
        "artifact_refs": [record.root_ref for record in built_records],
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


def _resolve_artifact(identifier: str, artifact_id: str, *, root: Path | str = ARTIFACTS_ROOT) -> ResolvedArtifact:
    layout = _layout_for(identifier, root=root)
    if artifact_id == "request":
        return ResolvedArtifact(location=layout.request, dimension_id=None, matrix_entry=None)
    if artifact_id == "artifact_index":
        return ResolvedArtifact(location=layout.artifact_index, dimension_id=None, matrix_entry=None)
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


def _rule_packet_preview(payload: dict[str, Any]) -> dict[str, Any]:
    return {
        "master_id": payload["master_id"],
        "run_scope_ref": payload.get("run_scope_ref"),
        "input_refs": payload["input_refs"],
        "uncertainty_flags": payload.get("uncertainty_flags", []),
        "missing_data_flags": payload.get("missing_data_flags", []),
    }


def _dimension_preview(payload: dict[str, Any], entry: dict[str, Any]) -> dict[str, Any]:
    if "state" in payload:
        return {
            "title": entry["title"],
            "coverage_status": entry["coverage_status"],
            "runtime_mode": entry.get("runtime_mode"),
            "missing_reasons": entry.get("missing_reasons", []),
            "uncertainty_flags": entry.get("uncertainty_flags", []),
            "source_providers": entry["source_providers"],
            "fixture_source_providers": entry.get("fixture_source_providers", []),
            "attempted_providers": entry.get("attempted_providers", []),
            "provider_attempts": entry.get("provider_attempts", []),
            "data_keys": sorted(payload.get("data", {}).keys()),
        }
    return {
        "title": entry["title"],
        "coverage_status": entry["coverage_status"],
        "runtime_mode": entry.get("runtime_mode"),
        "missing_reasons": entry.get("missing_reasons", []),
        "uncertainty_flags": entry.get("uncertainty_flags", []),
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
                "attempted_providers": entry.get("attempted_providers", []),
                "provider_attempts": entry.get("provider_attempts", []),
            },
        }

    location = resolved.location
    assert location is not None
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
        "shared_snapshot_ref": artifact_index.get("shared_snapshot_ref", layout.shared_snapshot.ref),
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
