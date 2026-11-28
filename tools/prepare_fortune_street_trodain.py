"""Prepare the optional Castle Trodain assets from a local US Wii extract."""

from __future__ import annotations

import argparse
import fcntl
import json
import os
import shutil
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

from export_fortune_street_game_art import export_art
from export_fortune_street_models import TRODAIN_MODELS, export_models
from export_fortune_street_scene import align_board_origin, export_scene
from fortune_street_materials import decode_archive
from fortune_street_ui import extract as extract_suits
from fortune_street_ui import extract_play_ui_bundle
from import_fortune_street_audio import export_audio
from import_fortune_street_graphics import (
    import_graphics,
    read_game_camera,
    validate_git_location,
)

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT / "tools"
RUNTIME = ROOT / ".runtime"
REFERENCE = RUNTIME / "char-export-reference"
REFERENCE_COMMIT = "66211a5d3a61178f9f3a674474040b08a1b41636"
BUNDLES = (
    "fortune-street-graphics",
    "fortune-street-trodain",
    "fortune-street-board-scene",
    "fortune-street-ui",
    "fortune-street-ui-native",
    "fortune-street-game-art",
    "fortune-street-audio",
    "fortune-street-models",
    "fortune-street-materials",
    "fortune-street-characters",
)
ROSTER = ("ch_mii_01", "ch_nt_ddk", "ch_nt_ctr", "ch_nt_dkk", "guest-b-head")
SETUP = f"""Run these separately from the checkout root to install the pinned dependencies:
  pnpm --dir web install --frozen-lockfile
  git clone https://github.com/WiiListZ/mkwii-advanced-editor.git .runtime/char-export-reference
  git -C .runtime/char-export-reference checkout --detach {REFERENCE_COMMIT}
  ln -s ../../web/node_modules .runtime/char-export-reference/node_modules"""


def check_dependencies(node: Path) -> None:
    if not node.is_file() or not os.access(node, os.X_OK):
        raise ValueError(f"Node.js 20.19+ (20.x) or 22.12+ is required (use --node PATH)\n{SETUP}")
    version = subprocess.check_output([node, "--version"], text=True).strip()
    release = tuple(int(field) for field in version.removeprefix("v").split(".")[:2])
    if not ((20, 19) <= release < (21, 0) or release >= (22, 12)):
        raise ValueError(f"Node.js 20.19+ (20.x) or 22.12+ is required; found {version}")
    required = (
        "node_modules/three/package.json",
        "web/js/formats/brres.js",
        "web/js/editor/brresmodel.js",
        "web/js/editor/brres-export.js",
    )
    result = subprocess.run(
        ["git", "-C", REFERENCE, "rev-parse", "--verify", "HEAD"],
        capture_output=True,
        text=True,
        check=False,
    )
    if (
        not (REFERENCE / ".git").exists()
        or result.returncode
        or result.stdout.strip() != REFERENCE_COMMIT
        or any(not (REFERENCE / path).is_file() for path in required)
    ):
        raise ValueError(f"Missing or mismatched local animated BRRES exporter.\n{SETUP}")


def build_bundles(dump: Path, staging: Path, node: Path, portrait: Path | None) -> None:
    files = dump / "files"
    print("Exporting interface graphics and artwork", flush=True)
    export_interface(dump, staging, portrait)
    export_art(dump, staging / "fortune-street-game-art")
    export_audio(dump, staging / "fortune-street-audio")

    imported = staging / "fortune-street-graphics"
    import_graphics(dump, imported, [])
    archive = imported / "game/langEN/game_board_EN.brres"
    scene = imported / "scene/bg101.scene"
    print("Exporting board objects and scenery", flush=True)
    export_models(
        archive,
        staging / "fortune-street-trodain",
        TRODAIN_MODELS,
        scene=scene,
        animation_node=node,
    )
    board_origin = align_board_origin(
        (files / "param/torodeen.frb").read_bytes(),
        json.loads((ROOT / "boards/conversion_tests/trodain/trodain.json").read_text()),
    )
    scene_manifest = export_scene(
        imported / "bg/langEN/bg101_EN.brres",
        scene,
        staging / "fortune-street-board-scene",
        board_origin=board_origin,
        animation_node=node,
    )
    for key in ("unsupportedAnimations", "unsupportedModels", "unsupportedMaterialAnimations"):
        if scene_manifest[key]:
            raise ValueError(
                f"Castle Trodain scene export is incomplete ({key}): {scene_manifest[key]}"
            )

    export_models(archive, staging / "fortune-street-models")
    materials = staging / "fortune-street-materials"
    materials.mkdir()
    (materials / "materials.json").write_text(
        json.dumps(decode_archive(archive, imported / "scene/bg001.scene"), allow_nan=False),
        encoding="utf-8",
    )

    print("Exporting animated actors", flush=True)
    actors = staging / "fortune-street-characters"
    export_roster(dump, actors, node)
    for name in ROSTER:
        with (actors / f"{name}.glb").open("rb") as model:
            if model.read(4) != b"glTF":
                raise ValueError(f"expected a binary glTF for {name}")


def export_interface(dump: Path, staging: Path, portrait: Path | None) -> None:
    files = dump / "files"
    native_ui = staging / "fortune-street-ui-native"
    archive = files / "game/langEN/game_board_EN.arc"
    extract_suits(archive, staging / "fortune-street-ui")
    extract_play_ui_bundle(
        archive,
        native_ui,
        portrait_archive_root=files / "game",
        font_root=files / "font",
    )
    if portrait is None:
        return
    content = portrait.read_bytes()
    if not content.startswith(b"\x89PNG\r\n\x1a\n") or len(content) < 24:
        raise ValueError(f"Guest portrait must be a PNG: {portrait}")
    image = native_ui / "portraits/guest-b.png"
    image.write_bytes(content)
    manifest_path = native_ui / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest["portraits"]["guest-b"] = {
        "name": "Guest B",
        "path": "portraits/guest-b.png",
        "source": "local capture",
    }
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")


def export_roster(dump: Path, actors: Path, node: Path) -> None:
    subprocess.run(
        [
            "bash",
            TOOLS / "export_fortune_street_trodain_characters.sh",
            dump,
            "--output",
            actors,
            "--node",
            node,
        ],
        cwd=ROOT,
        env={**os.environ, "PYTHON": sys.executable},
        check=True,
    )


def publish_bundles(staging: Path, output: Path) -> None:
    # The existing converters record absolute provenance in their manifests.
    # Rewrite paths within the staging directory before moving them into place.
    prefixes = {
        (
            json.dumps(staging.as_posix() + "/", ensure_ascii=ascii_only)[1:-1],
            json.dumps(output.as_posix() + "/", ensure_ascii=ascii_only)[1:-1],
        )
        for ascii_only in (False, True)
    }
    for manifest in staging.rglob("*.json"):
        data = updated = manifest.read_text(encoding="utf-8")
        for old, new in prefixes:
            updated = updated.replace(old, new)
        if updated != data:
            manifest.write_text(updated, encoding="utf-8")
    if missing := [name for name in BUNDLES if not (staging / name).is_dir()]:
        raise ValueError(f"export did not produce all expected bundles: {', '.join(missing)}")
    backups = staging / "previous"
    backups.mkdir()
    retired = []
    published = []
    try:
        for name in BUNDLES:
            target = output / name
            if target.exists():
                target.rename(backups / name)
                retired.append(name)
            (staging / name).rename(target)
            published.append(name)
    except BaseException:
        for name in reversed(published):
            (output / name).rename(staging / name)
        for name in reversed(retired):
            (backups / name).rename(output / name)
        raise


def prepare(dump: Path, output: Path, node: Path, portrait: Path | None) -> None:
    dump = dump.resolve()
    output = output.resolve()
    if dump.is_relative_to(output) or output.is_relative_to(dump):
        raise ValueError("output and Wii extract directories must not overlap")
    if read_game_camera(dump) is None:
        raise ValueError(f"expected the verified US Fortune Street (ST7E01) extract at {dump}")
    check_dependencies(node)
    validate_git_location(output)
    validate_git_location(output / ".prepare-trodain-staging")
    output.mkdir(parents=True, exist_ok=True)
    with (output / ".prepare-fortune-street-trodain.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        for name in BUNDLES:
            target = output / name
            if target.is_symlink() or (target.exists() and not target.is_dir()):
                raise ValueError(f"expected a directory for existing generated output {target}")
        existing_portrait = output / "fortune-street-ui-native/portraits/guest-b.png"
        if portrait is None and existing_portrait.is_file():
            portrait = existing_portrait
        staging = Path(tempfile.mkdtemp(prefix=".prepare-trodain-", dir=output))
        succeeded = False
        try:
            build_bundles(dump, staging, node, portrait)
            publish_bundles(staging, output)
            succeeded = True
        finally:
            backups = staging / "previous"
            if succeeded or not backups.is_dir() or not any(backups.iterdir()):
                shutil.rmtree(staging)
            else:
                print(f"Local recovery directory preserved at {staging}", file=sys.stderr)


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__,
        epilog=SETUP,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("dump", type=Path, help="your extracted VANILLA-FILES directory")
    parser.add_argument(
        "--output-root",
        type=Path,
        default=RUNTIME,
        help="bundle root for staging or verification (default: checkout/.runtime, used by Vite)",
    )
    parser.add_argument("--node", type=Path, help="Node.js executable (default: find node on PATH)")
    parser.add_argument("--guest-portrait", type=Path, help="optional PNG from a local capture")
    args = parser.parse_args()
    try:
        node = args.node or Path(shutil.which("node") or "/nonexistent/node")
        prepare(args.dump, args.output_root, node.resolve(), args.guest_portrait)
    except (OSError, ValueError, struct.error, subprocess.SubprocessError) as exc:
        parser.exit(2, f"Castle Trodain preparation failed: {exc}\n")
    print(f"Prepared Castle Trodain assets in {args.output_root.resolve()}")


if __name__ == "__main__":
    main()
