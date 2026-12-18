"""Short-scale electric bass for the syncopated stock groove, dry mono 44.1 kHz."""

import math
import re
from functools import lru_cache
from random import Random

import numpy as np
import samplebank

SR = samplebank.SR
_TAKES = []
for path in sorted((samplebank.ROOT / "Fingerstyle Electric Bass").glob("IBFILA*.aif")):
    match = re.search(r"([A-G])(\d)X0(\d)$", path.stem)
    if match:
        # These AIFF recordings use bass E1 = 41.20 Hz.
        key = 12 * (1 + int(match[2])) + "C D EF G A B".index(match[1])
        _TAKES.append((key, int(match[3]), path))


@lru_cache(maxsize=32)
def _string(midi, take):
    # Keep the recorded finger attack, pickup coloration and string overtones.
    # A phase-matched fundamental prevents low notes from disappearing on a
    # strong pluck or wandering sharp as the vibrating string settles.
    source, _, path = take
    samples, _, tuning = samplebank._read(path, source)
    ratio = 2 ** ((midi - source) / 12) / (1 + tuning)
    count = min(int(SR * 1.24), int((len(samples) - 1) / ratio))
    audio = np.interp(np.arange(count) * ratio, np.arange(len(samples)), samples)
    f0 = 440 * 2 ** ((midi - 69) / 12)
    center = audio[round(0.016 * SR) : round(0.150 * SR)]
    t = np.arange(len(center)) + round(0.016 * SR)
    phase = np.angle(np.sum(center * np.hanning(len(center)) * np.exp(-2j * np.pi * t * f0 / SR)))
    audio[-2205:] *= np.linspace(1, 0, 2205)
    size = 1 << count.bit_length()
    freq = np.fft.rfftfreq(size, 1 / SR)
    # Smooth, zero-phase crossover. The first overtone stays intact.
    highpass = np.sin(0.5 * np.pi * np.clip((freq / f0 - 1.15) / 0.58, 0, 1)) ** 2
    pickup = np.interp(
        freq, [0, 300, 660, 1250, 2400, 4200, 6400, 9200], [1, 1, 0.87, 1.04, 1.11, 0.66, 0.18, 0]
    )
    upper = np.fft.irfft(np.fft.rfft(audio, size) * highpass * pickup, size)[:count]
    upper /= max(np.sqrt(np.mean(upper[: round(0.14 * SR)] ** 2)), 1e-7)
    return upper.astype(np.float32), f0, phase


def play(midi: int, seconds: float, velocity: int, seed: int) -> np.ndarray:
    """Return one plucked note and its damped release."""
    if not math.isfinite(seconds) or not 0 <= seconds <= 8:
        raise ValueError("duration must be between 0 and 8 seconds")
    gate = round(seconds * SR)
    if not gate or velocity <= 0:
        return np.zeros(gate, np.float32)
    rng = Random(int(seed))
    layer = np.clip((velocity - 48) / 16 + 3 + rng.uniform(-0.28, 0.28), 3, 7)
    take = min(
        _TAKES, key=lambda x: abs(x[0] - midi) + 0.3 * abs(x[1] - layer) + rng.uniform(0, 0.15)
    )
    upper, f0, phase = _string(midi, take)

    short = seconds <= 0.165
    length = gate + round((0.037 if short else 0.057) * SR)
    t = np.arange(length) / SR
    core = np.cos(2 * np.pi * f0 * t + phase)
    core *= (1 - np.exp(-t / 0.004)) * np.exp(-t / 1.07)
    n = min(len(upper), length)
    # Rounder on ghost notes; a little finger definition on the accents.
    edge = np.interp(velocity, [30, 70, 110, 127], [0.30, 0.41, 0.54, 0.58])
    motion = (0.94 + 0.28 * np.exp(-t[:n] / 0.023)) * np.exp(-t[:n] / 0.72)
    core[:n] += upper[:n] * edge * motion
    y = np.tanh(0.72 * core)
    env = np.ones(length)
    attack = min(round(0.0021 * SR), max(2, gate // 4))
    env[:attack] = np.sin(np.linspace(0, np.pi / 2, attack)) ** 2
    env[gate:] = np.cos(np.linspace(0, np.pi / 2, length - gate)) ** 2
    env[-1] = 0
    y *= env
    y -= env * (y.sum() / env.sum())
    # Reference the first 140ms, including the mute of short sixteenths.
    rms = np.sqrt(np.mean(y[: round(0.14 * SR)] ** 2))
    if rms > 1e-8:
        y *= 0.14 * (velocity / 100) ** 1.3 / rms
    return y.astype(np.float32)
