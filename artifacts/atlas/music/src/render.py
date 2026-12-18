"""Render the atlas from its MIDI arrangement, with a little elastic time."""

import json
import math
import subprocess
import sys
import wave
from random import Random

import music  # noqa: F401
import numpy as np
from folio import LIB, MEDIA, SONGS, SR, STUDIO

# isort: split
# folio adds the existing orchestral instrument directory.
import luthier
import samplebank
import tabor


def rms(x):
    return np.sqrt(np.mean(np.square(x), dtype=np.float64))


def write(file, x):
    with wave.open(str(file), "wb") as w:
        w.setparams((2, 2, SR, 0, "NONE", ""))
        for i in range(0, x.shape[1], SR):
            w.writeframes(np.rint(x[:, i : i + SR].T * 32767).astype("<i2").tobytes())


# Ratio, level, decay of each resonating mode. Wood has a strong first
# overtone two octaves above its fundamental. Glass is excited by a bow,
# not a hammer. The zither uses the twin courses of the existing lute.
MODES = {
    "celesta": [
        (1, 0.89, 0.70),
        (2.008, 0.15, 0.31),
        (4.02, 0.07, 0.29),
        (5.43, 0.042, 0.11),
        (8.5, 0.024, 0.08),
    ],
    "wood": [(1, 1, 0.34), (2, 0.13, 0.20), (3.982, 0.33, 0.087), (9.91, 0.062, 0.04)],
    "vibes": [(1, 1, 1.12), (1.002, 0.18, 0.64), (4.02, 0.16, 0.54), (9.9, 0.04, 0.15)],
    "flue": [(1, 1, 14), (2, 0.26, 15), (3, 0.11, 18), (4, 0.02, 12), (0.998, 0.19, 13)],
    # Coupled octave and fifth modes ring briefly after a rubber mallet hits.
    "pan": [(1, 1, 0.48), (2.002, 0.41, 0.24), (2.985, 0.18, 0.21), (4.74, 0.07, 0.06)],
    "bamboo": [(1, 1, 0.25), (2.91, 0.26, 0.13), (4.83, 0.12, 0.065), (6.89, 0.055, 0.028)],
    "steel": [
        (1, 1, 1.3),
        (2.02, 0.19, 0.9),
        (2.77, 0.12, 0.44),
        (4.124, 0.12, 0.35),
        (5.9, 0.038, 0.18),
        (8.5, 0.021, 0.1),
    ],
    "glass": [(1, 1, 5), (2.001, 0.15, 3), (2.996, 0.09, 4), (4.011, 0.045, 2)],
}


def mallet(name, p, d, v, seed):
    rng = Random(seed)
    hold = name in ("glass", "flue")
    tail = 0.7 if hold else 1.34
    f = 440 * 2 ** ((p - 69) / 12)
    t = np.arange(round((d + tail) * SR), dtype=np.float32) / SR
    y = np.zeros_like(t)
    for mode, level, decay in MODES[name]:
        if f * mode > 12400:
            continue
        hz = f * mode
        phase = t * (2 * math.pi * hz) + rng.random()
        if name == "glass":
            phase += 0.14 * np.sin(2 * math.pi * rng.uniform(3, 4) * t)
        if name == "pan":
            phase += (math.tau * hz * 0.00016) * (-np.expm1(-t / 0.025))
        y += level * np.exp(-t / decay) * np.sin(phase)
    if name == "vibes":
        y *= 0.90 + 0.10 * np.sin(2 * math.pi * 4.6 * t)
    y *= -np.expm1(-t / (min(0.3, 0.25 * d) if hold else 0.003))
    y *= np.cos(np.maximum(0, t - d) * (math.pi * 0.5 / tail)) ** 2
    y *= 0.14 * (v / 100) ** 1.3 / rms(y[: int(SR * (0.44 if hold else 0.18))])
    return y


def play(name, pitch, d, v, seed):
    if name in MODES:
        return mallet(name, pitch, d, v, seed) * (0.62 if name == "glass" else 0.74)
    if name in ("harp", "lute", "bell", "zither"):
        if name == "zither":
            y = luthier.play("lute", pitch, d, v, seed)
            # A light press against the bridge after each stroke.
            i = np.arange(len(y))
            travel = np.cumsum(1 + 0.0038 * np.exp(-i / (SR * 0.11)))
            y = np.interp(travel, i, y, right=0).astype(np.float32)
            return y * 0.88
        return luthier.play(name, pitch, d, v, seed) * (0.54 if name == "bell" else 0.83)
    if name in tabor_names:
        return tabor.play(name, pitch, d, v, seed) * (
            0.38
            if name == "tabor"
            else 0.094
            if name == "shaker"
            else 0.17
            if name == "tamb"
            else 0.28
        )
    if name == "pizz":
        # Soften the transient of the octave-raised upright with a bowed
        # understory. Its short decay keeps the waltz offbeats buoyant.
        y = samplebank.play("strings_short", pitch, d, v, seed)
        pluck = samplebank.play(name, pitch, d, v, seed)
        y *= 0.45
        y[: len(pluck)] += 0.23 * pluck
        return y
    y = samplebank.play(name, pitch, d, v, seed)
    if name == "bass":
        attack = min(round(0.03 * SR), len(y))
        y[:attack] *= np.sin(np.linspace(0, np.pi / 2, attack))
        return y * 0.57
    if name not in ("pizz", "bass"):
        attack = min(0.29 * d, 0.11 if name in ("strings", "cello", "horn") else 0.044)
        a = round(attack * SR)
        y[:a] *= np.sin(np.linspace(0, np.pi / 2, a, dtype=np.float32)) ** 2
        y *= np.interp(
            np.linspace(0, 1, len(y), dtype=np.float32),
            [0, 0.18, 0.47, 0.76, 1],
            [0.76, 0.98, 1.05, 0.89, 0.42],
        )
    return y * (0.69 if name in ("horn", "flute") else 0.78)


tabor_names = ("roll", "shaker", "tamb", "tabor", "rim")


def room(send, amount):
    path = STUDIO / "room.wav"
    if not path.exists():
        source = (
            "/Library/Audio/Impulse Responses/Apple/02 Medium Spaces/01 Rooms/"
            "02.0s Prince Hall One-OST.SDIR"
        )
        subprocess.run(["afconvert", "-f", "WAVE", "-d", "LEI16", source, str(path)], check=True)
    with wave.open(str(path), "rb") as w:
        assert w.getframerate() == SR and w.getnchannels() == 2
        hall = np.frombuffer(w.readframes(w.getnframes()), "<i2").reshape(-1, 2).astype(float).T
    hall[:, :735] = 0
    hall[:, 735:1470] *= np.linspace(0, 1, 735)
    size = 262144
    hop = size // 2
    f = np.fft.rfftfreq(size, 1 / SR)
    ir = np.fft.rfft(hall, size) * np.interp(
        f, [0, 90, 210, 450, 1850, 4300, 9000, 16500], [0, 0.16, 0.70, 0.95, 1, 0.79, 0.30, 0.03]
    )
    wet = np.zeros((2, len(send)), np.float32)
    for start in range(0, len(send), hop):
        end = min(len(send), start + size)
        block = np.fft.rfft(send[start : start + hop], size)
        wet[:, start:end] += np.fft.irfft(block * ir)[:, : end - start]
    wet *= amount / rms(wet)
    return wet


def mix(song, events):
    tick = song.bar / song.length
    n = (8 + song.loop_bars) * song.bar
    loop = song.loop_bars * song.bar
    dry = np.zeros((2, n), np.float32)
    send = np.zeros(n, np.float32)
    rng = Random(song.seed)
    for j, (voice, pos, gate, p, v, pan) in enumerate(events):
        sustain = voice in ("strings", "cello", "horn", "clarinet", "flute")
        lag = -0.037 if voice in ("strings", "cello", "horn") else -0.012 if sustain else 0
        # One conductor across the desks, with small independent breaths.
        lag += rng.uniform(-0.007, 0.007) + 0.017 * math.sin(math.pi * pos / song.length)
        start = max(0, round(pos * tick + lag * SR))
        d = gate * tick / SR + (0.040 if sustain else 0)
        y = play(voice, p, d, v, j + song.seed)
        send_gain = 0.30 if voice in ("bass", "tabor", "pizz") else 1.14 if sustain else 0.74
        for offset in [0, loop] if 4 * song.length <= pos <= 8 * song.length else [0]:
            a = start + offset
            if a >= n:
                continue
            b = min(a + len(y), n)
            note = y[: b - a]
            angle = (pan + 1) * math.pi / 4
            dry[0, a:b] += math.cos(angle) * note
            dry[1, a:b] += math.sin(angle) * note
            send[a:b] += send_gain * note
    dry += room(send, song.hall * rms(dry))
    del send
    e = np.sqrt(np.mean(dry.reshape(2, -1, song.bar) ** 2, axis=(0, 2)))
    gains = np.clip((np.median(e) / np.maximum(e, 1e-6)) ** 0.46, 0.76, 1.36)
    for a in range(0, n, SR):
        dry[:, a : a + SR] *= np.interp(
            np.arange(a, min(n, a + SR)), (np.arange(len(e)) + 0.5) * song.bar, gains
        )
    dry *= 0.134 / rms(dry)
    dry[:] = 0.925 * np.tanh(dry / 0.925)
    dry[:, : SR // 4] *= np.sin(np.linspace(0, math.pi / 2, SR // 4))
    # Crossfade the identical performance in the reprise, after the
    # previous harmony has long stopped ringing. Keep the final 250 ms
    # and 100 ms beyond the loop point bit-identical to the first pass.
    length = song.bar
    source = dry[:, n - loop - length : n - loop]
    weight = np.sin(np.minimum(1, np.linspace(0, 1.62, length)) * math.pi / 2) ** 2
    dry[:, -length:] += (source - dry[:, -length:]) * weight
    dry[:, -SR // 4 :] = source[:, -SR // 4 :]
    return np.concatenate([dry, dry[:, n - loop : n - loop + SR // 10]], axis=1)


def metadata(s):
    return {
        "title": s.title,
        "file": s.slug + ".flac",
        "loopStart": 8 * s.bar / SR,
        "loopEnd": (8 + s.loop_bars) * s.bar / SR,
    }


def render(song):
    events = song.events()
    (LIB / "midi").mkdir(exist_ok=True, parents=True)
    (LIB / "midi" / (song.slug + ".mid")).write_bytes(song.midi(events))
    pcm = mix(song, events)
    wav = STUDIO / "mix.wav"
    write(wav, pcm)
    out = MEDIA / metadata(song)["file"]
    subprocess.run(["afconvert", "-f", "flac", "-d", "flac", str(wav), str(out)], check=True)
    print(
        song.slug,
        len(events),
        round(rms(pcm), 4),
        round(abs(pcm).max(), 4),
        out.stat().st_size,
        flush=True,
    )


if __name__ == "__main__":
    STUDIO.mkdir(exist_ok=True, parents=True)
    MEDIA.mkdir(exist_ok=True, parents=True)
    for key in sys.argv[1:] or SONGS:
        render(SONGS[key])
    manifest = {
        s.slug: metadata(s) for s in SONGS.values() if (MEDIA / (s.slug + ".flac")).is_file()
    }
    (MEDIA / "scores.json").write_text(json.dumps(manifest, indent=2) + "\n")
