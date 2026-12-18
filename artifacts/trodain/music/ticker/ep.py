"""A dry, single-pickup electric piano with tuned tines and coupled tone bars."""

import numpy as np

SR = 44100
TAU = 2 * np.pi


def play(midi, seconds, velocity, seed):
    """Return one 44.1 kHz mono key strike, including damper tail."""
    f = 440 * 2 ** ((midi - 69) / 12)
    gate = round(max(0, seconds) * SR)
    tail = round(SR * (0.195 + 0.114 * (265 / f) ** 0.42))
    n = gate + tail
    v = float(np.clip(velocity / 100, 0, 1.27))
    if not gate or v == 0:
        return np.zeros(n, np.float32)

    key = np.random.default_rng(112349 + int(midi))
    strike = np.random.default_rng(int(seed) % 2**64)
    t = np.arange(n, dtype=np.float32) / SR
    touch = v * strike.uniform(0.979, 1.021)
    bark = max(0, touch - 0.65) ** 1.56
    sustain = key.uniform(2.05, 2.36) * (305 / f) ** 0.50
    # Two nearly synchronous mechanical modes exchange energy as the note rings.
    # The tine relaxes a few cents in the first 30 ms after a hard strike.
    angle = TAU * f * (t - 0.000054 * touch**2 * np.expm1(-t / 0.031))
    beat = key.uniform(0.34, 0.64) * (f / 300) ** 0.44
    bar = angle + TAU * beat * t + key.uniform(-0.26, 0.26)
    tone = np.sin(angle) * np.exp(-t / sustain)
    tone += 0.16 * np.sin(bar) * np.exp(-t / (sustain * 1.62))
    # Off-axis pickup adds even harmonics and a brief midrange growl.
    warm = key.uniform(0.94, 1.06)
    mids = 1 / (1 + (f / 945) ** 2)
    edge = np.exp(-t / (0.127 + 0.04 * touch))
    tone += (
        (0.15 + 0.18 * touch + 0.37 * bark * edge)
        * warm
        * mids
        * np.sin(2 * angle - 0.33)
        * np.exp(-2.55 * t / sustain)
    )
    tone += (
        (0.043 + 0.102 * touch**2 + 0.56 * bark * edge)
        * mids
        * np.sin(3 * angle + 0.48)
        * np.exp(-4.0 * t / sustain)
    )
    tone += (0.024 * touch + 0.34 * bark) * mids * edge * np.sin(4 * angle - 0.82)
    # Flexural partials from a hammer striking a cantilever. Roll off the
    # upper tines so short high notes keep the same round attack as low ones.
    for ratio, gain, decay in ((6.267, 0.19, 0.165), (17.55, 0.043, 0.046)):
        hz = ratio * f * key.uniform(0.995, 1.005)
        if hz < 10500:
            strength = gain * touch**1.45 / (1 + (hz / 3550) ** 2.5)
            tone += strength * np.cos(TAU * hz * t) * np.exp(-t / decay)
    tone *= -np.expm1(-t / (0.0042 / (0.45 + touch)))
    # Quiet rubber tip impact and short key-bed resonance.
    count = min(n, round(0.056 * SR))
    u = t[:count]
    noise = strike.normal(size=count)
    filt = np.fft.rfftfreq(count, 1 / SR)
    tap = np.fft.irfft(np.fft.rfft(noise) / (1 + (filt / 1650) ** 4), count)
    tone[:count] += (
        (0.21 * tap + 0.066 * np.sin(TAU * 302 * u))
        * touch**0.65
        * -np.expm1(-u / 0.001)
        * np.exp(-u / 0.0082)
    )
    # Return the felt gradually to the tine on key release.
    s = np.linspace(0, 1, tail, dtype=np.float32)
    tone[gate:] *= np.exp(-7.4 * s**1.4) * np.cos(np.pi * s / 2) ** 2
    tone[-1] = 0
    rms = np.sqrt(np.mean(tone[: round(0.14 * SR)] ** 2))
    tone *= 0.14 * v**1.3 / max(rms, 1e-9)
    return tone.astype(np.float32, copy=False)
