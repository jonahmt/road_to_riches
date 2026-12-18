"""Dry mono court percussion. Every hit is generated from its own strike seed."""

import numpy as np

SR = 44_100
TAU = 2.0 * np.pi


def _rms(signal):
    return np.sqrt(np.mean(signal * signal) + 1e-18)


def _grain(rng, n, bands):
    """Shape a fresh noise burst through broad overlapping resonances."""
    size = 1 << (n - 1).bit_length()
    hz = np.fft.rfftfreq(size, 1 / SR)
    weight = np.zeros_like(hz)
    for center, width, level in bands:
        weight += level * np.exp(-0.5 * ((hz - center) / width) ** 2)
    weight *= hz / (hz + 280)
    field = rng.normal(size=hz.size) + 1j * rng.normal(size=hz.size)
    y = np.fft.irfft(field * weight, n=size)[:n]
    return y / _rms(y)


def _strike(t, attack, fall):
    return -np.expm1(-t / attack) * np.exp(-t / fall)


def _drum(rng, midi, force, edge):
    # A tensioned skin, a short wood-on-hide contact and a quiet gut snare.
    # Higher orders have much more energy near the rim. The split pairs reflect
    # uneven hand lacing and die independently, leaving a rounded bass note.
    n = int(SR * (0.48 if edge else 0.82))
    t = np.arange(n) / SR
    fundamental = 124 * 2 ** (np.clip(midi - 40, -10, 12) / 72)
    fundamental *= rng.uniform(0.984, 1.018)
    # Mild release of tension after impact, under a third of a semitone.
    phase = TAU * fundamental * (t - 0.00032 * force * np.expm1(-t / 0.022))
    ratios = (
        1,
        1.593,
        1.63,
        2.136,
        2.295,
        2.654,
        2.918,
        3.163,
        3.50,
        3.66,
        4.06,
        4.23,
        4.62,
        5.44,
        6.31,
        7.21,
        8.05,
    )
    gains = (
        (
            0.23,
            0.49,
            0.18,
            0.46,
            0.21,
            0.43,
            0.31,
            0.22,
            0.24,
            0.2,
            0.19,
            0.12,
            0.16,
            0.12,
            0.11,
            0.09,
            0.07,
        )
        if edge
        else (
            1,
            0.48,
            0.21,
            0.23,
            0.34,
            0.15,
            0.17,
            0.12,
            0.09,
            0.08,
            0.07,
            0.07,
            0.07,
            0.06,
            0.05,
            0.04,
            0.03,
        )
    )
    y = np.zeros(n)
    sustain = (0.069 if edge else 0.127) * rng.uniform(0.87, 1.12)
    for r, a in zip(ratios, gains):
        freq = r * rng.uniform(0.993, 1.007)
        decay = sustain * rng.uniform(0.85, 1.08) / r**0.72
        strike = _strike(t, 0.00075 + 0.001 / r, decay)
        y += a * rng.uniform(0.8, 1.16) * strike * np.sin(phase * freq + rng.uniform(-1.8, 1.8))
    # The hoop has its own pitch, largely independent of skin tension.
    for hz, volume in ((475, 0.6), (861, 0.52), (1372, 0.35), (2110, 0.22)):
        y += (
            volume
            * (0.82 if edge else 0.21)
            * _strike(t, 0.00045, 0.014)
            * np.sin(TAU * hz * rng.uniform(0.98, 1.02) * t + rng.uniform(-3, 3))
        )
    contact = _grain(rng, n, [(550, 265, 1), (1480, 520, 0.77), (3350, 1100, 0.4 + 0.16 * force)])
    y += contact * (0.76 if edge else 0.55) * _strike(t, 0.00065, 0.009)
    gut = _grain(rng, n, [(680, 310, 0.67), (1380, 260, 1), (2040, 355, 0.5), (3260, 720, 0.26)])
    y += 0.19 * gut * _strike(t, 0.004, sustain * 0.55) * (0.55 + 0.45 * np.abs(np.sin(phase)))
    return y


def _tamb(rng, force):
    # Several pairs of loose discs collide, rebound and fall back against
    # the frame at different times. Each pair keeps its own tuning.
    n = int(0.48 * SR)
    t = np.arange(n) / SR
    y = 0.44 * np.sin(TAU * rng.uniform(235, 260) * t) * _strike(t, 0.001, 0.024)
    contact = _grain(rng, n, [(470, 175, 0.6), (1030, 340, 1), (2110, 690, 0.43)])
    y += 0.52 * contact * _strike(t, 0.001, 0.014)
    metal = _grain(
        rng, n, [(1850, 600, 0.28), (3480, 940, 0.66), (5580, 1180, 1), (8340, 1460, 0.45)]
    )
    for pair in range(6):
        tune = rng.uniform(0.84, 1.15)
        when = rng.uniform(0.001, 0.021)
        for volume in (1, 0.52, 0.21):
            start = int(when * SR)
            length = min(n - start, int(SR * 0.26))
            s = t[:length]
            block = y[start : start + length]
            block += metal[start : start + length] * 0.23 * volume * _strike(s, 0.0004, 0.009)
            for hz, level in (
                (2030, 0.5),
                (3150, 0.73),
                (4890, 1),
                (6240, 0.7),
                (8100, 0.38 * force),
            ):
                f = hz * tune * rng.uniform(0.983, 1.017)
                decay = rng.uniform(0.023, 0.048) * (3600 / f) ** 0.32
                block += (
                    0.14
                    * level
                    * volume
                    * _strike(s, 0.00035, decay)
                    * np.sin(TAU * f * s + rng.uniform(-3, 3))
                )
            when += rng.uniform(0.019, 0.044)
    return y


def _shaker(rng):
    # Seeds collect against one wall and scatter after the wrist reverses.
    n = int(SR * 0.26)
    t = np.arange(n) / SR
    grains = _grain(
        rng,
        n,
        [
            (900, 370, 0.09),
            (2130, 750, 0.42),
            (4170, 1330, 1),
            (6490, 1500, 0.59),
            (9200, 1700, 0.20),
        ],
    )
    envelope = np.zeros(n)
    for center, amount in ((0.021, 1), (0.069, 0.47)):
        onsets = np.maximum(0, rng.normal(center * rng.uniform(0.82, 1.25), 0.011, 85))
        for offset in onsets:
            start = int(offset * SR)
            end = start + int(0.026 * SR)
            envelope[start:end] += (
                amount
                * rng.uniform(0.23, 1.26)
                * _strike(t[: end - start], 0.00032, rng.uniform(0.0016, 0.0048))
            )
    return grains * envelope


def _roll(rng, n):
    # Felt mallets excite a dark, slowly evolving bronze wash. Slow amplitude
    # variations come from staggered strikes and neighboring resonances.
    t = np.arange(n) / SR
    progress = np.arange(n) / n
    body = _grain(rng, n, [(515, 170, 0.6), (990, 310, 0.63), (1550, 280, 0.6), (2450, 410, 0.31)])
    air = _grain(
        rng,
        n,
        [
            (3050, 780, 0.67),
            (4300, 700, 1),
            (5720, 740, 0.83),
            (7130, 1080, 0.48),
            (9900, 1520, 0.19),
        ],
    )
    bloom = np.sin(0.5 * np.pi * np.minimum(progress / 0.73, 1)) ** 2
    end = np.maximum(0, (progress - 0.73) / 0.27)
    bloom *= (1 - end) ** 2 * np.exp(-1.4 * end)
    mallets = np.zeros(n)
    start = 0
    while start < n * 0.73:
        stop = min(n, start + int(SR * 0.45))
        mallets[start:stop] += _strike(t[: stop - start], 0.017, rng.uniform(0.085, 0.135))
        start += int(SR * rng.uniform(0.068, 0.101))
    y = body * 0.68 + air * (0.34 + 0.57 * bloom)
    for hz in (398, 526, 769, 812, 1085, 1432, 1727, 1904, 2515, 2770, 3297, 3604):
        for _ in range(2):
            y += 0.074 * np.sin(TAU * (hz + rng.uniform(-6, 6)) * t + rng.uniform(-3, 3))
    return y * bloom * (0.81 + 0.14 * mallets)


def play(inst: str, midi: int, seconds: float, velocity: int, seed: int) -> np.ndarray:
    """Return mono float32 samples. One-shot resonances may outlast the note."""
    rng = np.random.default_rng(seed)
    force = max(0, velocity) / 100
    frames = max(0, round(seconds * SR))
    if inst == "roll":
        if not frames:
            return np.zeros(0, dtype=np.float32)
        y = _roll(rng, frames)
        level = 0.087 / _rms(y)
    else:
        if inst in ("tabor", "rim"):
            y = _drum(rng, midi, force, inst == "rim")
        elif inst == "tamb":
            y = _tamb(rng, force)
        elif inst == "shaker":
            y = _shaker(rng)
        else:
            raise ValueError(inst)
        fade = int(SR * 0.03)
        y[-fade:] *= np.linspace(1, 0, fade)
        level = 0.14 / _rms(y[: SR // 10])
    # A mild saturation catches the rare high crest where several discs meet.
    y = np.tanh(y * level * 0.86) / 0.86
    normal = 0.087 / _rms(y) if inst == "roll" else 0.14 / _rms(y[: SR // 10])
    return (y * (normal * force**1.3)).astype(np.float32)
