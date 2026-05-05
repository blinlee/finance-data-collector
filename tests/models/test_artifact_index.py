import pytest
from pydantic import ValidationError

from finance_data_collector.enums import CoverageStatus
from finance_data_collector.models.artifact_index import ArtifactIndex


BASE_ARTIFACT = {
    "artifact_id": "D1.quote_snapshot",
    "dimension_id": "D1",
    "title": "Quote Snapshot",
    "format": "json",
    "path": "dimensions/D1_quote_snapshot.json",
    "execution_role": "shared_view_source",
    "coverage_status": "available",
    "runtime_mode": "real_fetch",
    "included_in_shared_snapshot": True,
    "sources": ["akshare"],
    "as_of": "2026-04-19T09:40:00+08:00",
}

BASE_DIMENSION = {
    "artifact_id": "D1.quote_snapshot",
    "dimension_id": "D1",
    "title": "Quote Snapshot",
    "delivery_class": "must_implement",
    "applicability_code": "A",
    "runtime_state": "not_attempted_yet",
    "runtime_mode": "representative_fixture",
    "coverage_status": "not_attempted_yet",
    "format": "json",
    "path": "dimensions/D1_quote_snapshot.json",
    "source_providers": [],
    "fixture_source_providers": ["akshare"],
    "attempted_providers": [],
    "provider_attempts": [
        {
            "provider": "representative_fixture",
            "route_role": "demo_fixture",
            "attempted": False,
            "outcome": "demo_fixture",
            "detail": "demo fixture retained",
        }
    ],
    "missing_reasons": [],
    "uncertainty_flags": [],
    "message": "not_attempted_yet: mainline provider route has not been attempted yet",
    "included_in_shared_snapshot": True,
}


def test_artifact_index_requires_coverage_status_per_artifact():
    artifact = dict(BASE_ARTIFACT)
    artifact.pop("coverage_status")

    with pytest.raises(ValidationError):
        ArtifactIndex.model_validate(
            {
                "schema_version": "2026-04-19.shared-runtime-v1",
                "run_id": "run_001",
                "generated_at": "2026-04-19T09:41:00+08:00",
                "request_ref": "request.json",
                "shared_snapshot_ref": "shared_snapshot.json",
                "artifacts": [artifact],
            }
        )


@pytest.mark.parametrize(
    "bad_path",
    [
        "/tmp/escape.json",
        "../escape.json",
        "dimensions/*",
        "dimensions/",
    ],
)
def test_artifact_index_rejects_non_explicit_workspace_relative_paths(bad_path: str):
    artifact = dict(BASE_ARTIFACT)
    artifact["path"] = bad_path

    with pytest.raises(ValidationError):
        ArtifactIndex.model_validate(
            {
                "schema_version": "2026-04-19.shared-runtime-v1",
                "run_id": "run_001",
                "generated_at": "2026-04-19T09:41:00+08:00",
                "request_ref": "request.json",
                "shared_snapshot_ref": "shared_snapshot.json",
                "artifacts": [artifact],
            }
        )


def test_artifact_index_preserves_coverage_source_and_inclusion_semantics():
    index = ArtifactIndex.model_validate(
        {
            "schema_version": "2026-04-19.shared-runtime-v1",
            "run_id": "run_001",
            "generated_at": "2026-04-19T09:41:00+08:00",
            "request_ref": "request.json",
            "shared_snapshot_ref": "shared_snapshot.json",
            "artifacts": [BASE_ARTIFACT],
        }
    )

    artifact = index.artifacts[0]
    assert artifact.coverage_status is CoverageStatus.AVAILABLE
    assert artifact.runtime_mode.value == "real_fetch"
    assert artifact.included_in_shared_snapshot is True
    assert artifact.sources == ["akshare"]


def test_artifact_index_allows_missing_shared_snapshot_for_selected_dimension_runs():
    index = ArtifactIndex.model_validate(
        {
            "schema_version": "2026-04-19.shared-runtime-v1",
            "run_id": "run_001",
            "generated_at": "2026-04-19T09:41:00+08:00",
            "request_ref": "request.json",
            "shared_snapshot_ref": None,
            "artifacts": [{**BASE_ARTIFACT, "included_in_shared_snapshot": False}],
            "dimensions": {"D1": {**BASE_DIMENSION, "included_in_shared_snapshot": False}},
        }
    )

    assert index.shared_snapshot_ref is None
    assert index.artifacts[0].included_in_shared_snapshot is False
    assert index.dimensions["D1"].included_in_shared_snapshot is False


@pytest.mark.parametrize("surfaced_status", ["not_attempted_yet", "gated_before_enablement"])
def test_artifact_index_accepts_runtime_truth_coverage_states(surfaced_status: str):
    artifact = dict(BASE_ARTIFACT)
    artifact["coverage_status"] = surfaced_status

    index = ArtifactIndex.model_validate(
        {
            "schema_version": "2026-04-19.shared-runtime-v1",
            "run_id": "run_001",
            "generated_at": "2026-04-19T09:41:00+08:00",
            "request_ref": "request.json",
            "shared_snapshot_ref": "shared_snapshot.json",
            "artifacts": [artifact],
        }
    )

    assert index.artifacts[0].coverage_status == surfaced_status


@pytest.mark.parametrize(
    ("dimension_patch", "expected_runtime_mode"),
    [
        ({"runtime_state": "source_gap", "fixture_source_providers": [], "provider_attempts": []}, "real_fetch"),
        ({"runtime_state": "not_attempted_yet"}, "representative_fixture"),
        (
            {
                "runtime_state": "deferred_runtime",
                "path": None,
                "planned_path": "dimensions/D1_quote_snapshot.json",
                "fixture_source_providers": [],
                "provider_attempts": [],
            },
            "deferred_runtime",
        ),
    ],
)
def test_artifact_index_backfills_runtime_mode_for_legacy_dimension_entries(dimension_patch, expected_runtime_mode):
    dimension = dict(BASE_DIMENSION)
    dimension.pop("runtime_mode")
    dimension.update(dimension_patch)

    index = ArtifactIndex.model_validate(
        {
            "schema_version": "2026-04-19.shared-runtime-v1",
            "run_id": "run_001",
            "generated_at": "2026-04-19T09:41:00+08:00",
            "request_ref": "request.json",
            "shared_snapshot_ref": "shared_snapshot.json",
            "artifacts": [BASE_ARTIFACT],
            "dimensions": {"D1": dimension},
        }
    )

    assert index.dimensions["D1"].runtime_mode.value == expected_runtime_mode


def test_artifact_index_resolves_dimensions_by_dimension_id_or_artifact_id():
    deferred_dimension = {
        "artifact_id": "D13.commodity_special",
        "dimension_id": "D13",
        "title": "Commodity Special",
        "delivery_class": "deferred_runtime",
        "applicability_code": "D",
        "runtime_state": "deferred_runtime",
        "runtime_mode": "deferred_runtime",
        "coverage_status": None,
        "format": "json",
        "path": None,
        "planned_path": "dimensions/D13_commodity_special.json",
        "source_providers": [],
        "fixture_source_providers": [],
        "attempted_providers": [],
        "provider_attempts": [],
        "missing_reasons": ["runtime builder intentionally deferred in P1"],
        "uncertainty_flags": [],
        "message": "deferred_runtime: the D13 commodity-special contract slot remains visible",
        "included_in_shared_snapshot": False,
    }

    index = ArtifactIndex.model_validate(
        {
            "schema_version": "2026-04-19.shared-runtime-v1",
            "run_id": "run_001",
            "generated_at": "2026-04-19T09:41:00+08:00",
            "request_ref": "request.json",
            "shared_snapshot_ref": "shared_snapshot.json",
            "artifacts": [BASE_ARTIFACT],
            "dimensions": {"D1": BASE_DIMENSION, "D13": deferred_dimension},
        }
    )

    assert index.resolve_dimension("D1").artifact_id == "D1.quote_snapshot"
    assert index.resolve_dimension("D1.quote_snapshot").dimension_id == "D1"
    assert index.resolve_dimension("D13").planned_path == "dimensions/D13_commodity_special.json"


def test_artifact_index_rejects_non_deferred_dimensions_with_planned_path():
    ambiguous_dimension = dict(BASE_DIMENSION)
    ambiguous_dimension["planned_path"] = "dimensions/D1_quote_snapshot.future.json"

    with pytest.raises(ValidationError, match=r"planned_path"):
        ArtifactIndex.model_validate(
            {
                "schema_version": "2026-04-19.shared-runtime-v1",
                "run_id": "run_001",
                "generated_at": "2026-04-19T09:41:00+08:00",
                "request_ref": "request.json",
                "shared_snapshot_ref": "shared_snapshot.json",
                "artifacts": [BASE_ARTIFACT],
                "dimensions": {"D1": ambiguous_dimension},
            }
        )


def test_artifact_index_rejects_mismatched_dimension_keys():
    with pytest.raises(ValidationError):
        ArtifactIndex.model_validate(
            {
                "schema_version": "2026-04-19.shared-runtime-v1",
                "run_id": "run_001",
                "generated_at": "2026-04-19T09:41:00+08:00",
                "request_ref": "request.json",
                "shared_snapshot_ref": "shared_snapshot.json",
                "artifacts": [BASE_ARTIFACT],
                "dimensions": {"D2": BASE_DIMENSION},
            }
        )
