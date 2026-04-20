import json

import pytest

from finance_data_collector.dimensions.base import DigestDimensionSidecar, StructuredDimensionArtifact
from finance_data_collector.runtime.orchestrator import locate_artifact, run_collection


@pytest.mark.parametrize(
    ("target", "artifact_id", "model_type"),
    [
        ("CSI300", "D4", StructuredDimensionArtifact),
        ("600519", "D10", DigestDimensionSidecar),
        ("600519", "D13", StructuredDimensionArtifact),
    ],
)
def test_persisted_dimension_artifacts_remain_valid_against_declared_contracts(
    tmp_path,
    target: str,
    artifact_id: str,
    model_type,
):
    result = run_collection(target, root=tmp_path)
    location = locate_artifact(tmp_path, result["run_id"], artifact_id)
    payload = json.loads((tmp_path / location["ref"]).read_text(encoding="utf-8"))

    artifact = model_type.model_validate(payload)

    assert artifact.metadata.dimension_id == artifact_id
    assert artifact.runtime_mode is not None
    assert artifact.runtime_state is not None
    if artifact_id == "D13":
        assert artifact.coverage_status.value == "not_applicable"
        assert artifact.runtime_state == "not_applicable"
