"""Assemble a 3 x 3 contact sheet from Blender's stage or gameplay camera renders."""

from pathlib import Path

import bpy
import numpy as np

root = Path(__file__).resolve().parent
scratch = root.parents[2] / ".runtime/atlas-realm"
slugs = (
    "river-town",
    "great-hall",
    "ski-resort",
    "shrine",
    "clockwork",
    "glasshouse",
    "autumn-fair",
    "toy-railway",
    "opera",
)


def contact(angle=""):
    width, height, margin = 696, 428, 8
    sx = width * 3 + 4 * margin
    sy = height * 3 + 4 * margin
    buf = np.empty((sy, sx, 4), dtype=np.float32)
    buf[:] = (0.069, 0.08, 0.12, 1)
    for i, slug in enumerate(slugs):
        path = (scratch if angle else root) / (slug + angle + ".png")
        img = bpy.data.images.load(str(path))
        assert tuple(img.size) == (2 * width, 2 * height)
        img.scale(width, height)
        x = margin + (width + margin) * (i % 3)
        y = margin + (height + margin) * (2 - i // 3)
        pixels = np.empty(width * height * 4, dtype=np.float32)
        img.pixels.foreach_get(pixels)
        buf[y : y + height, x : x + width] = pixels.reshape(height, width, 4)
        bpy.data.images.remove(img)
    sheet = bpy.data.images.new("Contact sheet", sx, sy, alpha=False)
    sheet.pixels.foreach_set(buf.ravel())
    sheet.filepath_raw = str(root / ("contact" + angle.lower() + ".jpg"))
    sheet.file_format = "JPEG"
    sheet.save()
    bpy.data.images.remove(sheet)
