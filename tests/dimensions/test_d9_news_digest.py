from __future__ import annotations

from datetime import datetime
import json

from finance_data_collector.dimensions.d9_news_digest import build_d9
from finance_data_collector.enums import CoverageStatus
from finance_data_collector.models.identity import TargetContext
from finance_data_collector.providers.jin10 import clean_jin10_text


def test_d9_outputs_digest_markdown_and_sidecar_with_evidence_refs(
    fake_a_share_equity: TargetContext,
    as_of: datetime,
    tmp_path,
):
    digest_path, sidecar = build_d9(
        fake_a_share_equity,
        run_id="run_demo_001",
        output_dir=tmp_path,
        as_of=as_of,
        entries=[
            {
                "event_id": "evt-001",
                "date": "2026-04-19",
                "event_type": "announcement",
                "title": "Moutai guides stable channel inventory",
                "source": "Exchange filing",
                "summary": "Management reiterated channel discipline and stable wholesale pricing.",
                "raw_body": "Full raw filing body should not be dumped into the digest output.",
                "evidence_refs": ["evidence/filings/moutai_q1.pdf"],
                "derived_metrics": {"importance": 0.82},
            },
            {
                "event_id": "evt-002",
                "date": "2026-04-19",
                "event_type": "announcement",
                "title": "Moutai guides stable channel inventory",
                "source": "Company call",
                "summary": "A second retained item intentionally reuses the same title to verify unique anchors.",
                "evidence_refs": ["evidence/calls/moutai_channel_check.txt"],
            },
        ],
    )

    assert digest_path.name == "D9_news_events.md"
    assert digest_path.suffix == ".md"
    assert sidecar.metadata.dimension_id == "D9"
    assert sidecar.metadata.digest_ref == "dimensions/D9_news_events.md"
    assert sidecar.coverage_status is CoverageStatus.AVAILABLE
    assert sidecar.entries[0].entry_id == "evt-001"
    assert sidecar.entries[0].evidence_refs == ["evidence/filings/moutai_q1.pdf"]
    assert sidecar.entries[0].md_anchor.startswith("#")
    assert len({entry.md_anchor for entry in sidecar.entries}) == 2

    sidecar_path = tmp_path / sidecar.metadata.path
    assert sidecar_path == tmp_path / "dimensions" / "D9_news_events_index.json"
    assert sidecar_path.exists()
    sidecar_payload = json.loads(sidecar_path.read_text(encoding="utf-8"))
    assert sidecar_payload["metadata"]["ref"] == sidecar.metadata.ref
    assert [entry["md_anchor"] for entry in sidecar_payload["entries"]] == [
        entry.md_anchor for entry in sidecar.entries
    ]

    digest_text = digest_path.read_text(encoding="utf-8")
    assert "Moutai guides stable channel inventory" in digest_text
    assert "Full raw filing body should not be dumped" not in digest_text
    for entry in sidecar.entries:
        assert f'<a id="{entry.md_anchor.lstrip("#")}"></a>' in digest_text


def test_clean_jin10_text_keeps_legitimate_representative_news_titles() -> None:
    headline = "U.S. Representative proposes tariff bill"
    assert clean_jin10_text(headline) == headline


def test_clean_jin10_text_rejects_explicit_representative_placeholder_scaffold() -> None:
    assert clean_jin10_text("Representative filing headline") is None
