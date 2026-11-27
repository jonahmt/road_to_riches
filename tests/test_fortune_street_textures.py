"""Focused tests for the local GX texture to PNG converter."""

from __future__ import annotations

import importlib.util
import struct
import zlib
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "tools/fortune_street_textures.py"
SPEC = importlib.util.spec_from_file_location("fortune_street_textures", SCRIPT)
assert SPEC is not None and SPEC.loader is not None
textures = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(textures)


def tex0(width: int, height: int, gx_format: int, image: bytes) -> bytes:
    record = bytearray(0x40 + len(image))
    record[:4] = b"TEX0"
    struct.pack_into(">I", record, 4, len(record))
    struct.pack_into(">I", record, 8, 3)
    struct.pack_into(">I", record, 0x10, 0x40)
    struct.pack_into(">HH", record, 0x1C, width, height)
    struct.pack_into(">I", record, 0x20, gx_format)
    record[0x40:] = image
    return bytes(record)


def png_rgba(png: bytes) -> tuple[int, int, list[tuple[int, int, int, int]]]:
    assert png.startswith(b"\x89PNG\r\n\x1a\n")
    position = 8
    image_data = bytearray()
    width = height = 0
    while position < len(png):
        size = struct.unpack_from(">I", png, position)[0]
        tag = png[position + 4 : position + 8]
        payload = png[position + 8 : position + 8 + size]
        crc = struct.unpack_from(">I", png, position + 8 + size)[0]
        assert crc == zlib.crc32(tag + payload) & 0xFFFFFFFF
        if tag == b"IHDR":
            width, height, depth, color_type, _, _, _ = struct.unpack(">IIBBBBB", payload)
            assert (depth, color_type) == (8, 6)
        elif tag == b"IDAT":
            image_data.extend(payload)
        position += 12 + size

    scanlines = zlib.decompress(image_data)
    pixels = []
    stride = width * 4
    for row in range(height):
        start = row * (stride + 1)
        assert scanlines[start] == 0
        line = scanlines[start + 1 : start + 1 + stride]
        pixels.extend(tuple(line[index : index + 4]) for index in range(0, stride, 4))
    return width, height, pixels


@pytest.mark.parametrize(
    ("record", "expected"),
    [
        # CMPR tile, all selectors choose RGB565 red.
        (tex0(8, 8, 14, (b"\xf8\x00\xf8\x00" + bytes(4)) * 4), (255, 0, 0, 255)),
        # I8 stores intensity in one byte and expands it into RGBA.
        (tex0(8, 4, 1, bytes([127]) * 32), (127, 127, 127, 127)),
        # IA8 stores alpha first, then intensity.
        (tex0(4, 4, 3, bytes([64, 160]) * 16), (160, 160, 160, 64)),
        # RGBA8 stores 16 AR pairs followed by 16 GB pairs.
        (tex0(4, 4, 6, bytes([128, 255]) * 16 + bytes([64, 32]) * 16), (255, 64, 32, 128)),
    ],
)
def test_decodes_gx_texture_formats(record: bytes, expected: tuple[int, int, int, int]):
    png = textures.decode_texture(record, 0)
    width, height, pixels = png_rgba(png)
    assert width > 0 and height > 0
    assert set(pixels) == {expected}


def test_rejects_unknown_texture_format():
    with pytest.raises(ValueError, match="unsupported GX texture format"):
        textures.decode_texture(tex0(4, 4, 9, bytes(32)), 0)
