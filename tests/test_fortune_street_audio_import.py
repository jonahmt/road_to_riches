"""Verify identifier lookup and the WAV output using only synthetic archive data."""

import importlib
import json
import struct
import wave
from pathlib import Path

import pytest


def synthetic_archive(second_symbol):
    blob = bytearray(0x400)

    def words(offset, *values):
        struct.pack_into(f">{len(values)}I", blob, offset, *values)

    def section(offset, signature):
        blob[offset : offset + len(signature)] = signature

    def pointer_list(offset, *offsets):
        words(offset, len(offsets))
        for index, target in enumerate(offsets):
            words(offset + 4 + 8 * index, 0x01000000, target)

    section(0, b"RSAR\xfe\xff")
    words(0x10, 0x40, 0, 0x80)
    section(0x40, b"SYMB")
    words(0x48, 4, 2, 16, 24)
    section(0x58, b"SE_WALK\0" + second_symbol.encode("ascii") + b"\0")
    section(0x80, b"INFO")
    # INFO sound table lists the identifiers in reverse symbol order.
    words(0x8C, 0x28)
    words(0xAC, 0x40)
    pointer_list(0xB0, 0x60, 0x84)
    pointer_list(0xC8, 0xB0)
    words(0xE8, 1, 64)
    section(0xFC, bytes([16, 0, 3]))
    words(0x104, 0x100)
    words(0x10C, 0, 64)
    section(0x120, bytes([8, 0, 3]))
    words(0x128, 0x104)
    words(0x148, 0x190, 0, 0x250, 0, 0x01000000, 0xD8)
    pointer_list(0x160, 0xE8)
    words(0x188, 0, 1)
    words(0x170, 64, 0, 0, 0, 0)

    # Two RWSD sounds address waves in reverse order.
    section(0x190, b"RWSD\xfe\xff\x01\x03")
    words(0x1A0, 0x20)
    section(0x1B0, b"DATA")
    pointer_list(0x1B8, 0x18, 0x30)
    words(0x1E4, 0x48)
    words(0x1FC, 0x54)
    pointer_list(0x200, 0x60)
    pointer_list(0x20C, 0x64)
    words(0x218, 1, 0)

    section(0x250, b"RWAR\xfe\xff")
    words(0x260, 0x20, 0, 0x50)
    section(0x270, b"TABL")
    words(0x278, 2, 0x01000000, 0x10, 0xA0, 0x01000000, 0xB0, 0xA0)
    section(0x2A0, b"DATA")
    for start, first_sample in ((0x2B0, 0x30), (0x350, 0x70)):
        section(start, b"RWAV\xfe\xff")
        words(start + 16, 0x20, 0, 0x88)
        section(start + 0x20, b"INFO")
        section(start + 0x28, b"\x02\x01\x01\x00\x7d\x00")
        words(start + 0x30, 2, 5, 0x1C, 0x60)
        words(start + 0x44, 0x20)
        words(start + 0x48, 0, 0x30)
        section(start + 0x88, b"DATA")
        section(start + 0x90, bytes([1, first_sample, 0xF0]))
    return blob


@pytest.mark.parametrize(("role", "symbol"), [
    ("menu-confirm", "SE_DECIDE"),
    ("shop-price-up", "SE_SHOP_PRICE_UP"),
])
def test_source_symbols_resolve_to_correct_adpcm_wave(tmp_path, monkeypatch, role, symbol):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "tools"))
    importer = importlib.import_module("import_fortune_street_audio")
    monkeypatch.setattr(importer, "CUES", {
        key: importer.CUES[key] for key in ("piece-step", role)
    })
    dump = tmp_path / "dump"
    archive = dump / "files/sound/Itast.brsar"
    archive.parent.mkdir(parents=True)
    archive.write_bytes(synthetic_archive(symbol))
    output = tmp_path / "output"

    importer.export_audio(dump, output)

    for key, sample in (("piece-step", 6), (role, 14)):
        with wave.open(str(output / f"{key}.wav")) as sound:
            assert sound.getframerate() == 32000
            assert sound.getnframes() == 3
            assert struct.unpack("<3h", sound.readframes(3)) == (sample, 0, -2)
    manifest = json.loads((output / "manifest.json").read_text())
    assert manifest["cues"]["piece-step"]["symbol"] == "SE_WALK"
    assert manifest["cues"]["piece-step"]["volume"] == 8 / 127
    assert manifest["cues"][role]["symbol"] == symbol
    assert manifest["cues"][role]["loopStart"] == 0
