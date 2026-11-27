"""Extract the original Fortune Street NW4R board HUD suit icons and layout."""

from __future__ import annotations

import argparse
import json
import struct
from pathlib import Path

if __package__:
    from .fortune_street_textures import (
        _decode_color16,
        _decode_ia8,
        _encode_png,
        _rgb565,
        decode_tpl,
    )
    from .import_fortune_street_graphics import staged_output, validate_output
else:
    from fortune_street_textures import (
        _decode_color16,
        _decode_ia8,
        _encode_png,
        _rgb565,
        decode_tpl,
    )
    from import_fortune_street_graphics import staged_output, validate_output

LAYOUT_PATH = "arc/blyt/ui_game_003.brlyt"
DEFAULT_OUTPUT = Path(__file__).resolve().parents[1] / ".runtime/fortune-street-ui"


def _u32(data: bytes, at: int) -> int:
    if at < 0 or at + 4 > len(data):
        raise ValueError("truncated 32-bit field")
    return struct.unpack_from(">I", data, at)[0]


def read_u8(data: bytes) -> dict[str, bytes]:
    if len(data) < 0x20 or data[:4] != b"\x55\xaa\x38\x2d":
        raise ValueError("not a U8 archive")
    root = _u32(data, 4)
    if root + 12 > len(data):
        raise ValueError("U8 root node is outside archive")
    if data[root] != 1:
        raise ValueError("U8 root must be a directory")
    count = _u32(data, root + 8)
    names_at = root + count * 12
    names_end = root + _u32(data, 8)
    data_start = _u32(data, 12)
    if count < 1 or not names_at <= names_end <= data_start <= len(data):
        raise ValueError("invalid U8 node table")
    dirs: list[tuple[int, str, int]] = [(0, "", count)]
    result: dict[str, bytes] = {}
    for index in range(1, count):
        while dirs and index >= dirs[-1][2]:
            dirs.pop()
        if not dirs:
            raise ValueError("invalid U8 directory nesting")
        at = root + index * 12
        flags_name = _u32(data, at)
        name_at = names_at + (flags_name & 0xFFFFFF)
        if name_at >= names_end:
            raise ValueError("U8 name offset is outside archive")
        end = data.find(b"\0", name_at, names_end)
        if end < 0:
            raise ValueError("unterminated U8 name")
        name = data[name_at:end].decode("utf-8", "replace")
        kind = flags_name >> 24
        if kind not in (0, 1) or name in ("", ".", "..") or "/" in name:
            raise ValueError("invalid U8 node")
        if kind == 1:
            parent, subtree_end = struct.unpack_from(">II", data, at + 4)
            if parent != dirs[-1][0] or not index < subtree_end <= dirs[-1][2]:
                raise ValueError("invalid U8 directory bounds")
            dirs.append((index, name, subtree_end))
        else:
            offset, size = struct.unpack_from(">II", data, at + 4)
            if not data_start <= offset <= len(data) or size > len(data) - offset:
                raise ValueError(f"U8 file data outside archive: {name}")
            path = "/".join([d[1] for d in dirs[1:]] + [name])
            if path in result:
                raise ValueError(f"duplicate U8 file: {path}")
            result[path] = data[offset : offset + size]
    return result


def _cstr(data: bytes, at: int, size: int) -> str:
    return data[at : at + size].split(b"\0", 1)[0].decode("ascii", "replace")


def parse_brlyt(data: bytes) -> dict:
    if len(data) < 16 or data[:4] != b"RLYT":
        raise ValueError("not an NW4R RLYT layout")
    file_size = _u32(data, 8)
    if file_size > len(data) or file_size < 16:
        raise ValueError("invalid RLYT file size")
    if data[4:6] != b"\xfe\xff":
        raise ValueError("expected big-endian RLYT layout")
    pos, section_count = struct.unpack_from(">HH", data, 12)
    if not 16 <= pos <= file_size:
        raise ValueError("invalid RLYT section offset")
    sections = []
    while pos < file_size:
        if pos + 8 > file_size:
            raise ValueError("truncated RLYT section header")
        tag = data[pos : pos + 4].decode("ascii", "replace")
        size = _u32(data, pos + 4)
        if size < 8 or pos + size > file_size:
            raise ValueError(f"invalid {tag} section size")
        sections.append((tag, data[pos : pos + size]))
        pos += size
    if len(sections) != section_count:
        raise ValueError("RLYT section count mismatch")
    txl = []
    fonts = []
    for tag, sec in sections:
        if tag in ("txl1", "fnl1"):
            if len(sec) < 12:
                raise ValueError(f"short {tag} header")
            count = struct.unpack_from(">H", sec, 8)[0]
            if 12 + count * 8 > len(sec):
                raise ValueError("truncated RLYT texture name table")
            base = 12
            for i in range(count):
                off = _u32(sec, 12 + i * 8)
                if not count * 8 <= off < len(sec) - base:
                    raise ValueError("RLYT texture name offset outside section")
                end = sec.find(b"\0", base + off)
                if end < 0:
                    raise ValueError("unterminated RLYT texture name")
                value = sec[base + off : end].decode("ascii", "replace")
                (txl if tag == "txl1" else fonts).append(value)
    materials = []
    for tag, sec in sections:
        if tag == "mat1":
            if len(sec) < 12:
                raise ValueError(f"short {tag} header")
            count = struct.unpack_from(">H", sec, 8)[0]
            if 12 + count * 4 > len(sec):
                raise ValueError("truncated RLYT material table")
            for i in range(count):
                off = _u32(sec, 12 + i * 4)
                if not 12 + count * 4 <= off <= len(sec) - 64:
                    raise ValueError("RLYT material record outside section")
                name = _cstr(sec, off, 20)
                flags = _u32(sec, off + 60)
                tex_count = flags & 15
                tex_indices = []
                for j in range(tex_count):
                    tex_at = off + 64 + 4 * j
                    if tex_at + 2 > len(sec):
                        raise ValueError("truncated RLYT material texture map")
                    texture_index = struct.unpack_from(">H", sec, tex_at)[0]
                    if texture_index >= len(txl):
                        raise ValueError("texture index outside RLYT texture list")
                    tex_indices.append(texture_index)
                materials.append({"name": name, "textureIndices": tex_indices})
    panes = []
    stack = []
    for tag, sec in sections:
        if tag == "pae1":
            if not stack:
                raise ValueError("unmatched RLYT pane close")
            stack.pop()
            continue
        if tag == "pas1":
            if not panes:
                raise ValueError("missing RLYT parent pane")
            stack.append(panes[-1]["name"])
            continue
        if tag in ("pan1", "pic1", "wnd1", "bnd1", "txt1"):
            if len(sec) < 76:
                raise ValueError(f"short {tag} pane")
            name = _cstr(sec, 12, 16)
            position = struct.unpack_from(">3f", sec, 36)
            rotation = struct.unpack_from(">3f", sec, 48)
            sx, sy = struct.unpack_from(">ff", sec, 60)
            width, height = struct.unpack_from(">ff", sec, 68)
            pane = {
                "name": name,
                "type": tag,
                "parent": stack[-1] if stack else None,
                "translation": list(position),
                "rotation": list(rotation),
                "scale": [sx, sy],
                "size": [width, height],
                "anchorOrigin": sec[9],
            }
            if tag == "pic1":
                if len(sec) < 94:
                    raise ValueError("short pic1 section")
                pane["materialIndex"] = struct.unpack_from(">H", sec, 92)[0]
                material_index = pane["materialIndex"]
                if material_index >= len(materials):
                    raise ValueError("picture references missing RLYT material")
                mat = materials[material_index]
                pane["materialName"] = mat["name"]
                pane["textureNames"] = [txl[i] for i in mat["textureIndices"]]
            panes.append(pane)
    if stack:
        raise ValueError("unclosed RLYT pane group")
    return {
        "format": "NW4R RLYT",
        "version": int.from_bytes(data[6:8], "big"),
        "textures": txl,
        "fonts": fonts,
        "materials": materials,
        "panes": panes,
    }


def decode_tpl_ui(data: bytes) -> bytes:
    """Decode RGB565, RGB5A3, IA4 and IA8 single-image TPL resources."""
    if len(data) < 24 or data[:4] != b"\x00\x20\xaf\x30":
        raise ValueError("invalid TPL header")
    _, table_offset = struct.unpack_from(">II", data, 4)
    if table_offset + 8 > len(data):
        raise ValueError("TPL image table is outside the file")
    image_header, palette_header = struct.unpack_from(">II", data, table_offset)
    if palette_header != 0 or image_header + 0x24 > len(data):
        raise ValueError("unsupported TPL image header")
    height, width, gx_format, image_offset = struct.unpack_from(
        ">HHII", data, image_header
    )
    if (
        not width
        or not height
        or image_offset < image_header + 0x24
        or image_offset > len(data)
    ):
        raise ValueError("invalid TPL dimensions or image offset")
    if gx_format == 5:
        return decode_tpl(data)
    if gx_format == 2:
        size = ((width + 7) // 8) * ((height + 3) // 4) * 32
        return _decode_ia4(data[image_offset : image_offset + size], width, height)
    if gx_format not in (3, 4):
        raise ValueError(f"unsupported TPL GX format: {gx_format}")
    size = ((width + 3) // 4) * ((height + 3) // 4) * 32
    if size > len(data) - image_offset:
        raise ValueError("TPL image data is truncated")
    image = data[image_offset:image_offset + size]
    pixels = (_decode_color16(image, width, height, expand=_rgb565) if gx_format == 4
              else _decode_ia8(image, width, height))
    return _encode_png(width, height, pixels)


def _decode_ia4(data: bytes, width: int, height: int) -> bytes:
    """Decode GX IA4 sheets (8×4 tiled, A4 high nibble and I4 low nibble)."""
    expected = ((width + 7) // 8) * ((height + 3) // 4) * 32
    if len(data) != expected:
        raise ValueError("invalid IA4 sheet byte length")
    pixels = [(255, 255, 255, 0)] * (width * height)
    cursor = 0
    for tile_y in range(0, height, 4):
        for tile_x in range(0, width, 8):
            for row in range(4):
                for column in range(8):
                    value = data[cursor]
                    cursor += 1
                    alpha, intensity = (value >> 4) * 17, (value & 15) * 17
                    x, y = tile_x + column, tile_y + row
                    if x < width and y < height:
                        pixels[y * width + x] = (intensity, intensity, intensity, alpha)
    return _encode_png(width, height, pixels)


def parse_brfnt(data: bytes) -> dict:
    """Decode the ASCII glyph map and metadata from an NW4R RFNT/RFNA font."""
    if len(data) < 16 or data[:4] not in (b"RFNT", b"RFNA") or data[4:6] != b"\xfe\xff":
        raise ValueError("not a big-endian NW4R RFNT/RFNA font")
    file_size = _u32(data, 8)
    block_at, block_count = struct.unpack_from(">HH", data, 12)
    if file_size != len(data) or not 16 <= block_at < file_size:
        raise ValueError("invalid RFNT file bounds")
    blocks: dict[str, list[tuple[int, bytes]]] = {}
    pos = block_at
    while pos < file_size:
        if pos + 8 > file_size:
            raise ValueError("truncated RFNT block header")
        tag = data[pos : pos + 4].decode("ascii", "replace")
        size = _u32(data, pos + 4)
        if size < 8 or pos + size > file_size:
            raise ValueError(f"invalid RFNT {tag} block size")
        blocks.setdefault(tag, []).append((pos, data[pos : pos + size]))
        pos += size
    if sum(map(len, blocks.values())) != block_count:
        raise ValueError("RFNT block count mismatch")
    finf = blocks.get("FINF", [None])[0]
    tglp = blocks.get("TGLP", [None])[0]
    if finf is None or tglp is None:
        raise ValueError("RFNT lacks FINF or TGLP")
    finf_at, finf_block = finf
    tglp_at, tglp_block = tglp
    if len(finf_block) < 32 or len(tglp_block) < 48:
        raise ValueError("short RFNT font metadata")
    line_feed = finf_block[9]
    font_height, font_width, ascent = finf_block[28:31]
    cell_width, cell_height, baseline, max_char_width = tglp_block[8:12]
    sheet_size = _u32(tglp_block, 12)
    sheet_count, sheet_format, cells_per_row, cells_per_column = struct.unpack_from(
        ">4H", tglp_block, 16
    )
    sheet_width, sheet_height = struct.unpack_from(">HH", tglp_block, 24)
    sheet_ptr = _u32(tglp_block, 28)
    image_format = sheet_format & 0x7FFF
    if image_format not in (2, 3):
        raise ValueError(f"unsupported RFNT GX sheet format {sheet_format}; expected IA4/IA8")
    dimensions = (
        cell_width, cell_height, sheet_size, sheet_count, cells_per_row,
        cells_per_column, sheet_width, sheet_height,
    )
    if not all(dimensions):
        raise ValueError("zero RFNT sheet dimensions")
    if image_format == 2:
        expected_sheet_size = ((sheet_width + 7) // 8) * ((sheet_height + 3) // 4) * 32
    else:
        expected_sheet_size = ((sheet_width + 3) // 4) * ((sheet_height + 3) // 4) * 32
    if expected_sheet_size != sheet_size:
        raise ValueError("RFNT sheet dimensions disagree with sheetSize")

    # BRFNA archives store each GX page as a length-prefixed Nintendo HUF8
    # stream. Plain BRFNT sheets remain contiguous raw GX data. The page
    # pointer in TGLP is an absolute offset from the start of the font file.
    sheet_data: list[bytes] = []
    sheet_pos = sheet_ptr if sheet_ptr else tglp_at + 48
    has_huf_pages = sheet_pos + 5 <= file_size and data[sheet_pos + 4] == 0x28
    if not has_huf_pages and sheet_pos + sheet_count * sheet_size <= file_size:
        sheet_data = [
            data[sheet_pos + i * sheet_size : sheet_pos + (i + 1) * sheet_size]
            for i in range(sheet_count)
        ]
    else:
        sheet_pos = sheet_ptr if sheet_ptr else tglp_at + 48
    for _ in range(sheet_count - len(sheet_data)):
        if sheet_pos + 4 > file_size:
            raise ValueError("truncated RFNT compressed sheet length")
        compressed_size = _u32(data, sheet_pos)
        stream_at = sheet_pos + 4
        stream_end = stream_at + compressed_size
        if compressed_size < 8 or stream_end > file_size:
            raise ValueError("RFNT compressed sheet outside font file")
        stream = data[stream_at:stream_end]
        if stream[0] != 0x28:
            raise ValueError(f"unsupported RFNT compression header 0x{stream[0]:02x}")
        decoded_size = int.from_bytes(stream[1:4], "little")
        if decoded_size != sheet_size:
            raise ValueError("RFNT HUF8 output length disagrees with sheetSize")
        node_start = 5
        bits_at = 4 + 2 * (1 + stream[4])
        if bits_at > len(stream) or node_start >= bits_at:
            raise ValueError("invalid RFNT HUF8 tree bounds")
        word_end = len(stream) - ((len(stream) - bits_at) % 4)
        output = bytearray()
        for (word,) in struct.iter_unpack("<I", stream[bits_at:word_end]):
            for bit in range(31, -1, -1):
                branch = (word >> bit) & 1
                jump = stream[node_start]
                node_start = (node_start & ~1) + 2 * ((jump & 0x3F) + 1) + branch
                if node_start >= bits_at:
                    raise ValueError("RFNT HUF8 tree points outside its nodes")
                if jump & (0x80 >> branch):
                    output.append(stream[node_start])
                    node_start = 5
                    if len(output) == decoded_size:
                        break
            if len(output) == decoded_size:
                break
        if len(output) != decoded_size:
            raise ValueError("RFNT HUF8 stream ended before the full sheet")
        sheet_data.append(bytes(output))
        sheet_pos = stream_end

    widths: dict[int, dict[str, int]] = {}
    for block_at, block in blocks.get("CWDH", []):
        if len(block) < 16:
            raise ValueError("short RFNT CWDH block")
        first, last = struct.unpack_from(">HH", block, 8)
        if first > last or 16 + (last - first + 1) * 3 > len(block):
            raise ValueError("invalid RFNT CWDH glyph range")
        for glyph_index in range(first, last + 1):
            width_at = 16 + (glyph_index - first) * 3
            left, glyph_width, advance = block[width_at : width_at + 3]
            widths[glyph_index] = {
                "left": left - 256 if left >= 128 else left,
                "width": glyph_width,
                "advance": advance,
            }
    char_to_glyph: dict[str, int] = {}
    for _, block in blocks.get("CMAP", []):
        if len(block) < 22:
            raise ValueError("short RFNT CMAP block")
        first, last, mapping = struct.unpack_from(">3H", block, 8)
        if first > last:
            raise ValueError("invalid RFNT CMAP code range")
        if mapping == 0:
            offset = struct.unpack_from(">H", block, 20)[0]
            for codepoint in range(max(0x20, first), min(0x7E, last) + 1):
                char_to_glyph[chr(codepoint)] = codepoint - first + offset
        elif mapping == 1:
            table_count = last - first + 1
            if 20 + table_count * 2 > len(block):
                raise ValueError("truncated RFNT table CMAP table")
            for index in range(table_count):
                glyph_index = struct.unpack_from(">H", block, 20 + index * 2)[0]
                codepoint = first + index
                if 0x20 <= codepoint <= 0x7E and glyph_index != 0xFFFF:
                    char_to_glyph[chr(codepoint)] = glyph_index
        elif mapping == 2:
            if len(block) < 22:
                raise ValueError("short RFNT scan CMAP table")
            count = struct.unpack_from(">H", block, 20)[0]
            if 22 + count * 4 > len(block):
                raise ValueError("truncated RFNT scan CMAP table")
            for index in range(count):
                codepoint, glyph_index = struct.unpack_from(">HH", block, 22 + index * 4)
                if 0x20 <= codepoint <= 0x7E:
                    char_to_glyph[chr(codepoint)] = glyph_index

    cells_per_sheet = cells_per_row * cells_per_column
    glyphs = {}
    for char, glyph_index in char_to_glyph.items():
        if glyph_index >= sheet_count * cells_per_sheet:
            raise ValueError(f"RFNT glyph {glyph_index} is outside its texture sheets")
        page, local_index = divmod(glyph_index, cells_per_sheet)
        row, column = divmod(local_index, cells_per_row)
        metric = widths.get(glyph_index)
        if metric is None:
            raise ValueError(f"RFNT glyph {glyph_index} has no CWDH metric")
        glyphs[char] = {
            "index": glyph_index,
            "page": page,
            "x": column * (cell_width + 1),
            "y": row * (cell_height + 1),
            **metric,
        }
    return {
        "format": data[:4].decode("ascii"),
        "fontMetrics": {
            "lineFeed": line_feed,
            "height": font_height,
            "width": font_width,
            "ascent": ascent,
        },
        "glyphCell": {
            "width": cell_width,
            "height": cell_height,
            "baseline": baseline,
            "maxCharWidth": max_char_width,
        },
        "sheet": {
            "width": sheet_width,
            "height": sheet_height,
            "count": sheet_count,
            "size": sheet_size,
            "format": sheet_format,
            "cellsPerRow": cells_per_row,
            "cellsPerColumn": cells_per_column,
        },
        "glyphs": glyphs,
        "sheetData": sheet_data,
    }


def extract(archive: Path, output: Path) -> dict:
    archive, output = archive.resolve(), output.resolve()
    validate_output(archive, output)
    files = read_u8(archive.read_bytes())
    if LAYOUT_PATH not in files:
        raise ValueError(f"missing English player status layout: {LAYOUT_PATH}")
    result = parse_brlyt(files[LAYOUT_PATH])
    panes = {pane["name"]: pane for pane in result["panes"]}
    with staged_output(output) as publish:
        images = {}
        for suit in ("spade", "heart", "diamond", "club"):
            pane = panes.get("p_" + suit)
            if pane is None or len(pane.get("textureNames", [])) != 1:
                raise ValueError(f"missing suit image binding: {suit}")
            texture = pane["textureNames"][0]
            source_key = "arc/timg/" + texture
            if source_key not in files:
                raise ValueError(f"missing suit texture: {texture}")
            # Stable browser filenames, independent of source texture naming.
            filename = f"ui_{suit}2.png"
            (publish / filename).write_bytes(decode_tpl(files[source_key]))
            images[suit] = filename
        result.update(
            sourceLayout=LAYOUT_PATH,
            sourceArchive=archive.name,
            suitImages=images,
        )
        (publish / "ui_game_003.json").write_text(
            json.dumps(result, indent=2) + "\n", encoding="utf-8"
        )
    return result


def extract_play_ui_bundle(
    archive: Path,
    output: Path,
    portrait_archive_root: Path | None = None,
    font_root: Path | None = None,
) -> dict:
    """Extract source layouts and simple RGB5A3 art used by the playable HUD."""
    archive, output = archive.resolve(), output.resolve()
    validate_output(archive, output)
    files = read_u8(archive.read_bytes())
    layout_paths = (
        "arc/blyt/ui_game_002.brlyt",
        "arc/blyt/ui_game_003.brlyt",
        "arc/blyt/ui_game_004.brlyt",
        "arc/blyt/ui_menu_009c.brlyt",
    )
    texture_names = (
        "ui_st_01a.tpl", "ui_st_01b.tpl", "ui_coin_02.tpl",
        "ui_face_dummy00.tpl", "ui_face_dummy01.tpl",
        "ui_face_dummy02.tpl", "ui_face_dummy03.tpl",
        "ui_spade2.tpl", "ui_heart2.tpl", "ui_diamond2.tpl", "ui_club2.tpl",
        "ui_number01.tpl", "ui_number02.tpl", "ui_mark_back2.tpl", "ui_ya09.tpl",
        "ui_botan.tpl", "ui_window_17a.tpl", "ui_window_17b.tpl",
        "ui_window_17c.tpl", "ui_window_17d.tpl",
    )
    layouts = {}
    for path in layout_paths:
        if path not in files:
            raise ValueError(f"missing source layout: {path}")
        layouts[Path(path).stem] = parse_brlyt(files[path])
    required_fonts = sorted({name for layout in layouts.values() for name in layout["fonts"]})
    font_names = list(dict.fromkeys(required_fonts + ["font_alps_number.brfna"]))
    native_fonts = {}
    if font_root is not None:
        for font_name in font_names:
            source = font_root / font_name
            if not source.is_file():
                raise ValueError(f"missing referenced local font: {source}")
            parsed = parse_brfnt(source.read_bytes())
            native_fonts[font_name] = parsed
    missing = [name for name in texture_names if "arc/timg/" + name not in files]
    if missing:
        raise ValueError("missing source textures: " + ", ".join(missing))
    portrait_names = {"ddk": "Diddy Kong", "ctr": "Birdo", "dkk": "Donkey Kong"}
    portraits = {}
    if portrait_archive_root is not None:
        for code in portrait_names:
            portrait_archive = portrait_archive_root / f"ui_game_f_{code}.arc"
            if not portrait_archive.is_file():
                raise ValueError(f"missing local character archive: {portrait_archive}")
            character_files = read_u8(portrait_archive.read_bytes())
            key = f"arc/timg/facewdw_{code}1.tpl"
            if key not in character_files:
                raise ValueError(
                    f"missing native portrait texture in {portrait_archive.name}: {key}"
                )
            portraits[code] = decode_tpl(character_files[key])
    with staged_output(output) as publish:
        textures_dir = publish / "textures"
        layouts_dir = publish / "layouts"
        textures_dir.mkdir()
        layouts_dir.mkdir()
        for name, layout in layouts.items():
            (layouts_dir / f"{name}.json").write_text(
                json.dumps(layout, indent=2) + "\n", encoding="utf-8"
            )
        for source_name in texture_names:
            png = decode_tpl_ui(files["arc/timg/" + source_name])
            (textures_dir / (Path(source_name).stem + ".png")).write_bytes(png)
        font_manifest = {}
        if native_fonts:
            fonts_dir = publish / "fonts"
            fonts_dir.mkdir()
            for font_name, parsed in native_fonts.items():
                stem = Path(font_name).stem
                page_paths = []
                for page_index, page_data in enumerate(parsed.pop("sheetData")):
                    page_name = f"{stem}_{page_index:02d}.png"
                    target = fonts_dir / page_name
                    image_format = parsed["sheet"]["format"] & 0x7FFF
                    png = (
                        _decode_ia4(
                            page_data,
                            parsed["sheet"]["width"],
                            parsed["sheet"]["height"],
                        )
                        if image_format == 2
                        else _encode_png(
                            parsed["sheet"]["width"],
                            parsed["sheet"]["height"],
                            _decode_ia8(
                                page_data,
                                parsed["sheet"]["width"],
                                parsed["sheet"]["height"],
                            ),
                        )
                    )
                    target.write_bytes(png)
                    page_paths.append(f"fonts/{page_name}")
                font_manifest[font_name] = {**parsed, "pages": page_paths}
        portrait_map = {}
        if portraits:
            portraits_dir = publish / "portraits"
            portraits_dir.mkdir()
            for code, image_bytes in portraits.items():
                filename = f"{code}.png"
                (portraits_dir / filename).write_bytes(image_bytes)
                portrait_map[code] = {
                    "name": portrait_names[code],
                    "path": f"portraits/{filename}",
                }
        manifest = {
            "sourceArchive": archive.name,
            "layouts": {name: f"layouts/{name}.json" for name in layouts},
            "textures": {
                Path(name).stem: f"textures/{Path(name).stem}.png"
                for name in texture_names
            },
            "portraits": portrait_map,
            "fonts": font_manifest,
            "formatLimit": (
                "RGB565, RGB5A3, IA4 and IA8 TPL textures are decoded. Referenced RFNA/RFNT font "
                "atlases export IA4/IA8 ASCII glyph cells and advance metrics; other "
                "GX formats remain source references in layout JSON."
            ),
        }
        if native_fonts:
            (fonts_dir / "manifest.json").write_text(
                json.dumps(font_manifest, indent=2) + "\n", encoding="utf-8"
            )
        (publish / "manifest.json").write_text(
            json.dumps(manifest, indent=2) + "\n", encoding="utf-8"
        )
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--archive", type=Path, required=True, help="English game_board_EN.arc"
    )
    parser.add_argument(
        "--out", type=Path, default=DEFAULT_OUTPUT, help="new local output directory"
    )
    parser.add_argument(
        "--play-ui-bundle",
        type=Path,
        help="extract native turn HUD/menu layouts and RGB5A3/IA8 art",
    )
    parser.add_argument(
        "--portrait-archive-root",
        type=Path,
        help="local VANILLA-FILES/files/game directory with character archives",
    )
    parser.add_argument(
        "--font-root",
        type=Path,
        help="local VANILLA-FILES/files/font directory with referenced RFNA/RFNT fonts",
    )
    args = parser.parse_args()
    try:
        result = extract(args.archive, args.out)
        if args.play_ui_bundle:
            extract_play_ui_bundle(
                args.archive, args.play_ui_bundle, args.portrait_archive_root, args.font_root
            )
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(
        f"Read {len(result['panes'])} player status panes and four suit images "
        f"→ {args.out}"
    )


if __name__ == "__main__":
    main()
