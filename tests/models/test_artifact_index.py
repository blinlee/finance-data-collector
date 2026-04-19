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
    "included_in_shared_snapshot": True,
    "sources": ["akshare"],
    "as_of": "2026-04-19T09:40:00+08:00",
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
    assert artifact.included_in_shared_snapshot is True
    assert artifact.sources == ["akshare"]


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
