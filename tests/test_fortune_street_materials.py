"""Synthetic fixtures for the standalone GX material decoder."""

from __future__ import annotations

import struct

import pytest

from tools.fortune_street_materials import (
    ImportFormatError,
    RegisterState,
    _konst_selector,
    decode_color_channel,
    decode_scene_lighting,
    decode_tev_stage,
    tex_srt_matrix,
)


def bp(address: int, value: int) -> bytes:
    return b"\x61" + struct.pack(">I", address << 24 | (value & 0xFFFFFF))


def test_bp_mask_applies_once_and_xf_arrays_decode() -> None:
    state = RegisterState()
    commands = bp(0xFE, 0xFF) + bp(0x40, 0x123456) + bp(0x41, 0xABCDEF)
    commands += b"\x10" + struct.pack(">HHII", 1, 0x1040, 0x12345678, 0x9ABCDEF0)
    state.replay(commands)
    assert state.bp[0x40] == 0x56
    assert state.bp[0x41] == 0xABCDEF
    assert state.xf[0x1040] == 0x12345678
    assert state.xf[0x1041] == 0x9ABCDEF0


def test_tev_stage_decodes_abcd_order_and_konst_selectors() -> None:
    state = RegisterState()
    order = 2 | (3 << 3) | (1 << 6) | (4 << 7)
    color = 15 | (3 << 4) | (2 << 8) | (8 << 12) | (1 << 16) | (1 << 19) | (2 << 20) | (3 << 22)
    alpha = 7 << 4 | 6 << 7 | 5 << 10 | 4 << 13
    ksel = (0x0F << 4) | (0x1C << 9)
    state.bp.update({0x28: order, 0xC0: color, 0xC1: alpha, 0xF6: ksel})
    stage = decode_tev_stage(state, 0)
    assert stage["color"]["inputs"] == [8, 2, 3, 15]
    assert stage["color"]["inputNames"] == ["TEXC", "C0", "A0", "ZERO"]
    assert stage["color"]["opName"] == "ADD"
    assert stage["color"]["bias"] == 1
    assert stage["color"]["scale"] == 2
    assert stage["color"]["outputReg"] == 3
    assert stage["alpha"]["inputs"] == [4, 5, 6, 7]
    assert stage["konstColorSel"] == 15
    assert stage["konstAlphaSel"] == 28
    assert stage["konstAlpha"] == {"kind": "register", "register": "K0", "component": "A"}
    assert (stage["texMap"], stage["texCoordId"], stage["channelId"]) == (2, 3, 4)
    assert stage["textureEnabled"] is True


def test_compare_tev_and_fractional_konst_selectors() -> None:
    state = RegisterState()
    state.bp[0xC0] = 15 | (15 << 4) | (15 << 8) | (15 << 12) | (3 << 16) | (1 << 18) | (1 << 20)
    stage = decode_tev_stage(state, 0)
    assert stage["color"]["op"] == 11
    assert stage["color"]["opName"] == "COMP_GR16_EQ"
    assert _konst_selector(7) == {"kind": "fraction", "value": 0.125}
    assert _konst_selector(31, True) == {"kind": "register", "register": "K3", "component": "A"}


def test_srt_modes_return_row_major_affine_matrices() -> None:
    assert tex_srt_matrix(-1, 1, 1, 0, 0, 0) == [[1, 0, 0], [0, 1, 0], [0, 0, 1]]
    assert tex_srt_matrix(0, 1, 1, 0, 0, 0) == [[1, 0, 0], [0, 1, 0], [0, 0, 1]]
    with pytest.raises(ImportFormatError):
        tex_srt_matrix(3, 1, 1, 0, 0, 0)


def test_lighting_channel_flags_decode_vertex_and_register_sources() -> None:
    flags = (1 << 0) | (1 << 2) | (1 << 4)
    control = (
        1 | (1 << 1) | (0b1010 << 2) | (1 << 6) | (2 << 7) | (1 << 9) | (1 << 10) | (0b0101 << 11)
    )
    color = decode_color_channel(control, flags, [0.1, 0.2, 0.3, 1], [0.4, 0.5, 0.6, 1], "color")
    assert color["enable"] is True
    assert color["matColorSourceName"] == "VERTEX"
    assert color["ambColorSourceName"] == "VERTEX"
    assert color["lightingEnabled"] is True
    assert color["litMask"] == 0x5A
    assert color["diffuseFunctionName"] == "CLAMP"
    assert color["attenuationFunction"] == "SPOT"


def test_scene_lights_and_ambient_from_synthetic_fixture() -> None:
    scene = """Root:
  LightSetting:
    __Type: LightSetting
    Light:
      __Type: Light2
      LightNum: 2
      Enable: 1
      IsSpecular: 1
      Color:
        __Type: Color
        R: 128
        G: 64
        B: 255
      Dir:
        __Type: Vector
        X: 0.5
        Y: -0.25
        Z: 0.75
    AmbLight:
      __Type: AmbLight2
      LightNum: 0
      Color:
        __Type: Color
        R: 32
        G: 64
        B: 96
  TLItemRoot:
"""
    result = decode_scene_lighting(scene, "scene/test.scene")
    assert result["sourceFile"] == "scene/test.scene"
    assert result["binding"] == "preview_environment_unverified_for_model_archive"
    assert result["cameraLook"] is None
    assert result["lights"] == [
        {
            "id": 2,
            "name": "light2",
            "type": "directional",
            "enabled": True,
            "isSpecular": True,
            "color": [128 / 255, 64 / 255, 1, 1],
            "direction": [0.5, -0.25, 0.75],
            "position": None,
            "attenuation": None,
            "sourceType": "Light2",
        }
    ]
    assert result["ambient"][0]["color"] == [32 / 255, 64 / 255, 96 / 255, 1]
