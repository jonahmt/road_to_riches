"""Dry acoustic swing kit. Local strike RNG makes any part repeatable."""

import numpy as np

SR = 44100
TAU = np.pi * 2


def _noise(rng, n, bands):
    size = 1 << (n - 1).bit_length()
    f = np.fft.rfftfreq(size, 1 / SR)
    w = np.zeros_like(f)
    for hz, width, level in bands:
        w += level * np.exp(-0.5 * ((f - hz) / width) ** 2)
    w *= f / (f + 380)
    y = np.fft.irfft((rng.normal(size=f.size) + 1j * rng.normal(size=f.size)) * w)[:n]
    return y / np.std(y)


def _env(t, attack, sustain):
    return -np.expm1(-t / attack) * np.exp(-t / sustain)


def _shell(t, rng, kick, force):
    hz = (73 if kick else 170) * rng.uniform(0.981, 1.019)
    phase = TAU * hz * (t - 0.0014 * force * np.expm1(-t / 0.017))
    modes = (1, 1.43, 1.64, 2.01, 2.34, 2.74, 3.55, 4.72, 6.2)
    gains = (
        (1, 0.23, 0.4, 0.25, 0.13, 0.12, 0.08, 0.045, 0.03)
        if kick
        else (0.85, 0.44, 0.46, 0.34, 0.28, 0.23, 0.2, 0.17, 0.14)
    )
    hold = (0.091 if kick else 0.064) * rng.uniform(0.9, 1.06)
    y = np.zeros_like(t)
    for r, a in zip(modes, gains):
        wave = np.sin(phase * r * rng.uniform(0.99, 1.01) + rng.uniform(-1.2, 1.2))
        y += a * wave * _env(t, 0.00075, hold / r**0.74)
    if kick:
        # Felt beater and the first short reflection inside the shell.
        y += (
            0.44
            * _noise(rng, len(t), [(260, 130, 1), (810, 325, 0.5), (1770, 710, 0.19)])
            * _env(t, 0.001, 0.011)
        )
        y += 0.26 * np.sin(TAU * 112 * t) * _env(t, 0.003, 0.041)
    else:
        skin = _noise(rng, len(t), [(520, 240, 1), (1380, 420, 0.72), (2610, 730, 0.5)])
        wires = _noise(
            rng,
            len(t),
            [(980, 450, 0.63), (2130, 590, 0.88), (3680, 1010, 0.83), (6320, 1520, 0.33)],
        )
        y += 0.87 * skin * _env(t, 0.0005, 0.013)
        y += 0.95 * wires * _env(t, 0.0024, 0.043) * (0.82 + 0.18 * np.abs(np.sin(phase)))
    return y


def _metal(t, rng, ride):
    # The ride has lingering, closely spaced partials. The hat chokes on contact.
    d = rng.uniform(0.26, 0.35) if ride else rng.uniform(0.034, 0.051)
    metal = _noise(
        rng,
        len(t),
        [
            (2190, 580, 0.35),
            (3540, 740, 0.57),
            (5230, 1000, 0.87),
            (7160, 1280, 0.7),
            (10120, 2010, 0.32),
        ],
    )
    y = metal * _env(t, 0.0008, d * 0.68)
    impact = _noise(rng, len(t), [(1770, 380, 0.69), (3410, 650, 0.69), (5700, 1310, 0.46)])
    y += 0.93 * impact * _env(t, 0.00034, 0.009)
    if ride:
        y += 0.31 * np.sin(TAU * rng.uniform(2260, 2300) * t) * _env(t, 0.00055, 0.07)
    for center in (974, 1340, 1644, 2331, 2678, 3288, 4387, 5660, 7315):
        for _ in range(2):
            hz = center * rng.uniform(0.97, 1.03) * (1 if ride else 1.42)
            amp = (0.115 if ride else 0.088) * rng.uniform(0.78, 1.12)
            y += (
                amp
                * np.sin(TAU * hz * t + rng.uniform(-3, 3))
                * _env(t, 0.0011, d * rng.uniform(0.72, 1.18) * (3000 / hz) ** 0.33)
            )
    return y


def play(inst, velocity, seed):
    length = dict(kick=0.59, snare=0.44, ride=1.48, hat=0.28, brush=0.38, stick=0.21)[inst]
    rng = np.random.default_rng(seed)
    t = np.arange(round(SR * length)) / SR
    force = max(0, velocity) / 100
    if inst in ("kick", "snare"):
        y = _shell(t, rng, inst == "kick", force)
    elif inst in ("ride", "hat"):
        y = _metal(t, rng, inst == "ride")
    elif inst == "brush":
        # Wire bundle skimming a coated head, with a soft trailing swish.
        y = _noise(
            rng,
            len(t),
            [
                (640, 310, 0.58),
                (1330, 480, 0.75),
                (2740, 1020, 1),
                (4780, 1460, 0.69),
                (7540, 1220, 0.2),
            ],
        )
        flutter = np.interp(t, np.linspace(0, length, 95), rng.uniform(0.68, 1.2, 95))
        y *= flutter * (_env(t, 0.005, 0.047) + 0.54 * _env(t, 0.057, 0.112))
    else:
        y = _noise(rng, len(t), [(920, 300, 0.56), (2290, 710, 1), (3570, 840, 0.54)]) * _env(
            t, 0.00026, 0.006
        )
        for hz, level in ((494, 0.34), (832, 0.8), (1277, 0.88), (2160, 0.49), (3125, 0.36)):
            y += (
                level
                * np.sin(TAU * hz * rng.uniform(0.976, 1.025) * t)
                * _env(t, 0.00043, 0.019 * (890 / hz) ** 0.52)
            )
    y[-1800:] *= np.linspace(1, 0, 1800)

    def rms(a):
        return np.sqrt(np.mean(a[:4410] ** 2))

    y = np.tanh(0.13 * y / rms(y))
    return (y * (0.14 / rms(y) * force**1.3)).astype(np.float32)
