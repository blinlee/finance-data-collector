from __future__ import annotations

import importlib.util
from datetime import datetime

from finance_data_collector.dimensions.base import StructuredDimensionArtifact
from finance_data_collector.enums import CoverageStatus
from finance_data_collector.models.identity import TargetContext
from finance_data_collector.runtime.orchestrator import _build_d13_artifact


def test_d13_has_no_first_class_dimension_module_yet() -> None:
    assert importlib.util.find_spec("finance_data_collector.dimensions.d13_commodity_special") is None


def test_d13_currently_remains_orchestrator_owned_not_applicable_artifact(
    fake_a_share_equity: TargetContext,
    as_of: datetime,
):
    artifact = _build_d13_artifact(fake_a_share_equity, run_id="run_demo_001", as_of=as_of)

    assert isinstance(artifact, StructuredDimensionArtifact)
    assert artifact.metadata.dimension_id == "D13"
    assert artifact.metadata.path == "dimensions/D13_commodity_special.json"
    assert artifact.coverage_status is CoverageStatus.NOT_APPLICABLE
    assert artifact.data == {
        "commodity_snapshot": {},
        "special_contracts": {},
        "linked_signals": {},
    }
    assert artifact.state.missing_reasons == [
        "commodity-special semantics are not part of the current A/H runtime scope in the frozen v2 contract"
    ]
