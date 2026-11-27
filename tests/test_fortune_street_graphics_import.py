"""Synthetic formats for the local graphics importer."""

from __future__ import annotations

import hashlib
import importlib.util
import json
import struct
import subprocess
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "tools/import_fortune_street_graphics.py"
SPEC = importlib.util.spec_from_file_location("import_fortune_street_graphics", SCRIPT)
assert SPEC is not None and SPEC.loader is not None
importer = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(importer)


def lz11_literals(data: bytes) -> bytes:
    tokens = b"".join(b"\0" + data[offset : offset + 8] for offset in range(0, len(data), 8))
    return b"\x11" + len(data).to_bytes(3, "little") + tokens


def sample_brres() -> bytes:
    # Two dictionaries follow the root header. Their relative pointers reference
    # the section and the length-prefixed names at the end of the archive.
    root = b"root" + struct.pack(">I", 88)
    for name_offset in (92, 61):
        root += struct.pack(">II", 40, 1) + bytes(16)
        root += struct.pack(">HHHHii", 0, 0, 0, 0, name_offset, 40)
    section = b"MDL0" + struct.pack(">I", 8)
    names = struct.pack(">I", 4) + b"mesh\0" + struct.pack(">I", 5) + b"model\0"
    payload = root + section + names
    return b"bres\xfe\xff\0\0" + struct.pack(">IHH", len(payload) + 16, 16, 2) + payload


@pytest.mark.parametrize(
    ("token", "length", "extended"),
    [(b"\x20\x00", 3, False), (b"\x00\x00\x00", 17, False), (b"\x10\x00\x00\x00", 273, True)],
)
def test_lz11_overlapping_back_references(token, length, extended):
    size = (length + 1).to_bytes(4, "little")
    header = bytes(3) + size if extended else size[:3]
    assert importer.decompress_lz11(b"\x11" + header + b"\x40a" + token) == b"a" * (length + 1)


def test_indexes_published_archive(tmp_path):
    archive = sample_brres()
    source = tmp_path / "dump/files"
    source.mkdir(parents=True)
    (source / "example.cmpres").write_bytes(lz11_literals(archive))
    output = tmp_path / "output"
    result = importer.import_graphics(source.parent, output, ["example.cmpres"])

    assert (output / "example.brres").read_bytes() == archive
    assert result == json.loads((output / "index.json").read_text())
    assert result["assets"][0] == {
        "source": "example.cmpres",
        "path": "example.brres",
        "format": "brres",
        "size": len(archive),
        "sha256": hashlib.sha256(archive).hexdigest(),
        "group_count": 1,
        "groups": [
            {
                "name": "mesh",
                "count": 1,
                "entries": [{"name": "model", "type": "MDL0", "offset": 104, "size": 8}],
            }
        ],
    }


def test_failed_asset_does_not_publish_previous_assets(tmp_path):
    source = tmp_path / "dump/files"
    source.mkdir(parents=True)
    (source / "valid.scene").write_bytes(b"Root:\n")
    (source / "truncated.cmpres").write_bytes(b"\x11\x01\x00\x00")
    output = tmp_path / "output"

    with pytest.raises(ValueError, match=r"truncated\.cmpres: truncated LZ11 payload"):
        importer.import_graphics(source.parent, output, ["valid.scene", "truncated.cmpres"])

    assert not output.exists()
    assert not list(tmp_path.glob(".fortune-street-*"))


def test_disallows_imports_into_source_or_unignored_checkout(tmp_path):
    checkout = tmp_path / "checkout"
    checkout.mkdir()
    subprocess.run(["git", "init", "-q", str(checkout)], check=True)
    (checkout / ".gitignore").write_text(".runtime/\n/custom/\n")
    source = tmp_path / "dump/files"
    source.mkdir(parents=True)
    (source / "example.scene").write_bytes(b"Root:\n")

    with pytest.raises(ValueError, match="overlaps the source directory"):
        importer.import_graphics(source.parent, source / "output", ["example.scene"])
    with pytest.raises(ValueError, match="must be Git-ignored"):
        importer.import_graphics(source.parent, checkout / "output", ["example.scene"])

    importer.import_graphics(source.parent, checkout / ".runtime/output", ["example.scene"])
    assert (checkout / ".runtime/output/example.scene").is_file()

    importer.import_graphics(source.parent, checkout / "custom", ["example.scene"])
    assert (checkout / "custom/example.scene").is_file()


def test_game_camera_only_reads_the_identified_executable(tmp_path, monkeypatch):
    path = tmp_path / "sys/main.dol"
    path.parent.mkdir()
    payload = bytearray(importer.US_DOL_SIZE)
    for row, values in ((1, [82, 58, -0.4, 0.85]), (5, [67, 36, 10.5, 0.97])):
        struct.pack_into(">4f", payload, 0x44F5E8 + row * 16, *values)
    for offset, value in ((0x4AB7D4, 35), (0x4AB7A8, 10), (0x4AB7D8, 3500)):
        struct.pack_into(">f", payload, offset, value)
    path.write_bytes(payload)
    assert importer.read_game_camera(tmp_path) is None
    monkeypatch.setattr(importer, "US_DOL_SHA256", hashlib.sha256(payload).hexdigest())
    camera = importer.read_game_camera(tmp_path)
    assert camera["projection"] == {"vertical_fov_degrees": 35, "near": 10, "far": 3500}
    assert camera["modes"]["avatar"]["image_up_offset"] == pytest.approx(-0.4)
    assert camera["modes"]["dice"] == pytest.approx(
        {
            "mode_id": 5,
            "eye_distance": 67,
            "elevation_degrees": 36,
            "image_up_offset": 10.5,
            "retention_per_30hz_frame": 0.97,
        }
    )
