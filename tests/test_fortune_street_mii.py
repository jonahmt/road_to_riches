"""Checks for packed RFL profiles, geometry scaling, and GX textures."""

import importlib
import struct
from pathlib import Path

import pytest


@pytest.fixture
def rfl(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "tools"))
    return importlib.import_module("fortune_street_mii")


def test_profile_decodes_indices_and_rejects_glasses(rfl):
    data = bytearray(74)
    struct.pack_into(
        ">11H",
        data,
        32,
        3 << 13,
        (12 << 9) | (5 << 6) | 32,
        10 << 11,
        3 << 13,
        17 << 10,
        4 << 9,
        (3 << 12) | (11 << 3),
        5 << 11,
        0,
        0,
        0,
    )
    profile = rfl.read_profile(data)
    assert (profile.skin_shape, profile.hair_shape, profile.hair_color, profile.flip_hair) == (
        3,
        12,
        5,
        True,
    )
    assert (profile.nose.kind, profile.nose.y, profile.eyes.kind, profile.eyes.scale) == (
        3,
        11,
        17,
        4,
    )
    data[48] = 0x10
    with pytest.raises(ValueError, match="glasses"):
        rfl.read_profile(data)


def test_original_shape_scaling_and_triangle_winding(rfl):
    record = b"nose" + struct.pack(
        ">H9hH3h9B", 3, 0, 0, 0, 0, 256, 0, 256, 0, 0, 1, 0, 0, 16384, 1, 3, 0x90, 0, 0, 1, 0, 2, 0
    )
    mesh = rfl.shape(record, b"nose", (0, 3, 0), scale=2)
    assert [v[:3] for v in mesh.vertices] == [(0, 3, 0), (0, 5, 0), (2, 3, 0)]
    assert mesh.indices == [0, 2, 1]
    reflected = rfl.shape(record, b"nose", flip=True)
    assert reflected.vertices[-1][:3] == (-1, 0, 0)
    assert reflected.indices == [0, 1, 2]


def test_gx_i4_reads_both_nibbles(rfl):
    record = bytearray(64)
    struct.pack_into(">BBHH", record, 0, 0, 0, 2, 1)
    struct.pack_into(">I", record, 28, 32)
    record[32] = 0x3D
    assert rfl.texture(record) == (2, 1, [(51,) * 4, (221,) * 4])
