"""Render Ticker Tape in stereo with all delays and releases crossing the loop."""

import wave

import bars
import beat
import chart
import ep
import low
import midi
import numpy as np

sr = 44100
q = 60 / chart.BPM
n = round(chart.BARS * 4 * q * sr)
dry = np.zeros((2, n))
room = np.zeros(n)
melody = np.zeros(n)
levels = dict(
    ep=0.62,
    solo=1.06,
    mallet=0.79,
    bass=1.01,
    kick=1.21,
    hat=0.35,
    shaker=0.38,
    rim=0.83,
    conga=0.75,
    tumba=0.82,
    open=0.42,
    click=0.53,
)
for i, (inst, start, length, pitch, vel, pan) in enumerate(chart.events):
    seed = 6021 + i
    if inst in beat.DURATION:
        y = beat.play(inst, vel, seed)
    else:
        voice = {"mallet": bars, "bass": low, "ep": ep, "solo": ep}[inst]
        y = voice.play(pitch, length * q, vel, seed)
    if inst == "ep":
        y *= 0.97 + 0.10 * np.sin(
            2 * np.pi * 4.4 * (start * q + np.arange(len(y)) / sr) + pan * 2.1
        )
    idx = (round(start * q * sr) + np.arange(len(y))) % n
    y *= levels[inst]
    theta = (1 + pan) * np.pi / 4
    if inst == "ep":
        theta += 0.10 * np.sin(2 * np.pi * 9 * start / 32)
    dry[0, idx] += np.cos(theta) * y
    dry[1, idx] += np.sin(theta) * y
    if inst in ("mallet", "solo"):
        melody[idx] += y
    if inst not in ("kick", "bass"):
        room[idx] += y * (1.12 if inst in ("mallet", "solo") else 0.67)

# A faint dotted-eighth answer in the opposite corner of the room.
for ch in range(2):
    dry[ch] += np.roll(melody, round((1 + ch) * q * sr * 0.75)) * (0.091 if ch == 0 else 0.057)
    rng = np.random.default_rng(123 + ch)
    t = np.arange(sr) / sr
    ir = rng.normal(0, 0.026, sr) * np.exp(-t / 0.238) * np.minimum(1, t / 0.05)
    for seconds, v in zip((0.019, 0.041, 0.073, 0.110), (0.63, -0.35, 0.29, 0.135)):
        ir[int(sr * (seconds + rng.uniform(-0.005, 0.005)))] += v
    f = np.fft.rfftfreq(n, 1 / sr)
    response = np.fft.rfft(ir, n) * np.interp(
        f, [0, 130, 320, 3600, 10200], [0, 0.16, 1, 0.78, 0.05]
    )
    dry[ch] += 0.16 * np.fft.irfft(response * np.fft.rfft(room))

mix = np.fft.irfft(
    np.fft.rfft(dry)
    * np.interp(
        f,
        [0, 27, 44, 115, 230, 460, 1200, 3300, 11000, 17500],
        [0, 0.23, 0.91, 1, 0.9, 0.96, 0.95, 0.82, 0.75, 0.20],
    )
)
mix *= 0.133 / np.sqrt(np.mean(mix * mix))
mix = 0.94 * np.tanh(mix / 0.94)
print(len(chart.events), "notes, peak", abs(mix).max(), "seam", mix[:, 0] - mix[:, -1])


def write(path, y):
    with wave.open(path, "wb") as w:
        w.setparams((2, 2, sr, 0, "NONE", ""))
        w.writeframes(np.rint(y.T * 32767).astype("<i2").tobytes())


write("Ticker-Tape.wav", mix)

midi.write(
    "Ticker-Tape.mid",
    chart.events,
    title="Ticker Tape",
    bpm=chart.BPM,
    bars=chart.BARS,
    instruments={
        "mallet": ("Marimba", 0, 12),
        "ep": ("Electric piano chords", 1, 4),
        "solo": ("Electric piano answers", 2, 4),
        "bass": ("Fingerstyle bass", 3, 33),
        "kit": ("Drums and percussion", 9, None),
    },
    drums={
        "kick": 36,
        "rim": 37,
        "click": 76,
        "hat": 42,
        "open": 46,
        "shaker": 70,
        "tumba": 64,
        "conga": 63,
    },
)

# The listening copy demonstrates the join, then fades on the second pass.
preview = np.tile(mix, (1, 2))
preview[:, -2 * sr :] *= np.cos(np.linspace(0, np.pi / 2, 2 * sr)) ** 2
write("Ticker-Tape-preview.wav", preview)
