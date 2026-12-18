"""Dry jazz voices for the ticker cue. All notes are in concert MIDI."""

import math
import re
from functools import lru_cache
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


@lru_cache(maxsize=64)
def _partials(section, midi, forte):
    # Use only the measured spectral envelope. There is no sample waveform,
    # ensemble beating, tuning drift, or broadband attack in the output.
    take = bank._voice(section, midi, SR, forte, Random(17), quick=True)
    fundamental = 440.0 * 2 ** ((midi - 69) / 12)
    trumpet = section.startswith("trumpet")
    partial = np.arange(1, min(23, int(6400 / fundamental)) + 1)
    frequencies = partial * fundamental
    width = int(SR * max(0.039, 7.0 / fundamental))
    window = np.hanning(width)
    times = np.array([0, 0.022, 0.046, 0.083, 0.134, 0.195, 0.290, 0.420, 0.565, 0.733, 0.885])
    bins = frequencies * 8192 / SR
    spread = np.maximum(bins * 0.019, 1.25 * 8192 / width)
    indexes = [slice(round(b - r), round(b + r) + 1) for b, r in zip(bins, spread)]
    rows = []
    for t in times:
        start = round(SR * t)
        spectrum = abs(np.fft.rfft(window * take[start : start + width], 8192)) ** 2
        rows.append([np.sqrt(spectrum[i].sum()) for i in indexes])
    rows = np.array(rows)
    rows /= np.maximum(np.linalg.norm(rows, axis=1, keepdims=True), 1e-9)
    # Preserve the bloom of the bell without letting individual brass players'
    # harmonic cancellations mask the root or make a rasp abruptly jump out.
    rows = 0.53 * rows + 0.47 * np.median(rows[:4] if section.endswith("_short") else rows, axis=0)
    prior = np.exp(-0.19 * (partial - 1)) if trumpet else np.exp(-0.24 * (partial - 1))
    rows = 0.74 * rows + 0.26 * prior
    rows[:, 0] = np.maximum(rows[:, 0], 0.55 if trumpet else 0.46)
    cutoff = 2860 if trumpet else 2150
    rows *= 1 / np.sqrt(1 + (frequencies / cutoff) ** 5)
    rows /= np.linalg.norm(rows, axis=1, keepdims=True)
    return times, rows


def _resynthesize(section, midi, velocity, seed, gate, n, loud):
    """Rebuild the pitched component without the section's detuning or room noise."""
    stab = section.endswith("_short")
    rng = Random(int(seed))
    times, partials = _partials(section, midi, loud)
    t = np.arange(n) / SR
    tail = n - gate
    theta = t * (2 * np.pi * 440 * 2 ** ((midi - 69) / 12)) + rng.uniform(0, 2 * np.pi)
    y = np.zeros(len(t), np.float32)
    brightness = np.clip((velocity - 60) / 50, 0, 1)
    rise = 0.009 if section.startswith("trumpet") else 0.013
    pressure = (1 - np.exp(-t / rise)) * (0.82 + 0.18 * np.exp(-t / 0.114))
    pressure[gate:] *= np.linspace(1, 0.22, tail)
    for i, amps in enumerate(partials.T):
        # One common phase clock for the whole note, including its release.
        k = i + 1
        phase = 0.52 * i * i + rng.uniform(-0.09, 0.09)
        lift = min(i * 0.23, 1)
        gain = np.interp(t, times, amps)
        gain *= 1 - lift * (1 - pressure * (0.74 + 0.26 * brightness))
        y += gain * np.sin(k * theta + phase)
    env = 0.84 + 0.16 * np.exp(-t / 0.085)
    attack = min(round(SR * (0.008 if stab else 0.016)), max(2, gate // 3))
    env[:attack] *= np.sin(np.linspace(0, np.pi / 2, attack)) ** 2
    if stab:
        env[:gate] *= 1 - 0.24 * (t[:gate] / (gate / SR)) ** 2
        env[gate:] *= 0.76
    env[gate:] *= np.cos(np.linspace(0, np.pi / 2, tail)) ** 2
    return _normalize(y, env, gate, velocity)


def _normalize(y, env, gate, velocity):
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
    attack = min(round(SR * (0.011 if stab else 0.019)), max(2, gate // 3))
    body = np.arange(n, dtype=np.float32) / SR
    env = 0.79 + 0.21 * np.exp(-body / 0.049)
    env[:attack] *= np.sin(np.linspace(0, np.pi / 2, attack)) ** 2
    if seconds < 0.38:
        env *= 1 - (0.32 if stab else 0.24) * np.minimum(body / seconds, 1) ** 2
    env[gate:] *= np.cos(np.linspace(0, np.pi / 2, n - gate)) ** 2
    recorded = _normalize(y, env, gate, velocity)
    if inst == "sax":
        return recorded

    # Keep the natural articulation at the front. Within a few dozen milliseconds
    # the stable harmonics carry the chord, with just a little live texture.
    pitched = _resynthesize(section, midi, velocity, seed, gate, n, loud)
    breath = 0.17 + 0.39 * np.exp(-np.arange(n) / SR / 0.042)
    return (pitched * (1 - breath * 0.4) + recorded * breath).astype(np.float32)
