"""Build standalone game assets and editable scenes from explicit meshes."""

import argparse
import importlib
import json
import struct
import sys
from pathlib import Path

import bpy
from mathutils import Vector as V

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here))
from sculpt import finish, initialize, linear  # noqa: E402

OUT = here.parents[2] / "web" / "public" / "atlas" / "realms"
OUT.mkdir(exist_ok=True, parents=True)
WORLDS = {
    "storm-plains": ("8494b3", "fff1be", "b498ff"),
    "frostfire": ("adcbeb", "ffe3b4", "b8efff"),
    "sky-harbor": ("ffdab2", "ffedb9", "ffa980"),
    "coral": ("69bad8", "dbf9ff", "8fffe0"),
    "moon-garden": ("7c81b8", "ffe1f8", "87daff"),
    "pirate-cove": ("7574af", "ffd9b2", "96dcff"),
    "crystal-forge": ("81599d", "ffd4a8", "a7e4ff"),
    "aurora": ("7997bb", "bcdafa", "7affdb"),
    "dragon-bones": ("bfd4dc", "fff0c9", "ffe4a1"),
}


def new(name, data, position, aim):
    o = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(o)
    o.location = position
    o.rotation_euler = (V(aim) - V(position)).to_track_quat("-Z", "Y").to_euler()
    return o


def studio(scene, name, preview):
    sky, day, rim = WORLDS[name]
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 3 if preview else 6
    scene.cycles.max_bounces = 1
    scene.cycles.use_denoising = True
    scene.render.threads_mode = "FIXED"
    scene.render.threads = 2
    scene.render.resolution_x = 1024 if preview else 1600
    scene.render.resolution_y = 576 if preview else 900
    scene.render.resolution_percentage = 100
    scene.render.use_stamp_filename = False
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.exposure = -0.34
    scene.world = bpy.data.worlds.new("Sky")
    scene.world.use_nodes = True
    bg = scene.world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (*linear(sky), 1)
    bg.inputs["Strength"].default_value = 0.9
    for i, (c, energy, loc) in enumerate(
        [(day, 3.2, (-18, -28, 48)), (rim, 1.9, (17, 30, 36)), ("bbcafe", 0.65, (20, -8, 20))]
    ):
        sun = bpy.data.lights.new(f"Source {i}", "SUN")
        sun.color = linear(c)
        sun.angle = 0.23
        sun.energy = energy
        new(sun.name, sun, loc, (0, 0, 0))
    return new("Gallery", bpy.data.cameras.new("Camera"), (0, -62, 46), (0, 3, 7))


def verify(filename):
    data = filename.read_bytes()
    assert data[:4] == b"glTF"
    gltf = json.loads(data[20 : 20 + struct.unpack_from("<I", data, 12)[0]])
    prims = [p for m in gltf["meshes"] for p in m["primitives"]]
    assert all("COLOR_0" in p["attributes"] for p in prims)
    triangles = sum(gltf["accessors"][p["indices"]]["count"] // 3 for p in prims)
    nodes = [n["name"] for n in gltf["nodes"]]
    print(
        f"CHECKED {filename.name} {len(data)} bytes {triangles} triangles "
        f"{len(prims)} batches {nodes}",
        flush=True,
    )


def build(name, preview, check, sources_only):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version = 0
    scene = bpy.context.scene
    scene.name = name
    initialize(2527 + list(WORLDS).index(name))
    importlib.import_module(name.replace("-", "_")).compose()
    finish()
    if check:
        print(f"Generated {name} with {len(scene.objects)} meshes")
        return
    if not preview and not sources_only:
        path = OUT / (name + ".glb")
        bpy.ops.export_scene.gltf(
            filepath=str(path),
            export_format="GLB",
            export_vertex_color="ACTIVE",
            export_all_vertex_colors=True,
            export_normals=True,
            export_yup=True,
            export_animations=False,
        )
        verify(path)
    cam = studio(scene, name, preview)
    cam.data.lens = 34
    scene.camera = cam
    target = here if not preview else here.parents[2] / ".runtime" / "atlas-wilds"
    target.mkdir(exist_ok=True, parents=True)
    scene.render.filepath = "//" + name + ".png"
    if not preview:
        for screen in bpy.data.screens:
            for area in screen.areas:
                for space in area.spaces:
                    if space.type == "FILE_BROWSER" and space.params is not None:
                        # Factory workspaces may include the build user's home directory.
                        space.params.directory = b"/" * len(space.params.directory)
                        space.params.directory = b"//"
                if area.type == "VIEW_3D":
                    area.spaces.active.region_3d.view_perspective = "CAMERA"
                    area.spaces.active.shading.color_type = "VERTEX"
        bpy.ops.wm.save_as_mainfile(
            filepath=str(here / (name + ".blend")), compress=True, relative_remap=False
        )
    if sources_only:
        return
    scene.render.filepath = str(target / (name + ".png"))
    bpy.ops.render.render(write_still=True)
    # Validate the part of the ground seen through the real board.
    scene.render.filepath = str(
        here.parents[2] / ".runtime" / "atlas-wilds" / (name + "-detail.png")
    )
    cam.location = (0, -19.88, 40.7)
    cam.rotation_euler = (V((0, -2.5, 12.8)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = 32
    scene.render.resolution_x = 800
    scene.render.resolution_y = 450
    scene.cycles.samples = 3
    bpy.ops.render.render(write_still=True)


parser = argparse.ArgumentParser(description=__doc__)
mode = parser.add_mutually_exclusive_group()
mode.add_argument(
    "--preview", action="store_true", help="Only render reduced-size proofs under .runtime"
)
mode.add_argument(
    "--check", action="store_true", help="Generate and validate Blender meshes in memory"
)
mode.add_argument("--sources-only", action="store_true", help="Rebuild the editable scenes only")
parser.add_argument("worlds", nargs="*", help="World slugs, defaults to all nine")
args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else [])
unknown = set(args.worlds).difference(WORLDS)
if unknown:
    parser.error(f"Unknown worlds: {', '.join(sorted(unknown))}")
for slug in args.worlds or WORLDS:
    build(slug, args.preview, args.check, args.sources_only)
