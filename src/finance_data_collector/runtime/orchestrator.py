from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
import re
from typing import Any

from finance_data_collector.enums import AssetType, CoverageStatus, Market, TargetHandleType
from finance_data_collector.models.artifact_index import ArtifactIndex
from finance_data_collector.models.common import validate_runtime_identifier
from finance_data_collector.models.identity import TargetContext
from finance_data_collector.models.request import Request, RequestedTargetHandle
from finance_data_collector.models.rule_packet import RulePacket, RulePacketInputRefs
from finance_data_collector.models.shared_snapshot import SharedSnapshot, SharedSnapshotCoverage, SharedSnapshotMetadata
from finance_data_collector.resolve.normalizer import NormalizedTarget, normalize_target
from finance_data_collector.runtime.paths import RuntimeLayout, build_runtime_layout
from finance_data_collector.runtime.storage import persist_json
from finance_data_collector.settings import ARTIFACTS_ROOT

SCHEMA_VERSION = "2026-04-19.shared-runtime-v1"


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


def derive_run_id(target: str) -> str:
    normalized = normalize_target(target)
    return derive_run_id_from_normalized(normalized)


def derive_run_id_from_normalized(normalized: NormalizedTarget) -> str:
    slug = f"{normalized.market}_{normalized.target_family}_{normalized.normalized_code}".lower()
    safe_slug = re.sub(r"[^a-z0-9._-]+", "_", slug).strip("_")
    return f"run_{safe_slug}"


def resolve_target_payload(target: str) -> dict[str, Any]:
    normalized = normalize_target(target)
    target_context = _build_target_context(normalized)
    return {
        "action": "resolve",
        "ok": True,
        "target_context": target_context.model_dump(mode="json"),
        "normalized_target": normalized.model_dump(mode="json"),
        "run_id": derive_run_id_from_normalized(normalized),
    }


def resolve_run_id(identifier: str, *, root: Path | str = ARTIFACTS_ROOT) -> str:
    root_path = Path(root)

    try:
        safe_identifier = validate_runtime_identifier(identifier, field_name="run_id")
    except ValueError:
        safe_identifier = None

    if safe_identifier is not None:
        candidate = root_path / "runs" / safe_identifier
        if candidate.exists() and candidate.is_dir():
            return safe_identifier
        if safe_identifier.startswith("run_"):
            return safe_identifier

    return derive_run_id(identifier)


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
    )


def _build_dimension_artifacts() -> list[dict[str, Any]]:
    return []


def _build_artifact_index(layout: RuntimeLayout, artifacts: list[dict[str, Any]], generated_at: datetime) -> ArtifactIndex:
    return ArtifactIndex(
        schema_version=SCHEMA_VERSION,
        run_id=layout.run_id,
        generated_at=generated_at,
        request_ref=layout.request.ref,
        shared_snapshot_ref=layout.shared_snapshot.ref,
        artifacts=artifacts,
    )


def _build_shared_snapshot(
    layout: RuntimeLayout,
    target_context: TargetContext,
    generated_at: datetime,
) -> SharedSnapshot:
    return SharedSnapshot(
        schema_version=SCHEMA_VERSION,
        run_id=layout.run_id,
        request_ref=layout.request.ref,
        generated_at=generated_at,
        market_data={},
        financial_data={},
        news_or_sentiment={},
        metadata=SharedSnapshotMetadata(
            target_context=target_context,
            dimension_artifacts=[],
        ),
        data_sources={
            "runtime": {
                "orchestrator": "skeleton",
                "artifact_stage": "shared_snapshot",
            }
        },
        coverage=SharedSnapshotCoverage(
            datasets={"runtime": CoverageStatus.AVAILABLE},
            dimensions={},
        ),
    )


def _build_rule_packet(
    *,
    layout: RuntimeLayout,
    request: Request,
    packet_master_id: str,
) -> RulePacket:
    return RulePacket(
        schema_version=SCHEMA_VERSION,
        master_id=packet_master_id,
        target_handle=request.target.value,
        run_scope_ref=f"run:{layout.run_id}",
        input_refs=RulePacketInputRefs(
            request=layout.request.ref,
            shared_snapshot=layout.shared_snapshot.ref,
            artifacts=[],
        ),
        sub_analyses={},
        key_metrics={},
        uncertainty_flags=["packet_builder_not_yet_integrated"],
        missing_data_flags=[],
    )


def run_collection(
    target: str,
    *,
    root: Path | str = ARTIFACTS_ROOT,
    include_packet: bool = False,
    packet_master_id: str = "default.packet",
) -> dict[str, Any]:
    normalized = normalize_target(target)
    layout = build_runtime_layout(root, run_id=derive_run_id_from_normalized(normalized))
    generated_at = _utcnow()
    stage_order: list[str] = []

    request = _build_request(target, normalized)
    persist_json(layout.request, request)
    stage_order.append("request")

    target_context = _build_target_context(normalized)
    stage_order.append("resolve")

    artifacts = _build_dimension_artifacts()
    stage_order.append("build")

    artifact_index = _build_artifact_index(layout, artifacts, generated_at)
    persist_json(layout.artifact_index, artifact_index)
    stage_order.append("index")

    shared_snapshot = _build_shared_snapshot(layout, target_context, generated_at)
    persist_json(layout.shared_snapshot, shared_snapshot)
    stage_order.append("snapshot")

    packet_ref: str | None = None
    if include_packet:
        packet_location = layout.rule_packet_location(packet_master_id)
        packet = _build_rule_packet(
            layout=layout,
            request=request,
            packet_master_id=packet_master_id,
        )
        persist_json(packet_location, packet)
        packet_ref = packet_location.ref
        stage_order.append("packet")

    return {
        "action": "run",
        "ok": True,
        "run_id": layout.run_id,
        "target_context": target_context.model_dump(mode="json"),
        "request_ref": layout.request.ref,
        "artifact_index_ref": layout.artifact_index.ref,
        "shared_snapshot_ref": layout.shared_snapshot.ref,
        "packet_ref": packet_ref,
        "artifact_count": len(artifacts),
        "artifact_refs": [],
        "stage_order": stage_order,
    }
