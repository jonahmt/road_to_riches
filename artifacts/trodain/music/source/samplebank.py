"""Render a single note from the installed, unmodified GarageBand orchestral library.

Audio never goes to disk here. Pitches are concert MIDI, A4 = 440 Hz. The
C4 *files* in this particular library sound at 261.6 Hz (MIDI 60), regardless
of which octave name the host assigns. The cello uses the 7a low strings.
"""

import math
import re
import wave
from functools import lru_cache
from pathlib import Path
from random import Random

import numpy as np

SR = 44100
ROOT = Path("/Library/Application Support/GarageBand/Instrument Library/Sampler/Sampler Files")
_FOLDERS = {
    "flute": "Flute Solo",
    "clarinet": "Clarinet Solo",
    "horn": "French Horns",
    "trumpet": "Trumpets",
    "strings": "String Ensemble",
    "bass": "Upright Jazz Bass",
}
_INDEX = {}


def _scan():
    for section, folder in _FOLDERS.items():
        base = ROOT / folder
        for path in sorted(base.rglob("*")):
            if not path.is_file():
                continue
            note = re.search(r"([A-G])(#?)(\d)(?: M|X\d\d)?$", path.stem)
            if not note:
                continue
            pitch = 12 * (1 + int(note[3])) + "C D EF G A B".index(note[1]) + bool(note[2])
            if section == "bass":
                if "KBLONS" not in path.name:
                    continue  # skip unpitched string and finger noise
                key = "bass"
            elif section == "strings":
                if "9b" in path.name:
                    continue  # double bass
                key = "strings"
            elif "_sus_" in path.stem:
                key = section
            elif "_stac_" in path.stem:
                key = section + "_short"
            else:
                continue
            loud = (
                path.name[2] == "f"
                if key == "strings"
                else "_f_" in path.name or "_f1_" in path.name
            )
            _INDEX.setdefault(key, []).append((pitch, loud, path))


_scan()


def _pitch_error(x, midi):
    # Measure several harmonics, as the loudest partial is often the second
    # or third. Keep the player’s vibrato, compensate only the center pitch.
    n = 65536
    start = min(len(x) // 6, 2500)
    y = x[start : start + SR // 3]
    spec = abs(np.fft.rfft(y * np.hanning(len(y)), n))
    fundamental = n * 440 * 2 ** ((midi - 69) / 12) / SR
    weighted = energy = 0.0
    for j in range(1, 8):
        center = fundamental * j
        if center > n // 3:
            break
        half = max(3, round(0.025 * center))
        a = int(center) - half
        power = spec[a : a + 2 * half + 1] ** 2
        energy += power.sum()
        weighted += np.dot(power, (a + np.arange(len(power))) / center - 1)
    return np.clip(weighted / max(energy, 1e-9), -0.017, 0.017)


@lru_cache(maxsize=56)
def _read(path, midi):
    # Maximum mono cache: 56 × 3.25 s at 44.1 kHz float32, about 31 MiB.
    if path.suffix == ".wav":
        with wave.open(str(path), "rb") as src:
            assert src.getsampwidth() == 2 and src.getframerate() == SR
            channels = src.getnchannels()
            raw = src.readframes(int(SR * 3.25))
        data = np.frombuffer(raw, "<i2")
    else:
        # Only the upright is AIFF. Read it directly, without transcoding.
        import aifc

        with aifc.open(str(path), "rb") as src:
            assert src.getsampwidth() == 2 and src.getframerate() == SR
            channels = src.getnchannels()
            raw = src.readframes(int(SR * 2.6))
        data = np.frombuffer(raw, ">i2")
    audio = data.reshape(-1, channels).mean(axis=1, dtype=np.float32) / 32768
    audio -= audio.mean()
    if path.suffix != ".wav" and midi >= 40:
        # Some upright takes have a 64 Hz body resonance louder than the
        # actual string. Attenuate only sub-fundamental content before tuning.
        size = 1 << (len(audio) + SR // 8).bit_length()
        bins = np.fft.rfft(audio, size)
        root = size * 440 * 2 ** ((midi - 69) / 12) / SR
        low, high = round(root * 0.78), round(root * 0.94)
        bins[:low] = 0
        bins[low:high] *= np.sin(np.linspace(0, np.pi / 2, high - low)) ** 2
        audio = np.fft.irfft(bins, size)[: len(audio)].astype(np.float32)
    step = 88
    n = min(len(audio) // step, 230)
    rms = np.sqrt(np.mean(audio[: n * step].reshape(n, step) ** 2, axis=1))
    # Ignore initial silence and low-level breath preceding the musical attack.
    level = rms.max()
    delay = max(0, np.argmax(rms >= 0.23 * level) * step - step)
    firm = max(0, np.argmax(rms >= 0.48 * level) * step - step)
    return audio[delay:].copy(), firm - delay, _pitch_error(audio[delay:], midi)


def _choose(name, midi, loud, rng):
    table = _INDEX[name]
    best = min(abs(p - midi) + 0.9 * (f != loud) for p, f, path in table)
    options = [
        (p, path) for p, f, path in table if abs(p - midi) + 0.9 * (f != loud) <= best + 1e-6
    ]
    return rng.choice(options)


def _voice(section, midi, n, loud, rng, quick=False):
    source, path = _choose(section, midi, loud, rng)
    audio, firm, error = _read(path, source)
    if quick:
        audio = audio[firm:]
    ratio = 2 ** ((midi - source + rng.uniform(-0.013, 0.013)) / 12) / (1 + error)
    # Long bowed notes loop with an overlapping crossfade in their steady portion.
    tail = section == "bass" or section.endswith("_short")
    if ratio * n > len(audio) - 2 and not tail:
        overlap = min(int(0.19 * SR), len(audio) // 5)
        start, end = len(audio) // 3, len(audio) - overlap
        mix = np.linspace(0, np.pi / 2, overlap, dtype=np.float32)
        seam = audio[end - overlap : end] * np.cos(mix) + audio[start : start + overlap] * np.sin(
            mix
        )
        repeat = np.concatenate((seam, audio[start + overlap : end - overlap]))
        audio = np.concatenate(
            (audio[: end - overlap], np.tile(repeat, math.ceil((n * ratio + 2) / len(repeat))))
        )
    # Upper pizzicati repitch the clean, high-register plucks. Prevent aliasing
    # on large upward intervals with a tapered band limit prior to resampling.
    if ratio > 1.22:
        segment = audio[: min(len(audio), int(n * ratio) + 1024)]
        spec = np.fft.rfft(segment)
        top = int(len(spec) / ratio)
        first = int(0.81 * top)
        spec[first:top] *= np.linspace(1.0, 0.0, top - first)
        spec[top:] = 0
        audio = np.fft.irfft(spec, len(segment)).astype(np.float32)
    count = min(n, int((len(audio) - 2) / ratio))
    out = np.zeros(n, np.float32)
    # Cubic interpolator. Use chunks so temporary arrays do not grow with the note.
    for a in range(0, count, 32768):
        b = min(a + 32768, count)
        t = np.arange(a, b, dtype=np.float64) * ratio
        i = t.astype(np.int32)
        u = (t - i).astype(np.float32)
        p, q, r, s = audio[np.maximum(i - 1, 0)], audio[i], audio[i + 1], audio[i + 2]
        out[a:b] = q + 0.5 * u * (
            (r - p) + u * ((2 * p - 5 * q + 4 * r - s) + u * (3 * (q - r) + s - p))
        )
    if count < n:
        k = min(count, SR // 18)
        out[count - k : count] *= np.linspace(1, 0, k, dtype=np.float32)
    return out


def play(inst: str, midi: int, seconds: float, velocity: int, seed: int) -> np.ndarray:
    """Return one mono float32 note including an audible post-key-up release."""
    if not math.isfinite(seconds) or seconds < 0 or seconds > 120:
        raise ValueError("note duration must be in [0, 120] seconds")
    gate = round(SR * seconds)
    if gate == 0 or velocity <= 0:
        return np.zeros(gate, np.float32)
    short = inst.endswith("_short")
    name = inst.removesuffix("_short")
    strings = name in ("strings", "cello")
    pluck = name in ("bass", "pizz")
    rng = Random(int(seed))
    loud = velocity + rng.uniform(-4, 4) >= (92 if strings else 97)
    release = 0.122 if pluck else 0.136 if short else 0.24 if strings else 0.183
    n = gate + round(release * SR)
    if pluck:
        y = _voice("bass", midi, n, False, rng)
    elif strings:
        y = _voice("strings", midi, n, loud, rng, quick=short or seconds < 0.24)
    else:
        y = _voice(inst, midi, n, loud, rng, quick=short or seconds < 0.24)
    # Attacks reach audible level promptly, even for the slowest bow strokes.
    fade = 0.002 if pluck else 0.003 if short else 0.013 if strings else 0.007
    k = min(max(2, gate // 3), round(fade * SR))
    env = np.ones(n, np.float32)
    env[:k] = np.sin(np.linspace(0, np.pi / 2, k, dtype=np.float32)) ** 2
    env[gate:] = np.cos(np.linspace(0, np.pi / 2, n - gate, dtype=np.float32)) ** 2
    env[-1] = 0
    if name == "pizz" or (short and strings):
        tau = 0.169 if pluck else 0.29
        env *= np.exp(np.arange(n, dtype=np.float32) * (-1.0 / (tau * SR)))
    y *= env
    y -= env * (y.sum(dtype=np.float64) / env.sum(dtype=np.float64))
    # Level-match the body, not the silent end of a short articulation.
    body = min(gate, round((0.205 if short or name == "pizz" else 0.48 if pluck else 1.4) * SR))
    rms = np.sqrt(np.mean(y[:body] ** 2))
    if rms > 1e-7:
        y *= 0.14 * (velocity / 100) ** 1.3 / rms
        peak = np.max(abs(y))
        if peak > 0.85:
            # Smooth high-crest-factor plucks without flattening the body.
            y[:] = np.copysign(
                0.78 + 0.2 * np.tanh((np.abs(y) - 0.78) * 5), y, where=np.abs(y) > 0.78, out=y
            )
            y -= env * (y.sum(dtype=np.float64) / env.sum(dtype=np.float64))
    return y
