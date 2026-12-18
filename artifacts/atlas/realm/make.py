"""Build editable scenes, glTF and previews in Blender. See design/atlas_realm.md."""

import sys
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from autumn import autumn
from clockwork import clockwork
from glasshouse import glasshouse
from hall import hall
from opera import opera
from river import river
from shrine import shrine
from ski import ski
from studio import build, root
from toy import toy

scenes = {
    "opera": (opera, 0.86, "efe6ff"),
    "toy-railway": (toy, 0.82, "fff6dc"),
    "autumn-fair": (autumn, 0.91, "fff0dc"),
    "glasshouse": (glasshouse, 0.75, "f5ffec"),
    "clockwork": (clockwork, 0.88, "ffe9d3"),
    "shrine": (shrine, 0.83, "ffefe7"),
    "ski-resort": (ski, 0.67, "e4f4ff"),
    "great-hall": (hall, 0.96, "e7e6ff"),
    "river-town": (river, 0.95, "e5efff"),
}

if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    for slug, (generator, ambient, sky) in scenes.items():
        if args and slug not in args and "all" not in args:
            continue
        scene = build(slug, generator, ambient, sky)
        if "nopic" not in args:
            bpy.ops.render.render(write_still=True)
        if "angles" in args:
            for name in ("Overhead", "Play"):
                scene.camera = bpy.data.objects[name]
                scene.render.filepath = str(
                    root.parents[2] / ".runtime/atlas-realm" / (slug + "-" + name + ".png")
                )
                bpy.ops.render.render(write_still=True)

    if "sheet" in args:
        from sheet import contact

        contact()
        if "angles" in args:
            contact("-Play")
            contact("-Overhead")
