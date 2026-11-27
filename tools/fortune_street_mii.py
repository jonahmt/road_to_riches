"""Import a local Wii RFL profile and head resources into a portable GLB.

This subset handles plain faces without glasses, hats, or facial hair. It reads
the resource geometry and composites the normal-expression face tattoo. Format
and transformation reference: https://github.com/koopthekoopa/RFL.
"""

from __future__ import annotations

import argparse
import math
import struct
from dataclasses import dataclass
from pathlib import Path

from export_fortune_street_models import Material, Mesh, triangulate, write_glb
from fortune_street_textures import _decode_color16, _decode_rgb5a3, _encode_png
from import_fortune_street_graphics import validate_git_location

HAIR_COLORS = (
    (30, 26, 24),
    (56, 32, 21),
    (85, 38, 23),
    (112, 64, 36),
    (114, 114, 120),
    (73, 54, 26),
    (122, 89, 40),
    (193, 159, 100),
)
SKIN_COLORS = (
    (240, 216, 196),
    (255, 188, 128),
    (216, 136, 80),
    (255, 176, 144),
    (152, 80, 48),
    (82, 46, 28),
)
EYE_COLORS = (
    (0, 0, 0),
    (124, 128, 128),
    (112, 80, 64),
    (112, 110, 64),
    (88, 104, 184),
    (72, 128, 104),
)
MOUTH_COLORS = (
    ((190, 78, 38), (113, 42, 4)),
    ((216, 48, 40), (120, 21, 16)),
    ((207, 68, 71), (126, 37, 40)),
)
EYE_ROTATIONS = (
    29,
    28,
    28,
    28,
    29,
    28,
    28,
    28,
    29,
    28,
    28,
    28,
    28,
    29,
    29,
    28,
    28,
    28,
    29,
    29,
    28,
    29,
    28,
    29,
    29,
    28,
    29,
    28,
    28,
    29,
    28,
    28,
    28,
    29,
    29,
    29,
    28,
    28,
    29,
    29,
    29,
    28,
    28,
    29,
    29,
    29,
    29,
    29,
)
BROW_ROTATIONS = (
    26,
    26,
    27,
    25,
    26,
    25,
    26,
    25,
    28,
    25,
    26,
    24,
    27,
    27,
    26,
    26,
    25,
    25,
    26,
    26,
    27,
    26,
    25,
    27,
)
PLACE_X = 0.88961464
PLACE_Y = 0.9276675
DEFAULT_OUTPUT = (
    Path(__file__).resolve().parents[1] / ".runtime/fortune-street-characters/guest-b-head.glb"
)


def archive_record(data: bytes, section: int, index: int) -> bytes:
    if data[:4] == b"\x55\xaa8-":
        (root,) = struct.unpack_from(">I", data, 4)
        kind_name, start, length = struct.unpack_from(">III", data, root + 12)
        if (
            kind_name >> 24
            or start + length > len(data)
            or not data[root + 24 + (kind_name & 0xFFFFFF) :].startswith(b"RFL_Res.dat\0")
        ):
            raise ValueError("expected a single RFL_Res.dat file in the U8 archive")
        data = data[start : start + length]
    (sections,) = struct.unpack_from(">H", data)
    if sections != 18 or not 0 <= section < sections:
        raise ValueError("expected an 18-section RFL_Res.dat")
    (start,) = struct.unpack_from(">I", data, 4 + 4 * section)
    limit = (
        struct.unpack_from(">I", data, 8 + 4 * section)[0] if section < sections - 1 else len(data)
    )
    if not 4 + sections * 4 <= start < limit <= len(data):
        raise ValueError("RFL section exceeds archive")
    (count,) = struct.unpack_from(">H", data, start)
    if not 0 <= index < count:
        raise ValueError(f"RFL section {section} has no entry {index}")
    a, b = struct.unpack_from(">II", data, start + 4 + 4 * index)
    payload = start + 8 + count * 4
    if not payload <= payload + a <= payload + b <= limit:
        raise ValueError("RFL record exceeds archive")
    return data[payload + a : payload + b]


@dataclass(frozen=True)
class Feature:
    kind: int
    color: int
    scale: int
    y: int
    x: int = 0
    rotation: int = 0


@dataclass(frozen=True)
class Profile:
    skin_shape: int
    skin_color: int
    skin_texture: int
    hair_shape: int
    hair_color: int
    flip_hair: bool
    nose: Feature
    eyes: Feature
    brows: Feature
    mouth: Feature


def read_profile(data: bytes) -> Profile:
    if len(data) not in (74, 76):
        raise ValueError("expected a 74-byte Wii RFLCharData or 76-byte RFLStoreData")
    face, hair, brows, brow_detail, eyes, eye_detail, nose, mouth, glass, beard, mole = (
        struct.unpack_from(">11H", data, 0x20)
    )
    if (glass >> 12) or (beard >> 12) or (mole >> 15):
        raise ValueError("profiles with glasses, facial hair, or a mole are unsupported")
    return Profile(
        face >> 13,
        (face >> 10) & 7,
        (face >> 6) & 15,
        hair >> 9,
        (hair >> 6) & 7,
        bool(hair & 0x20),
        Feature(nose >> 12, 0, (nose >> 8) & 15, (nose >> 3) & 31),
        Feature(
            eyes >> 10,
            eye_detail >> 13,
            (eye_detail >> 9) & 15,
            eyes & 31,
            (eye_detail >> 5) & 15,
            (eyes >> 5) & 31,
        ),
        Feature(
            brows >> 11,
            brow_detail >> 13,
            (brow_detail >> 9) & 15,
            (brow_detail >> 4) & 31,
            brow_detail & 15,
            (brows >> 6) & 31,
        ),
        Feature(mouth >> 11, (mouth >> 9) & 3, (mouth >> 5) & 15, mouth & 31),
    )


def shape(
    record: bytes,
    tag: bytes,
    translation=(0, 0, 0),
    scale=1.0,
    flip=False,
    material: Material | None = None,
) -> Mesh | None:
    if record[:4] != tag:
        raise ValueError(f"expected RFL shape {tag!r}")
    cursor = 40 if tag == b"face" else 4
    textured = tag not in (b"hair", b"frhd", b"berd", b"nose")

    def read(fmt: str) -> tuple:
        nonlocal cursor
        value = struct.unpack_from(">" + fmt, record, cursor)
        cursor += struct.calcsize(">" + fmt)
        return value

    def vectors(count: int, width: int) -> list[tuple]:
        return [read(f"{width}h") for _ in range(count)]

    (position_count,) = read("H")
    if position_count == 0:
        return None
    raw_positions = vectors(position_count, 3)
    normals = vectors(read("H")[0], 3)
    uv = vectors(read("H")[0], 2) if textured else [(0, 0)]
    reflect = -1 if flip else 1
    positions = [
        tuple(
            (int(256 * o) + ((v * sign * int(256 * scale)) >> 8)) / 256
            for o, v, sign in zip(translation, position, (reflect, 1, 1))
        )
        for position in raw_positions
    ]
    vertices = []
    indices = []
    (primitive_count,) = read("B")
    for _ in range(primitive_count):
        count, opcode = read("BB")
        primitive_start = len(vertices)
        for _ in range(count):
            p, n, *tex = read("BBB" if textured else "BB")
            s, t = uv[tex[0] if tex else 0]
            nx, ny, nz = normals[n]
            length = math.hypot(nx, ny, nz)
            vertices.append(
                (*positions[p], nx * reflect / length, ny / length, nz / length, s / 8192, t / 8192)
            )
        if opcode == 0x80 and count % 4 == 0:
            for i in range(primitive_start, primitive_start + count, 4):
                indices.extend((i, i + 2, i + 1, i, i + 3, i + 2))
        else:
            indices.extend(triangulate(opcode, primitive_start, count))
    if flip:
        for i in range(0, len(indices), 3):
            indices[i + 1], indices[i + 2] = indices[i + 2], indices[i + 1]
    return Mesh(tag.decode("ascii"), material or flat(tag.decode("ascii")), vertices, indices)


def flat(name: str, translucent=False) -> Material:
    return Material(name, name, 33071, 33071, 9729, 9729, translucent)


def texture(record: bytes) -> tuple[int, int, list[tuple[int, int, int, int]]]:
    kind, _, w, h = struct.unpack_from(">BBHH", record)
    offset = struct.unpack_from(">I", record, 0x1C)[0]
    data = record[offset:]
    if kind == 5:
        return w, h, _decode_color16(data, w, h, expand=_decode_rgb5a3)
    if kind != 0:
        raise ValueError(f"unsupported RFL texture format {kind}")
    pixels = []
    stride = (w + 7) // 8
    for y in range(h):
        for x in range(w):
            tile = (y // 8) * stride + x // 8
            byte = data[tile * 32 + (y % 8) * 4 + (x % 8) // 2]
            intensity = ((byte >> (4 if x % 2 == 0 else 0)) & 15) * 17
            pixels.append((intensity,) * 4)
    return w, h, pixels


def compose_mask(archive: bytes, profile: Profile, size: int = 128) -> bytes:
    canvas = [(0, 0, 0, 0)] * (size * size)
    resolution = size / 64
    y_unit = 1.16 * PLACE_Y

    def paint(
        record: bytes,
        center: tuple[float, float],
        dimensions: tuple[float, float],
        angle: float,
        origin: float,
        mirrored: bool,
        colors: tuple[tuple[int, ...], ...],
    ):
        w, h, pixels = texture(record)
        # Apply the three channel weights of the RFL texture combiner before filtering.
        if len(colors) == 1:
            pixels = [(*colors[0], a) for _, _, _, a in pixels]
        else:
            dark, tint = colors
            pixels = [
                (*(min(255, round((r * d + b * t) / 255) + g) for d, t in zip(dark, tint)), a)
                for r, g, b, a in pixels
            ]
        co, si = math.cos(math.radians(angle)), math.sin(math.radians(angle))
        cx, cy = (coordinate * resolution for coordinate in center)
        width, height = (dimension * resolution for dimension in dimensions)

        for py in range(size):
            screen_y = (py + 0.5 - cy) / PLACE_Y
            for px in range(size):
                screen_x = (px + 0.5 - cx) / PLACE_X
                u = (screen_x * co + screen_y * si) / width - origin
                v = (-screen_x * si + screen_y * co) / height + 0.5
                if not (0 <= u <= 1 and 0 <= v <= 1):
                    continue
                if mirrored:
                    u = 1 - u
                tx = min(w - 1, max(0, u * w - 0.5))
                ty = min(h - 1, max(0, v * h - 0.5))
                x0, y0 = int(tx), int(ty)
                x1, y1 = min(x0 + 1, w - 1), min(y0 + 1, h - 1)
                samples = [
                    pixels[yy * w + xx] for yy, xx in ((y0, x0), (y0, x1), (y1, x0), (y1, x1))
                ]
                fx, fy = tx - x0, ty - y0
                rgba = [
                    round(
                        sum(
                            pixel[c] * weight
                            for pixel, weight in zip(
                                samples,
                                ((1 - fx) * (1 - fy), fx * (1 - fy), (1 - fx) * fy, fx * fy),
                            )
                        )
                    )
                    for c in range(4)
                ]
                i = py * size + px
                old = canvas[i]
                old_weight = old[3] / 255
                new_weight = rgba[3] / 255 * (1 - old_weight)
                total = old_weight + new_weight
                if total:
                    canvas[i] = (
                        *(
                            round((old[c] * old_weight + rgba[c] * new_weight) / total)
                            for c in range(3)
                        ),
                        round(total * 255),
                    )

    def pair(section, feature: Feature, dims, y_base, rotation, colors):
        record = archive_record(archive, section, feature.kind)
        width, height = (d * (1 + 0.4 * feature.scale) for d in dims)
        offset = PLACE_X * feature.x
        cy = y_base + y_unit * feature.y
        paint(record, (32 - offset, cy), (width, height), rotation, -1, False, colors)
        paint(record, (32 + offset, cy), (width, height), -rotation, 0, True, colors)

    mouth = profile.mouth
    mouth_scale = 1 + 0.4 * mouth.scale
    paint(
        archive_record(archive, 11, mouth.kind),
        (32, 29.25885 + y_unit * mouth.y),
        (396 / 64 * mouth_scale, 288 / 64 * mouth_scale),
        0,
        -0.5,
        False,
        MOUTH_COLORS[mouth.color],
    )
    brow = profile.brows
    pair(
        2,
        brow,
        (324 / 64, 288 / 64),
        16.549807,
        11.25 * ((brow.rotation + BROW_ROTATIONS[brow.kind]) % 32),
        (HAIR_COLORS[brow.color],),
    )
    eye = profile.eyes
    dark = {9: (255, 130, 0), 20: (0, 255, 255)}.get(eye.kind, (0, 0, 0))
    pair(
        1,
        eye,
        (342 / 64, 288 / 64),
        18.451525,
        11.25 * ((eye.rotation + EYE_ROTATIONS[eye.kind]) % 32),
        (dark, EYE_COLORS[eye.color]),
    )
    return _encode_png(size, size, canvas)


def export_head(archive: bytes, profile: Profile) -> tuple[list[Mesh], dict[str, bytes]]:
    face = archive_record(archive, 3, profile.skin_shape)
    anchors = struct.unpack_from(">9f", face, 4)
    nose = profile.nose
    nose_translation = (anchors[0], anchors[1] - 1.5 * (nose.y - 8), anchors[2])
    nose_scale = 0.4 + 0.175 * nose.scale
    hair_translation = anchors[6:9]
    cap = archive_record(archive, 16, profile.hair_shape)
    if cap[4:6] != b"\0\0":
        raise ValueError("profiles with a cap are unsupported")
    meshes = [
        shape(face, b"face"),
        shape(
            archive_record(archive, 5, profile.hair_shape),
            b"frhd",
            hair_translation,
            flip=profile.flip_hair,
            material=flat("skin"),
        ),
        shape(
            archive_record(archive, 8, profile.hair_shape),
            b"hair",
            hair_translation,
            flip=profile.flip_hair,
        ),
        shape(
            archive_record(archive, 13, nose.kind),
            b"nose",
            nose_translation,
            nose_scale,
            material=flat("skin"),
        ),
        shape(archive_record(archive, 9, profile.skin_shape), b"mask", material=flat("mask", True)),
        shape(
            archive_record(archive, 14, nose.kind),
            b"nsln",
            nose_translation,
            nose_scale,
            material=flat("nsln", True),
        ),
    ]
    skin = SKIN_COLORS[profile.skin_color]
    w, h, face_pixels = texture(archive_record(archive, 4, profile.skin_texture))
    face_pixels = [
        (
            *(
                round((texture_channel * green + base * (255 - green)) / 255)
                for texture_channel, base in zip((r, a, b), skin)
            ),
            255,
        )
        for r, green, b, a in face_pixels
    ]
    pngs = {
        "face": _encode_png(w, h, face_pixels),
        "skin": _encode_png(1, 1, [(*skin, 255)]),
        "hair": _encode_png(1, 1, [(*HAIR_COLORS[profile.hair_color], 255)]),
        "mask": compose_mask(archive, profile),
    }
    if meshes[-1] is not None:
        w, h, pixels = texture(archive_record(archive, 15, nose.kind))
        pngs["nsln"] = _encode_png(w, h, [(0, 0, 0, a) for _, _, _, a in pixels])
    return [mesh for mesh in meshes if mesh is not None], pngs


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("resource", type=Path, help="local RFLRes01.arc or RFL_Res.dat")
    parser.add_argument(
        "profile", type=Path, help="local 74-byte profile, or DOL with --profile-offset"
    )
    parser.add_argument("--profile-offset", type=lambda raw: int(raw, 0))
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    options = parser.parse_args()
    try:
        output = options.output.resolve()
        if output in (options.resource.resolve(), options.profile.resolve()):
            raise ValueError("output would overwrite an input file")
        validate_git_location(output)
        profile_data = options.profile.read_bytes()
        if options.profile_offset is not None:
            start = options.profile_offset
            if not 0 <= start <= len(profile_data) - 74:
                raise ValueError("profile offset exceeds input size")
            profile_data = profile_data[start : start + 74]
        meshes, pngs = export_head(options.resource.read_bytes(), read_profile(profile_data))
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_bytes(write_glb("rfl-head", meshes, pngs))
    except (OSError, ValueError, struct.error, IndexError) as exc:
        parser.exit(2, f"RFL export failed: {exc}\n")
    print(f"Exported {len(meshes)} original RFL head parts to {output}")


if __name__ == "__main__":
    main()
