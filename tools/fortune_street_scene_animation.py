"""Read the primary sampler and material-color channels used by NW4R scenes."""

from __future__ import annotations

import math
import struct
from dataclasses import dataclass

from import_fortune_street_graphics import ImportFormatError, read_dictionary


@dataclass(frozen=True)
class AnimationBlock:
    archive: bytes
    offset: int
    end: int

    def read(self, fmt: str, offset: int) -> tuple:
        fmt = ">" + fmt
        if not self.offset <= offset <= self.end - struct.calcsize(fmt):
            raise ImportFormatError("scene animation exceeds its archive section")
        return struct.unpack_from(fmt, self.archive, offset)

    def mats(self, count: int) -> list[tuple[str, int]]:
        (offset,) = self.read("I", self.offset + 0x10)
        absolute = self.offset + offset
        if not offset or absolute >= self.end:
            raise ImportFormatError("scene animation material dictionary is missing")
        materials = read_dictionary(self.archive, absolute, self.end)
        if count != len(materials):
            raise ImportFormatError("scene animation material count disagrees with dictionary")
        return materials


def read_curve(block: AnimationBlock, at: int, constant: bool) -> float | list[tuple]:
    if constant:
        (value,) = block.read("f", at)
        if not math.isfinite(value):
            raise ImportFormatError("non-finite SRT0 constant")
        return value
    (offset,) = block.read("I", at)
    if not offset:
        raise ImportFormatError("missing SRT0 curve")
    start = at + offset
    count, _ = block.read("H2xf", start)
    if count < 1 or count * 12 > block.end - (start + 8):
        raise ImportFormatError("invalid SRT0 keyframe count")
    keys = [block.read("3f", start + 8 + i * 12) for i in range(count)]
    if not all(math.isfinite(value) for key in keys for value in key):
        raise ImportFormatError("non-finite SRT0 keyframe")
    if any(a[0] >= b[0] for a, b in zip(keys, keys[1:])):
        raise ImportFormatError("SRT0 frames are not strictly ascending")
    return keys


def read_primary_srt(archive: bytes, entry: dict) -> dict:
    start = entry["offset"]
    block = AnimationBlock(archive, start, start + entry["size"])
    (version,) = block.read("I", start + 8)
    if version not in (4, 5):
        raise ImportFormatError(f"unsupported SRT0 version {version}")
    info = start + (0x18 if version == 5 else 0x14)
    last_frame, count, mode, loop = block.read("HHII", info + 8)
    if mode != 0:
        raise ImportFormatError(f"unsupported SRT0 texture matrix mode {mode}")
    materials = {}
    for name, material in block.mats(count):
        texture_flags, _ = block.read("II", material + 4)
        if not texture_flags & 1:
            continue
        (offset,) = block.read("I", material + 0x0C)
        at = material + offset
        (flags,) = block.read("I", at)
        cursor = at + 4

        def channel(bit: int) -> float | list[tuple]:
            nonlocal cursor
            result = read_curve(block, cursor, bool(flags & bit))
            cursor += 4
            return result

        scale_s = 1 if flags & 0x02 else channel(0x20)
        scale_t = scale_s if flags & 0x10 else channel(0x40)
        rotation = 0 if flags & 0x04 else channel(0x80)
        translate_s, translate_t = (0, 0) if flags & 0x08 else (channel(0x100), channel(0x200))
        materials[name] = [scale_s, scale_t, rotation, translate_s, translate_t]
    return {"lastFrame": last_frame, "loop": bool(loop), "materials": materials}


def read_primary_color(archive: bytes, entry: dict) -> dict:
    start = entry["offset"]
    block = AnimationBlock(archive, start, start + entry["size"])
    (version,) = block.read("I", start + 8)
    if version not in (3, 4):
        raise ImportFormatError(f"unsupported CLR0 version {version}")
    info = start + (0x18 if version == 4 else 0x14)
    last_frame, count, loop = block.read("HHI", info + 8)
    materials = {}
    for name, material in block.mats(count):
        (flags,) = block.read("I", material + 4)
        if not flags & 1:  # Only MAT0 maps to the portable base material color.
            continue
        mask, data = block.read("II", material + 8)
        colors = (
            [data] if flags & 2 else list(block.read(f"{last_frame + 1}I", material + 0x0C + data))
        )
        materials[name] = {"mask": mask, "values": colors}
    return {"lastFrame": last_frame, "loop": bool(loop), "materials": materials}


def collect_material_animations(archive: bytes, resources: dict, placements: list[dict]) -> dict:
    decoded = {"textureAnimations": {}, "colorAnimations": {}, "unsupportedMaterialAnimations": {}}
    types = {
        "TLRtsa": ("textureAnimations", "SRT0", ".rtsa", read_primary_srt),
        "TLRcla": ("colorAnimations", "CLR0", ".rcla", read_primary_color),
    }
    for placement in placements:
        for animation in placement["animations"]:
            mapping = types.get(animation["type"])
            if mapping is None:
                continue
            group, resource_type, suffix, parse = mapping
            name = animation["source"]
            if not name.endswith(suffix) or name in decoded[group]:
                continue
            try:
                decoded[group][name] = parse(
                    archive, resources[resource_type, name.removesuffix(suffix)]
                )
            except (KeyError, ValueError) as exc:
                decoded["unsupportedMaterialAnimations"][name] = str(exc)
    return decoded
