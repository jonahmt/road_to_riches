"""Decode a small set of Nintendo BRRES TEX0 formats to PNG using stdlib only.

``decode_texture`` accepts the full BRRES byte string and the absolute offset of
one TEX0 record. The returned PNG contains the base image level; mip levels are
not included. Supported GX formats are CMPR, I8, IA8, RGB565, RGB5A3 and RGBA8.
"""

from __future__ import annotations

import struct
import zlib
from functools import partial

_TEX0_HEADER_SIZE = 0x40
_GX_FORMATS = {1: "I8", 3: "IA8", 4: "RGB565", 5: "RGB5A3", 6: "RGBA8", 14: "CMPR"}


def _rgb565(value: int) -> tuple[int, int, int, int]:
    """Expand one big-endian GX RGB565 value to 8-bit RGBA."""
    red = (value >> 11) & 0x1F
    green = (value >> 5) & 0x3F
    blue = value & 0x1F
    return (
        (red << 3) | (red >> 2),
        (green << 2) | (green >> 4),
        (blue << 3) | (blue >> 2),
        255,
    )


def _decode_cmpr(data: bytes, width: int, height: int) -> list[tuple[int, int, int, int]]:
    """Decode GX CMPR tiles, stored as four DXT1 blocks per 8x8 tile."""
    pixels = [(0, 0, 0, 0)] * (width * height)
    cursor = 0
    for tile_y in range(0, height, 8):
        for tile_x in range(0, width, 8):
            # Nintendo's 8x8 tile consists of TL, TR, BL, and BR 4x4 blocks.
            for block_y in (0, 4):
                for block_x in (0, 4):
                    color0_value, color1_value = struct.unpack_from(">HH", data, cursor)
                    row_selectors = data[cursor + 4 : cursor + 8]
                    cursor += 8
                    color0, color1 = _rgb565(color0_value), _rgb565(color1_value)
                    if color0_value > color1_value:
                        colors = (
                            color0,
                            color1,
                            tuple((5 * color0[i] + 3 * color1[i]) // 8 for i in range(3)) + (255,),
                            tuple((3 * color0[i] + 5 * color1[i]) // 8 for i in range(3)) + (255,),
                        )
                    else:
                        average = tuple((color0[i] + color1[i]) // 2 for i in range(3))
                        colors = (
                            color0,
                            color1,
                            average + (255,),
                            average + (0,),
                        )
                    for row, selectors in enumerate(row_selectors):
                        for column in range(4):
                            color_index = (selectors >> (6 - 2 * column)) & 0x03
                            x = tile_x + block_x + column
                            y = tile_y + block_y + row
                            if x < width and y < height:
                                pixels[y * width + x] = colors[color_index]
    return pixels


def _decode_i8(data: bytes, width: int, height: int) -> list[tuple[int, int, int, int]]:
    """Decode GX I8, which is tiled in 8x4 blocks."""
    pixels = [(0, 0, 0, 0)] * (width * height)
    cursor = 0
    for tile_y in range(0, height, 4):
        for tile_x in range(0, width, 8):
            for row in range(4):
                for column in range(8):
                    intensity = data[cursor]
                    cursor += 1
                    x, y = tile_x + column, tile_y + row
                    if x < width and y < height:
                        pixels[y * width + x] = (intensity, intensity, intensity, intensity)
    return pixels


def _decode_ia8(data: bytes, width: int, height: int) -> list[tuple[int, int, int, int]]:
    """Decode GX IA8 (one alpha byte followed by one intensity byte) in 4x4 tiles."""
    pixels = [(0, 0, 0, 0)] * (width * height)
    cursor = 0
    for tile_y in range(0, height, 4):
        for tile_x in range(0, width, 4):
            for row in range(4):
                for column in range(4):
                    alpha, intensity = data[cursor], data[cursor + 1]
                    cursor += 2
                    x, y = tile_x + column, tile_y + row
                    if x < width and y < height:
                        pixels[y * width + x] = (intensity, intensity, intensity, alpha)
    return pixels


def _decode_rgba8(data: bytes, width: int, height: int) -> list[tuple[int, int, int, int]]:
    """Decode GX RGBA8 4x4 tiles, whose AR and GB planes are stored separately."""
    pixels = [(0, 0, 0, 0)] * (width * height)
    cursor = 0
    for tile_y in range(0, height, 4):
        for tile_x in range(0, width, 4):
            alpha_red = data[cursor : cursor + 32]
            green_blue = data[cursor + 32 : cursor + 64]
            cursor += 64
            for row in range(4):
                for column in range(4):
                    item = (row * 4 + column) * 2
                    alpha, red = alpha_red[item], alpha_red[item + 1]
                    green, blue = green_blue[item], green_blue[item + 1]
                    x, y = tile_x + column, tile_y + row
                    if x < width and y < height:
                        pixels[y * width + x] = (red, green, blue, alpha)
    return pixels


def _png_chunk(tag: bytes, payload: bytes) -> bytes:
    return (
        struct.pack(">I", len(payload))
        + tag
        + payload
        + struct.pack(">I", zlib.crc32(tag + payload) & 0xFFFFFFFF)
    )


def _encode_png(width: int, height: int, pixels: list[tuple[int, int, int, int]]) -> bytes:
    scanlines = bytearray()
    for row in range(height):
        scanlines.append(0)  # PNG filter type 0: None.
        for red, green, blue, alpha in pixels[row * width : (row + 1) * width]:
            scanlines.extend((red, green, blue, alpha))
    header = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)
    return (
        b"\x89PNG\r\n\x1a\n"
        + _png_chunk(b"IHDR", header)
        + _png_chunk(b"IDAT", zlib.compress(scanlines, 9))
        + _png_chunk(b"IEND", b"")
    )


def decode_texture(archive: bytes, offset: int) -> bytes:
    """Decode one TEX0 record at absolute ``offset`` into an RGBA PNG.

    Raises:
        ValueError: if the record is truncated, has invalid dimensions or
            offsets, or uses a GX format outside CMPR, I8, IA8, RGB565, RGB5A3 and RGBA8.
    """
    if offset < 0 or offset + _TEX0_HEADER_SIZE > len(archive):
        raise ValueError("TEX0 header is outside the archive")
    if archive[offset : offset + 4] != b"TEX0":
        raise ValueError("missing TEX0 record at the requested offset")

    record_size = struct.unpack_from(">I", archive, offset + 4)[0]
    if record_size < _TEX0_HEADER_SIZE or offset + record_size > len(archive):
        raise ValueError("invalid or truncated TEX0 record size")

    # NW4R stores this relative pointer at +0x10. The first 0x40 bytes hold
    # the TEX0 header; image data is tiled and aligned after it.
    image_relative = struct.unpack_from(">I", archive, offset + 0x10)[0]
    image_offset = offset + image_relative
    width, height = struct.unpack_from(">HH", archive, offset + 0x1C)
    gx_format = struct.unpack_from(">I", archive, offset + 0x20)[0]
    format_name = _GX_FORMATS.get(gx_format)
    if format_name is None:
        raise ValueError(f"unsupported GX texture format: {gx_format}")
    if not width or not height:
        raise ValueError("TEX0 dimensions must be nonzero")
    if image_offset < offset + _TEX0_HEADER_SIZE or image_offset > offset + record_size:
        raise ValueError("TEX0 image data offset is outside its record")

    tile_width, tile_height, tile_bytes = {
        "CMPR": (8, 8, 32),
        "I8": (8, 4, 32),
        "IA8": (4, 4, 32),
        "RGB5A3": (4, 4, 32),
        "RGB565": (4, 4, 32),
        "RGBA8": (4, 4, 64),
    }[format_name]
    columns = (width + tile_width - 1) // tile_width
    rows = (height + tile_height - 1) // tile_height
    base_size = columns * rows * tile_bytes
    if base_size > record_size - image_relative:
        raise ValueError("TEX0 base image is truncated")
    image_data = archive[image_offset : image_offset + base_size]
    decoder = {
        "CMPR": _decode_cmpr,
        "I8": _decode_i8,
        "IA8": _decode_ia8,
        "RGB5A3": partial(_decode_color16, expand=_decode_rgb5a3),
        "RGB565": partial(_decode_color16, expand=_rgb565),
        "RGBA8": _decode_rgba8,
    }[format_name]
    try:
        pixels = decoder(image_data, width, height)
    except (IndexError, struct.error) as exc:
        raise ValueError("TEX0 image data is truncated") from exc
    return _encode_png(width, height, pixels)


def _decode_rgb5a3(value: int) -> tuple[int, int, int, int]:
    """Expand one big-endian GX RGB5A3 value to 8-bit RGBA."""
    if value & 0x8000:
        red = (value >> 10) & 0x1F
        green = (value >> 5) & 0x1F
        blue = value & 0x1F
        return (
            (red << 3) | (red >> 2),
            (green << 3) | (green >> 2),
            (blue << 3) | (blue >> 2),
            255,
        )
    alpha = (value >> 12) & 0x07
    red = (value >> 8) & 0x0F
    green = (value >> 4) & 0x0F
    blue = value & 0x0F
    return (red * 17, green * 17, blue * 17, (alpha * 255 + 3) // 7)


def decode_tpl(data: bytes) -> bytes:
    """Decode a single-image Nintendo TPL RGB5A3 texture into an RGBA PNG.

    TPL stores its 4x4 RGB5A3 blocks in GX tiled order. ``decode_tpl`` is
    intentionally scoped to the single-image format used by the board HUD.
    """
    if len(data) < 12 or struct.unpack_from(">I", data, 0)[0] != 0x0020AF30:
        raise ValueError("invalid TPL header")
    image_count, table_offset = struct.unpack_from(">II", data, 4)
    if image_count != 1:
        raise ValueError("TPL must contain exactly one image")
    if table_offset < 12 or table_offset + 8 > len(data):
        raise ValueError("TPL image table is outside the file")
    image_header_offset, palette_header_offset = struct.unpack_from(">II", data, table_offset)
    if palette_header_offset != 0:
        raise ValueError("paletted TPL images are unsupported")
    if image_header_offset < table_offset + 8 or image_header_offset + 0x24 > len(data):
        raise ValueError("TPL image header is outside the file")
    height, width, gx_format, image_offset = struct.unpack_from(">HHII", data, image_header_offset)
    if gx_format != 5:
        raise ValueError(f"unsupported TPL GX format: {gx_format}")
    if not width or not height:
        raise ValueError("TPL dimensions must be nonzero")
    if image_offset < image_header_offset + 0x24 or image_offset > len(data):
        raise ValueError("TPL image data offset is outside the file")

    tile_width = tile_height = 4
    tile_bytes = 32
    columns = (width + tile_width - 1) // tile_width
    rows = (height + tile_height - 1) // tile_height
    image_size = columns * rows * tile_bytes
    if image_size > len(data) - image_offset:
        raise ValueError("TPL RGB5A3 image data is truncated")

    return _encode_png(
        width, height, _decode_color16(data[image_offset:], width, height, expand=_decode_rgb5a3)
    )


def _decode_color16(
    data: bytes, width: int, height: int, *, expand
) -> list[tuple[int, int, int, int]]:
    pixels = [(0, 0, 0, 0)] * (width * height)
    cursor = 0
    for tile_y in range(0, height, 4):
        for tile_x in range(0, width, 4):
            for row in range(4):
                for column in range(4):
                    value = struct.unpack_from(">H", data, cursor)[0]
                    cursor += 2
                    x, y = tile_x + column, tile_y + row
                    if x < width and y < height:
                        pixels[y * width + x] = expand(value)
    return pixels
