"""Rosewood bars and a faint shimmering resonator, in concert pitch."""

import numpy as np

SR = 44100
TAU = 2 * np.pi


def play(midi, seconds, velocity, seed):
    """Strike one bar. Duration is the time before damping, plus a natural tail."""
    if seconds <= 0 or velocity <= 0:
        return np.zeros(0, dtype=np.float32)
    rng = np.random.default_rng(seed)
    hz = 440.0 * 2 ** ((midi - 69) / 12)
    size = (440 / hz) ** 0.42
    force = velocity / 100
    damp = max(0.085, seconds)
    tail = 0.42 * size
    length = min(damp + tail, 2.3 * size)
    t = np.arange(round(SR * length)) / SR
    phase = TAU * hz * t
    # A wrapped mallet takes a few milliseconds to transfer energy to the bar.
    contact = 0.0013 * size * rng.uniform(0.93, 1.07) / (0.62 + 0.38 * force)
    attack = -np.expm1(-t / contact)
    y = np.sin(phase) * np.exp(-t / (0.36 * size))
    # The tube builds slightly later than the wood. A slow shutter changes
    # only the amplitude of this halo, keeping the pitch of the bar fixed.
    halo = -np.expm1(-t / 0.024) * np.exp(-t / (0.36 * size))
    shutter = 1 + 0.19 * np.sin(TAU * 4.65 * t + rng.uniform(0, TAU))
    y += halo * shutter * (0.27 * np.sin(phase) + 0.14 * np.sin(2 * phase))
    # Tuned bending modes. The higher modes fade quickly under the yarn.
    brightness = force**0.58 * rng.uniform(0.94, 1.06)
    for ratio, strength, decay in (
        (4.0, 0.225, 0.062),
        (9.96, 0.089, 0.021),
        (17.3, 0.027, 0.009),
    ):
        f = hz * ratio
        if f > 11000:
            continue
        amount = strength * brightness / (1 + (f / 4900) ** 3)
        y += amount * np.exp(-t / (decay * size)) * np.sin(phase * ratio)
    # A short, rounded wooden knock gives each contact a little individuality.
    for f, level in ((655, 0.11), (1280, 0.09), (2190, 0.075)):
        mode = f * rng.uniform(0.95, 1.05)
        y += brightness * level * np.exp(-t / 0.008) * np.sin(TAU * mode * t)
    y *= attack**2
    y *= np.exp(-7 * np.maximum((t - damp) / tail, 0) ** 1.5)
    y *= np.minimum(1, (length - t) / 0.012) ** 2
    rms = np.sqrt(np.mean(y[: SR // 10] ** 2))
    return (y * (0.14 * force**1.3 / rms)).astype(np.float32)
