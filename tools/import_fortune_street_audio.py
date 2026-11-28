#!/usr/bin/env python3
"""Import selected NintendoWare sound effects from a personal Wii dump."""

import argparse
import hashlib
import json
import struct
import wave
from pathlib import Path

# The archive symbols identify the cues; the roles identify web presentation events.
CUES = {
    "menu-confirm": "SE_DECIDE",
    "menu-cancel": "SE_CANCEL",
    "menu-cursor": "SE_CURSOR",
    "dice-shake": "SE_DICESHAKE",
    "dice-throw": "SE_DICETHROW",
    "dice-roll": "SE_DICEROLL",
    "piece-step": "SE_WALK",
    "suit-collect": "SE_GET_MARK",
    "rent-pay": "SE_PAY_S",
    "shop-buy": "SE_BUY_SHOP",
    "shop-sell": "SE_SELL_SHOP",
    "shop-invest": "SE_ZOUSHI",
    "shop-price-up": "SE_SHOP_PRICE_UP",
    "stock-price-up": "SE_STK_PRICE_UP",
    "stock-price-down": "SE_STK_PRICE_DOWN",
    "venture-window": "SE_CHANCE_WINDOW",
    "venture-cursor": "SE_CHANCE_CURSOR",
    "venture-reveal": "SE_CHANCE_OPEN",
}

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / ".runtime" / "fortune-street-audio"


def u32(data, offset):
    return struct.unpack_from(">I", data, offset)[0]


def expect(data, offset, signature):
    if data[offset : offset + len(signature)] != signature:
        raise ValueError(f"Expected {signature!r} at offset {offset:#x}")


def references(data, base, table):
    """Read a NintendoWare list of typed references relative to base."""
    for index in range(u32(data, table)):
        yield base + u32(data, table + 8 + index * 8)


def symbol_table(archive):
    section = u32(archive, 16)
    expect(archive, section, b"SYMB")
    base = section + 8
    table = base + u32(archive, base)
    for index in range(u32(archive, table)):
        start = base + u32(archive, table + 4 + index * 4)
        yield archive[start : archive.index(0, start)].decode("ascii")


def archive_segments(archive, base):
    """Index each group file by header offset and wave-data offset."""
    groups = base + u32(archive, base + 36)
    for group in references(archive, base, groups):
        header_base = u32(archive, group + 16)
        audio_base = u32(archive, group + 24)
        for entry in references(archive, base, base + u32(archive, group + 36)):
            yield u32(archive, entry), (
                header_base + u32(archive, entry + 4),
                audio_base + u32(archive, entry + 12),
            )


def wave_sound(archive, header, bank, note_index):
    expect(archive, header, b"RWSD\xfe\xff\x01\x03")
    data = header + u32(archive, header + 16)
    expect(archive, data, b"DATA")
    base = data + 8
    entry = list(references(archive, base, base))[note_index]
    notes = list(references(archive, base, base + u32(archive, entry + 20)))
    if len(notes) != 1:
        raise ValueError("Expected a single-note sound")
    wave_id = u32(archive, notes[0])

    expect(archive, bank, b"RWAR\xfe\xff")
    table = bank + u32(archive, bank + 16)
    wave_data = bank + u32(archive, bank + 24)
    expect(archive, table, b"TABL")
    expect(archive, wave_data, b"DATA")
    if wave_id >= u32(archive, table + 8):
        raise ValueError(f"Wave {wave_id} falls outside the wave archive")
    record = table + 12 + wave_id * 12
    start = wave_data + u32(archive, record + 4)
    return archive[start : start + u32(archive, record + 8)]


def extract_cues(archive):
    expect(archive, 0, b"RSAR\xfe\xff")
    names = list(symbol_table(archive))
    section = u32(archive, 24)
    expect(archive, section, b"INFO")
    base = section + 8
    files = dict(archive_segments(archive, base))
    sounds = {}
    for entry in references(archive, base, base + u32(archive, base + 4)):
        symbol = u32(archive, entry)
        if symbol < len(names):
            sounds[names[symbol]] = entry

    for role, name in CUES.items():
        entry = sounds[name]
        if archive[entry + 22] != 3:
            raise ValueError(f"{name} does not identify a wave sound")
        note_index = u32(archive, base + u32(archive, entry + 28))
        header, bank = files[u32(archive, entry + 4)]
        volume = archive[entry + 20] / 127
        yield role, name, volume, wave_sound(archive, header, bank, note_index)


def decode_dsp(data, start, codec_info, sample_count):
    coefficients = struct.unpack_from(">16h", data, codec_info)
    history_1, history_2 = struct.unpack_from(">hh", data, codec_info + 36)
    samples = []
    for frame in range(start, start + ((sample_count + 13) // 14) * 8, 8):
        control = data[frame]
        predictor = (control >> 4) * 2
        scale = 1 << (control & 15)
        for index in range(min(14, sample_count - len(samples))):
            packed = data[frame + 1 + index // 2]
            nibble = (packed >> (4 if index % 2 == 0 else 0)) & 15
            if nibble >= 8:
                nibble -= 16
            value = ((nibble * scale << 11) + 1024
                     + coefficients[predictor] * history_1
                     + coefficients[predictor + 1] * history_2) >> 11
            sample = max(-32768, min(32767, value))
            samples.append(sample)
            history_2, history_1 = history_1, sample
    return samples


def dsp_sample_count(nibbles):
    frames, remainder = divmod(nibbles, 16)
    return frames * 14 + max(0, remainder - 2)


def decode_rwav(data):
    expect(data, 0, b"RWAV\xfe\xff")
    info = u32(data, 16)
    audio = u32(data, 24)
    expect(data, info, b"INFO")
    expect(data, audio, b"DATA")
    info += 8
    encoding, looped, channels, rate_high, rate_low = struct.unpack_from(">BBBBH", data, info)
    rate = (rate_high << 16) | rate_low
    if encoding != 2 or not 1 <= channels <= 2 or rate == 0:
        raise ValueError("Expected a mono or stereo DSP-ADPCM wave")
    if data[info + 6] != 0 or info + u32(data, info + 20) != audio:
        raise ValueError("Unexpected RWAV audio data location")
    sample_count = dsp_sample_count(u32(data, info + 12))
    loop_start = dsp_sample_count(u32(data, info + 8)) if looped else None
    channel_table = info + u32(data, info + 16)
    channel_samples = []
    for index in range(channels):
        entry = info + u32(data, channel_table + index * 4)
        start = audio + 8 + u32(data, entry)
        codec_info = info + u32(data, entry + 4)
        channel_samples.append(decode_dsp(data, start, codec_info, sample_count))
    return rate, loop_start, channel_samples


def export_audio(dump, output_dir):
    source = dump / "files" / "sound" / "Itast.brsar"
    archive = source.read_bytes()
    output_dir.mkdir(parents=True, exist_ok=True)
    manifest = {}
    for role, symbol, volume, data in extract_cues(archive):
        rate, loop_start, channels = decode_rwav(data)
        frames = len(channels[0])
        peak = max(abs(sample) for channel in channels for sample in channel)
        if frames <= 0 or peak <= 0:
            raise ValueError(f"Empty or silent sound for {symbol}")
        wav_name = f"{role}.wav"
        with wave.open(str(output_dir / wav_name), "wb") as output:
            output.setparams((len(channels), 2, rate, frames, "NONE", "not compressed"))
            pcm = [sample for frame in zip(*channels) for sample in frame]
            output.writeframes(struct.pack(f"<{len(pcm)}h", *pcm))
        manifest[role] = {
            "symbol": symbol, "file": wav_name, "volume": volume,
            "duration": round(frames / rate, 5), "peak": peak,
            "loopStart": None if loop_start is None else loop_start / rate,
        }
        print(f"{role:18} {symbol:18} {frames / rate:6.3f}s  peak {peak:5}")
    (output_dir / "manifest.json").write_text(json.dumps({
        "archive": source.name, "sha256": hashlib.sha256(archive).hexdigest(), "cues": manifest,
    }, indent=2) + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "dump", type=Path, help="Extracted Wii disc root containing files/sound/Itast.brsar"
    )
    args = parser.parse_args()
    if OUTPUT.is_symlink() or not OUTPUT.resolve().is_relative_to(ROOT / ".runtime"):
        parser.error("expected a local, gitignored .runtime output directory")
    export_audio(args.dump, OUTPUT)


if __name__ == "__main__":
    main()
