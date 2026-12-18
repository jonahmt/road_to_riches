"""Dry jazz voices for the ticker cue. All notes are in concert MIDI."""

import math
import re
from random import Random

import numpy as np
import samplebank as bank

SR = bank.SR


def _register():
    # The older AIFF alto collection uses C3 for middle C. The WAV brass
    # recordings use C4. These are sounding pitches, no Eb/Bb transposition.
    sax, trombone, attacks = [], [], []
    for path in sorted((bank.ROOT / "Alto Sax").glob("YTASMLNOM*")):
        match = re.search(r"([A-G])(\d)X\d+$", path.name)
        if match:
            pitch = 12 * (int(match[2]) + 2) + "C D EF G A B".index(match[1])
            sax.append((pitch, False, path))
    for path in sorted((bank.ROOT / "Trombones").rglob("*.wav")):
        match = re.search(r"_([A-G])(#?)(\d)$", path.stem)
        if match:
            pitch = 12 * (int(match[3]) + 1) + "C D EF G A B".index(match[1]) + bool(match[2])
            takes = attacks if "_stac_" in path.stem else trombone
            takes.append((pitch, "_ff" in path.stem, path))
    # Share the orchestral sampler's pitch calibration, resampler and bounded cache.
    bank._INDEX.update(ticker_alto=sax, ticker_bone=trombone, ticker_bone_short=attacks)


_register()


def _fall(voice, gate, semitones):
    """A relaxed lip bend over the last few milliseconds of a held note."""
    start = gate - min(gate // 5, round(0.085 * SR))
    tail = voice[start:]
    t = np.linspace(0, 1, len(tail))
    # Integrating relative frequencies keeps the incoming waveform continuous.
    offset = np.cumsum(np.exp2((-semitones / 12) * t**1.75)) - 1
    tail[:] = np.interp(offset, np.arange(len(tail)), tail)


def play(inst: str, midi: int, seconds: float, velocity: int, seed: int) -> np.ndarray:
    """Return a mono float32 attack, body and release at 44100 Hz."""
    section = {"sax": "ticker_alto", "trumpet": "trumpet", "trombone": "ticker_bone"}[inst]
    if not math.isfinite(seconds) or not 0 <= seconds <= 120:
        raise ValueError("duration must be in [0, 120] seconds")
    gate = round(seconds * SR)
    if not gate or velocity <= 0:
        return np.zeros(gate, dtype=np.float32)
    rng = Random(int(seed))
    stab = seconds <= 0.19
    if stab and inst != "sax":
        section += "_short"
    loud = velocity + rng.uniform(-4, 4) >= (97 if inst == "trumpet" else 104)
    release = 0.044 if stab else 0.066 if seconds < 0.38 else 0.099
    n = gate + round(SR * release)
    y = bank._voice(section, midi, n, loud, rng, quick=True)

    # A quicker tongue and slightly detached end for the off-beat chords.
    attack = min(round(SR * (0.0025 if stab else 0.004)), max(2, gate // 3))
    body = np.arange(n, dtype=np.float32) / SR
    env = 0.79 + 0.21 * np.exp(-body / 0.049)
    env[:attack] *= np.sin(np.linspace(0, np.pi / 2, attack)) ** 2
    if seconds >= 0.38:
        depth = {"trumpet": 1.45, "sax": 1.9, "trombone": 2.4}[inst]
        _fall(y, gate, depth * rng.uniform(0.74, 1.13))
    else:
        env *= 1 - (0.32 if stab else 0.24) * np.minimum(body / seconds, 1) ** 2
    env[gate:] *= np.cos(np.linspace(0, np.pi / 2, n - gate)) ** 2
    env[-1] = 0
    y *= env
    weight = env.sum(dtype=np.float64)
    y -= env * (y.sum(dtype=np.float64) / weight)
    rms = np.sqrt(np.mean(y[:gate] ** 2))
    if rms > 1e-7:
        y *= 0.14 * (velocity / 100) ** 1.3 / rms
        if np.max(abs(y)) > 0.78:
            hot = np.abs(y) > 0.78
            peaks = y[hot]
            y[hot] = np.copysign(0.78 + 0.20 * np.tanh((abs(peaks) - 0.78) * 5), peaks)
            y -= env * (y.sum(dtype=np.float64) / weight)
    return y
