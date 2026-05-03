from __future__ import annotations

from importlib import import_module
from typing import Callable

from pydantic import Field, field_validator

from finance_data_collector.dimensions.contracts import (
    DimensionCutoverState,
    DimensionExecutionClassification,
    DimensionOutputKind,
)
from finance_data_collector.models.common import ContractModel, validate_runtime_identifier


class DimensionOwnerBinding(ContractModel):
    module_path: str
    symbol_name: str

    @field_validator("module_path")
    @classmethod
    def validate_module_path(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized or normalized.startswith(".") or normalized.endswith(".") or "/" in normalized or "\\" in normalized:
            raise ValueError("module_path must be a dotted import path")
        return normalized

    @field_validator("symbol_name")
    @classmethod
    def validate_symbol_name(cls, value: str) -> str:
        return validate_runtime_identifier(value, field_name="symbol_name")


class DimensionRegistryEntry(ContractModel):
    dimension: str
    slug: str
    owner_binding: DimensionOwnerBinding
    execution_classification: DimensionExecutionClassification
    canonical_output_kind: DimensionOutputKind
    cutover_state: DimensionCutoverState
    migration_wave: str
    notes: list[str] = Field(default_factory=list)

    @field_validator("dimension")
    @classmethod
    def validate_dimension(cls, value: str) -> str:
        return validate_runtime_identifier(value, field_name="dimension")

    @field_validator("slug", "migration_wave")
    @classmethod
    def validate_non_blank(cls, value: str, info) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError(f"{info.field_name} must not be blank")
        return normalized


DIMENSION_REGISTRY: tuple[DimensionRegistryEntry, ...] = (
    DimensionRegistryEntry(
        dimension="D1",
        slug="quote_snapshot",
        owner_binding=DimensionOwnerBinding(module_path="finance_data_collector.dimensions.d1_quote_snapshot", symbol_name="execute_d1_owner"),
        execution_classification=DimensionExecutionClassification.LIVE,
        canonical_output_kind=DimensionOutputKind.STRUCTURED_JSON,
        cutover_state=DimensionCutoverState.CANONICAL_NEW,
        migration_wave="live_wave",
        notes=[
            "Task 4 cutover: orchestrator now routes D1 fetch/build through the dimension module.",
            "Thin provider helper support remains in runtime.live_fetch behind the dimension-owned entrypoint bridge.",
        ],
    ),
    DimensionRegistryEntry(
        dimension="D2",
        slug="price_window",
        owner_binding=DimensionOwnerBinding(module_path="finance_data_collector.dimensions.d2_price_window", symbol_name="execute_d2_owner"),
        execution_classification=DimensionExecutionClassification.LIVE,
        canonical_output_kind=DimensionOutputKind.STRUCTURED_JSON,
        cutover_state=DimensionCutoverState.CANONICAL_NEW,
        migration_wave="live_wave",
        notes=[
            "Task 5 cutover: orchestrator now routes D2 fetch/build through the dimension module.",
            "Thin price-window helper support remains in runtime.live_fetch behind the dimension-owned entrypoint bridge.",
        ],
    ),
    DimensionRegistryEntry(
        dimension="D3",
        slug="fundamentals",
        owner_binding=DimensionOwnerBinding(module_path="finance_data_collector.dimensions.d3_fundamentals", symbol_name="execute_d3_owner"),
        execution_classification=DimensionExecutionClassification.STUB,
        canonical_output_kind=DimensionOutputKind.STRUCTURED_JSON,
        cutover_state=DimensionCutoverState.LEGACY,
        migration_wave="substrate_only",
    ),
    DimensionRegistryEntry(
        dimension="D4",
        slug="valuation_ratios",
        owner_binding=DimensionOwnerBinding(module_path="finance_data_collector.dimensions.d4_valuation_ratios", symbol_name="execute_d4_owner"),
        execution_classification=DimensionExecutionClassification.STUB,
        canonical_output_kind=DimensionOutputKind.STRUCTURED_JSON,
        cutover_state=DimensionCutoverState.LEGACY,
        migration_wave="substrate_only",
    ),
    DimensionRegistryEntry(
        dimension="D5",
        slug="industry_board_concept",
        owner_binding=DimensionOwnerBinding(module_path="finance_data_collector.dimensions.d5_industry_board_concept", symbol_name="execute_d5_owner"),
        execution_classification=DimensionExecutionClassification.STUB,
        canonical_output_kind=DimensionOutputKind.STRUCTURED_JSON,
        cutover_state=DimensionCutoverState.LEGACY,
        migration_wave="substrate_only",
    ),
    DimensionRegistryEntry(
        dimension="D6",
        slug="fund_flow",
        owner_binding=DimensionOwnerBinding(module_path="finance_data_collector.dimensions.d6_fund_flow", symbol_name="execute_d6_owner"),
        execution_classification=DimensionExecutionClassification.STUB,
        canonical_output_kind=DimensionOutputKind.STRUCTURED_JSON,
        cutover_state=DimensionCutoverState.LEGACY,
        migration_wave="substrate_only",
    ),
    DimensionRegistryEntry(
        dimension="D7",
        slug="market_structure",
        owner_binding=DimensionOwnerBinding(module_path="finance_data_collector.dimensions.d7_market_structure", symbol_name="execute_d7_owner"),
        execution_classification=DimensionExecutionClassification.LIVE,
        canonical_output_kind=DimensionOutputKind.STRUCTURED_JSON,
        cutover_state=DimensionCutoverState.CANONICAL_NEW,
        migration_wave="live_wave",
        notes=[
            "Task 6 cutover: orchestrator now routes D7 fetch/build through the dimension module.",
            "Thin market-structure helper support remains in runtime.live_fetch behind the dimension-owned entrypoint bridge.",
        ],
    ),
    DimensionRegistryEntry(
        dimension="D8",
        slug="market_heat",
        owner_binding=DimensionOwnerBinding(module_path="finance_data_collector.dimensions.d8_market_heat", symbol_name="execute_d8_owner"),
        execution_classification=DimensionExecutionClassification.STUB,
        canonical_output_kind=DimensionOutputKind.STRUCTURED_JSON,
        cutover_state=DimensionCutoverState.LEGACY,
        migration_wave="substrate_only",
    ),
    DimensionRegistryEntry(
        dimension="D9",
        slug="news_digest",
        owner_binding=DimensionOwnerBinding(module_path="finance_data_collector.dimensions.d9_news_digest", symbol_name="execute_d9_owner"),
        execution_classification=DimensionExecutionClassification.STUB,
        canonical_output_kind=DimensionOutputKind.DIGEST_MARKDOWN_SIDECAR,
        cutover_state=DimensionCutoverState.LEGACY,
        migration_wave="substrate_only",
    ),
    DimensionRegistryEntry(
        dimension="D10",
        slug="research_digest",
        owner_binding=DimensionOwnerBinding(module_path="finance_data_collector.dimensions.d10_research_digest", symbol_name="execute_d10_owner"),
        execution_classification=DimensionExecutionClassification.LIVE,
        canonical_output_kind=DimensionOutputKind.DIGEST_MARKDOWN_SIDECAR,
        cutover_state=DimensionCutoverState.CANONICAL_NEW,
        migration_wave="live_wave",
        notes=[
            "Task 7 cutover: orchestrator now routes D10 fetch/build through the dimension module.",
            "Thin research-entry helper support remains in runtime.live_fetch behind the dimension-owned entrypoint bridge.",
        ],
    ),
    DimensionRegistryEntry(
        dimension="D11",
        slug="sentiment_digest",
        owner_binding=DimensionOwnerBinding(module_path="finance_data_collector.dimensions.d11_sentiment_digest", symbol_name="execute_d11_owner"),
        execution_classification=DimensionExecutionClassification.STUB,
        canonical_output_kind=DimensionOutputKind.DIGEST_MARKDOWN_SIDECAR,
        cutover_state=DimensionCutoverState.LEGACY,
        migration_wave="substrate_only",
        notes=["Authority surface reserves the slot even though the dedicated module is not yet present in this worktree."],
    ),
    DimensionRegistryEntry(
        dimension="D12",
        slug="event_rule_metadata",
        owner_binding=DimensionOwnerBinding(module_path="finance_data_collector.dimensions.d12_event_rule_metadata", symbol_name="execute_d12_owner"),
        execution_classification=DimensionExecutionClassification.LIVE,
        canonical_output_kind=DimensionOutputKind.STRUCTURED_JSON,
        cutover_state=DimensionCutoverState.CANONICAL_NEW,
        migration_wave="live_wave",
        notes=["Task 8 moved the D12 runtime entrypoint into the dimension module; runtime.live_fetch keeps only a bounded compatibility shim."],
    ),
    DimensionRegistryEntry(
        dimension="D13",
        slug="commodity_special",
        owner_binding=DimensionOwnerBinding(module_path="finance_data_collector.dimensions.d13_commodity_special", symbol_name="execute_d13_owner"),
        execution_classification=DimensionExecutionClassification.NOT_APPLICABLE,
        canonical_output_kind=DimensionOutputKind.STRUCTURED_JSON,
        cutover_state=DimensionCutoverState.LEGACY,
        migration_wave="substrate_only",
        notes=["Authority surface reserves the dimension-owned slot; current runtime still persists D13 from orchestrator."],
    ),
    DimensionRegistryEntry(
        dimension="D14",
        slug="index_benchmark",
        owner_binding=DimensionOwnerBinding(module_path="finance_data_collector.dimensions.d14_index_benchmark", symbol_name="execute_d14_owner"),
        execution_classification=DimensionExecutionClassification.STUB,
        canonical_output_kind=DimensionOutputKind.STRUCTURED_JSON,
        cutover_state=DimensionCutoverState.LEGACY,
        migration_wave="substrate_only",
    ),
    DimensionRegistryEntry(
        dimension="D15",
        slug="convertible_linkage",
        owner_binding=DimensionOwnerBinding(module_path="finance_data_collector.dimensions.d15_convertible_linkage", symbol_name="execute_d15_owner"),
        execution_classification=DimensionExecutionClassification.STUB,
        canonical_output_kind=DimensionOutputKind.STRUCTURED_JSON,
        cutover_state=DimensionCutoverState.LEGACY,
        migration_wave="substrate_only",
    ),
    DimensionRegistryEntry(
        dimension="D16",
        slug="external_macro_geopolitical_context",
        owner_binding=DimensionOwnerBinding(module_path="finance_data_collector.dimensions.d16_external_context", symbol_name="execute_d16_owner"),
        execution_classification=DimensionExecutionClassification.LIVE,
        canonical_output_kind=DimensionOutputKind.DIGEST_MARKDOWN_SIDECAR,
        cutover_state=DimensionCutoverState.CANONICAL_NEW,
        migration_wave="live_wave",
        notes=["Task 9 moved the D16 runtime entrypoints into the dimension module; runtime.live_fetch keeps only bounded compatibility shims for fetch/enrich."],
    ),
    DimensionRegistryEntry(
        dimension="D17",
        slug="global_regime_factor_board",
        owner_binding=DimensionOwnerBinding(module_path="finance_data_collector.dimensions.d17_global_regime_factor_board", symbol_name="execute_d17_owner"),
        execution_classification=DimensionExecutionClassification.LIVE,
        canonical_output_kind=DimensionOutputKind.STRUCTURED_JSON,
        cutover_state=DimensionCutoverState.CANONICAL_NEW,
        migration_wave="live_wave",
        notes=["Task 10 moved the D17 runtime entrypoints into the dimension module; runtime.live_fetch keeps only bounded compatibility shims for fetch/enrich."],
    ),
)


def registry_dimensions() -> tuple[str, ...]:
    return tuple(entry.dimension for entry in DIMENSION_REGISTRY)


def registry_by_dimension() -> dict[str, DimensionRegistryEntry]:
    return {entry.dimension: entry for entry in DIMENSION_REGISTRY}


def load_owner_binding(binding: DimensionOwnerBinding) -> Callable:
    module = import_module(binding.module_path)
    owner = getattr(module, binding.symbol_name)
    if not callable(owner):
        msg = f"owner binding is not callable: {binding.module_path}:{binding.symbol_name}"
        raise TypeError(msg)
    return owner
