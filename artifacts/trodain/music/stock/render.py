"""Render the cue with circular room reflections so the final tails overlap the downbeat."""

import wave

import horns
import keys
import kit
import midi
import numpy as np
import samplebank
import tune

SR = 44100
beat = 60 / 112
N = round(16 * SR * beat)
dry = np.zeros((2, N))
send = np.zeros(N)
level = dict(
    bass=1.31,
    trombone=0.84,
    sax=0.59,
    trumpet=0.61,
    keys=0.45,
    kick=1.34,
    snare=0.49,
    brush=0.54,
    hat=0.41,
    ride=0.40,
)
for i, (inst, t, d, p, v, pan) in enumerate(tune.events):
    seed = 158 + i
    if inst == "bass":
        y = samplebank.play(inst, p, d * beat, v, seed)
    elif inst in ("trumpet", "sax", "trombone"):
        y = horns.play(inst, p, d * beat, v, seed)
        if inst == "sax" and 4 < t < 8:
            y *= 0.84
        else:
            # Soften upper partials in the section while leaving the solo reed clear.
            if inst == "sax":
                y *= 0.52
            hz = np.fft.rfftfreq(len(y), 1 / SR)
            y = np.fft.irfft(
                np.fft.rfft(y)
                * np.interp(
                    hz, [0, 60, 130, 970, 1900, 3200, 4900, 7400], [0, 0, 1, 1, 0.83, 0.58, 0.33, 0]
                ),
                len(y),
            )
    elif inst == "keys":
        y = keys.play(p, d * beat, v, seed)
    else:
        y = kit.play(inst, v, seed)
    if inst in ("sax", "trombone", "trumpet") and d > 1:
        y *= np.interp(
            np.arange(len(y)) / len(y), [0, 0.12, 0.43, 0.8, 1], [1.1, 1.07, 0.72, 0.42, 0.25]
        )
    y *= level[inst]
    idx = (round(t * beat * SR) + np.arange(len(y))) % N
    dry[0, idx] += y * np.cos((pan + 1) * np.pi / 4)
    dry[1, idx] += y * np.sin((pan + 1) * np.pi / 4)
    send[idx] += y * (0.14 if inst in ("bass", "kick") else 1)
# Tight club ambience with slightly diffuse returns either side of the stage.
rng = np.random.default_rng(345)
ir = np.zeros((2, N))
for j in range(2):
    for delay, amp in zip([0.018, 0.028, 0.036, 0.057, 0.079], [0.5, 0.45, -0.28, 0.23, -0.14]):
        ir[j, int(SR * (delay + rng.uniform(-0.003, 0.003)))] = amp
    t = np.arange(SR) / SR
    ir[j, :SR] += rng.normal(0, 0.023, SR) * np.exp(-t / 0.161) * np.minimum(1, t / 0.055)
freq = np.fft.rfftfreq(N, 1 / SR)
space = np.fft.irfft(
    np.fft.rfft(ir)
    * np.fft.rfft(send)
    * np.interp(freq, [0, 180, 500, 3600, 12500], [0, 0.51, 1, 0.72, 0])
)
mix = dry + space * 0.23
mix = np.fft.irfft(
    np.fft.rfft(mix)
    * np.interp(
        freq,
        [0, 30, 53, 94, 190, 440, 1000, 2900, 9500, 14000],
        [0, 0.54, 1, 1.12, 1, 0.93, 0.92, 0.85, 0.86, 0.42],
    )
)


def rms(x):
    return np.sqrt(np.mean(x * x))


mix *= 0.123 / rms(mix)
mix = 0.94 * np.tanh(mix / 0.94)
print("rms", rms(mix), "peak", abs(mix).max(), "wrap delta", mix[:, 0] - mix[:, -1])


def wav(name, y):
    with wave.open(name, "wb") as w:
        w.setparams((len(y), 2, SR, 0, "NONE", ""))
        w.writeframes(np.rint(y.T * 32767).astype("<i2").tobytes())


wav("Pocket-Change.wav", mix)
preview = np.tile(mix, (1, 3))
preview[:, -SR:] *= np.cos(np.linspace(0, np.pi / 2, SR)) ** 2
wav("Pocket-Change-preview.wav", preview)
midi.write("Pocket-Change.mid", tune.events)
