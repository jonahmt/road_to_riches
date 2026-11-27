"""Structural checks for exported skinned character GLBs."""

import json
import math
import struct
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
MODEL_DIR = ROOT / ".runtime/fortune-street-characters"
CHARACTERS = {
    "ch_mii_01": {
        "clips": {"100", "101", "300_01", "300_02", "400_s", "400_m", "400_e"},
        "bones": 30,
    },
    "ch_nt_ddk": {
        "clips": {
            "idle",
            "run",
            "ch_nt_ddk_stand_02",
            "ch_nt_ddk_dice_s",
            "ch_nt_ddk_dice_m",
            "ch_nt_ddk_dice_e",
            "ch_nt_ddk_goal",
        },
        "bones": 30,
    },
    "ch_nt_ctr": {
        "clips": {
            "idle",
            "run",
            "ch_nt_ctr_stand_02",
            "ch_nt_ctr_dice_s",
            "ch_nt_ctr_dice_m",
            "ch_nt_ctr_dice_e",
            "ch_nt_ctr_goal",
        },
        "bones": 30,
    },
    "ch_nt_dkk": {
        "clips": {
            "idle",
            "run",
            "ch_nt_dkk_stand_02",
            "ch_nt_dkk_dice_s",
            "ch_nt_dkk_dice_m",
            "ch_nt_dkk_dice_e",
            "ch_nt_dkk_goal",
        },
        "bones": 30,
    },
}


COMPONENTS = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}
COMPONENT_FORMATS = {5121: "B", 5123: "H", 5125: "I", 5126: "f"}


def parse_glb(path: Path):
    data = path.read_bytes()
    assert data[:4] == b"glTF"
    version, declared_length = struct.unpack_from("<II", data, 4)
    assert version == 2
    assert declared_length == len(data)
    json_length, json_kind = struct.unpack_from("<II", data, 12)
    assert json_kind == 0x4E4F534A
    document = json.loads(data[20 : 20 + json_length].decode("utf-8").rstrip(" \t\r\n\0"))
    bin_header = 20 + json_length
    bin_length, bin_kind = struct.unpack_from("<II", data, bin_header)
    assert bin_kind == 0x004E4942
    binary = data[bin_header + 8 : bin_header + 8 + bin_length]
    assert document["buffers"][0]["byteLength"] <= len(binary)
    return document, binary


def accessor_values(document, binary, accessor_index):
    accessor = document["accessors"][accessor_index]
    view = document["bufferViews"][accessor["bufferView"]]
    component = COMPONENT_FORMATS[accessor["componentType"]]
    width = COMPONENTS[accessor["type"]]
    size = struct.calcsize("<" + component)
    stride = view.get("byteStride", size * width)
    begin = view.get("byteOffset", 0) + accessor.get("byteOffset", 0)
    end = begin + (accessor["count"] - 1) * stride + size * width
    assert 0 <= begin <= end <= len(binary)
    values = []
    for i in range(accessor["count"]):
        values.extend(struct.unpack_from("<" + component * width, binary, begin + i * stride))
    return values, width


def validate_character(
    path: Path,
    expected_clips: set[str],
    min_bones: int,
    expects_uvs: bool = True,
):
    document, binary = parse_glb(path)
    for key in ("nodes", "meshes", "materials", "animations", "skins"):
        assert all("extras" not in item for item in document.get(key, []))
    nodes = document["nodes"]
    skins = document.get("skins", [])
    assert skins, "expected a skin"
    assert max(len(skin["joints"]) for skin in skins) >= min_bones
    for skin in skins:
        assert all(0 <= joint < len(nodes) for joint in skin["joints"])

    meshes = document.get("meshes", [])
    assert meshes
    textured_images = document.get("images", [])
    for image in textured_images:
        assert "bufferView" in image, "character textures should be embedded in the GLB"
        assert image["bufferView"] < len(document["bufferViews"])
    textures = document.get("textures", [])
    materials = document.get("materials", [])
    for material in materials:
        for value in material.values():
            if isinstance(value, dict) and isinstance(value.get("index"), int):
                assert value["index"] < len(textures)
    for texture in textures:
        assert texture["source"] < len(textured_images)

    skinned_mesh_count = 0
    uv_count = 0
    for node in nodes:
        if "mesh" not in node:
            continue
        if "skin" in node:
            skinned_mesh_count += 1
            joint_count = len(skins[node["skin"]]["joints"])
            assert node["skin"] < len(skins)
        else:
            joint_count = None
        mesh = meshes[node["mesh"]]
        for primitive in mesh["primitives"]:
            attributes = primitive["attributes"]
            assert "POSITION" in attributes
            positions, _ = accessor_values(document, binary, attributes["POSITION"])
            vertex_count = len(positions) // 3
            assert all(math.isfinite(value) for value in positions)
            if "TEXCOORD_0" in attributes:
                uv_count += 1
                uvs, _ = accessor_values(document, binary, attributes["TEXCOORD_0"])
                assert len(uvs) == vertex_count * 2
                assert all(math.isfinite(value) for value in uvs)
            if "indices" in primitive:
                indices, _ = accessor_values(document, binary, primitive["indices"])
                assert indices and max(indices) < vertex_count
                assert len(indices) % 3 == 0
            if "material" in primitive:
                assert primitive["material"] < len(materials)
            if joint_count is not None:
                joints, _ = accessor_values(document, binary, attributes["JOINTS_0"])
                weights, _ = accessor_values(document, binary, attributes["WEIGHTS_0"])
                assert len(joints) == len(weights) == vertex_count * 4
                assert all(0 <= index < joint_count for index in joints)
                for i in range(0, len(weights), 4):
                    assert abs(sum(weights[i : i + 4]) - 1) < 0.025
    assert skinned_mesh_count > 0
    assert (uv_count > 0) is expects_uvs

    animations = document.get("animations", [])
    clip_names = {animation["name"] for animation in animations}
    assert expected_clips <= clip_names
    for animation in animations:
        assert animation["channels"]
        for channel in animation["channels"]:
            assert channel["target"]["node"] < len(nodes)
            assert channel["sampler"] < len(animation["samplers"])
        for sampler in animation["samplers"]:
            assert sampler["input"] < len(document["accessors"])
            assert sampler["output"] < len(document["accessors"])


@pytest.mark.parametrize("model,requirements", CHARACTERS.items())
def test_exported_character_glb_is_skinned_and_animated(model, requirements):
    path = MODEL_DIR / f"{model}.glb"
    if not path.exists():
        pytest.skip("ignored local original game assets have not been exported")
    validate_character(
        path,
        requirements["clips"],
        requirements["bones"],
        requirements.get("uvs", True),
    )


def test_character_cli_pins_upstream_and_accepts_separate_mii_motion_archive():
    source = (ROOT / "tools/export_fortune_street_characters.mjs").read_text()
    assert "66211a5d3a61178f9f3a674474040b08a1b41636" in source
    assert '"--animation-archive"' in source
    assert "decompressLz11(animationData)" in source
