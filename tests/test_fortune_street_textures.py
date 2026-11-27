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


def tpl(width: int, height: int, color_for_pixel) -> bytes:
    table_offset = 12
    header_offset = table_offset + 8
    image_offset = header_offset + 0x24
    padded_width = (width + 3) // 4 * 4
    padded_height = (height + 3) // 4 * 4
    pixels = bytearray()
    for tile_y in range(0, padded_height, 4):
        for tile_x in range(0, padded_width, 4):
            for row in range(4):
                for column in range(4):
                    pixels.extend(struct.pack(">H", color_for_pixel(tile_x + column, tile_y + row)))
    record = bytearray(image_offset + len(pixels))
    struct.pack_into(">III", record, 0, 0x0020AF30, 1, table_offset)
    struct.pack_into(">II", record, table_offset, header_offset, 0)
    struct.pack_into(">HHII", record, header_offset, height, width, 5, image_offset)
    record[image_offset:] = pixels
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
        (tex0(4, 4, 4, bytes([0x07, 0xE0]) * 16), (0, 255, 0, 255)),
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


def test_checks_padded_tile_extent_before_expanding_pixels():
    with pytest.raises(ValueError, match="base image is truncated"):
        textures.decode_texture(tex0(1024, 1024, 14, bytes(32)), 0)


def test_decodes_tpl_rgb5a3_both_alpha_encodings_and_crops_18x18():
    # Opaque RGB555 red; the 18x18 HUD icon is stored in padded 4x4 tiles.
    png = textures.decode_tpl(tpl(18, 18, lambda _x, _y: 0xFC00))
    width, height, pixels = png_rgba(png)
    assert (width, height) == (18, 18)
    assert set(pixels) == {(255, 0, 0, 255)}

    # A3RGB4: alpha 3/7, red 15/15, green and blue zero.
    png = textures.decode_tpl(tpl(4, 4, lambda _x, _y: 0x3F00))
    assert set(png_rgba(png)[2]) == {(255, 0, 0, (3 * 255 + 3) // 7)}


def test_tpl_rgb5a3_tile_order_is_left_to_right():
    def pixel(x: int, _y: int) -> int:
        return 0xFC00 if x < 4 else 0x801F

    _, _, pixels = png_rgba(textures.decode_tpl(tpl(8, 4, pixel)))
    for row in range(4):
        assert set(pixels[row * 8 : row * 8 + 4]) == {(255, 0, 0, 255)}
        assert set(pixels[row * 8 + 4 : row * 8 + 8]) == {(0, 0, 255, 255)}


@pytest.mark.parametrize(
    ("record", "message"),
    [
        (b"bad", "invalid TPL header"),
        (tpl(4, 4, lambda _x, _y: 0)[:30], "outside the file"),
        (tpl(4, 4, lambda _x, _y: 0)[:-1], "image data is truncated"),
    ],
)
def test_rejects_malformed_tpl_records(record: bytes, message: str):
    with pytest.raises(ValueError, match=message):
        textures.decode_tpl(record)


def test_ui_tpl_decodes_the_ia4_status_suit_plate():
    from tools.fortune_street_ui import decode_tpl_ui

    record = bytearray(tpl(8, 4, lambda _x, _y: 0))
    struct.pack_into(">I", record, 24, 2)
    record[56:] = bytes([0xF3, 0x01] * 16)
    width, height, pixels = png_rgba(decode_tpl_ui(bytes(record)))
    assert (width, height) == (8, 4)
    assert pixels == [(51, 51, 51, 255), (17, 17, 17, 0)] * 16
