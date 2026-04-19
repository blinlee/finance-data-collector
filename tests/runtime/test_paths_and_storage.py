import json
from pathlib import Path

import pytest

from finance_data_collector.runtime.paths import build_runtime_layout, locate_from_ref
from finance_data_collector.runtime.storage import persist_json, persist_markdown


def test_runtime_layout_creates_deterministic_shared_and_run_paths(tmp_path):
    layout = build_runtime_layout(tmp_path, run_id="run_demo_001")

    assert layout.run_id == "run_demo_001"
    assert layout.run_dir == tmp_path / "runs" / "run_demo_001"
    assert layout.registry.ref == "shared/shared_canonical_identity_registry.json"
    assert layout.request.ref == "runs/run_demo_001/request.json"
    assert layout.shared_snapshot.ref == "runs/run_demo_001/shared_snapshot.json"
    assert layout.dimensions_dir.exists()
    assert layout.rule_packets_dir.exists()

    second_layout = build_runtime_layout(tmp_path, run_id="run_demo_001")
    assert second_layout.run_dir == layout.run_dir


@pytest.mark.parametrize(
    "bad_run_id",
    ["", ".", "..", "../../escape", "/tmp/escape", "nested/run", "bad*run"],
)
def test_runtime_layout_rejects_path_like_run_ids_before_creating_directories(tmp_path, bad_run_id):
    with pytest.raises(ValueError):
        build_runtime_layout(tmp_path, run_id=bad_run_id)

    assert not (tmp_path / "shared").exists()
    assert not (tmp_path / "runs").exists()


def test_runtime_layout_returns_explicit_locations_for_dimension_and_packet_artifacts(tmp_path):
    layout = build_runtime_layout(tmp_path, run_id="run_demo_002")

    dimension = layout.dimension_location("D1.quote_snapshot", "json")
    packet = layout.rule_packet_location("master.alpha")

    assert dimension.artifact_id == "D1.quote_snapshot"
    assert dimension.ref == "runs/run_demo_002/dimensions/D1.quote_snapshot.json"
    assert packet.ref == "runs/run_demo_002/rule_packets/master.alpha.json"


@pytest.mark.parametrize(
    "artifact_id,format_name",
    [
        ("../../escape", "json"),
        ("nested/artifact", "json"),
        ("D1.quote_snapshot", "../../json"),
    ],
)
def test_runtime_layout_rejects_path_like_dimension_identifiers(tmp_path, artifact_id, format_name):
    layout = build_runtime_layout(tmp_path, run_id="run_demo_002")

    with pytest.raises(ValueError):
        layout.dimension_location(artifact_id, format_name)


@pytest.mark.parametrize("master_id", ["../master", "nested/master", "bad*master"])
def test_runtime_layout_rejects_path_like_rule_packet_identifiers(tmp_path, master_id):
    layout = build_runtime_layout(tmp_path, run_id="run_demo_002")

    with pytest.raises(ValueError):
        layout.rule_packet_location(master_id)


@pytest.mark.parametrize(
    "bad_ref",
    [
        "",
        ".",
        "./foo",
        "/etc/passwd",
        "../secret.txt",
        "runs/*/request.json",
        "runs/run_demo_003",
        "runs/run_demo_003/",
    ],
)
def test_locate_from_ref_rejects_workspace_escaping_or_non_explicit_refs(tmp_path, bad_ref):
    with pytest.raises(ValueError):
        locate_from_ref(tmp_path, bad_ref)


def test_storage_helpers_persist_json_and_markdown_with_locations(tmp_path):
    layout = build_runtime_layout(tmp_path, run_id="run_demo_003")
    dimension = layout.dimension_location("D9.news_digest", "json")
    digest = layout.dimension_location("D9.news_digest", "md")

    persisted_json = persist_json(dimension, {"headline_count": 3})
    persisted_md = persist_markdown(digest, "# Digest\n\nReady")

    assert json.loads(persisted_json.path.read_text(encoding="utf-8")) == {"headline_count": 3}
    assert persisted_md.path.read_text(encoding="utf-8") == "# Digest\n\nReady\n"
    assert persisted_json.ref == dimension.ref
    assert persisted_md.ref == digest.ref


def test_persist_json_uses_atomic_replace(tmp_path, monkeypatch):
    layout = build_runtime_layout(tmp_path, run_id="run_demo_004")
    dimension = layout.dimension_location("D9.news_digest", "json")
    persist_json(dimension, {"headline_count": 1})

    replace_calls: list[tuple[str, str]] = []
    original_replace = Path.replace

    def tracking_replace(self: Path, target: Path):
        replace_calls.append((self.as_posix(), Path(target).as_posix()))
        return original_replace(self, target)

    monkeypatch.setattr(Path, "replace", tracking_replace)

    persist_json(dimension, {"headline_count": 3})

    assert replace_calls, "persist_json should replace the destination atomically"
    assert replace_calls[-1][1] == dimension.path.as_posix()
    assert json.loads(dimension.path.read_text(encoding="utf-8")) == {"headline_count": 3}
