"""Synthetic coverage for the static board object exporter."""

from __future__ import annotations

import importlib
import json
import struct
from pathlib import Path

import pytest


@pytest.fixture
def exporter(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "tools"))
    return importlib.import_module("export_fortune_street_models")


def gx_setup(low: int, high: int, vat: int) -> bytes:
    return b"".join(
        struct.pack(">BBI", 8, register, value)
        for register, value in [(0x50, low), (0x60, high), (0x70, vat)]
    )


def test_indexed_geometry_and_strips(exporter):
    # XYZ index16, normal index8, color index8, no color 1, and TEX0 index16.
    assert exporter.gx_index_widths(gx_setup(0x5600, 3, 0x41360C09)) == [2, 1, 1, 0, 2]
    assert exporter.triangulate(0x90, 10, 3) == [10, 12, 11]
    assert exporter.triangulate(0x98, 10, 5) == [10, 12, 11, 12, 13, 11, 12, 14, 13]
    assert exporter.triangulate(0xA0, 10, 4) == [10, 12, 11, 10, 13, 12]


@pytest.mark.parametrize(
    ("low", "high", "vat", "error"),
    [(0x5601, 3, 0x41360C09, "weighted"), (0x5600, 3, 0x41360E09, "binormal")],
)
def test_rejects_unsupported_geometry(exporter, low, high, vat, error):
    with pytest.raises(ValueError, match=error):
        exporter.gx_index_widths(gx_setup(low, high, vat))
    with pytest.raises(ValueError, match="unsupported GX primitive"):
        exporter.triangulate(0x80, 0, 4)


def test_bind_pose_and_normal_transform(exporter):
    matrix = (0, -2, 0, 3, 1, 0, 0, 4, 0, 0, 5, 6)
    assert exporter.transform_xyz(matrix, 1, 2, 3) == (-1, 5, 21)
    inverse_transpose = exporter.normal_transform(matrix)
    assert exporter.transform_xyz(inverse_transpose, 0, 1, 0) == (-0.5, 0, 0)


def test_native_rgb565_is_expanded_to_opaque_rgba(exporter):
    assert exporter.rgb565_to_rgba(b"\xff\xff") == b"\xff\xff\xff\xff"
    assert exporter.rgb565_to_rgba(b"\xf8\x00") == b"\xff\x00\x00\xff"
    assert exporter.rgb565_to_rgba(b"\x08\x41") == b"\x08\x08\x08\xff"


def test_binary_gltf_embeds_texture_native_colors_normals_and_uvs(exporter):
    material = exporter.Material("shadow", "sample", 10497, 10497, 9729, 9729, True)
    mesh = exporter.Mesh(
        "polygon0",
        material,
        [(1, 1, 1, 0, 1, 0, 0, 0), (2, 1, 1, 0, 1, 0, 1, 0), (1, 1, 3, 0, 1, 0, 0, 1)],
        [0, 1, 2],
        [bytes([255, 128, 0, 64]), bytes([255] * 4), bytes([0, 0, 0, 255])],
    )
    payload = b"\x89PNG\r\n\x1a\n"
    glb = exporter.write_glb("example", [mesh], {"sample": payload})
    assert struct.unpack_from("<4sII", glb) == (b"glTF", 2, len(glb))
    json_length, chunk_type = struct.unpack_from("<I4s", glb, 12)
    assert chunk_type == b"JSON"
    index = json.loads(glb[20 : 20 + json_length])
    bin_length, bin_type = struct.unpack_from("<I4s", glb, 20 + json_length)
    binary = glb[28 + json_length :]
    assert bin_type == b"BIN\0" and len(binary) == bin_length
    assert index["materials"][0]["alphaMode"] == "BLEND"
    primitive = index["meshes"][0]["primitives"][0]
    attributes = primitive["attributes"]
    position, normal, uv = (
        index["accessors"][attributes[key]] for key in ("POSITION", "NORMAL", "TEXCOORD_0")
    )
    assert (position["min"], position["max"]) == ([1, 1, 1], [2, 1, 3])
    colors = index["accessors"][attributes["COLOR_0"]]
    assert colors["componentType"] == 5121 and colors["normalized"] and colors["type"] == "VEC4"
    color_offset = index["bufferViews"][colors["bufferView"]]["byteOffset"]
    assert binary[color_offset : color_offset + 12] == b"".join(mesh.colors)
    view = index["bufferViews"][normal["bufferView"]]
    assert struct.unpack_from("<3f", binary, view["byteOffset"] + normal["byteOffset"]) == (0, 1, 0)
    assert struct.unpack_from("<2f", binary, view["byteOffset"] + uv["byteOffset"]) == (0, 0)
    indices = index["accessors"][primitive["indices"]]
    offset = index["bufferViews"][indices["bufferView"]]["byteOffset"]
    assert struct.unpack_from("<3I", binary, offset) == (0, 1, 2)
    image = index["bufferViews"][index["images"][0]["bufferView"]]
    assert binary[image["byteOffset"] : image["byteOffset"] + image["byteLength"]] == payload


def test_untextured_die_geometry_needs_no_gltf_image_or_sampler(exporter):
    assert exporter.gx_index_widths(gx_setup(0x1600, 0, 0x41360C09)) == [2, 1, 0, 0, 0]
    material = exporter.Material("white", None, 0, 0, 0, 0, False)
    vertices = [(x, y, 0, 0, 0, 1, 0, 0) for x, y in ((0, 0), (1, 0), (0, 1))]
    glb = exporter.write_glb(
        "untextured", [exporter.Mesh("face", material, vertices, [0, 1, 2])], {}
    )
    length = struct.unpack_from("<I", glb, 12)[0]
    model = json.loads(glb[20 : 20 + length])
    assert not {"textures", "images", "samplers"}.intersection(model)
    assert "baseColorTexture" not in model["materials"][0]["pbrMetallicRoughness"]


def test_xy_position_stream_is_padded_to_three_components(exporter, monkeypatch):
    archive = bytearray(72)
    struct.pack_into(">5IBBH", archive, 8, 48, 0, 7, 0, 3, 2, 4, 2)
    struct.pack_into(">4h", archive, 48, -4, 12, 2, 0)
    monkeypatch.setattr(exporter.ModelData, "group", lambda self, slot: [("position", 0)])
    data = exporter.ModelData(bytes(archive), 0, len(archive))
    assert data.coordinates(2, 7, 1, 3) == [(-1, 3, 0), (0.5, 0, 0)]
