"""Focused coverage for local static scene import."""

from __future__ import annotations

import importlib
import struct
from pathlib import Path

import pytest


@pytest.fixture
def exporter(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "tools"))
    return importlib.import_module("export_fortune_street_scene")


SCENE = """Root:
  __Type: Root
  TLItemRoot:
    __Type: TLItemRoot
    PlayType: AUTO
    TLMover:
      Trans:
        X: -4
    scenery.rmdl:
      __Type: TLModel
      EntryDraw: 1
      Filename: scenery.rmdl
      TLMover:
        Trans:
          Y: 2
        Rot:
          Z: 30
        Scale:
          X: 0.5
      sway.rcha:
        __Type: TLCharaAnim
        Filename: sway.rcha
    shadow.rmdl:
      __Type: TLModel
      EntryDraw: 0
      Filename: shadow.rmdl
  SetPiece:
    __Type: TLItemRoot
    PlayType: STOP
    hidden.rmdl:
      __Type: TLModel
      EntryDraw: 1
      Filename: hidden.rmdl
"""


def test_scene_parses_global_mover_and_visible_local_placements(exporter):
    transform, placements = exporter.get_static_placements(SCENE)

    assert transform["position"] == (-4, 0, 0)
    assert placements == [
        {
            "name": "scenery.rmdl",
            "model": "scenery",
            "timeline": "TLItemRoot",
            "position": (0, 2, 0),
            "rotationDegrees": (0, 0, 30),
            "scale": (0.5, 1, 1),
            "priority": 0,
            "animations": [
                {
                    "type": "TLCharaAnim",
                    "source": "sway.rcha",
                    "speed": 1.0,
                    "startFrame": 0.0,
                    "loop": False,
                }
            ],
        }
    ]


def test_scene_rejects_indentation_jumps_and_nonfinite_transforms(exporter):
    with pytest.raises(ValueError, match="invalid scene field"):
        exporter.parse_scene_document("Root:\n    Orphan: 1")
    with pytest.raises(ValueError, match="non-finite"):
        exporter.get_static_placements(SCENE.replace("X: -4", "X: inf"))


def test_vertex_stride_keeps_indexed_and_direct_extra_uv_channels(exporter):
    # Index16 xyz, index8 normal, index8 TEX0, direct VATB float32 ST for TEX1,
    # and index16 TEX2 for fourteen bytes total.
    commands = b"".join(
        struct.pack(">BBI", 8, register, value)
        for register, value in ((0x50, 0x1600), (0x60, 0x36), (0x70, 1 << 21), (0x80, 9))
    )
    widths = exporter.gx_scene_widths(commands)

    assert widths[:7] == [2, 1, 0, 0, 1, 8, 2]
    assert sum(widths) == 14


def test_vertex_stride_rejects_weighted_or_truncated_static_stream(exporter):
    commands = b"".join(
        struct.pack(">BBI", 8, register, value)
        for register, value in ((0x50, 0x1601), (0x60, 2), (0x70, 1 << 21))
    )
    with pytest.raises(ValueError, match="weighted"):
        exporter.gx_scene_widths(commands)
    with pytest.raises(ValueError, match="incomplete"):
        exporter.gx_scene_widths(commands[:-1])


def test_translation_is_verified_against_entire_planar_board(exporter, monkeypatch):
    from types import SimpleNamespace

    squares = [
        SimpleNamespace(index=i, x=x, y=z, waypoints=[SimpleNamespace(from_id=0, to_ids=[1, 2])])
        for i, (x, z) in enumerate(((0, 0), (64, 0), (-128, 64)))
    ]
    monkeypatch.setattr(exporter, "parse_frb", lambda _: SimpleNamespace(squares=squares))
    board = {
        "squares": [
            {"id": 0, "position": [16, 8]},
            {"id": 1, "position": [20, 8]},
            {"id": 2, "position": [8, 12]},
        ]
    }
    assert exporter.align_board_origin(b"", board) == (16, 0, 8)

    board["squares"][2]["position"][0] += 1
    with pytest.raises(ValueError, match="not a translation"):
        exporter.align_board_origin(b"", board)


def test_f96_curve_uses_field_relative_offset_and_signed_tangents(exporter):
    animation = importlib.import_module("fortune_street_scene_animation")
    data = struct.pack(">IfH2xf6f", 8, 2.5, 2, 0.5, 0, 0, -0.5, 2, 1, 0.25)
    block = animation.AnimationBlock(data, 0, len(data))
    assert animation.read_curve(block, 0, False) == [(0, 0, -0.5), (2, 1, 0.25)]
    assert animation.read_curve(block, 4, True) == 2.5

    malformed = struct.pack(">IfH2xf6f", 8, 2.5, 2, 0.5, 2, 0, 0, 1, 1, 0)
    with pytest.raises(ValueError, match="not strictly ascending"):
        animation.read_curve(animation.AnimationBlock(malformed, 0, len(malformed)), 0, False)
