"""Export textured Wii board objects from an imported English BRRES."""

from __future__ import annotations

import argparse
import json
import math
import struct
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from fortune_street_textures import decode_texture
from import_fortune_street_graphics import (
    ImportFormatError,
    index_brres,
    read_dictionary,
    staged_output,
    validate_output,
)

MODELS = ("obj_mark_heart01", "obj_mass_heart01", "obj_build01_01")
TRODAIN_MODELS = (
    "obj_mass_normal01",
    "obj_sign01_ja",
    "obj_price01",
    "obj_board01",
    "obj_dice01",
    "obj_mass_bank01",
    "obj_bld_bank01",
    "obj_mass_casino01",
    "obj_bld_casino01_ja",
    "obj_mass_lucky01",
    "obj_mass_holiday01",
    "obj_mass_chance01",
    "obj_mark_card01",
    *(f"obj_mass_{suit}01" for suit in ("spade", "clover", "diamond", "heart")),
    *(f"obj_mark_{suit}01" for suit in ("spade", "clover", "diamond", "heart")),
    *(f"obj_build01_{tier:02}" for tier in range(1, 8)),
)
DEFAULT_OUTPUT = Path(__file__).resolve().parents[1] / ".runtime/fortune-street-models"
COORDINATE_TYPES = ("B", "b", "H", "h", "f")
WRAP_MODES = (33071, 10497, 33648)
FILTER_MODES = (9728, 9729, 9984, 9985, 9986, 9987)


@dataclass(frozen=True)
class Material:
    name: str
    texture: str | None
    wrap_s: int
    wrap_t: int
    min_filter: int
    mag_filter: int
    translucent: bool


@dataclass
class Mesh:
    name: str
    material: Material
    vertices: list[tuple[float, ...]]
    indices: list[int]
    colors: list[bytes] | None = None


@dataclass(frozen=True)
class ModelData:
    archive: bytes
    start: int
    end: int

    def read(self, fmt: str, offset: int) -> tuple:
        fmt = ">" + fmt
        if not self.start <= offset <= self.end - struct.calcsize(fmt):
            raise ImportFormatError("MDL0 field exceeds model bounds")
        return struct.unpack_from(fmt, self.archive, offset)

    def take(self, offset: int, length: int) -> bytes:
        if not self.start <= offset <= offset + length <= self.end:
            raise ImportFormatError("MDL0 data exceeds model bounds")
        return self.archive[offset : offset + length]

    def group(self, slot: int) -> list[tuple[str, int]]:
        (relative,) = self.read("I", self.start + 0x10 + slot * 4)
        if not relative:
            return []
        offset = self.start + relative
        self.take(offset, 24)
        entries = read_dictionary(self.archive, offset, self.end)
        for _, entry in entries:
            self.take(entry, 1)
        return entries

    def coordinates(
        self, slot: int, array_id: int, dimension: int, components: int
    ) -> list[tuple[float, ...]]:
        for _, array in self.group(slot):
            data_offset, _, index, stored_dimension, encoding, shift, stride, count = self.read(
                "5IBBH", array + 8
            )
            if index != array_id:
                continue
            flat_position = slot == 2 and dimension == 1 and stored_dimension == 0
            if (stored_dimension != dimension and not flat_position) or encoding >= len(
                COORDINATE_TYPES
            ):
                raise ImportFormatError("unsupported coordinate encoding")
            fmt = COORDINATE_TYPES[encoding] * (2 if flat_position else components)
            if stride < struct.calcsize(">" + fmt):
                raise ImportFormatError("coordinate stride is too small")
            scale = 2**shift if encoding != 4 else 1
            values = [
                tuple(value / scale for value in self.read(fmt, array + data_offset + i * stride))
                for i in range(count)
            ]
            if not all(math.isfinite(value) for item in values for value in item):
                raise ImportFormatError("non-finite position or texture coordinate")
            return [(*v, 0.0) for v in values] if flat_position else values
        raise ImportFormatError(f"missing MDL0 coordinate array {array_id}")

    def colors(self, array_id: int) -> list[bytes]:
        for _, array in self.group(4):
            data_offset, _, index, channels, encoding, stride, _, count = self.read(
                "5IBBH", array + 8
            )
            if index != array_id:
                continue
            if (channels, encoding) == (0, 0):
                width = 2
            elif (channels, encoding) == (1, 4):
                width = 3
            elif (channels, encoding) == (1, 5):
                width = 4
            else:
                raise ImportFormatError("unsupported indexed vertex-color format")
            if stride < width:
                raise ImportFormatError("color stride is too small")
            values = [self.take(array + data_offset + i * stride, width) for i in range(count)]
            if width == 3:
                return [rgba6_to_rgba8(value) for value in values]
            return values if width == 4 else [rgb565_to_rgba(value) for value in values]
        raise ImportFormatError(f"missing MDL0 color array {array_id}")


def rgb565_to_rgba(data: bytes) -> bytes:
    pixel = int.from_bytes(data, "big")
    r, g, b = pixel >> 11, (pixel >> 5) & 0x3F, pixel & 0x1F
    return bytes((r << 3 | r >> 2, g << 2 | g >> 4, b << 3 | b >> 2, 255))


def rgba6_to_rgba8(data: bytes) -> bytes:
    packed = int.from_bytes(data, "big")
    channels = [(packed >> shift) & 63 for shift in (18, 12, 6, 0)]
    return bytes((value << 2) | (value >> 4) for value in channels)


def gx_index_widths(commands: bytes) -> list[int]:
    registers = {}
    cursor = 0
    while cursor < len(commands):
        opcode = commands[cursor]
        cursor += 1
        if opcode == 0:
            continue
        if opcode == 8 and cursor + 5 <= len(commands):
            register, value = struct.unpack_from(">BI", commands, cursor)
            registers[register] = value
            cursor += 5
        elif opcode == 0x10 and cursor + 4 <= len(commands):
            words, _ = struct.unpack_from(">HH", commands, cursor)
            cursor += 4 + (words + 1) * 4
        else:
            raise ImportFormatError(f"unsupported GX setup command 0x{opcode:02x}")
        if cursor > len(commands):
            raise ImportFormatError("truncated GX setup command")
    if not {0x50, 0x60, 0x70}.issubset(registers):
        raise ImportFormatError("missing GX vertex format")
    vcd_low, vcd_high, vat = (registers[register] for register in (0x50, 0x60, 0x70))
    if vcd_low & 0x1FF or vcd_high & ~3:
        raise ImportFormatError("weighted matrices and additional UV channels are unsupported")
    modes = [(vcd_low >> bit) & 3 for bit in (9, 11, 13, 15)] + [vcd_high & 3]
    if 1 in modes or not all(modes[i] for i in (0, 1)):
        raise ImportFormatError("only indexed positions, normals and TEX0 are supported")
    if modes[4] and not vat & (1 << 21):
        raise ImportFormatError("only ST texture coordinates are supported")
    if vat & (1 << 9):
        raise ImportFormatError("normal/binormal/tangent streams are unsupported")
    return [max(0, mode - 1) for mode in modes]


def triangulate(opcode: int, first: int, count: int) -> list[int]:
    if opcode == 0x90 and count >= 3 and count % 3 == 0:
        triangles = ((i, i + 1, i + 2) for i in range(0, count, 3))
    elif opcode == 0x98 and count >= 3:
        triangles = ((i + (i & 1), i + 1 - (i & 1), i + 2) for i in range(count - 2))
    elif opcode == 0xA0 and count >= 3:
        triangles = ((0, i, i + 1) for i in range(1, count - 1))
    else:
        raise ImportFormatError(f"unsupported GX primitive 0x{opcode:02x} with {count} vertices")
    # Reverse the native GX front faces to glTF's counterclockwise convention.
    return [first + index for a, b, c in triangles for index in (a, c, b)]


def read_shape(
    model: ModelData,
    shape: int,
    matrix: tuple[float, ...],
    name: str,
    material: Material,
    *,
    widths_reader=gx_index_widths,
) -> Mesh:
    _, command_size, command_offset = model.read("3I", shape + 0x18)
    setup = model.take(shape + 0x18 + command_offset, command_size)
    widths = widths_reader(setup)
    width = sum(widths)
    _, display_size, display_offset = model.read("3I", shape + 0x24)
    display = model.take(shape + 0x24 + display_offset, display_size)
    vertex_count, triangle_count, pos_id, normal_id, color_id, _, uv_id = model.read(
        "II5h", shape + 0x40
    )
    positions = model.coordinates(2, pos_id, 1, 3)
    normals = model.coordinates(3, normal_id, 0, 3)
    uv = model.coordinates(5, uv_id, 1, 2) if widths[4] else [(0.0, 0.0)]
    colors = model.colors(color_id) if widths[2] else None
    normal_matrix = normal_transform(matrix)
    vertices = []
    vertex_colors = [] if colors is not None else None
    indices = []
    cursor = 0
    while cursor < len(display):
        opcode = display[cursor]
        cursor += 1
        if not opcode:  # GX NOP padding is allowed between batches.
            continue
        if cursor + 2 > len(display):
            raise ImportFormatError("truncated GX primitive header")
        (count,) = struct.unpack_from(">H", display, cursor)
        cursor += 2
        if cursor + count * width > len(display):
            raise ImportFormatError("truncated GX primitive vertices")
        indices.extend(triangulate(opcode, len(vertices), count))
        for _ in range(count):
            end = cursor + width
            normal_start = cursor + widths[0]
            pos_index = int.from_bytes(display[cursor:normal_start], "big")
            color_start = normal_start + widths[1]
            normal_index = int.from_bytes(display[normal_start:color_start], "big")
            if vertex_colors is not None and colors is not None:
                color_index = int.from_bytes(display[color_start : color_start + widths[2]], "big")
                if color_index >= len(colors):
                    raise ImportFormatError("GX color index exceeds its array")
                vertex_colors.append(colors[color_index])
            uv_start = cursor + sum(widths[:4])
            uv_index = int.from_bytes(display[uv_start : uv_start + widths[4]], "big")
            if pos_index >= len(positions) or normal_index >= len(normals) or uv_index >= len(uv):
                raise ImportFormatError("GX coordinate index exceeds its array")
            x, y, z = positions[pos_index]
            s, t = uv[uv_index]
            normal = transform_xyz(normal_matrix, *normals[normal_index])
            length = math.hypot(*normal)
            if not length:
                raise ImportFormatError("zero-length MDL0 normal")
            vertices.append((*transform_xyz(matrix, x, y, z), *(n / length for n in normal), s, t))
            cursor = end
    if not indices or len(vertices) != vertex_count or len(indices) != triangle_count * 3:
        raise ImportFormatError("GX display list disagrees with MDL0 shape counts")
    return Mesh(name, material, vertices, indices, vertex_colors)


def transform_xyz(
    matrix: tuple[float, ...], x: float, y: float, z: float
) -> tuple[float, float, float]:
    a, b, c, tx, d, e, f, ty, g, h, i, tz = matrix
    return (a * x + b * y + c * z + tx, d * x + e * y + f * z + ty, g * x + h * y + i * z + tz)


def normal_transform(matrix: tuple[float, ...]) -> tuple[float, ...]:
    a, b, c, _, d, e, f, _, g, h, i, _ = matrix
    # The cofactor matrix divided by the determinant is the inverse transpose.
    cofactors = (
        e * i - f * h,
        f * g - d * i,
        d * h - e * g,
        0,
        c * h - b * i,
        a * i - c * g,
        b * g - a * h,
        0,
        b * f - c * e,
        c * d - a * f,
        a * e - b * d,
        0,
    )
    det = a * cofactors[0] + b * cofactors[1] + c * cofactors[2]
    if not det:
        raise ImportFormatError("singular MDL0 bind matrix")
    return tuple(value / det for value in cofactors)


def get_material(model: ModelData, name: str, base: int, translucent: bool) -> Material:
    count, relative = model.read("2I", base + 0x2C)
    if not count:
        return Material(
            name, None, WRAP_MODES[0], WRAP_MODES[0], FILTER_MODES[1], FILTER_MODES[1], translucent
        )
    if not relative:
        raise ImportFormatError("missing material sampler table")
    sampler = base + relative
    name_offset, palette_offset, _, _, texture_map, _, wrap_s, wrap_t, min_f, mag_f = model.read(
        "ii8I", sampler
    )
    if palette_offset or texture_map != 0 or wrap_s >= 3 or wrap_t >= 3 or min_f >= 6 or mag_f >= 2:
        raise ImportFormatError("unsupported primary texture sampler")
    start = sampler + name_offset
    if not 4 <= start < len(model.archive):
        raise ImportFormatError("material texture name exceeds archive bounds")
    (length,) = struct.unpack_from(">I", model.archive, start - 4)
    stop = start + length
    if not length or stop >= len(model.archive) or model.archive[stop] != 0:
        raise ImportFormatError("invalid material texture name")
    texture = model.archive[start:stop].decode("utf-8")
    return Material(
        name,
        texture,
        WRAP_MODES[wrap_s],
        WRAP_MODES[wrap_t],
        FILTER_MODES[min_f],
        FILTER_MODES[mag_f],
        translucent,
    )


def read_model(
    archive: bytes,
    start: int,
    size: int,
    *,
    shape_reader: Callable[[ModelData, int, tuple[float, ...], str, Material], Mesh] = read_shape,
) -> list[Mesh]:
    model = ModelData(archive, start, start + size)
    if model.read("I", start + 8)[0] != 11:
        raise ImportFormatError("only MDL0 version 11 is supported")
    definitions = dict(model.group(0))
    bones = {model.read("I", bone + 0x0C)[0]: bone for _, bone in model.group(1)}
    materials = {model.read("I", entry + 0x0C)[0]: (name, entry) for name, entry in model.group(8)}
    shapes = {model.read("I", entry + 0x3C)[0]: (name, entry) for name, entry in model.group(10)}
    meshes = []
    drawn = set()
    for draw_list in ("DrawOpa", "DrawXlu"):
        if draw_list not in definitions:
            continue
        record = definitions[draw_list]
        while (opcode := model.read("B", record)[0]) != 1:
            if opcode != 4:
                raise ImportFormatError("unsupported MDL0 draw-list opcode")
            material_id, shape_id, bone_id, _ = model.read("HHHB", record + 1)
            record += 8
            if shape_id in drawn:
                raise ImportFormatError("multiple draws of one MDL0 shape are unsupported")
            if material_id not in materials or shape_id not in shapes or bone_id not in bones:
                raise ImportFormatError(
                    "MDL0 draw list references a missing material, shape, or bone"
                )
            name, shape = shapes[shape_id]
            material = get_material(model, *materials[material_id], draw_list == "DrawXlu")
            bone = bones[bone_id]
            (matrix_id,) = model.read("i", shape + 8)
            if matrix_id < 0 or matrix_id != model.read("i", bone + 0x10)[0]:
                raise ImportFormatError("only rigid bind-pose shapes are supported")
            matrix = model.read("12f", bone + 0x70)
            if not all(math.isfinite(value) for value in matrix):
                raise ImportFormatError("non-finite MDL0 bind matrix")
            meshes.append(shape_reader(model, shape, matrix, name, material))
            drawn.add(shape_id)
    if not drawn or drawn != shapes.keys():
        raise ImportFormatError("MDL0 draw lists do not cover all shapes")
    return meshes


def write_glb(name: str, meshes: list[Mesh], pngs: dict[str, bytes]) -> bytes:
    binary = bytearray()
    accessors = []
    views = []
    materials = []
    images = []
    samplers = []
    textures = []
    primitives = []
    image_indices = {}

    def add_view(data: bytes, **fields: int) -> int:
        index = len(views)
        views.append({"buffer": 0, "byteOffset": len(binary), "byteLength": len(data), **fields})
        binary.extend(data)
        binary.extend(b"\0" * (-len(binary) % 4))
        return index

    def add_accessor(view: int, count: int, kind: str, component: int, **fields) -> int:
        index = len(accessors)
        accessors.append(
            {
                "bufferView": view,
                "componentType": component,
                "count": count,
                "type": kind,
                **fields,
            }
        )
        return index

    for mesh in meshes:
        material = mesh.material
        base_color = {}
        if material.texture is not None:
            if material.texture not in image_indices:
                image_indices[material.texture] = len(images)
                images.append(
                    {
                        "name": material.texture,
                        "bufferView": add_view(pngs[material.texture]),
                        "mimeType": "image/png",
                    }
                )
            samplers.append(
                {
                    "wrapS": material.wrap_s,
                    "wrapT": material.wrap_t,
                    "minFilter": material.min_filter,
                    "magFilter": material.mag_filter,
                }
            )
            textures.append(
                {"source": image_indices[material.texture], "sampler": len(samplers) - 1}
            )
            base_color = {"baseColorTexture": {"index": len(textures) - 1}}
        materials.append(
            {
                "name": material.name,
                "alphaMode": "BLEND" if material.translucent else "OPAQUE",
                "doubleSided": True,
                "pbrMetallicRoughness": {
                    **base_color,
                    "metallicFactor": 0,
                    "roughnessFactor": 1,
                },
                "extensions": {"KHR_materials_unlit": {}},
            }
        )

        count = len(mesh.vertices)
        packed_vertices = b"".join(struct.pack("<8f", *vertex) for vertex in mesh.vertices)
        view = add_view(packed_vertices, byteStride=32, target=34962)
        xyz = list(zip(*(vertex[:3] for vertex in struct.iter_unpack("<8f", packed_vertices))))
        position = add_accessor(
            view,
            count,
            "VEC3",
            5126,
            byteOffset=0,
            min=list(map(min, xyz)),
            max=list(map(max, xyz)),
        )
        normals = add_accessor(view, count, "VEC3", 5126, byteOffset=12)
        texcoord = add_accessor(view, count, "VEC2", 5126, byteOffset=24)
        index_view = add_view(struct.pack(f"<{len(mesh.indices)}I", *mesh.indices), target=34963)
        indices = add_accessor(index_view, len(mesh.indices), "SCALAR", 5125)
        attributes = {"POSITION": position, "NORMAL": normals, "TEXCOORD_0": texcoord}
        if mesh.colors is not None:
            color_view = add_view(b"".join(mesh.colors), target=34962)
            attributes["COLOR_0"] = add_accessor(color_view, count, "VEC4", 5121, normalized=True)
        primitives.append(
            {
                "attributes": attributes,
                "indices": indices,
                "material": len(materials) - 1,
                "extras": {"name": mesh.name},
            }
        )

    gltf = {
        "asset": {"version": "2.0", "generator": "Road to Riches Fortune Street model exporter"},
        "extensionsUsed": ["KHR_materials_unlit"],
        "scene": 0,
        "scenes": [{"nodes": [0]}],
        "nodes": [{"name": name, "mesh": 0}],
        "meshes": [{"name": name, "primitives": primitives}],
        "materials": materials,
        **({"textures": textures, "images": images, "samplers": samplers} if textures else {}),
        "buffers": [{"byteLength": len(binary)}],
        "bufferViews": views,
        "accessors": accessors,
    }
    document = json.dumps(gltf, separators=(",", ":"), allow_nan=False).encode()
    document += b" " * (-len(document) % 4)
    return (
        struct.pack("<4sII", b"glTF", 2, 28 + len(document) + len(binary))
        + struct.pack("<I4s", len(document), b"JSON")
        + document
        + struct.pack("<I4s", len(binary), b"BIN\0")
        + binary
    )


def export_models(
    archive_path: Path,
    output: Path,
    names=MODELS,
    *,
    scene: Path | None = None,
    animation_node: Path | None = None,
) -> None:
    archive_path = archive_path.resolve()
    output = output.resolve()
    validate_output(archive_path, output)
    archive = archive_path.read_bytes()
    index = index_brres(archive)
    by_type = {
        kind: {
            entry["name"]: entry
            for group in index
            for entry in group["entries"]
            if entry["type"] == kind
        }
        for kind in ("MDL0", "TEX0")
    }
    models = {}
    pngs = {}
    for name in names:
        try:
            record = by_type["MDL0"][name]
            meshes = read_model(archive, record["offset"], record["size"])
            for mesh in meshes:
                texture = mesh.material.texture
                if texture is not None and texture not in pngs:
                    pngs[texture] = decode_texture(archive, by_type["TEX0"][texture]["offset"])
            models[name] = write_glb(name, meshes, pngs)
        except KeyError as exc:
            raise ImportFormatError(f"{name}: missing archive resource {exc}") from exc
        except ValueError as exc:
            raise ImportFormatError(f"{name}: {exc}") from exc

    with staged_output(output) as publish:
        if scene is not None:
            from fortune_street_materials import decode_archive

            manifest = decode_archive(archive_path, scene, model_names=names, board_objects=True)
            (publish / "materials.json").write_text(
                json.dumps(manifest, separators=(",", ":")), encoding="utf-8"
            )
        if animation_node is not None:
            from export_fortune_street_scene import convert_animated_scene_model

            arrow = "obj_ui_game_039"
            convert_animated_scene_model(
                animation_node, archive_path, arrow, [arrow], publish / f"{arrow}.glb"
            )
            for palette in (1, 2, 3, 4, 8):
                name = f"obj_ui_cursor_{palette:02}"
                (publish / f"{name}.png").write_bytes(
                    decode_texture(archive, by_type["TEX0"][name]["offset"])
                )
        for name, data in models.items():
            (publish / f"{name}.glb").write_bytes(data)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Export textured Fortune Street board objects to local GLB files.",
        epilog=(
            "Supports version 11 MDL0 rigid geometry with indexed positions, normals, and UVs. "
            "Exports the primary texture as unlit base color, native primary vertex colors, and "
            "translucent draw classification. Additional texture stages, lighting, culling, "
            "and animations are outside this export."
        ),
    )
    parser.add_argument("archive", type=Path, help="imported game/langEN/game_board_EN.brres")
    parser.add_argument(
        "--output",
        type=Path,
        help="output directory (default under .runtime, selected by export mode)",
    )
    parser.add_argument(
        "--trodain", action="store_true", help="export all common models used on Castle Trodain"
    )
    parser.add_argument(
        "--animation-node",
        type=Path,
        help="also export the Wii movement arrow and its player palettes",
    )
    args = parser.parse_args()
    names = TRODAIN_MODELS if args.trodain else MODELS
    default = DEFAULT_OUTPUT.with_name("fortune-street-trodain") if args.trodain else DEFAULT_OUTPUT
    output = args.output or default
    try:
        scene = args.archive.resolve().parents[2] / "scene/bg101.scene" if args.trodain else None
        export_models(args.archive, output, names, scene=scene, animation_node=args.animation_node)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(f"Exported {len(names)} GLB files to {output.resolve()}")


if __name__ == "__main__":
    main()
