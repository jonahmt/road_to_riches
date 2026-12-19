"""Render Banners Aloft, the original three-second promotion flourish."""

import math
from random import Random

import numpy as np
from folio import ROOT, SR, STUDIO
from render import play, rms, room, write

DEST = ROOT / "web/public/trodain/promotion.wav"


def score():
    # Seconds, MIDI pitch, gate, velocity. Violins and flute lead the rising call,
    # with the horns answering one octave below. The cadence lands in D major.
    for at, pitch, gate, velocity in [
        (0.00, 74, 0.07, 94),
        (0.15, 79, 0.12, 100),
        (0.40, 83, 0.07, 94),
        (0.55, 86, 0.11, 104),
        (0.79, 88, 0.08, 95),
        (0.95, 85, 0.10, 93),
        (1.21, 86, 0.68, 102),
    ]:
        voice = "horn_short" if gate < 0.2 else "horn"
        yield voice, at, pitch - 12, gate, velocity - 22, 0.17
        yield "strings", at, pitch, gate, velocity, -0.23
        yield "celesta", at, pitch + 12, gate, velocity - 26, 0.27
        yield "flute", at, pitch, gate, velocity - 7, -0.06

    for at, chord, gate in [
        (0.15, [71, 74], 0.12),
        (0.55, [69, 78], 0.11),
        (0.79, [67, 73], 0.08),
        (0.95, [69, 76], 0.10),
        (1.21, [62, 69, 78, 81], 0.68),
    ]:
        for i, pitch in enumerate(chord):
            yield "strings", at, pitch, gate, 72, -0.4 + i * 0.26
        yield "rim", at, 45, 0.09, 86, 0.24

    for i, pitch in enumerate([74, 78, 81, 86, 90]):
        yield "harp", 1.21 + i * 0.055, pitch, 0.38, 77 - i * 3, 0.46
    yield "tamb", 1.21, 54, 0.2, 93, -0.23
    yield "bell", 1.21, 86, 0.85, 87, 0


def render():
    STUDIO.mkdir(parents=True, exist_ok=True)
    rng = Random(486)
    mix = np.zeros((2, SR * 3), np.float32)
    for i, (voice, at, pitch, gate, velocity, pan) in enumerate(score()):
        delay = rng.uniform(-0.005, 0.005)
        if voice in ("strings", "horn", "cello"):
            delay -= min(0.034, gate * 0.17)
        a = max(0, round((at + delay) * SR))
        sound = play(voice, pitch, gate, velocity, 507 + i)
        # Lift the bow and damp the keys between the pickup notes.
        if at < 1.2:
            sound = sound[: round(SR * (gate + 0.056))]
            n = round(SR * 0.056)
            sound[-n:] *= np.cos(np.linspace(0, math.pi / 2, n)) ** 2
        b = min(mix.shape[1], a + len(sound))
        theta = (pan + 1) * math.pi / 4
        mix[0, a:b] += sound[: b - a] * math.cos(theta)
        mix[1, a:b] += sound[: b - a] * math.sin(theta)
    mix += room(mix.mean(axis=0), 0.23 * rms(mix))
    # Leave space for the court score by thinning the lower register.
    bins = np.fft.rfftfreq(mix.shape[1], 1 / SR)
    curve = np.interp(
        bins,
        [0, 250, 400, 880, 1400, 2800, 6200, 11000],
        [0, 0.28, 0.68, 0.90, 1, 1.11, 0.94, 0.17],
    )
    mix[:] = np.fft.irfft(np.fft.rfft(mix) * curve)
    mix[:] = 0.90 * np.tanh(mix * 0.14 / rms(mix))
    mix[:, -SR // 3 :] *= np.cos(np.linspace(0, math.pi / 2, SR // 3)) ** 2
    print(DEST, "RMS", rms(mix), "peak", abs(mix).max())
    write(DEST, mix)


if __name__ == "__main__":
    render()
