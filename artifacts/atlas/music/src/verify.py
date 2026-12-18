"""Decode every delivered work, audit the joints and make the listening reel.

The reel places a new world on each eight second mark, with a short
overlap at both ends. The seam audition file stays in the ignored studio.
"""

import json
import re
from pathlib import Path
from struct import unpack_from
from subprocess import run
from tempfile import TemporaryDirectory

import numpy as np
from folio import LIB, MEDIA, ROOT, SONGS, SR, STUDIO
from render import metadata, write

# Chosen entrances into each theme, counted from the prelude in 0-based bars.
HIGHLIGHTS = {
    "river-town": 4,
    "great-hall": 1,
    "ski-resort": 4,
    "shrine": 12,
    "clockwork": 12,
    "storm-plains": 28,
    "frostfire": 12,
    "sky-harbor": 4,
    "coral": 4,
    "moon-garden": 4,
    "sun-dunes": 8,
    "starfall": 28,
    "pirate-cove": 4,
    "glasshouse": 16,
    "honeyvale": 4,
    "cloud-library": 20,
    "autumn-fair": 4,
    "toy-railway": 4,
    "crystal-forge": 4,
    "aurora": 12,
    "opera": 4,
    "dragon-bones": 4,
    "sugar-isles": 4,
    "jungle-temple": 4,
}


def decode(track, path):
    run(["afconvert", "-f", "WAVE", "-d", "LEI16", str(track), str(path)], check=True)
    # afconvert can emit WAVE_FORMAT_EXTENSIBLE even for ordinary stereo.
    data = path.read_bytes()
    assert data[:4] == b"RIFF" and data[8:12] == b"WAVE"
    found = False
    i = 12
    while i + 8 <= len(data):
        kind, length = unpack_from("<4sI", data, i)
        i += 8
        if kind == b"fmt ":
            fmt, channels, hz, _, _, bits = unpack_from("<HHIIHH", data, i)
            assert fmt in (1, 65534) and (channels, hz, bits) == (2, SR, 16)
            found = True
        elif kind == b"data":
            assert found and length % 4 == 0
            return np.frombuffer(data, "<i2", length // 2, i).reshape(-1, 2)
        i += length + (length % 2)
    raise ValueError(track)


def validate(song, info):
    assert metadata(song) == info
    assert (LIB / "midi" / (song.slug + ".mid")).read_bytes() == song.midi(song.events()), song.slug
    path = MEDIA / info["file"]
    with TemporaryDirectory(dir=STUDIO) as temp:
        x = decode(path, Path(temp) / "decoded.wav")
    start, end = [round(info[q] * SR) for q in ("loopStart", "loopEnd")]
    assert len(x) == end + SR // 10 and end - start >= 50 * SR
    before, after = SR // 4, SR // 10
    assert np.array_equal(x[start - before : start + after], x[end - before : end + after]), (
        song.slug
    )
    peak = max(int(x.max()), -int(x.min())) / 32767
    rms = np.sqrt(np.mean(x.astype(np.float32) ** 2, dtype=np.float64)) / 32767
    assert peak < 0.95 and 0.11 < rms < 0.15
    assert abs(int(x[0, 0])) + abs(int(x[0, 1])) == 0
    print(
        f"{song.slug:<16}{(end - start) / SR:6.2f}s   {20 * np.log10(peak):5.2f} dBFS   "
        f"{20 * np.log10(rms):5.2f} dB RMS   {before + after:,} matching frames",
        flush=True,
    )
    clip_start = song.bar * HIGHLIGHTS[song.slug] - SR // 2
    clip = x[clip_start : clip_start + 9 * SR].astype(np.float32) / 32767
    # Reconstruct a real jump exactly where Web Audio will wrap.
    seam = (
        np.concatenate((x[end - 3 * SR : end], x[start : start + 3 * SR])).astype(np.float32)
        / 32767
    )
    return clip, seam


def fades(pcm, n):
    weights = np.sin(np.linspace(0, np.pi / 2, n)) ** 2
    pcm[:n] *= weights[:, None]
    pcm[-n:] *= weights[::-1, None]


def run_checks():
    STUDIO.mkdir(exist_ok=True, parents=True)
    info = json.loads((MEDIA / "scores.json").read_text())
    # The printed guide and reel follow the on-screen order.
    catalog = (ROOT / "web/src/atlas/catalog.ts").read_text()
    order = re.findall(r'\["([\w-]+)", "[^"]+", "#', catalog)
    assert len(order) == len(SONGS) and set(order) == set(SONGS) == set(HIGHLIGHTS) == set(info)
    reel = np.zeros(((8 * len(SONGS) + 1) * SR, 2), np.float32)
    seams = []
    for j, slug in enumerate(order):
        clip, seam = validate(SONGS[slug], info[slug])
        fades(clip, SR)
        fades(seam, SR // 3)
        seams.append(seam)
        offset = 8 * j * SR
        reel[offset : offset + len(clip)] += clip
    write(STUDIO / "joins.wav", np.concatenate(seams).T)
    write(STUDIO / "preview.wav", reel.T)
    run(
        [
            "afconvert",
            "-f",
            "m4af",
            "-d",
            "aac",
            "-b",
            "224000",
            str(STUDIO / "preview.wav"),
            str(LIB / "Atlas.m4a"),
        ],
        check=True,
    )


if __name__ == "__main__":
    run_checks()
