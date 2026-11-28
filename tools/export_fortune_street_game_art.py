"""Export the map atlas and illustrations used in a local Castle Trodain match."""

import argparse
import csv
import json
import struct
from pathlib import Path

from fortune_street_textures import (
    _decode_i8,
    _decode_ia8,
    _decode_rgb5a3,
    _encode_png,
    decode_texture,
)
from fortune_street_ui import decode_tpl_ui, read_u8
from import_fortune_street_graphics import (
    decompress_lz11,
    index_brres,
    staged_output,
    validate_output,
)

ROOT = Path(__file__).resolve().parents[1]
# Card 005 on our server awards a Suit Yourself card. Wii card 089 depicts that award.
CARD_ART = {1: 1, 2: 2, 3: 3, 4: 4, 5: 89}


def export_art(dump: Path, output: Path) -> None:
    validate_output(dump.resolve(), output.resolve())
    files = dump / "files"
    ui = read_u8((files / "game/langEN/game_board_EN.arc").read_bytes())
    with staged_output(output) as publish:
        (publish / "minimap.png").write_bytes(decode_tpl_ui(ui["arc/timg/ui_minimap_icon_ja.tpl"]))
        (publish / "venture-frame.png").write_bytes(
            decode_tpl_ui(ui["arc/timg/ui_chancecard_slot.tpl"])
        )
        for name in (
            "ui_chance_card_w01",
            "ui_chance_card_w02",
            "ui_chance_card_w03",
            "ui_chance_card_w04",
            "ui_chance_card_01",
        ):
            (publish / f"{name}.png").write_bytes(decode_tpl_ui(ui[f"arc/timg/{name}.tpl"]))
        (publish / "stock-certificate.png").write_bytes(decode_tpl_ui(ui["arc/timg/ui_kabu_s.tpl"]))
        for name in (
            "ui_levelup01_ja", "ui_ya_06", "ui_kabu_yaji_01", "ui_botan_01", "ui_botan_02",
        ):
            (publish / f"{name}.png").write_bytes(decode_tpl_ui(ui[f"arc/timg/{name}.tpl"]))
        for frame in (13, 16):
            (publish / f"finance-window-{frame}.png").write_bytes(window_frame(ui, frame))
        for rank in range(1, 8):
            key = f"ui_shop_s_{rank:02}"
            (publish / f"shop-{rank}.png").write_bytes(decode_tpl_ui(ui[f"arc/timg/{key}.tpl"]))
        (publish / "rank.png").write_bytes(decode_tpl_ui(ui["arc/timg/ui_shop_rank.tpl"]))
        with (files / "localize/ui_message.en.csv").open(encoding="utf-8-sig", newline="") as text:
            messages = dict(csv.reader(text))
        names = {}
        for value in range(10, 1001, 10):
            label = messages.get(str(5332 + value // 10), "")
            if label and not label.startswith("<"):
                names[str(value)] = label
        (publish / "shop-names.json").write_text(json.dumps(names), encoding="utf-8")
        for card, image in CARD_ART.items():
            path = files / f"chance_card/langEN/ui_chancecard_{image:03}_EN.cmpres"
            resource = f"ui_chancecard_{image:03}_ja"
            (publish / f"card-{card}.png").write_bytes(archive_texture(path, resource))
        effects = (files / "effect/Itasuto_Effects.breft").read_bytes()
        for name, filename in (("tx_Star20_sk", "die-glint"), ("tx_Star21_sk", "die-star")):
            (publish / f"{filename}.png").write_bytes(effect_texture(effects, name))
        panel = files / "game/ui_game_chance_panel.cmpres"
        (publish / "venture-back.png").write_bytes(archive_texture(panel, "ui_chance_panel00b"))


def window_frame(archive: dict[str, bytes], frame: int) -> bytes:
    """Join the four NW4R window corners for a stretchable CSS border image."""
    corners = []
    for suffix in "abcd":
        data = archive[f"arc/timg/ui_window_{frame}{suffix}.tpl"]
        table = struct.unpack_from(">I", data, 8)[0]
        header = struct.unpack_from(">I", data, table)[0]
        height, width, fmt, offset = struct.unpack_from(">HHII", data, header)
        if (width, height, fmt) != (32, 32, 3) or len(data) < offset + 2048:
            raise ValueError(f"unexpected dimensions or format for window {frame}{suffix}")
        corners.append(_decode_ia8(data[offset : offset + 2048], width, height))
    pixels = [corners[(y // 32) * 2 + x // 32][(y % 32) * 32 + x % 32]
              for y in range(64) for x in range(64)]
    return _encode_png(64, 64, pixels)


def effect_texture(data: bytes, texture: str) -> bytes:
    """Decode IA8 and paletted C8 textures used by the original dice emitters."""
    if len(data) < 32 or data[:4] != b"REFT":
        raise ValueError("invalid effect texture archive")
    base = 24 + struct.unpack_from(">I", data, 24)[0]
    cursor = base + 8
    for _ in range(struct.unpack_from(">H", data, base + 4)[0]):
        length = struct.unpack_from(">H", data, cursor)[0]
        cursor += 2
        name = data[cursor : cursor + length]
        cursor += length
        offset, size = struct.unpack_from(">II", data, cursor)
        cursor += 8
        if name != texture.encode("ascii") + b"\0":
            continue
        entry = base + offset
        width, height, byte_count, fmt = struct.unpack_from(">HHIB", data, entry + 4)
        start = entry + 0x40
        end = start + byte_count
        if not width or not height or size < byte_count or start + size > len(data):
            raise ValueError("invalid effect texture dimensions or payload")
        pixels = data[start:end]
        if fmt == 3 and byte_count == ((width + 3) // 4) * ((height + 3) // 4) * 32:
            colors = _decode_ia8(pixels, width, height)
        elif fmt == 9 and byte_count == ((width + 7) // 8) * ((height + 3) // 4) * 32:
            palette_format, entries, palette_size = struct.unpack_from(">BHI", data, entry + 13)
            if (
                palette_format != 2
                or entries * 2 != palette_size
                or byte_count + palette_size > size
            ):
                raise ValueError("invalid RGB5A3 effect palette")
            packed_palette = data[end : end + palette_size]
            palette = [_decode_rgb5a3(v) for (v,) in struct.iter_unpack(">H", packed_palette)]
            indices = [rgba[0] for rgba in _decode_i8(pixels, width, height)]
            if not palette or max(indices) >= len(palette):
                raise ValueError("effect texture palette index out of range")
            colors = [palette[index] for index in indices]
        else:
            raise ValueError(f"unsupported format or dimensions for {texture}")
        return _encode_png(width, height, colors)
    raise ValueError(f"missing effect texture {texture}")


def archive_texture(path: Path, name: str) -> bytes:
    archive = decompress_lz11(path.read_bytes())
    for group in index_brres(archive):
        for entry in group["entries"]:
            if entry["type"] == "TEX0" and entry["name"] == name:
                return decode_texture(archive, entry["offset"])
    raise ValueError(f"{path.name} is missing {name}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dump", type=Path, help="extracted VANILLA-FILES directory")
    parser.add_argument("--output", type=Path, default=ROOT / ".runtime/fortune-street-game-art")
    args = parser.parse_args()
    try:
        export_art(args.dump, args.output.resolve())
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
