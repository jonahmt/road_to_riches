"""Extract the original Fortune Street NW4R board HUD suit icons and layout."""

from __future__ import annotations

import argparse
import json
import struct
from pathlib import Path

if __package__:
    from .fortune_street_textures import decode_tpl
    from .import_fortune_street_graphics import staged_output, validate_output
else:
    from fortune_street_textures import decode_tpl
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
    for tag, sec in sections:
        if tag == "txl1":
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
                txl.append(sec[base + off : end].decode("ascii", "replace"))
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
        "materials": materials,
        "panes": panes,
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
        result.update(sourceLayout=LAYOUT_PATH, sourceArchive=archive.name, suitImages=images)
        (publish / "ui_game_003.json").write_text(
            json.dumps(result, indent=2) + "\n", encoding="utf-8"
        )
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, required=True, help="English game_board_EN.arc")
    parser.add_argument(
        "--out", type=Path, default=DEFAULT_OUTPUT, help="new local output directory"
    )
    args = parser.parse_args()
    try:
        result = extract(args.archive, args.out)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(f"Read {len(result['panes'])} player status panes and four suit images → {args.out}")


if __name__ == "__main__":
    main()
