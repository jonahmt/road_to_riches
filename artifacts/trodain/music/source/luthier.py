"""Original dry, mono plucked-string and bronze bell voices at 44.1 kHz."""

from math import log, pi, sin

import numpy as np

SR = 44_100
TAU = 2 * pi
_TAIL = {"lute": 0.31, "harp": 0.94, "bell": 1.08}

# Soundboard modes: frequency, Q, coupling. The air cavity, the bridge and
# the broad upper resonances colour both string motion and the player's touch.
_BODIES = {
    "lute": (
        (173, 5.4, 0.31),
        (284, 7, 0.51),
        (396, 6, 0.27),
        (508, 5, 0.30),
        (718, 5.8, 0.30),
        (1013, 4.6, 0.23),
        (1720, 3.2, 0.19),
        (2880, 3, 0.13),
    ),
    "harp": (
        (118, 5, 0.24),
        (211, 6, 0.38),
        (356, 5, 0.30),
        (486, 6, 0.21),
        (654, 5.9, 0.26),
        (977, 4.2, 0.22),
        (1648, 3.7, 0.20),
        (3190, 3.1, 0.14),
    ),
}


def _board(body, hz):
    response = 0.61 + 0j
    for mode, q, strength in body:
        r = hz / mode
        response += strength / (1 + 1j * q * (r - 1 / r))
    return response


def _contact(out, rng, hz, inst, vel):
    """A soft band-limited fingertip or clapper and the body it excites."""
    harp, bell = inst == "harp", inst == "bell"
    n = min(len(out), 4096)
    t = np.arange(n) / SR
    f = np.fft.rfftfreq(n, 1 / SR)
    noise = np.fft.rfft(rng.normal(size=n))
    cutoff = (2700 if bell else 2100 if harp else 3300) * (0.65 + 0.35 * vel)
    noise *= (1 - np.exp(-((f / 680) ** 2))) / (1 + (f / cutoff) ** 6)
    touch = np.fft.irfft(noise, n)
    fall = 0.0036 if bell else 0.012 if harp else 0.009
    touch *= (0.095 if bell else 0.23 if harp else 0.37) * vel**0.56 * np.exp(-t / fall)
    if not bell:
        # Free ringing of the body dies away independently of the string.
        for mode, q, coupling in _BODIES[inst]:
            attack = (1 - np.exp(-t / 0.0009)) * np.exp(-pi * mode * t / (2.2 * q))
            touch += (
                coupling
                * (0.36 if harp else 0.63)
                * attack
                * np.sin(TAU * mode * t + rng.uniform(-pi, pi))
            )
        # A very short scrape occurs as the fingertip slips off the string.
        scratch = (2600 if harp else 3600) * rng.uniform(0.86, 1.13)
        touch += (
            (0.044 if harp else 0.088)
            * np.exp(-t / 0.003)
            * np.sin(TAU * scratch * (t + 0.0015 * np.expm1(-t / 0.0018)))
        )
    else:
        touch += 0.055 * np.sin(TAU * (hz * 0.68) * t) * np.exp(-t / 0.005)
    out[:n] += touch * (1 - np.exp(-t / 0.00028))


def _strings(out, t, rng, hz, inst, vel):
    harp = inst == "harp"
    body = _BODIES[inst]
    # A displaced triangular string has bridge force proportional to
    # sin(n*pi*pluck)/n. Finger width smooths the sharp corner of the triangle.
    pluck = rng.uniform(0.21, 0.306) if harp else rng.uniform(0.138, 0.218)
    edge = (0.021 if harp else 0.013) / (0.6 + 0.4 * vel)
    slope = (1.17 if harp else 1.07) - 0.22 * (vel - 1)
    # Stiff strings stretch the higher modes slightly sharp.
    stiffness = (3.5e-5 if harp else 1.35e-5) * (hz / 330) ** 0.38
    sustain = (1.27 if harp else 0.44) * (300 / hz) ** 0.36 * rng.uniform(0.94, 1.06)
    cutoff = (6500 if harp else 7100) * (0.52 + 0.48 * vel)
    # At release the string is under extra tension. The initial pitch excess
    # relaxes within a few dozen milliseconds rather than modulating forever.
    tension = (0.0014 if harp else 0.0039) * vel * rng.uniform(0.72, 1.15)
    clock = t - tension * 0.034 * np.expm1(-t / 0.034)
    split = rng.choice((-1.0, 1.0)) * rng.uniform(0.0011, 0.00235)
    # The second string of a paired lute course follows the first by a
    # fraction of a millisecond. The single treble course has no partner.
    pair = not harp and hz < 390
    lag = rng.uniform(0.00032, 0.00078)
    for k in range(1, min(36, int(10900 / hz)) + 1):
        freq = hz * k * (1 + stiffness * (k * k - 1)) ** 0.5
        if freq >= 11000:
            break
        width = pi * edge * k
        amp = (
            sin(pi * k * pluck)
            / (sin(pi * pluck) * k**slope)
            * (sin(width) / width) ** 2
            / (1 + (freq / cutoff) ** 3)
        )
        if abs(amp) < 0.003:
            continue
        response = _board(body, freq)
        amp *= abs(response)
        phase = np.angle(response) + rng.normal(0, 0.038 * k**0.42)
        decay = sustain / (
            1 + (0.18 if harp else 0.236) * (k - 1) ** 1.38 + 0.09 * (freq / 2200) ** 2
        )
        # High modes become inaudible well before the fundamental. Stop
        # synthesizing them below -86 dB so long notes cost little extra.
        n = min(len(t), int(SR * decay * log(1 + abs(amp) * 20000)) + 1)
        u = t[:n]
        angle = TAU * freq * clock[:n]
        wave = np.sin(angle + phase)
        if pair and k <= 16:
            wave += 0.57 * np.sin(angle * (1 + split) + phase - TAU * freq * lag)
        elif k <= 7:
            # Weak orthogonal vibration decays more slowly and creates the
            # changing colour of a harp string after the finger has left it.
            spread = split * (0.52 if harp else 0.41)
            level = 0.23 if harp else 0.14
            out[:n] += (
                level
                * amp
                * np.sin(angle * (1 + spread) + phase + 0.63)
                * np.exp(-u / (1.48 * decay))
            )
        out[:n] += amp * wave * np.exp(-u / decay)
    out *= -np.expm1(-t / (0.004 if harp else 0.0022))


def _bell(out, t, rng, hz, vel):
    # Tuned fundamental and twelfth, plus short inharmonic rim modes.
    # Imperfect circular symmetry splits each low mode into a beating pair.
    ring = (925 / hz) ** 0.25
    modes = (
        (1, 0.86, 1.04),
        (2.005, 0.049, 0.58),
        (2.991, 0.216, 0.54),
        (4.18, 0.028, 0.19),
        (5.429, 0.094, 0.25),
        (7.27, 0.031, 0.115),
        (8.73, 0.026, 0.072),
        (11.37, 0.017, 0.047),
    )
    split = rng.uniform(0.76, 1.53)
    for k, (ratio, amp, decay) in enumerate(modes):
        f = hz * ratio
        if f > 14000:
            break
        tau = decay * ring
        u = t[: int(8 * tau * SR)]
        phase = rng.uniform(-0.33, 0.33)
        wave = np.sin(TAU * f * u + phase)
        if k <= 3:
            wave += 0.29 * np.sin(TAU * (f + split * (1 + 0.61 * k)) * u + phase + 0.42)
        out[: len(u)] += amp * wave * np.exp(-u / tau) * (vel**0.69 if k else 1)
    out *= -np.expm1(-t / 0.00155)


def play(inst: str, midi: int, seconds: float, velocity: int, seed: int) -> np.ndarray:
    """Render one note. seconds is the held duration before gentle damping."""
    tail = _TAIL[inst]
    duration = max(0.0, float(seconds))
    samples = round((duration + tail) * SR)
    out = np.zeros(samples, np.float32)
    if velocity <= 0 or duration == 0:
        return out
    rng = np.random.default_rng(int(seed) % 2**64)
    hz = 440.0 * 2 ** ((midi - 69) / 12)
    vel = min(127.0, float(velocity)) / 100
    t = np.arange(samples, dtype=np.float32) / SR
    if inst == "bell":
        _bell(out, t, rng, hz, vel)
    else:
        _strings(out, t, rng, hz, inst, vel)
    _contact(out, rng, hz, inst, vel)
    # A fingertip gradually arrests the string. The raised cosine also
    # guarantees a zero final sample for a seamless overlap-add mixer.
    start = round(duration * SR)
    x = np.linspace(0, 1, samples - start, dtype=np.float32)
    out[start:] *= np.exp(-4.2 * x * x) * (0.5 + 0.5 * np.cos(pi * x))
    attack = out[: round(0.14 * SR)]
    out *= (0.14 * vel**1.3) / max(1.0e-7, float(np.sqrt(np.mean(attack**2))))
    return out
