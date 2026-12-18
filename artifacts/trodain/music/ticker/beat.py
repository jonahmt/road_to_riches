"""Small samba-funk percussion set, one mono strike per call."""

import numpy as np

SR = 44100
DURATION = {
    "kick": 0.61,
    "rim": 0.195,
    "click": 0.135,
    "shaker": 0.21,
    "hat": 0.17,
    "open": 0.68,
    "conga": 0.58,
    "tumba": 0.72,
}


def _air(r, n, *peaks):
    # Noisy contact through resonant bands, with a rolloff above the last band.
    length = 1 << n.bit_length()
    f = np.fft.rfftfreq(length, 1 / SR)
    response = np.zeros_like(f)
    for pitch, q, weight in peaks:
        response += weight / (1 + (q * (f / pitch - 1)) ** 2)
    response *= f / (f + 450)
    spectrum = np.fft.rfft(r.standard_normal(length)) * response
    y = np.fft.irfft(spectrum)[:n]
    return y / y.std()


def _env(t, attack, decay):
    return (1 - np.exp(-t / attack)) * np.exp(-t / decay)


def _bass(t, r, touch):
    # Short, muffled resonant head, rounded mallet, brief excursion in pitch.
    clock = t + (0.004 + touch * 0.002) * (1 - np.exp(-t / 0.013))
    angle = 2 * np.pi * r.uniform(61.4, 62.8) * clock
    y = np.sin(angle) * _env(t, 0.0017, 0.083)
    y += 0.43 * np.sin(1.88 * angle - 0.3) * _env(t, 0.001, 0.043)
    y += 0.28 * np.sin(2.56 * angle + 0.4) * _env(t, 0.00095, 0.027)
    y += 0.18 * np.sin(2 * np.pi * 91 * t) * _env(t, 0.006, 0.095)
    felt = _air(r, len(t), (307, 1.8, 1), (722, 1.6, 0.61), (1830, 2.3, 0.14))
    return y + 0.48 * felt * _env(t, 0.00036, 0.008)


def _wood(t, r, small):
    # A stick pivoting off the hoop gives a second knock against the shell.
    modes = (
        ((1070, 1), (1660, 0.54), (2740, 0.81), (3550, 0.4))
        if small
        else ((334, 0.28), (506, 0.84), (726, 1), (1192, 0.66), (1570, 0.55), (2208, 0.38))
    )
    y = np.zeros_like(t)
    tune = r.uniform(0.975, 1.024)
    for hz, amount in modes:
        ring = (0.014 if small else 0.021) * (780 / hz) ** 0.42
        y += (
            amount
            * _env(t, 0.00033, ring)
            * np.sin(2 * np.pi * hz * t * tune + r.uniform(-1.4, 1.4))
        )
    dust = _air(r, len(t), (1240, 2, 0.82), (2570, 2.1, 1), (4280, 2.2, 0.42))
    y += dust * _env(t, 0.00024, 0.0044)
    if not small:
        delay = int(r.uniform(0.0042, 0.0064) * SR)
        y[delay:] += 0.42 * y[:-delay].copy()
    return y


def _hands(t, r, high, touch):
    # Open tones. The heel damps the centre less on the deeper tumba.
    pitch = (196 if high else 130.81) * r.uniform(0.990, 1.011)
    hold = (0.081 if high else 0.113) * r.uniform(0.94, 1.06)
    phase = 2 * np.pi * pitch * (t - touch * 0.0007 * np.expm1(-t / 0.023))
    y = np.zeros_like(t)
    for ratio, gain in (
        (1, 1),
        (1.53, 0.26),
        (1.91, 0.43),
        (2.22, 0.39),
        (2.72, 0.23),
        (3.19, 0.16),
        (4.13, 0.12),
        (5.55, 0.09),
    ):
        life = hold / ratio**1.19
        shape = np.sin(phase * ratio * r.uniform(0.995, 1.005) + r.uniform(-1, 1))
        y += shape * _env(t, 0.001 / ratio, life) * gain * r.uniform(0.86, 1.08)
    palm = _air(r, len(t), (540, 1.9, 1), (1110, 2, 0.91), (2480, 1.75, 0.42))
    y += 0.44 * palm * _env(t, 0.00056, 0.012)
    fingers = np.maximum(0, t - r.uniform(0.003, 0.006))
    y += (0.56 if high else 0.32) * touch * palm * _env(fingers, 0.00031, 0.007)
    return y


def _seeds(t, r):
    noise = _air(r, len(t), (1590, 2.9, 0.4), (3320, 2, 1), (5450, 2.6, 0.71), (7510, 4.1, 0.26))
    grains = np.zeros_like(t)
    for time, width, amp in ((0.019, 0.009, 1), (0.042, 0.011, 0.56), (0.071, 0.013, 0.21)):
        start = np.clip(r.normal(time, width, 105), 0, 0.14)
        np.add.at(grains, (start * SR).astype(int), r.uniform(0.18, amp + 0.18, len(start)))
    motion = np.convolve(grains, _env(t[:620], 0.00028, 0.0023))[: len(t)]
    return noise * motion


def _brass(t, r, loose):
    # Small thin hats, thumb-muted top plate and a flick of the pedal.
    duration = r.uniform(0.077, 0.104) if loose else r.uniform(0.016, 0.023)
    spray = _air(r, len(t), (3430, 3.5, 0.5), (5530, 3.1, 1), (7520, 4, 0.71), (9700, 3.8, 0.33))
    y = spray * _env(t, 0.00071, duration)
    for hz in (1720, 2190, 2998, 3405, 4127, 4670, 5351, 6336, 7820, 9714):
        freq = hz * r.uniform(0.984, 1.016)
        y += (
            0.132
            * _env(t, 0.0004, duration * r.uniform(0.83, 1.37))
            * np.sin(2 * np.pi * freq * t + r.uniform(-3, 3))
        )
    if loose:
        y += 0.55 * spray * _env(np.maximum(0, t - 0.029), 0.006, 0.084)
    return y


def play(inst, velocity, seed):
    """Render one hit with its release, mono float32 at 44.1 kHz."""
    t = np.arange(round(SR * DURATION[inst])) / SR
    r = np.random.default_rng(seed)
    touch = max(0, velocity) / 100
    if inst == "kick":
        y = _bass(t, r, touch)
    elif inst in ("click", "rim"):
        y = _wood(t, r, inst == "click")
    elif inst in ("conga", "tumba"):
        y = _hands(t, r, inst == "conga", touch)
    elif inst == "shaker":
        y = _seeds(t, r)
    else:
        y = _brass(t, r, inst == "open")
    y[-700:] *= np.linspace(1, 0, 700) ** 2

    def level(x):
        return np.sqrt(np.mean(x[:4410] ** 2))

    y = np.tanh(0.15 * y / level(y))
    return (y * (0.14 * touch**1.3 / level(y))).astype(np.float32)
