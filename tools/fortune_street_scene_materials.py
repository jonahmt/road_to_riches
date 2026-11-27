"""Generate the optional Wii material sidecar for locally imported scenery."""

from __future__ import annotations

import base64
import struct

from fortune_street_materials import _read_model_materials, decode_scene_lighting
from fortune_street_textures import decode_texture
from import_fortune_street_graphics import ImportFormatError


def scene_materials(archive: bytes, resources: dict, models: dict, scene: str) -> dict:
    textures = {
        name: {**resource, **texture_dimensions(archive, resource["offset"])}
        for (kind, name), resource in resources.items()
        if kind == "TEX0"
    }
    definitions = {}
    texture_images = {}
    skipped = {}
    try:
        lighting = decode_scene_lighting(scene, "source scene")
    except ImportFormatError:
        lighting = {"lights": []}

    for name in models:
        try:
            materials = _read_model_materials(
                archive, resources["MDL0", name], textures, "source scene archive"
            )
        except (ImportFormatError, KeyError, struct.error) as exc:
            skipped[name] = str(exc)
            continue
        for material in materials:
            key = f"{name}/{material['name']}"
            try:
                for sampler in material["samplers"]:
                    texture_name = sampler["textureName"]
                    if texture_name in texture_images:
                        continue
                    png = decode_texture(archive, textures[texture_name]["offset"])
                    texture_images[texture_name] = {
                        "pngDataUrl": "data:image/png;base64,"
                        + base64.b64encode(png).decode("ascii")
                    }
            except (ImportFormatError, KeyError, ValueError, struct.error) as exc:
                skipped[key] = str(exc)
                continue
            definitions[key] = material

    return {
        "schemaVersion": 1,
        "lighting": lighting,
        "materialsByName": definitions,
        "texturesByName": texture_images,
        "skipped": skipped,
    }


def texture_dimensions(archive: bytes, offset: int) -> dict:
    width, height = struct.unpack_from(">HH", archive, offset + 0x1C)
    return {"width": width, "height": height}
