from __future__ import annotations

from finance_data_collector.dimensions.contracts import (
    DimensionCutoverState,
    DimensionExecutionClassification,
    DimensionOutputKind,
    DimensionResultArtifactRef,
    DimensionResultEnvelope,
)
from finance_data_collector.dimensions.registry import DIMENSION_REGISTRY, registry_by_dimension, registry_dimensions
from finance_data_collector.enums import ArtifactFormat, CoverageStatus
from finance_data_collector.models.common import ProviderAttempt, ProviderAttemptOutcome, ProviderAttemptRouteRole


def test_registry_authority_surface_enumerates_all_17_dimensions() -> None:
    assert registry_dimensions() == tuple(f"D{i}" for i in range(1, 18))
    assert len(DIMENSION_REGISTRY) == 17


def test_registry_entries_expose_required_authority_fields() -> None:
    for entry in DIMENSION_REGISTRY:
        assert entry.dimension.startswith("D")
        assert entry.slug
        assert entry.owner_binding.module_path.startswith("finance_data_collector.dimensions.")
        assert entry.owner_binding.symbol_name
        assert isinstance(entry.execution_classification, DimensionExecutionClassification)
        assert isinstance(entry.canonical_output_kind, DimensionOutputKind)
        assert isinstance(entry.cutover_state, DimensionCutoverState)
        assert entry.migration_wave

    by_dimension = registry_by_dimension()
    assert by_dimension["D11"].owner_binding.module_path.endswith("d11_sentiment_digest")
    assert by_dimension["D13"].execution_classification is DimensionExecutionClassification.NOT_APPLICABLE
    assert by_dimension["D1"].cutover_state is DimensionCutoverState.CANONICAL_NEW
    assert by_dimension["D2"].cutover_state is DimensionCutoverState.CANONICAL_NEW
    assert by_dimension["D7"].cutover_state is DimensionCutoverState.CANONICAL_NEW
    assert by_dimension["D10"].cutover_state is DimensionCutoverState.CANONICAL_NEW
    assert by_dimension["D12"].cutover_state is DimensionCutoverState.CANONICAL_NEW
    assert by_dimension["D16"].cutover_state is DimensionCutoverState.CANONICAL_NEW
    assert by_dimension["D17"].cutover_state is DimensionCutoverState.CANONICAL_NEW


def test_dimension_result_envelope_requires_provider_trace_or_declared_absence() -> None:
    envelope = DimensionResultEnvelope(
        dimension="D13",
        status=CoverageStatus.NOT_APPLICABLE,
        output_artifact=DimensionResultArtifactRef(
            artifact_id="D13",
            path="dimensions/D13_commodity_special.json",
            format=ArtifactFormat.JSON,
        ),
        output_schema_version="dimension_result_v1",
        reason_code="not_applicable",
        reason_details=["A-share phase keeps only applicability context for D13."],
        provider_trace_declared_absent=True,
    )

    assert envelope.provider_trace is None
    assert envelope.provider_trace_declared_absent is True


def test_dimension_result_envelope_accepts_provider_trace_when_present() -> None:
    envelope = DimensionResultEnvelope(
        dimension="D1",
        status=CoverageStatus.AVAILABLE,
        output_artifact=DimensionResultArtifactRef(
            artifact_id="D1",
            path="dimensions/D1_quote_snapshot.json",
            format=ArtifactFormat.JSON,
        ),
        output_schema_version="dimension_result_v1",
        provider_trace=[
            ProviderAttempt(
                provider="akshare",
                route_role=ProviderAttemptRouteRole.MAINLINE_PUBLIC,
                attempted=True,
                outcome=ProviderAttemptOutcome.AVAILABLE,
            )
        ],
    )

    assert envelope.provider_trace_declared_absent is False
    assert envelope.provider_trace[0].provider == "akshare"
