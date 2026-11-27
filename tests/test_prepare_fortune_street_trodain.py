"""Keep generated bundles intact until the preparation transaction succeeds."""

import importlib
from pathlib import Path

import pytest


@pytest.fixture
def preparation(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "tools"))
    module = importlib.import_module("prepare_fortune_street_trodain")
    monkeypatch.setattr(module, "BUNDLES", ("board", "ui"))
    return module


def test_publication_restores_all_previous_bundles(preparation, tmp_path, monkeypatch):
    output = tmp_path / "runtime"
    staging = output / "new"
    for parent, data in ((output, b"previous"), (staging, b"rebuilt")):
        for name in preparation.BUNDLES:
            bundle = parent / name
            bundle.mkdir(parents=True)
            (bundle / "asset").write_bytes(data)

    rename = Path.rename

    def fail_one_replacement(source, destination):
        if source == staging / "ui" and destination == output / "ui":
            raise OSError("injected publish failure")
        return rename(source, destination)

    monkeypatch.setattr(Path, "rename", fail_one_replacement)
    with pytest.raises(OSError, match="injected publish failure"):
        preparation.publish_bundles(staging, output)
    for name in preparation.BUNDLES:
        assert (output / name / "asset").read_bytes() == b"previous"
        assert (staging / name / "asset").read_bytes() == b"rebuilt"


def test_build_failure_keeps_existing_output_and_portrait(preparation, tmp_path, monkeypatch):
    dump = tmp_path / "dump"
    output = tmp_path / "runtime"
    portrait = output / "fortune-street-ui-native/portraits/guest-b.png"
    portrait.parent.mkdir(parents=True)
    portrait.write_bytes(b"original capture")
    monkeypatch.setattr(preparation, "read_game_camera", lambda _: {})
    monkeypatch.setattr(preparation, "check_dependencies", lambda _: None)

    def fail_build(_dump, staging, _node, source_portrait):
        assert source_portrait == portrait
        (staging / "board").mkdir()
        raise ValueError("injected exporter failure")

    monkeypatch.setattr(preparation, "build_bundles", fail_build)
    with pytest.raises(ValueError, match="injected exporter failure"):
        preparation.prepare(dump, output, Path("node"), None)
    assert portrait.read_bytes() == b"original capture"
    assert not list(output.glob(".prepare-trodain-*"))


def test_successful_publish_keeps_provenance_paths_valid(preparation, tmp_path):
    import json

    output = tmp_path / "runtime"
    staging = output / ".prepare-trodain-example"
    for name in preparation.BUNDLES:
        (staging / name).mkdir(parents=True)
    manifest = staging / "board/manifest.json"
    source = staging / "ui/texture.png"
    source.write_bytes(b"texture")
    manifest.write_text(json.dumps({"source": str(source)}), encoding="utf-8")

    preparation.publish_bundles(staging, output)

    exported = json.loads((output / "board/manifest.json").read_text(encoding="utf-8"))
    assert Path(exported["source"]).read_bytes() == b"texture"
