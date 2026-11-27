"""Decode NW4R MDL0 GX materials into a small offline preview manifest.

The decoder intentionally retains raw GX selectors/register fields alongside
human-readable names. It does not replace the console's fixed-function pipeline;
the manifest is an input to a WebGL shader that evaluates the decoded stages.
"""

from __future__ import annotations

import argparse
import base64
import json
import math
import re
import struct
from pathlib import Path
from typing import Any

try:  # CLI execution places tools/ on sys.path; package/test execution uses relative imports.
    from .fortune_street_textures import decode_texture
    from .import_fortune_street_graphics import ImportFormatError, index_brres, read_dictionary
except ImportError:  # pragma: no cover - exercised by the standalone CLI.
    from fortune_street_textures import decode_texture
    from import_fortune_street_graphics import ImportFormatError, index_brres, read_dictionary


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_ARCHIVE = ROOT / ".runtime/fortune-street-graphics/game/langEN/game_board_EN.brres"
DEFAULT_SCENE = ROOT / ".runtime/fortune-street-graphics/scene/bg001.scene"
DEFAULT_OUTPUT = ROOT / ".runtime/fortune-street-materials/materials.json"
SAMPLE_MODELS = ("obj_mark_heart01", "obj_mass_heart01", "obj_build01_01")

CC_NAMES = (
    "CPREV",
    "APREV",
    "C0",
    "A0",
    "C1",
    "A1",
    "C2",
    "A2",
    "TEXC",
    "TEXA",
    "RASC",
    "RASA",
    "ONE",
    "HALF",
    "KONST",
    "ZERO",
)
CA_NAMES = ("APREV", "A0", "A1", "A2", "TEXA", "RASA", "KONST", "ZERO")
COMPARE_NAMES = ("NEVER", "LESS", "EQUAL", "LEQUAL", "GREATER", "NEQUAL", "GEQUAL", "ALWAYS")
ALPHA_OP_NAMES = ("AND", "OR", "XOR", "XNOR")
BLEND_MODE_NAMES = ("NONE", "BLEND", "LOGIC", "SUBTRACT")
BLEND_FACTOR_NAMES = (
    "ZERO",
    "ONE",
    "SRCCLR",
    "INVSRCCLR",
    "SRCALPHA",
    "INVSRCALPHA",
    "DSTALPHA",
    "INVDSTALPHA",
)
LOGIC_OP_NAMES = (
    "CLEAR",
    "AND",
    "REVAND",
    "COPY",
    "INVAND",
    "NOOP",
    "XOR",
    "OR",
    "NOR",
    "EQUIV",
    "INV",
    "REVOR",
    "INVCOPY",
    "INVOR",
    "NAND",
    "SET",
)
TEXGEN_SOURCE_NAMES = (
    "POSITION",
    "NORMAL",
    "COLOR0",
    "BINORMAL",
    "TANGENT",
    "TEX0",
    "TEX1",
    "TEX2",
    "TEX3",
    "TEX4",
    "TEX5",
    "TEX6",
    "TEX7",
)
TEXGEN_TYPE_NAMES = {
    0: "MTX3x4",
    1: "MTX2x4",
    2: "BUMP0",
    3: "BUMP1",
    4: "BUMP2",
    5: "BUMP3",
    6: "BUMP4",
    7: "BUMP5",
    8: "BUMP6",
    9: "BUMP7",
    10: "SRTG",
}
MAP_MODE_NAMES = {0: "TEXCOORD", 1: "ENV_CAMERA", 2: "PROJECTION", 3: "ENV_LIGHT", 4: "ENV_SPEC"}
WRAP_NAMES = ("CLAMP", "REPEAT", "MIRROR")
FILTER_NAMES = ("NEAR", "LINEAR", "NEAR_MIP_NEAR", "LIN_MIP_NEAR", "NEAR_MIP_LIN", "LIN_MIP_LIN")
DIFFUSE_NAMES = ("NONE", "SIGN", "CLAMP", "RESERVED")
ATTENUATION_NAMES = ("SPEC", "SPOT", "NONE")


def _u8(data: bytes, offset: int) -> int:
    return data[offset]


def _u16(data: bytes, offset: int) -> int:
    return struct.unpack_from(">H", data, offset)[0]


def _i8(data: bytes, offset: int) -> int:
    return struct.unpack_from(">b", data, offset)[0]


def _u32(data: bytes, offset: int) -> int:
    return struct.unpack_from(">I", data, offset)[0]


def _i32(data: bytes, offset: int) -> int:
    return struct.unpack_from(">i", data, offset)[0]


def _f32(data: bytes, offset: int) -> float:
    value = struct.unpack_from(">f", data, offset)[0]
    if not math.isfinite(value):
        raise ImportFormatError("non-finite GX material value")
    return value


def _enum(values: tuple[str, ...] | list[str], number: int, label: str = "UNKNOWN") -> str:
    return values[number] if 0 <= number < len(values) else f"{label}_{number}"


def _signed11(value: int) -> int:
    # GX TEV color registers are stored in unsigned 11-bit color fields.
    return value & 0x7FF


def _konst_selector(value: int, alpha: bool = False) -> dict[str, Any]:
    if 0 <= value <= 7:
        return {"kind": "fraction", "value": (8 - value) / 8.0}
    if 12 <= value <= 15:
        return {"kind": "register", "register": f"K{value - 12}", "component": "RGB"}
    if 16 <= value <= 31:
        offset = value - 16
        component = ("R", "G", "B", "A")[offset // 4]
        return {"kind": "register", "register": f"K{offset % 4}", "component": component}
    return {"kind": "unknown", "selector": value, "alpha": alpha}


class RegisterState:
    """BP/CP/XF register state after replaying material and TEV display lists."""

    def __init__(self) -> None:
        self.bp: dict[int, int] = {}
        self.bp_set: set[int] = set()
        self.cp: dict[int, int] = {}
        self.xf: dict[int, int] = {}
        self.tev_banks = [[0] * 8, [0] * 8]
        # GX default swap tables: RGBA, RRR A, GGG A, BBB A.
        for table in range(0, 8, 2):
            self.bp[0xF6 + table] = 0b0100
            self.bp[0xF6 + table + 1] = 0b1110

    def replay(self, commands: bytes) -> None:
        cursor = 0
        bp_mask = 0x00FFFFFF
        while cursor < len(commands):
            opcode = commands[cursor]
            cursor += 1
            if opcode == 0:  # GX NOP padding.
                continue
            if opcode == 0x61:  # GX_LOAD_BP_REG
                if cursor + 4 > len(commands):
                    raise ImportFormatError("truncated GX BP register write")
                word = _u32(commands, cursor)
                cursor += 4
                address, value = word >> 24, word & 0x00FFFFFF
                if address == 0xFE:
                    bp_mask = value
                    continue
                previous = self.bp.get(address, 0)
                value = (previous & ~bp_mask) | (value & bp_mask)
                self.bp[address] = value
                self.bp_set.add(address)
                bp_mask = 0x00FFFFFF
                if 0xE0 <= address <= 0xE7:
                    bank = (value >> 23) & 1
                    self.tev_banks[bank][address - 0xE0] = value
                continue
            if opcode == 0x08:  # GX_LOAD_CP_REG
                if cursor + 5 > len(commands):
                    raise ImportFormatError("truncated GX CP register write")
                address = commands[cursor]
                self.cp[address] = _u32(commands, cursor + 1)
                cursor += 5
                continue
            if opcode == 0x10:  # GX_LOAD_XF_REG
                if cursor + 4 > len(commands):
                    raise ImportFormatError("truncated GX XF register header")
                count = _u16(commands, cursor) + 1
                address = _u16(commands, cursor + 2)
                cursor += 4
                if count > 16 or cursor + count * 4 > len(commands):
                    raise ImportFormatError("invalid or truncated GX XF register write")
                for index in range(count):
                    self.xf[address + index] = _u32(commands, cursor + index * 4)
                cursor += count * 4
                continue
            raise ImportFormatError(f"unsupported GX register-list opcode 0x{opcode:02x}")


def _operation(bias: int, scale: int, subtract: bool) -> tuple[int, str]:
    if bias == 3:
        return (
            8 + scale * 2 + int(subtract),
            f"COMP_{('R8', 'GR16', 'BGR24', 'RGB8')[scale]}_{'EQ' if subtract else 'GT'}",
        )
    return (int(subtract), "SUB" if subtract else "ADD")


def decode_tev_stage(registers: RegisterState, index: int) -> dict[str, Any]:
    order = registers.bp.get(0x28 + index // 2, 0)
    shift = 12 if index & 1 else 0
    order = order >> shift
    tex_map = order & 0x07
    tex_coord = (order >> 3) & 0x07
    texture_enabled = bool((order >> 6) & 1)
    raster_channel = (order >> 7) & 0x07

    color = registers.bp.get(0xC0 + index * 2, 0)
    cbias, csub = (color >> 16) & 0x03, bool((color >> 18) & 1)
    cop, cop_name = _operation(cbias, (color >> 20) & 0x03, csub)
    color_inputs = [(color >> shift) & 0x0F for shift in (12, 8, 4, 0)]
    alpha = registers.bp.get(0xC1 + index * 2, 0)
    abias, asub = (alpha >> 16) & 0x03, bool((alpha >> 18) & 1)
    aop, aop_name = _operation(abias, (alpha >> 20) & 0x03, asub)
    alpha_inputs = [(alpha >> shift) & 0x07 for shift in (13, 10, 7, 4)]
    ksel = registers.bp.get(0xF6 + index // 2, 0)
    kcolor_shift, kalpha_shift = (14, 19) if index & 1 else (4, 9)
    kcsel, kasel = (ksel >> kcolor_shift) & 0x1F, (ksel >> kalpha_shift) & 0x1F
    rswap, tswap = alpha & 0x03, (alpha >> 2) & 0x03

    def swap_table(table_id: int) -> list[int]:
        rg = registers.bp.get(0xF6 + table_id * 2, 0)
        ba = registers.bp.get(0xF7 + table_id * 2, 0)
        return [rg & 3, (rg >> 2) & 3, ba & 3, (ba >> 2) & 3]

    return {
        "index": index,
        "color": {
            "inputs": color_inputs,
            "inputNames": [_enum(CC_NAMES, value, "CC") for value in color_inputs],
            "op": cop,
            "opName": cop_name,
            "bias": cbias,
            "scale": (color >> 20) & 3,
            "scaleName": ("1", "2", "4", "1/2")[(color >> 20) & 3],
            "clamp": bool((color >> 19) & 1),
            "outputReg": (color >> 22) & 3,
        },
        "alpha": {
            "inputs": alpha_inputs,
            "inputNames": [_enum(CA_NAMES, value, "CA") for value in alpha_inputs],
            "op": aop,
            "opName": aop_name,
            "bias": abias,
            "scale": (alpha >> 20) & 3,
            "scaleName": ("1", "2", "4", "1/2")[(alpha >> 20) & 3],
            "clamp": bool((alpha >> 19) & 1),
            "outputReg": (alpha >> 22) & 3,
        },
        "konstColorSel": kcsel,
        "konstAlphaSel": kasel,
        "konstColor": _konst_selector(kcsel),
        "konstAlpha": _konst_selector(kasel, True),
        "texCoordId": tex_coord,
        "texMap": tex_map if texture_enabled else None,
        "channelId": raster_channel,
        "textureEnabled": texture_enabled,
        "rasterSwapTable": rswap,
        "textureSwapTable": tswap,
        "rasterSwap": swap_table(rswap),
        "textureSwap": swap_table(tswap),
    }


def decode_rgba_registers(words: list[int]) -> list[dict[str, Any]]:
    colors = []
    for register in range(4):
        low = words[register * 2]
        high = words[register * 2 + 1]
        raw = [_signed11(low), _signed11(high >> 12), _signed11(high), _signed11(low >> 12)]
        colors.append({"raw": raw, "rgba": [component / 255.0 for component in raw]})
    return colors


def decode_color_channel(
    control: int, flags: int, mat_color: list[float], amb_color: list[float], channel: str
) -> dict[str, Any]:
    mat_source = control & 1
    lighting_enabled = bool((control >> 1) & 1)
    lit_mask = ((control >> 11) & 0x0F) << 4 | ((control >> 2) & 0x0F)
    amb_source = (control >> 6) & 1
    diffuse = (control >> 7) & 3
    attenuation_enabled = bool((control >> 9) & 1)
    attenuation_select = (control >> 10) & 1
    color_bit = 0 if channel == "color" else 1
    ambient_bit = 2 if channel == "color" else 3
    channel_bit = 4 if channel == "color" else 5
    return {
        "channel": channel,
        "enable": bool(flags & (1 << channel_bit)),
        "matColorEnabled": bool(flags & (1 << color_bit)),
        "ambColorEnabled": bool(flags & (1 << ambient_bit)),
        "matColor": mat_color,
        "ambColor": amb_color,
        "matColorSource": mat_source,
        "matColorSourceName": "VERTEX" if mat_source else "REGISTER",
        "ambColorSource": amb_source,
        "ambColorSourceName": "VERTEX" if amb_source else "REGISTER",
        "lightingEnabled": lighting_enabled,
        "litMask": lit_mask,
        "diffuseFunction": diffuse,
        "diffuseFunctionName": _enum(DIFFUSE_NAMES, diffuse),
        "attenuationEnabled": attenuation_enabled,
        "attenuationSelect": attenuation_select,
        "attenuationFunction": ("SPOT" if attenuation_select else "SPEC")
        if attenuation_enabled
        else "NONE",
    }


def tex_srt_matrix(
    mode: int,
    scale_s: float,
    scale_t: float,
    rotation_deg: float,
    translation_s: float,
    translation_t: float,
) -> list[list[float]]:
    """Return the row-major 3x3 GX texture SRT matrix (Basic/Maya/XSI/Max)."""
    theta = math.radians(rotation_deg)
    sin_r, cos_r = math.sin(theta), math.cos(theta)
    if mode == -1:  # Basic
        tx, ty = translation_s, translation_t
        m00, m01 = scale_s * cos_r, -scale_t * sin_r
        m10, m11 = scale_s * sin_r, scale_t * cos_r
    elif mode == 0:  # Maya
        m00, m01 = scale_s * cos_r, scale_t * -sin_r
        m10, m11 = scale_s * sin_r, scale_t * cos_r
        tx = scale_s * (-0.5 * cos_r - 0.5 * sin_r + 0.5 - translation_s)
        ty = scale_t * (-0.5 * cos_r + 0.5 * sin_r - 0.5 + translation_t) + 1.0
    elif mode == 1:  # XSI
        m00, m01 = scale_s * cos_r, scale_s * -sin_r
        m10, m11 = scale_t * sin_r, scale_t * cos_r
        tx = scale_s * sin_r - scale_s * cos_r * translation_s - scale_s * sin_r * translation_t
        ty = (
            -scale_t * cos_r
            - scale_t * sin_r * translation_s
            + scale_t * cos_r * translation_t
            + 1.0
        )
    elif mode == 2:  # 3ds Max
        m00, m01 = scale_s * cos_r, scale_s * sin_r
        m10, m11 = scale_t * -sin_r, scale_t * cos_r
        tx = scale_s * (-cos_r * (translation_s + 0.5) + sin_r * (translation_t - 0.5)) + 0.5
        ty = scale_t * (sin_r * (translation_s + 0.5) + cos_r * (translation_t - 0.5)) + 0.5
    else:
        raise ImportFormatError(f"unsupported MDL0 texture matrix mode {mode}")
    return [[m00, m01, tx], [m10, m11, ty], [0.0, 0.0, 1.0]]


def _mat4_rows_from_effect(data: bytes, offset: int) -> list[list[float]]:
    values = [_f32(data, offset + i * 4) for i in range(12)]
    # Native matrix table stores 3x4 in column-major groups; embed as 4x4 rows.
    return [
        [values[0], values[1], values[2], values[3]],
        [values[4], values[5], values[6], values[7]],
        [values[8], values[9], values[10], values[11]],
        [0.0, 0.0, 0.0, 1.0],
    ]


def _texgen(registers: RegisterState, index: int) -> dict[str, Any]:
    value = registers.xf.get(0x1040 + index, 0)
    projection = (value >> 1) & 1
    form = (value >> 2) & 1
    tg_type = (value >> 4) & 3
    source_index = (value >> 7) & 0x0F
    emboss_source = (value >> 12) & 7
    emboss_light = (value >> 15) & 7
    source = (
        TEXGEN_SOURCE_NAMES[source_index]
        if source_index < len(TEXGEN_SOURCE_NAMES)
        else f"UNKNOWN_{source_index}"
    )
    if tg_type == 1:
        type_id, source = 2 + emboss_light, f"TEXCOORD{emboss_source}"
    elif tg_type == 2:
        type_id, source = 10, "COLOR1" if form else "COLOR0"
    elif tg_type == 3:
        raise ImportFormatError(f"unsupported GX texgen type {tg_type}")
    else:
        type_id = 1 if projection else 0
    dual = registers.xf.get(0x1050 + index, 0)
    return {
        "index": index,
        "source": source,
        "type": type_id,
        "typeName": TEXGEN_TYPE_NAMES.get(type_id, f"UNKNOWN_{type_id}"),
        "projection": "STQ" if projection else "ST",
        "form": "ABC1" if form else "AB11",
        "matrix": 60,
        "normalize": bool((dual >> 8) & 1),
        "postMatrix": (dual & 0xFF) + 64,
    }


def _read_string_relative(data: bytes, base: int, relative: int) -> str:
    start = base + relative
    if start < 4 or start >= len(data):
        raise ImportFormatError("relative MDL0 string offset is outside BRRES")
    length = _u32(data, start - 4)
    end = start + length
    if not length or end >= len(data) or data[end] != 0:
        raise ImportFormatError("invalid MDL0 material texture name")
    try:
        return data[start:end].decode("utf-8")
    except UnicodeDecodeError as exc:
        raise ImportFormatError("invalid material texture name encoding") from exc


def _texture_samplers(
    data: bytes,
    base: int,
    model_end: int,
    texpltt_count: int,
    texpltt_offset: int,
    texture_entries: dict[str, dict[str, Any]],
) -> list[dict[str, Any]]:
    if not texpltt_count:
        return []
    start = base + texpltt_offset
    if texpltt_offset == 0 or start + texpltt_count * 0x34 > model_end:
        raise ImportFormatError("MDL0 sampler table exceeds model bounds")
    samplers = []
    for index in range(texpltt_count):
        item = start + index * 0x34
        name_rel, palette_rel = struct.unpack_from(">ii", data, item)
        tex_map, tlut = struct.unpack_from(">II", data, item + 0x10)
        wrap_s, wrap_t, min_filter, mag_filter = struct.unpack_from(">IIII", data, item + 0x18)
        lod_bias = _f32(data, item + 0x28)
        max_aniso = _u32(data, item + 0x2C)
        bias_clamp, edge_lod = _u8(data, item + 0x30), _u8(data, item + 0x31)
        name = _read_string_relative(data, item, name_rel)
        palette = _read_string_relative(data, item, palette_rel) if palette_rel else None
        if (
            wrap_s >= len(WRAP_NAMES)
            or wrap_t >= len(WRAP_NAMES)
            or min_filter >= len(FILTER_NAMES)
            or mag_filter > 1
        ):
            raise ImportFormatError(f"unsupported sampler state in material texture {name}")
        texture = texture_entries.get(name)
        if texture is None:
            raise ImportFormatError(f"material references missing TEX0 image {name}")
        samplers.append(
            {
                "name": f"tex{index}",
                "textureName": name,
                "texturePng": name,
                "textureSize": [texture["width"], texture["height"]],
                "texMap": tex_map,
                "texCoord": None,
                "texCoords": [],
                "palette": palette,
                "tlut": tlut,
                "wrapS": wrap_s,
                "wrapSName": WRAP_NAMES[wrap_s],
                "wrapT": wrap_t,
                "wrapTName": WRAP_NAMES[wrap_t],
                "minFilter": min_filter,
                "minFilterName": FILTER_NAMES[min_filter],
                "magFilter": mag_filter,
                "magFilterName": FILTER_NAMES[mag_filter],
                "lodBias": lod_bias,
                "maxAniso": max_aniso,
                "biasClamp": bool(bias_clamp),
                "edgeLod": bool(edge_lod),
            }
        )
    return samplers


def _display_list(
    registers: RegisterState, data: bytes, start: int, size: int, bounds: tuple[int, int]
) -> None:
    lo, hi = bounds
    if start < lo or size < 0 or start + size > hi:
        raise ImportFormatError("GX material display list exceeds MDL0 bounds")
    registers.replay(data[start : start + size])


def _tev_registers(state: RegisterState) -> dict[str, Any]:
    return {
        "registers": decode_rgba_registers(state.tev_banks[0]),
        "constants": decode_rgba_registers(state.tev_banks[1]),
    }


def _decode_material(
    data: bytes,
    model_name: str,
    model_start: int,
    model_end: int,
    material_name: str,
    base: int,
    texture_entries: dict[str, dict[str, Any]],
    archive_path: str,
) -> dict[str, Any]:
    if base < model_start or base + 0x40 > model_end:
        raise ImportFormatError("MDL0 material header exceeds model bounds")
    material_size = _u32(data, base)
    if material_size < 0x40 or base + material_size > model_end:
        raise ImportFormatError("invalid MDL0 material size")
    version = _u32(data, model_start + 8)
    header_end = 0x34 + (4 if version >= 10 else 0) + 4
    if header_end + 4 > material_size:
        raise ImportFormatError("MDL0 material header is truncated")
    flags = _u32(data, base + 0x10)
    num_tex_gens, num_channels, num_tev, num_ind = struct.unpack_from(">BBBB", data, base + 0x14)
    if num_tex_gens > 8 or num_channels > 2 or num_tev > 16 or num_ind > 4:
        raise ImportFormatError("invalid MDL0 material stage counts")
    cull_mode = _u32(data, base + 0x18)
    z_comp_loc = bool(_u8(data, base + 0x1C))
    light_set_idx, fog_idx = _i8(data, base + 0x1D), _i8(data, base + 0x1E)
    tev_offset = _u32(data, base + 0x28)
    texpltt_count, texpltt_offset = struct.unpack_from(">II", data, base + 0x2C)
    if tev_offset == 0 or base + tev_offset + 0x20 > model_end:
        raise ImportFormatError("missing or invalid MDL0 TEV entry")
    tev_entry = base + tev_offset
    tev_size = _u32(data, tev_entry)
    tev_stages = _u8(data, tev_entry + 0x0C)
    if tev_size < 0x20 or tev_entry + tev_size > model_end or tev_stages != num_tev:
        raise ImportFormatError("invalid MDL0 TEV table size or stage count")

    registers = RegisterState()
    material_dl_rel = _u32(data, base + header_end)
    if material_dl_rel == 0:
        raise ImportFormatError("missing MDL0 material GX display list")
    material_dl = base + material_dl_rel
    # NW4R's material register list is 32 + 128 + 64 + 160 bytes.
    _display_list(registers, data, material_dl, 384, (base, base + material_size))
    tev_command_start = tev_entry + 0x20
    _display_list(registers, data, tev_command_start, tev_size - 0x20, (model_start, model_end))

    samplers = _texture_samplers(
        data, base, model_end, texpltt_count, texpltt_offset, texture_entries
    )
    tex_srt_flags = _u32(data, base + header_end + 0x16C)
    tex_matrix_mode = _u32(data, base + header_end + 0x170)
    if tex_matrix_mode not in (0, 1, 2, 0xFFFFFFFF):
        raise ImportFormatError(f"unsupported MDL0 tex matrix mode {tex_matrix_mode}")
    srt_entries = []
    matrix_entries = []
    for index in range(8):
        srt_offset = base + header_end + 0x174 + index * 0x14
        flags_for_srt = (tex_srt_flags >> (index * 4)) & 0x0F
        scale_s = 1.0 if flags_for_srt & 2 else _f32(data, srt_offset)
        scale_t = 1.0 if flags_for_srt & 2 else _f32(data, srt_offset + 4)
        rotation = 0.0 if flags_for_srt & 4 else _f32(data, srt_offset + 8)
        trans_s = 0.0 if flags_for_srt & 8 else _f32(data, srt_offset + 12)
        trans_t = 0.0 if flags_for_srt & 8 else _f32(data, srt_offset + 16)
        matrix_base = base + header_end + 0x214 + index * 0x34
        ref_camera, ref_light, map_mode = (
            _i8(data, matrix_base),
            _i8(data, matrix_base + 1),
            _i8(data, matrix_base + 2),
        )
        effect_matrix = _mat4_rows_from_effect(data, matrix_base + 4)
        srt_entries.append(
            {
                "index": index,
                "matrixMode": tex_matrix_mode,
                "scale": [scale_s, scale_t],
                "rotationDeg": rotation,
                "translation": [trans_s, trans_t],
                "matrix": tex_srt_matrix(
                    -1 if tex_matrix_mode == 0xFFFFFFFF else tex_matrix_mode,
                    scale_s,
                    scale_t,
                    rotation,
                    trans_s,
                    trans_t,
                ),
                "mapMode": map_mode,
                "mapModeName": MAP_MODE_NAMES.get(map_mode, f"UNKNOWN_{map_mode}"),
                "refCamera": ref_camera,
                "refLight": ref_light,
                "effectMatrix": effect_matrix,
            }
        )
        matrix_entries.append((ref_camera, ref_light, map_mode, effect_matrix))

    texgens = [_texgen(registers, i) for i in range(num_tex_gens)]
    for texgen in texgens:
        srt_index = texgen["index"]
        srt = srt_entries[srt_index]
        texgen.update(
            {
                "srtIndex": srt_index,
                "matrixMode": srt["matrixMode"],
                "srtMatrix": srt["matrix"],
                "effectMatrix": srt["effectMatrix"],
                "mapMode": srt["mapMode"],
                "mapModeName": srt["mapModeName"],
                "refCamera": srt["refCamera"],
                "refLight": srt["refLight"],
            }
        )
        if srt["mapMode"] == 2:
            texgen["matrix"] = 0  # PNMTX0 projection.
        elif srt["mapMode"] in (1, 3, 4):
            texgen["matrix"] = 30 + srt_index * 3  # texture matrix for environment maps.
        else:
            texgen["matrix"] = 60  # identity for vertex texture coordinates.

    tev = {
        "stages": [decode_tev_stage(registers, i) for i in range(num_tev)],
        **_tev_registers(registers),
    }
    channels = []
    channel_base = base + header_end + 0x3B4
    for index in range(num_channels):
        ch = channel_base + index * 0x14
        channel_flags = _u32(data, ch)
        mat_color = [_u8(data, ch + 4 + i) / 255.0 for i in range(4)]
        amb_color = [_u8(data, ch + 8 + i) / 255.0 for i in range(4)]
        control_color, control_alpha = _u32(data, ch + 0x0C), _u32(data, ch + 0x10)
        channels.append(
            {
                "index": index,
                "flags": channel_flags,
                "flagsDecoded": {
                    "matColor": bool(channel_flags & 1),
                    "matAlpha": bool(channel_flags & 2),
                    "ambColor": bool(channel_flags & 4),
                    "ambAlpha": bool(channel_flags & 8),
                    "colorControl": bool(channel_flags & 16),
                    "alphaControl": bool(channel_flags & 32),
                },
                "color": decode_color_channel(
                    control_color, channel_flags, mat_color, amb_color, "color"
                ),
                "alpha": decode_color_channel(
                    control_alpha, channel_flags, mat_color, amb_color, "alpha"
                ),
                "rawControl": {"color": control_color, "alpha": control_alpha},
            }
        )

    alpha_reg = registers.bp.get(0xF3, 0)
    cmode = registers.bp.get(0x41, 0)
    zmode = registers.bp.get(0x40, 0)
    cull = cull_mode if cull_mode in (0, 1, 2, 3) else 0
    alpha_test = {
        "compareA": (alpha_reg >> 16) & 7,
        "compareAName": COMPARE_NAMES[(alpha_reg >> 16) & 7],
        "referenceA": (alpha_reg & 0xFF) / 255.0,
        "referenceARaw": alpha_reg & 0xFF,
        "compareB": (alpha_reg >> 19) & 7,
        "compareBName": COMPARE_NAMES[(alpha_reg >> 19) & 7],
        "referenceB": ((alpha_reg >> 8) & 0xFF) / 255.0,
        "referenceBRaw": (alpha_reg >> 8) & 0xFF,
        "op": (alpha_reg >> 22) & 7,
        "opName": _enum(ALPHA_OP_NAMES, (alpha_reg >> 22) & 7),
    }
    rop = {
        "blendMode": (
            3
            if (cmode & 1) and ((cmode >> 11) & 1)
            else (1 if cmode & 1 else (2 if cmode & 2 else 0))
        ),
        "blendModeName": "SUBTRACT"
        if (cmode & 1) and ((cmode >> 11) & 1)
        else ("BLEND" if cmode & 1 else ("LOGIC" if cmode & 2 else "NONE")),
        "srcFactor": (cmode >> 8) & 7,
        "srcFactorName": BLEND_FACTOR_NAMES[(cmode >> 8) & 7],
        "dstFactor": (cmode >> 5) & 7,
        "dstFactorName": BLEND_FACTOR_NAMES[(cmode >> 5) & 7],
        "dither": bool((cmode >> 2) & 1),
        "logicOp": (cmode >> 12) & 15,
        "logicOpName": LOGIC_OP_NAMES[(cmode >> 12) & 15],
        "depthTest": bool(zmode & 1),
        "depthFunc": (zmode >> 1) & 7,
        "depthFuncName": COMPARE_NAMES[(zmode >> 1) & 7],
        "depthWrite": bool((zmode >> 4) & 1),
        "colorUpdate": bool((cmode >> 3) & 1),
        "alphaUpdate": bool((cmode >> 4) & 1),
        "cullMode": cull,
        "cullModeName": ("NONE", "FRONT", "BACK", "ALL")[cull],
        "zCompLoc": z_comp_loc,
    }
    # TEV order is stage-dependent; sampler references remain named by native TEX0.
    sampler_by_map = {sampler["texMap"]: sampler for sampler in samplers}
    for stage in tev["stages"]:
        sampler = sampler_by_map.get(stage["texMap"]) if stage["texMap"] is not None else None
        stage["textureName"] = sampler["textureName"] if sampler else None
        if sampler and stage["texCoordId"] not in sampler["texCoords"]:
            sampler["texCoords"].append(stage["texCoordId"])
            if sampler["texCoord"] is None:
                sampler["texCoord"] = stage["texCoordId"]
    return {
        "name": material_name,
        "sourceModel": model_name,
        "sourceArchive": archive_path,
        "flags": {
            "translucent": bool(flags & 0x80000000),
            "raw": flags,
            "zCompLoc": z_comp_loc,
            "cullMode": cull,
        },
        "samplers": samplers,
        "texgens": texgens,
        "texSrt": srt_entries,
        "tev": tev,
        "lighting": {
            "channels": channels,
            "lightSetIndex": light_set_idx,
            "fogIndex": fog_idx,
            "declaredChannelCount": num_channels,
        },
        "alphaTest": alpha_test,
        "rop": rop,
        "declaredCounts": {
            "texGens": num_tex_gens,
            "channels": num_channels,
            "tevStages": num_tev,
            "indirectStages": num_ind,
        },
    }


def _read_model_materials(
    data: bytes,
    model_entry: dict[str, Any],
    texture_entries: dict[str, dict[str, Any]],
    archive_path: str,
) -> list[dict[str, Any]]:
    start, size = model_entry["offset"], model_entry["size"]
    end = start + size
    if end > len(data) or size < 0x30 or data[start : start + 4] != b"MDL0":
        raise ImportFormatError("invalid sample MDL0 bounds")
    material_group_rel = _u32(data, start + 0x10 + 8 * 4)
    if not material_group_rel:
        return []
    group_pos = start + material_group_rel
    material_entries = read_dictionary(data, group_pos, end)
    return [
        _decode_material(
            data, model_entry["name"], start, end, name, entry, texture_entries, archive_path
        )
        for name, entry in material_entries
    ]


def _component_block(body: str, name: str) -> list[float] | None:
    match = re.search(
        rf"(?m)^      {re.escape(name)}:\n(?P<body>.*?)(?=^      [A-Za-z][A-Za-z0-9]*:|\Z)",
        body,
        re.S,
    )
    if not match:
        return None
    vals = {}
    for axis, value in re.findall(
        r"(?m)^        ([XYZRGB]):\s*([-+0-9.eE]+)\s*$", match.group("body")
    ):
        vals[axis] = float(value) if axis in "XYZ" else int(value)
    axes = "XYZ" if name == "Dir" else "RGB"
    if any(axis not in vals for axis in axes):
        raise ImportFormatError(f"incomplete scene {name} vector")
    if axes == "RGB":
        return [vals[a] / 255.0 for a in "RGB"]
    return [float(vals[a]) for a in "XYZ"]


def decode_scene_lighting(text: str, source_file: str) -> dict[str, Any]:
    start = text.find("  LightSetting:")
    if start < 0:
        raise ImportFormatError("scene has no LightSetting")
    end = text.find("\n  TLItemRoot:", start)
    section = text[start:] if end < 0 else text[start:end]
    record_re = re.compile(
        r"(?ms)^    (?P<kind>Light|AmbLight):\n(?P<body>.*?)(?=^    (?:Light|AmbLight):|\Z)"
    )
    lights, ambient = [], []
    for match in record_re.finditer(section):
        kind, body = match.group("kind"), match.group("body")

        def scalar(field: str, default: str | None = None) -> str | None:
            result = re.search(rf"(?m)^      {re.escape(field)}:\s*(\S+)\s*$", body)
            return result.group(1) if result else default

        number = int(scalar("LightNum", "0"))
        color = _component_block(body, "Color")
        if color is None:
            raise ImportFormatError("scene light has no RGB color")
        if kind == "Light":
            direction = _component_block(body, "Dir")
            if direction is None:
                raise ImportFormatError("scene directional light has no direction")
            lights.append(
                {
                    "id": number,
                    "name": f"light{number}",
                    "type": "directional",
                    "enabled": bool(int(scalar("Enable", "0"))),
                    "isSpecular": bool(int(scalar("IsSpecular", "0"))),
                    "color": [*color, 1.0],
                    "direction": direction,
                    "position": None,
                    "attenuation": None,
                    "sourceType": "Light2",
                }
            )
        else:
            ambient.append(
                {
                    "id": number,
                    "name": f"ambient{number}",
                    "color": [*color, 1.0],
                    "sourceType": "AmbLight2",
                }
            )
    if not lights or not ambient:
        raise ImportFormatError("scene LightSetting must contain directional and ambient records")
    return {
        "sourceFile": source_file,
        "binding": "preview_environment_unverified_for_model_archive",
        "cameraLook": None,
        "lights": lights,
        "ambient": ambient,
    }


def _material_entry_map(data: bytes) -> tuple[dict[str, dict[str, Any]], dict[str, dict[str, Any]]]:
    groups = index_brres(data)
    by_type = {
        kind: {
            entry["name"]: entry
            for group in groups
            for entry in group["entries"]
            if entry["type"] == kind
        }
        for kind in ("MDL0", "TEX0")
    }
    return by_type["MDL0"], by_type["TEX0"]


def decode_archive(
    archive_path: Path,
    scene_path: Path | None = None,
    *,
    model_names=SAMPLE_MODELS,
    board_objects=False,
) -> dict[str, Any]:
    archive_path = archive_path.resolve()
    data = archive_path.read_bytes()
    models, texture_records = _material_entry_map(data)
    texture_entries = {}
    texture_pngs = {}
    for name, record in texture_records.items():
        # Decode only images referenced by the six proof materials after parsing below.
        texture_entries[name] = {
            "offset": record["offset"],
            "size": record["size"],
            "width": _u16(data, record["offset"] + 0x1C),
            "height": _u16(data, record["offset"] + 0x1E),
        }

    materials = {}
    for model_name in model_names:
        if model_name not in models:
            raise ImportFormatError(f"missing sample MDL0 {model_name}")
        for material in _read_model_materials(
            data, models[model_name], texture_entries, archive_path.as_posix()
        ):
            key = model_name + "/" + material["name"] if board_objects else material["name"]
            if key in materials:
                raise ImportFormatError(f"duplicate target material name: {material['name']}")
            materials[key] = material
    wanted = {
        sampler["textureName"]
        for material in materials.values()
        for sampler in material["samplers"]
    }
    if board_objects:
        # The shop, district and building PAT0 tracks select numbered native palettes.
        for name in tuple(wanted):
            if name.endswith(".00"):
                wanted.update(
                    key
                    for key in texture_records
                    if key.startswith(name[:-2]) and key[-2:].isdigit()
                )
    for name in sorted(wanted):
        entry = texture_records[name]
        png = decode_texture(data, entry["offset"])
        texture_pngs[name] = {
            "textureName": name,
            "texturePng": name,
            "sourceOffset": entry["offset"],
            "sourceSize": entry["size"],
            "width": texture_entries[name]["width"],
            "height": texture_entries[name]["height"],
            "gxFormat": _u32(data, entry["offset"] + 0x20),
            "pngBytes": len(png),
            "pngDataUrl": "data:image/png;base64," + base64.b64encode(png).decode("ascii"),
        }

    lighting = None
    if scene_path is not None:
        scene_path = scene_path.resolve()
        try:
            source_file = scene_path.relative_to(
                ROOT / ".runtime/fortune-street-graphics"
            ).as_posix()
        except ValueError:
            source_file = scene_path.as_posix()
        lighting = decode_scene_lighting(scene_path.read_text(encoding="utf-8"), source_file)
    return {
        "schemaVersion": 1,
        "source": {
            "archive": archive_path.as_posix(),
            "models": list(model_names),
            "materialCount": len(materials),
            "coordinateSystem": "GX/NW4R source; no scene binding implied",
        },
        "materialsByName": materials,
        "texturesByName": texture_pngs,
        "lighting": lighting,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, default=DEFAULT_ARCHIVE)
    parser.add_argument("--scene", type=Path, default=DEFAULT_SCENE)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    if args.output.resolve() in {args.archive.resolve(), args.scene.resolve()}:
        parser.error("choose an output path distinct from the input archive and scene")
    manifest = decode_archive(args.archive, args.scene)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(manifest, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(
        f"Decoded {len(manifest['materialsByName'])} GX materials and "
        f"{len(manifest['texturesByName'])} TEX0 images -> {args.output.resolve()}"
    )


if __name__ == "__main__":
    main()
