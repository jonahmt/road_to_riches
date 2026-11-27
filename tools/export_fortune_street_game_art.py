"""Export the map atlas and illustrations used in a local Castle Trodain match."""

import argparse
import csv
import json
from pathlib import Path

from fortune_street_textures import decode_texture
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
        panel = files / "game/ui_game_chance_panel.cmpres"
        (publish / "venture-back.png").write_bytes(archive_texture(panel, "ui_chance_panel00b"))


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
