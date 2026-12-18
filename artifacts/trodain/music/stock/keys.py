"""Dry upright piano. Stiff strings, a felt hammer, and a resonant spruce board."""

from math import atan2, log, pi, sin

import numpy as np

SR = 44100
TAU = 2 * pi
# Resonant frequency, quality factor, relative transfer from bridge to board.
WOOD = (
    (131, 4, 0.21),
    (186, 5, 0.39),
    (247, 4.9, 0.33),
    (354, 4.5, 0.36),
    (474, 5.8, 0.28),
    (623, 4.7, 0.24),
    (866, 4.3, 0.32),
    (1388, 3.8, 0.17),
    (1813, 3.6, 0.22),
    (2659, 3.2, 0.13),
    (3911, 2.9, 0.1),
)


def _transfer(freq):
    h = 0.52 + 0j
    for f, q, gain in WOOD:
        h += gain / (1 + 1j * q * (freq / f - f / freq))
    return h


def _knock(y, rng, velocity, hz):
    # Short felt compression noise followed by the soundboard's free modes.
    n = min(len(y), 4096)
    t = np.arange(n) / SR
    f = np.fft.rfftfreq(n, 1 / SR)
    wave = np.fft.rfft(rng.normal(size=n))
    cutoff = 1200 + 2600 * velocity + 0.5 * hz
    noise = np.fft.irfft(wave / (1 + (f / cutoff) ** 4), n)
    contact = 0.32 * noise * np.exp(-t / 0.0058) * velocity**0.62
    for freq, q, gain in WOOD:
        decay = np.exp(-pi * freq * t / (q * 2.5))
        contact += 0.55 * gain * decay * np.sin(TAU * freq * t + rng.uniform(-0.9, 0.9))
    y[:n] += (1 - np.exp(-t / 0.00056)) * contact


def play(midi, seconds, velocity, seed):
    """One held key plus its damper release, 44.1 kHz mono float32."""
    hz = 440.0 * 2 ** ((midi - 69) / 12)
    v = np.clip(float(velocity) / 100, 0, 1.27)
    gate = max(0, round(float(seconds) * SR))
    nrel = round(SR * (0.218 + 0.075 * (330 / hz) ** 0.45))
    y = np.zeros(gate + nrel, np.float32)
    if not gate or not v:
        return y
    strike = np.random.default_rng(int(seed) % 2**64)
    # The piano's tuning and strike position belong to the key. Only the
    # hammer, residual string motion and mechanical noise vary between hits.
    key = np.random.default_rng(738195 + int(midi))
    spread = key.uniform(0.00076, 0.00155)
    x = key.uniform(0.111, 0.128) + strike.uniform(-0.0015, 0.0015)
    B = (0.00014 + 0.000135 * (hz / 440) ** 1.9) * key.uniform(0.86, 1.15)
    sustain = 0.91 * (330 / hz) ** 0.43 * key.uniform(0.89, 1.05)
    edge = (1300 + 3550 * v**1.57) * (hz / 330) ** 0.26
    width = 1.26 - 0.37 * v + 0.09 * log(hz / 440)
    t = np.arange(len(y), dtype=np.float32) / SR
    # A slight pitch relaxation as the struck strings lose tension.
    clock = t - 0.000043 * v * np.expm1(-t / 0.022)
    for k in range(1, min(42, int(13500 / hz)) + 1):
        f = hz * k * ((1 + B * k * k) / (1 + B)) ** 0.5
        if f > 13900:
            break
        body = _transfer(f)
        amp = sin(k * pi * x) / (k**width * sin(pi * x))
        amp *= abs(body) * key.uniform(0.84, 1.14) / (1 + (f / edge) ** 2.5)
        if abs(amp) < 0.0025:
            continue
        phase = atan2(body.imag, body.real) + key.normal(0, 0.16) + strike.normal(0, 0.044)
        tau = sustain / (1 + 0.12 * (k - 1) ** 1.42 + 0.032 * (f / 1100) ** 1.7)
        n = min(len(y), 1 + round(SR * tau * log(1 + abs(amp) * 22000)))
        u = t[:n]
        angle = TAU * f * clock[:n]
        # Three strings per note. A common bridge motion loses energy fast;
        # the less strongly coupled, slightly detuned modes ring freely.
        group = 0.73 * np.sin(angle + phase) * np.exp(-u / (0.37 * tau))
        group += 0.32 * np.sin(angle * (1 - spread) + phase - 0.28) * np.exp(-u / tau)
        group += (
            0.27 * np.sin(angle * (1 + spread * 1.23) + phase + 0.36) * np.exp(-u / (tau * 0.92))
        )
        y[:n] += amp * group
    y *= -np.expm1(-t / (0.0011 + 0.0014 / (v + 0.26)))
    _knock(y, strike, v, hz)
    # Let the felt take up the string's motion gradually after key-up.
    s = np.linspace(0, 1, nrel, dtype=np.float32)
    y[gate:] *= np.exp(-7.7 * s**1.36) * (0.5 + 0.5 * np.cos(pi * s))
    attack = y[: round(0.12 * SR)]
    y *= 0.14 * v**1.3 / max(1.0e-8, float(np.mean(attack**2)) ** 0.5)
    # Round only the strongest fortissimo hammer peaks, leaving articulation
    # and the requested note level intact.
    hot = np.abs(y) > 0.7
    if np.any(hot):
        y[hot] = np.sign(y[hot]) * (0.7 + 0.21 * np.tanh((np.abs(y[hot]) - 0.7) / 0.21))
        y *= 0.14 * v**1.3 / float(np.mean(attack**2)) ** 0.5
    return y
