from __future__ import annotations

from datetime import datetime
import json

import pytest

from finance_data_collector.dimensions.base import DigestSourceBreakdown
from finance_data_collector.dimensions.d10_research_digest import build_d10
from finance_data_collector.enums import CoverageStatus
from finance_data_collector.models.identity import TargetContext


def test_d10_index_target_is_not_applicable(fake_index_target: TargetContext, as_of: datetime, tmp_path):
    digest_path, sidecar = build_d10(
        fake_index_target,
        run_id="run_demo_001",
        output_dir=tmp_path,
        as_of=as_of,
    )

    assert digest_path.name == "D10_research_digest.md"
    assert sidecar.coverage_status is CoverageStatus.NOT_APPLICABLE
    assert sidecar.missing_reasons == ["research/rating digest is not a P1 artifact for this target class"]
    assert sidecar.entries == []

    sidecar_path = tmp_path / sidecar.metadata.path
    assert sidecar_path == tmp_path / "dimensions" / "D10_research_index.json"
    assert sidecar_path.exists()
    sidecar_payload = json.loads(sidecar_path.read_text(encoding="utf-8"))
    assert sidecar_payload["coverage_status"] == CoverageStatus.NOT_APPLICABLE.value


def test_d10_source_gap_keeps_attempted_provider_trace(
    fake_hk_equity: TargetContext,
    as_of: datetime,
    tmp_path,
):
    _, sidecar = build_d10(
        fake_hk_equity,
        run_id="run_demo_001",
        output_dir=tmp_path,
        as_of=as_of,
        entries=[],
        attempted_providers=["wind_public_backup"],
    )

    assert sidecar.coverage_status is CoverageStatus.SOURCE_GAP
    assert [source.provider_id for source in sidecar.sources] == ["wind_public_backup"]

    sidecar_path = tmp_path / sidecar.metadata.path
    sidecar_payload = json.loads(sidecar_path.read_text(encoding="utf-8"))
    assert [source["provider_id"] for source in sidecar_payload["sources"]] == ["wind_public_backup"]


def test_digest_source_breakdown_rejects_negative_counts() -> None:
    with pytest.raises(ValueError, match="non-negative"):
        DigestSourceBreakdown(
            source="jin10_flash",
            type="macro_news",
            item_count=-1,
            effective_item_count=0,
        )

    with pytest.raises(ValueError, match="non-negative"):
        DigestSourceBreakdown(
            source="jin10_flash",
            type="macro_news",
            item_count=0,
            effective_item_count=-1,
        )
