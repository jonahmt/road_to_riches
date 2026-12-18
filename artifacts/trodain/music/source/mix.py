"""Courtyard recording. Render the shared theme twice with the same variations."""

import math
import random
import wave

import luthier
import numpy as np
import samplebank
import score
import tabor

sr = 44100
bar = 79380
n = 64 * bar
loop = 56 * bar
dry = np.zeros((2, n), np.float32)
send = np.zeros(n, np.float32)
level = dict(
    flute=0.78,
    clarinet=0.78,
    horn=0.74,
    strings=0.77,
    cello=0.79,
    pizz=0.68,
    bass=0.94,
    lute=0.77,
    harp=0.92,
    bell=0.55,
    tabor=0.41,
    rim=0.24,
    tamb=0.25,
    shaker=0.23,
    roll=0.24,
)
rng = random.Random(851)
for j, (name, t, d, pitch, v, pan) in enumerate(score.events):
    ins = (
        luthier
        if name in ("lute", "harp", "bell")
        else tabor
        if name in ("tabor", "rim", "tamb", "shaker", "roll")
        else samplebank
    )
    bowed = name in ("strings", "cello")
    wind = name in ("flute", "horn", "clarinet")
    delay = (
        0.013 * math.sin(math.pi * t / 12)
        + 0.005 * math.sin(math.pi * t / 1.5)
        + rng.uniform(-0.007, 0.007)
    )
    if bowed:
        delay -= 0.032
    if wind:
        delay -= 0.012
    start = max(0, round((t * 0.30 + delay) * sr))
    duration = 0.30 * d + (0.032 if wind else 0.041 if bowed else 0)
    y = ins.play(name, pitch, duration, v, j + 121)
    y *= level[name]
    if wind or bowed:
        attack = min(0.32 * duration, 0.095 if bowed or name == "horn" else 0.047)
        a = round(attack * sr)
        y[:a] *= np.sin(np.linspace(0, np.pi / 2, a, dtype=np.float32)) ** 2
        y *= np.interp(
            np.arange(len(y)),
            [0, 0.13 * len(y), 0.50 * len(y), 0.78 * len(y), len(y)],
            [0.82, 0.93, 1.06, 0.89, 0.36],
        )
    for offset in [0, loop] if 24 <= t <= 49 else [0]:
        a = start + offset
        if a >= n:
            continue
        b = min(n, a + len(y))
        section = y[: b - a]
        angle = math.pi / 4 * (1 + pan)
        dry[0, a:b] += math.cos(angle) * section
        dry[1, a:b] += math.sin(angle) * section
        send[a:b] += section * (
            0.32 if name in ("bass", "tabor", "pizz") else 1.12 if wind or bowed else 0.78
        )


def rms(x):
    return np.sqrt(np.mean(x * x))


with wave.open("room.wav", "rb") as w:
    hall = np.frombuffer(w.readframes(w.getnframes()), "<i2").reshape(-1, 2).astype(float).T
hall[:, :720] = 0
hall[:, 720:1460] *= np.linspace(0, 1, 740)
size = 262144
hop = size // 2
f = np.fft.rfftfreq(size, 1 / sr)
ir = np.fft.rfft(hall, size) * np.interp(
    f, [0, 80, 180, 500, 1500, 4500, 9000, 18000], [0, 0.17, 0.72, 0.93, 1, 0.82, 0.42, 0.1]
)
wet = np.zeros_like(dry)
for a in range(0, n, hop):
    b = min(n, a + size)
    wet[:, a:b] += np.fft.irfft(np.fft.rfft(send[a : a + hop], size) * ir)[:, : b - a]
print("room channel ratio", rms(wet[0]) / rms(wet[1]))
wet *= 0.361 * rms(dry) / rms(wet)
dry += wet
del wet, send
# Smooth variations in the size of the ensemble without erasing individual accents.
e = np.sqrt(np.mean(dry.reshape(2, -1, bar) ** 2, axis=(0, 2)))

g = np.clip((np.median(e) / e) ** 0.43, 0.79, 1.28)
dry *= np.interp(np.arange(n), (np.arange(len(g)) + 0.5) * bar, g)
dry *= 0.136 / rms(dry)
print("unlimited peak", abs(dry).max())
dry[:] = 0.95 * np.tanh(dry / 0.95)
# Preserve identical samples around the wrap including ambience and dynamics.
length = bar
target = dry[:, n - loop - length : n - loop]

dry[:, -length:] += (target - dry[:, -length:]) * np.minimum(1, np.linspace(0, 1.7, length))
dry[:, -4410:] = target[:, -4410:]
print("rms", rms(dry), "peak", abs(dry).max())


def write(path, x):
    with wave.open(path, "wb") as w:
        w.setparams((2, 2, sr, 0, "NONE", ""))
        w.writeframes(np.rint(x.T * 32767).astype("<i2").tobytes())


dry[:, :13230] *= np.sin(np.linspace(0, np.pi / 2, 13230))
# Let the resampler see the continuation of the theme across the loop end.
write("game.wav", np.concatenate((dry, dry[:, n - loop : n - loop + sr // 10]), axis=1))
dry[:, -bar * 2 :] *= np.cos(np.linspace(0, np.pi / 2, bar * 2)) ** 2
write("audition.wav", dry)
