"""Export static NW4R scene geometry from a local BRRES and scene pair."""

from __future__ import annotations

import argparse
import json
import math
import os
import struct
import subprocess
import tempfile
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

from board_converter.convert_frb import parse_frb
from export_fortune_street_models import (
    Material,
    Mesh,
    ModelData,
    read_model,
    read_shape,
    write_glb,
)
from fortune_street_scene_animation import collect_material_animations
from fortune_street_scene_materials import scene_materials
from fortune_street_textures import decode_texture
from import_fortune_street_graphics import (
    ImportFormatError,
    index_brres,
    validate_git_location,
    validate_output,
)

DEFAULT_OUTPUT = Path(__file__).resolve().parents[1] / ".runtime/fortune-street-board-scene"
IDENTITY = {
    "position": (0.0, 0.0, 0.0),
    "rotationDegrees": (0.0, 0.0, 0.0),
    "scale": (1.0, 1.0, 1.0),
}


@dataclass
class SceneNode:
    name: str
    value: str
    children: list[SceneNode] = field(default_factory=list)

    def child(self, name: str) -> SceneNode | None:
        matches = [node for node in self.children if node.name == name]
        if len(matches) > 1:
            raise ImportFormatError(f"{self.name} contains multiple {name} entries")
        return matches[0] if matches else None

    def get(self, name: str, default: str = "") -> str:
        node = self.child(name)
        return node.value if node is not None else default


def parse_scene_document(text: str) -> SceneNode:
    """Read the nested name/value form used by the game's scene files."""
    document = SceneNode("<document>", "")
    stack = [document]
    for line_number, line in enumerate(text.splitlines(), 1):
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        content = line.lstrip(" ")
        indentation = len(line) - len(content)
        key, separator, value = content.partition(":")
        level = indentation // 2
        if not separator or not key or "\t" in key or indentation % 2 or level >= len(stack):
            raise ImportFormatError(f"invalid scene field at line {line_number}")
        stack = stack[: level + 1]
        if stack[-1].value:
            raise ImportFormatError(f"scalar scene field has children at line {line_number}")
        node = SceneNode(key.strip(), value.strip())
        stack[-1].children.append(node)
        stack.append(node)

    root = document.child("Root")
    if root is None or root.value or root.get("__Type") != "Root":
        raise ImportFormatError("missing scene Root")
    return root


def mover_transform(owner: SceneNode) -> dict[str, tuple[float, float, float]]:
    mover = owner.child("TLMover")
    if mover is None:
        return IDENTITY.copy()

    transform = {}
    for key, field_name in (("position", "Trans"), ("rotationDegrees", "Rot"), ("scale", "Scale")):
        defaults = IDENTITY[key]
        node = mover.child(field_name)
        transform[key] = (
            defaults
            if node is None
            else tuple(
                float(node.get(axis, str(default)))
                for default, axis in zip(defaults, "XYZ", strict=True)
            )
        )
        if not all(math.isfinite(value) for value in transform[key]):
            raise ImportFormatError(f"{owner.name} has a non-finite {field_name}")
    return transform


def get_static_placements(scene: str) -> tuple[dict, list[dict]]:
    """Read visible TLModel records on automatically playing timelines."""
    root = parse_scene_document(scene)
    placements = []
    transform = IDENTITY.copy()
    root_movers = []
    for timeline in root.children:
        if timeline.get("__Type") != "TLItemRoot" or timeline.get("PlayType") != "AUTO":
            continue
        if timeline.child("TLMover") is not None:
            root_movers.append(timeline.name)
            transform = mover_transform(timeline)
        for node in timeline.children:
            if node.get("__Type") != "TLModel" or node.get("EntryDraw") != "1":
                continue
            file_name = node.get("Filename")
            if not file_name.endswith(".rmdl") or not file_name[:-5]:
                raise ImportFormatError(f"{node.name} is missing an MDL0 reference")
            animations = [
                {
                    "type": child.get("__Type"),
                    "source": child.get("Filename"),
                    "speed": float(child.get("AnimSpeed", "1")),
                    "startFrame": float(child.get("AnimStartFrame", "0")),
                    "loop": child.get("LoopType") == "ENDLESS",
                }
                for child in node.children
                if child.get("Filename")
            ]
            placements.append(
                {
                    "name": node.name,
                    "model": file_name[:-5],
                    "timeline": timeline.name,
                    **mover_transform(node),
                    "priority": int(node.get("Priority", "0")),
                    "animations": animations,
                }
            )
    if len(root_movers) > 1:
        raise ImportFormatError("multiple AUTO timelines set the global scene transform")
    if not placements:
        raise ImportFormatError("scene has no drawable TLModel records on an AUTO timeline")
    return transform, placements


def align_board_origin(frb: bytes, board: dict) -> tuple[float, float, float]:
    """Verify the web board differs from its planar FRB by a single translation."""
    source = parse_frb(frb)
    connected = {
        square_id
        for square in source.squares
        for waypoint in square.waypoints
        for square_id in (square.index, waypoint.from_id, *waypoint.to_ids)
    }
    centers = [
        (square.x / 16, square.y / 16) for square in source.squares if square.index in connected
    ]
    target = sorted(board["squares"], key=lambda square: square["id"])
    if len(centers) != len(target) or len(centers) < 3:
        raise ImportFormatError("FRB and board JSON have different connected-square counts")
    offsets = [
        (square["position"][0] - x, square["position"][1] - z)
        for (x, z), square in zip(centers, target, strict=True)
    ]
    x_origin, z_origin = offsets[0]
    if not all(
        math.isclose(x_origin, x, abs_tol=1e-7) and math.isclose(z_origin, z, abs_tol=1e-7)
        for x, z in offsets
    ):
        raise ImportFormatError("board JSON is not a translation of the FRB square centers")
    return x_origin, 0.0, z_origin


def gx_scene_widths(commands: bytes) -> list[int]:
    """Read primary indices and secondary UV strides from a GX setup display list."""
    registers = {}
    cursor = 0
    try:
        while cursor < len(commands):
            opcode = commands[cursor]
            cursor += 1
            if opcode == 0:
                continue
            if opcode == 0x08:
                register, value = struct.unpack_from(">BI", commands, cursor)
                registers[register] = value
                cursor += 5
            elif opcode == 0x10:
                count, _ = struct.unpack_from(">HH", commands, cursor)
                cursor += 4 + (count + 1) * 4
                if cursor > len(commands):
                    raise ImportFormatError("truncated GX XF setup command")
            else:
                raise ImportFormatError(f"unsupported GX setup command 0x{opcode:02x}")
        low, high, vat_a = (registers[key] for key in (0x50, 0x60, 0x70))
    except (KeyError, struct.error) as exc:
        raise ImportFormatError("incomplete GX vertex setup") from exc

    if low & 0x1FF:
        raise ImportFormatError("weighted geometry is unsupported by the static importer")
    modes = [(low >> bit) & 3 for bit in (9, 11, 13, 15)] + [
        (high >> bit) & 3 for bit in range(0, 16, 2)
    ]
    if 1 in modes[:5] or not modes[0] or not modes[1]:
        raise ImportFormatError("positions and normals must be indexed")
    if vat_a & (1 << 9):
        raise ImportFormatError("normal/binormal/tangent streams are unsupported")
    if modes[4] and not vat_a & (1 << 21):
        raise ImportFormatError("primary texture coordinates must contain both S and T")

    widths = [max(0, mode - 1) for mode in modes]
    # VAT B/C locate the secondary texture component count and numeric encoding.
    vat_b, vat_c = (registers.get(key, 0) for key in (0x80, 0x90))
    vat_fields = [(vat_b, shift) for shift in (0, 9, 18, 27)]
    vat_fields += [(vat_c, shift) for shift in (5, 14, 23)]
    for slot, (vat, shift) in enumerate(vat_fields, 5):
        if modes[slot] == 1:
            encoding = (vat >> (shift + 1)) & 7
            if encoding > 4:
                raise ImportFormatError("unsupported direct secondary UV encoding")
            count = 1 + ((vat >> shift) & 1)
            widths[slot] = count * (1, 1, 2, 2, 4)[encoding]
    return widths


def read_static_scene_shape(
    model: ModelData, shape: int, matrix: tuple[float, ...], name: str, material: Material
) -> Mesh:
    return read_shape(model, shape, matrix, name, material, widths_reader=gx_scene_widths)


def export_scene(
    archive_path: Path,
    scene_path: Path,
    output: Path,
    *,
    board_origin: tuple[float, float, float] = (0.0, 0.0, 0.0),
    animation_node: Path | None = None,
) -> dict:
    archive_path = archive_path.resolve()
    scene_path = scene_path.resolve()
    output = output.resolve()
    validate_output(archive_path, output)
    if output.is_relative_to(scene_path) or scene_path.is_relative_to(output):
        raise ValueError("output overlaps the source scene")
    archive = archive_path.read_bytes()
    scene = scene_path.read_text(encoding="utf-8")
    scene_transform, placements = get_static_placements(scene)
    sections = index_brres(archive)
    resources = {
        (entry["type"], entry["name"]): entry for group in sections for entry in group["entries"]
    }
    expected_models = dict.fromkeys(placement["model"] for placement in placements)
    clips = {name: set() for name in expected_models}
    for placement in placements:
        for animation in placement["animations"]:
            clip = animation["source"]
            if animation["type"] == "TLCharaAnim" and clip.endswith(".rcha"):
                clips[placement["model"]].add(clip[:-5])

    skipped = {}
    exported = {}
    exported_clips = {}
    animation_errors = {}
    pngs = {}

    output.parent.mkdir(parents=True, exist_ok=True)
    staging_parent = output.parent
    try:
        validate_git_location(staging_parent / ".fortune-street-staging")
    except ValueError:
        staging_parent = Path(tempfile.gettempdir()).resolve()
    with tempfile.TemporaryDirectory(prefix=".fortune-street-", dir=staging_parent) as directory:
        staging = Path(directory)
        validate_git_location(staging)
        if staging.stat().st_dev != output.parent.stat().st_dev:
            raise ValueError("output and private staging must be on the same filesystem")
        publish = staging / "scene"
        publish.mkdir()
        for number, model_name in enumerate(expected_models, 1):
            url = f"model-{number:03}.glb"
            asset = publish / url
            if animation_node is not None and clips[model_name]:
                authored_clips = sorted(clips[model_name])
                try:
                    convert_animated_scene_model(
                        animation_node, archive_path, model_name, authored_clips, staging / url
                    )
                except (OSError, ValueError, subprocess.SubprocessError) as exc:
                    animation_errors[model_name] = str(exc)
                else:
                    os.rename(staging / url, asset)
                    exported[model_name] = url
                    exported_clips[model_name] = authored_clips
                    continue
            try:
                model = resources["MDL0", model_name]
                meshes = read_model(
                    archive, model["offset"], model["size"], shape_reader=read_static_scene_shape
                )
                for mesh in meshes:
                    texture = mesh.material.texture
                    if texture is not None and texture not in pngs:
                        pngs[texture] = decode_texture(
                            archive, resources["TEX0", texture]["offset"]
                        )
                glb = write_glb(model_name, meshes, pngs)
            except KeyError as exc:
                skipped[model_name] = f"missing resource {exc.args[0]!r}"
                continue
            except ValueError as exc:
                skipped[model_name] = str(exc)
                continue
            asset.write_bytes(glb)
            exported[model_name] = url
        if not exported:
            raise ImportFormatError(f"no scene models could be exported: {skipped}")

        native_materials = scene_materials(archive, resources, exported, scene)
        (publish / "materials.json").write_text(
            json.dumps(native_materials, separators=(",", ":"), allow_nan=False) + "\n",
            encoding="utf-8",
        )
        manifest = {
            "schemaVersion": 1,
            "archive": archive_path.name,
            "scene": scene_path.name,
            "sceneTransform": scene_transform,
            "boardOrigin": board_origin,
            **collect_material_animations(archive, resources, placements),
            "objects": [
                {**placement, "url": exported[placement["model"]]}
                for placement in placements
                if placement["model"] in exported
            ],
            "animationFrameRate": 60,
            "exportedClips": exported_clips,
            "unsupportedAnimations": animation_errors,
            "unsupportedModels": [
                {"model": model, "reason": reason} for model, reason in skipped.items()
            ],
            "coverage": {
                "sourceModels": len(expected_models),
                "exportedModels": len(exported),
                "sourcePlacements": len(placements),
                "exportedPlacements": sum(
                    placement["model"] in exported for placement in placements
                ),
                "animationReferences": dict(
                    Counter(animation["type"] for p in placements for animation in p["animations"])
                ),
                "animatedModels": len(exported_clips),
                "animationPlayback": bool(exported_clips),
                "materialMode": "native-gx-with-primary-texture-fallback",
                "nativeMaterialDefinitions": len(native_materials["materialsByName"]),
            },
        }
        (publish / "scene.json").write_text(
            json.dumps(manifest, indent=2, allow_nan=False) + "\n", encoding="utf-8"
        )
        os.rename(publish, output)
    return manifest


def convert_animated_scene_model(
    node: Path, archive: Path, name: str, clips: list[str], output: Path
) -> None:
    exporter = Path(__file__).with_name("export_fortune_street_characters.mjs")
    command = [
        str(node),
        str(exporter),
        "--archive",
        str(archive),
        "--model",
        name,
        "--scene-model",
    ]
    for clip in clips:
        command.extend(("--clip", clip))
    command.extend(("--out", str(output)))
    process = subprocess.run(command, capture_output=True, text=True, timeout=120, check=False)
    if process.returncode:
        raise ImportFormatError(
            process.stderr.strip().splitlines()[0]
            if process.stderr.strip()
            else "animated GLB exporter failed"
        )
    if output.stat().st_size < 12:
        raise ImportFormatError("animated GLB exporter returned a truncated file")
    with output.open("rb") as glb:
        if glb.read(4) != b"glTF":
            raise ImportFormatError("animated exporter did not return binary glTF")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Export local NW4R scene models and placements into a browser manifest.",
        epilog=(
            "Exports supported geometry and primary textures from AUTO timeline TLModels. "
            "Supply a Node runtime to enable the optional local MDL0/CHR0 exporter. "
            "See scene.json for coverage. The material preview supports TEX0 SRT and MAT0 CLR; "
            "secondary GX stages are outside scope."
        ),
    )
    parser.add_argument("archive", type=Path, help="imported English background .brres")
    parser.add_argument("scene", type=Path, help="corresponding .scene file")
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT, help="new local destination")
    parser.add_argument(
        "--animation-node", type=Path, help="Node executable for optional CHR0 playback"
    )
    parser.add_argument(
        "--layout-frb", type=Path, help="original planar board used to check origin"
    )
    parser.add_argument("--board-json", type=Path, help="corresponding converted web board")
    args = parser.parse_args()
    if (args.layout_frb is None) != (args.board_json is None):
        parser.error("--layout-frb and --board-json must be provided together")
    try:
        origin = (0.0, 0.0, 0.0)
        if args.layout_frb is not None:
            origin = align_board_origin(
                args.layout_frb.read_bytes(), json.loads(args.board_json.read_text())
            )
        manifest = export_scene(
            args.archive,
            args.scene,
            args.output,
            board_origin=origin,
            animation_node=args.animation_node,
        )
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    coverage = manifest["coverage"]
    print(
        f"Exported {coverage['exportedModels']}/{coverage['sourceModels']} models and "
        f"{coverage['exportedPlacements']}/{coverage['sourcePlacements']} placements "
        f"to {args.output.resolve() / 'scene.json'}"
    )


if __name__ == "__main__":
    main()
