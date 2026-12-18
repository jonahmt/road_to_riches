"""The Atlas folio. Eighth-note grid, with a separate key signature per dance.

Each line is a group of four bars. Capital C is middle C, little c the
octave above. Hyphens hold a note. Dots are rests. Accidentals (#, ~ or =)
in the tune are one-note exceptions to the signature. Chords have absolute
roots, including their own accidentals and inversions. / after the root
specifies a different bass. The conductor and each player have MIDI tracks.
"""

import re
import sys
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
from random import Random
from struct import pack

LIB = Path(__file__).resolve().parents[1]
ROOT = LIB.parents[2]
MEDIA = ROOT / "web/public/atlas/music"
STUDIO = ROOT / ".runtime/atlas-audio"
sys.path.insert(0, str(ROOT / "artifacts/trodain/music/source"))
from export_midi import DRUMS, EIGHTH, PARTS, PPQ, _meta, _track  # noqa: E402

PARTS = PARTS | {
    "celesta": ("Celesta", 3, 8),
    "steel": ("Steel chimes", 14, 14),
    "pan": ("Steel pan", 13, 114),
    "bamboo": ("Bamboo tubes", 12, 13),
    "flue": ("Flue organ", 2, 19),
    "wood": ("Rosewood bars", 12, 12),
    "glass": ("Glass choir", 13, 92),
    "zither": ("Zither", 14, 107),
    "vibes": ("Vibraphone", 15, 11),
}
PANS = dict(
    flute=-0.15,
    clarinet=0.16,
    horn=0.26,
    strings=-0.22,
    cello=0.21,
    pizz=0.09,
    bass=0.02,
    lute=-0.36,
    harp=0.38,
    bell=-0.28,
    glass=0.12,
    wood=0.28,
    zither=-0.26,
    celesta=-0.25,
    vibes=-0.02,
    roll=-0.23,
    tabor=0.07,
    shaker=-0.36,
    tamb=0.31,
    rim=0.27,
    flue=0.12,
    steel=-0.19,
    pan=0.17,
    bamboo=-0.21,
)
SR = 44100
NAMES = "C D EF G A B"
COLORS = {
    "": (0, 4, 7),
    "m": (0, 3, 7),
    "5": (0, 7),
    "7": (0, 4, 7, 10),
    "6": (0, 4, 7, 9),
    "m7": (0, 3, 7, 10),
    "j": (0, 4, 7, 11),
    "2": (0, 2, 7),
    "4": (0, 5, 7),
    "9": (0, 4, 7, 14),
    "m9": (0, 3, 7, 14),
    "dim": (0, 3, 6),
    "m6": (0, 3, 7, 9),
}
SONGS = {}


def key(note):
    return (
        NAMES.index(note[0].upper()) + note.count("#") - int(note.endswith("b") and len(note) > 1)
    )


def chord(symbol):
    symbol, _, bass = symbol.partition("/")
    root, shade = re.fullmatch("([A-G][b#]?)(.*)", symbol).groups()
    base = (key(bass or root) - 8) % 12 + 32
    root = (key(root) - 5) % 12 + 41
    return base, tuple(root + x for x in COLORS[shade])


def tune(phrase, sf, transpose=0):
    changed = ("FCGDAEB" if sf > 0 else "BEADGCF")[: abs(sf)]
    t = 0
    for token in re.finditer(r"([=#~]?)([a-gA-G.])(-*)", phrase):
        accidental, note, held = token.groups()
        if note != ".":
            offset = {
                "#": 1,
                "=": 0,
                "~": -1,
                "": (int(sf > 0) - int(sf < 0)) * int(note.upper() in changed),
            }[accidental]
            pitch = 60 + 12 * note.islower() + key(note) + offset
            yield t, 1 + len(held), pitch + transpose
        t += 1 + len(held)
    return t


@dataclass
class Score:
    slug: str
    title: str
    signature: str
    bpm: int  # Quarter note
    sf: int
    minor: int
    hall: float
    seed: int
    lines: str
    leads: list
    parts: list
    answers: list
    # Pattern symbols select steps of the broken chord. 0 is bass, 1 is
    # root and 2 onwards enumerate successive notes over two octaves.
    # Vary the right hand at each phrase boundary.
    profile: tuple
    rhythm: list

    def __post_init__(self):
        beats, unit = map(int, self.signature.split("/"))
        self.beats, self.unit = beats, unit
        self.length = beats * 8 // unit
        self.bar = round(SR * 30 * self.length / self.bpm)
        self.bars = [x.strip().split() for x in self.lines.strip().replace("\n", "|").split("|")]
        self.loop_bars = len(self.bars) - 4
        assert self.loop_bars >= 32 and not self.loop_bars % 4, (self.slug, len(self.bars))
        for i, (h, m) in enumerate(self.bars):
            chord(h)
            assert len(re.sub(r"[#=~]", "", m)) == self.length, (self.slug, i, h, m, self.length)
        assert len(self.leads) == len(self.parts) == len(self.profile) == len(self.bars) // 4
        SONGS[self.slug] = self

    def events(self):
        # Phrasing follows the individual four-bar sentences. No randomness
        # alters pitches. The same performance is replayed across the seam.
        rng = Random(self.seed)
        result = []
        notes = self.length

        def add(voice, pos, duration, pitch, velocity, pan=None):
            if velocity < 4:
                return
            result.append(
                (
                    voice,
                    b * notes + pos,
                    duration,
                    pitch,
                    round(velocity + rng.uniform(-1.6, 1.6)),
                    PANS[voice] if pan is None else pan,
                )
            )

        previous = None
        for b, (symbol, melody) in enumerate(self.bars):
            part = b // 4
            bass, ch = chord(symbol)
            density = self.profile[part]
            pattern = self.parts[part]
            lead, trans, volume = self.leads[part]
            swell = [0, 3, 2, -3][b % 4]

            def sing(voice, melody, trans, volume, pan=None):
                for pos, length, pitch in tune(melody, self.sf, trans):
                    accent = 2 if pos == 0 else -2 if pos % 2 else 0
                    add(voice, pos, 0.945 * length, pitch, volume + swell + accent, pan)

            sing(lead, melody, trans, volume)
            for start, voice, transpose, level, answer in self.answers:
                bars = answer.split()
                if start <= b < start + len(bars):
                    line = bars[b - start]
                    assert len(re.sub(r"[#=~]", "", line)) == notes, (self.slug, b, line)
                    sing(voice, line, transpose, level)
            # Two desk divisi. A small cost for leaving middle registers
            # keeps interior voices clear of the solo line. The horns take
            # occasional thirds and sixths from the violas.
            tones = [p for p in range(47, 70) if p % 12 in [x % 12 for x in ch]]
            pairs = [
                (lo, hi)
                for lo in tones
                for hi in tones
                if hi > lo + 2 and hi - lo < 12 and lo >= bass + 5 and hi >= 56
            ]

            def cost(pair):
                lo, hi = pair
                prev = previous or (53, 61)
                third = 0 if len(ch) < 3 or ch[1] % 12 in (lo % 12, hi % 12) else 2
                return (
                    abs(lo - prev[0])
                    + abs(hi - prev[1])
                    + 0.42 * abs(lo - 53)
                    + 0.44 * abs(hi - 61)
                    + third
                )

            lo, hi = previous = min(pairs, key=cost)
            if density:
                # Thin out at cadences and answer low solos above the line.
                low = "cello" if lead != "cello" else "strings"
                add(low, 0.04, notes * 0.934, lo, density, -0.29)
                add("strings", 0.10, notes * 0.925, hi, density + 1, 0.31)
                if density >= 34 and lead != "horn":
                    add("horn", notes / 2, notes * 0.47, hi, 24, 0.06)

            for player, figure, octave, level in pattern:
                figures = figure.split()
                f = figures[b % len(figures)]
                assert len(f) == notes, (self.slug, b, f)
                for pos, step in enumerate(f):
                    if not step.isdigit():
                        continue
                    num = int(step)
                    pitch = (
                        bass if not num else ch[(num - 1) % len(ch)] + 12 * ((num - 1) // len(ch))
                    )
                    # For open ninth figures, keep the upper neighbor in
                    # the treble register even when the bass is inverted.
                    pitch += octave
                    count = 1
                    while pos + count < notes and f[pos + count] == "-":
                        count += 1
                    vel = level + (0.9 * swell) + (3 if pos == 0 else -3 if pos % 2 else -1)
                    add(player, pos, count * 0.88, pitch, vel)

            for first, last, instrument, figure, pitch, volume in self.rhythm:
                if first <= part <= last:
                    variants = figure.split()
                    f = variants[b % len(variants)]
                    assert len(f) == notes, (self.slug, b, f)
                    for pos, letter in enumerate(f):
                        if letter in "xX":
                            add(instrument, pos, 0.48, pitch, volume + (6 if letter == "X" else 0))
            if b in (11, 19, 27) and self.profile[part + 1] > self.profile[part]:
                add("roll", notes * 0.36, notes * 0.61, 60, 26)
        return sorted(result, key=lambda e: e[1])

    def midi(self, events):
        # Repeat four opening bars for the same musical length as the FLAC.
        bar = self.length * EIGHTH
        end = (self.loop_bars + 8) * bar
        conductor = [
            (0, _meta(81, round(1e6 * self.bar / SR * 2 / self.length).to_bytes(3, "big"))),
            (
                0,
                _meta(
                    88,
                    bytes(
                        [self.beats, self.unit.bit_length() - 1, 36 if self.unit == 8 else 24, 8]
                    ),
                ),
            ),
            (0, _meta(89, bytes([self.sf % 256, self.minor]))),
        ]
        for i, label in [
            (0, "Prelude"),
            (4, "Main theme"),
            (8, "Loop start"),
            (self.loop_bars + 4, "Reprise"),
            (self.loop_bars + 8, "Loop end"),
        ]:
            conductor.append((i * bar, _meta(6, label.encode())))
        tracks = [_track(self.title, conductor, end)]
        parts = defaultdict(dict)
        for player, at, d, pitch, vel, pan in events:
            if player in DRUMS:
                pitch = DRUMS[player]
                player = "kit"
            for offset in (
                (0, self.loop_bars * bar) if 4 * self.length <= at < 8 * self.length else (0,)
            ):
                start = round(at * EIGHTH) + offset
                stop = min(end, start + round(d * EIGHTH))
                parts[player][start, pitch] = (stop, vel, pan)
        used = {9}
        for voice, group in parts.items():
            label, ch, program = PARTS[voice]
            if voice != "kit":
                if ch in used:
                    ch = next(i for i in range(16) if i not in used)
                used.add(ch)
            ms = [] if program is None else [(0, bytes([192 + ch, program]))]
            ms.append((0, bytes([176 + ch, 10, round(63 * (1 + PANS.get(voice, 0)))])))
            upcoming = {}
            for (t, p), (release, v, _) in sorted(group.items(), reverse=True):
                ms.append((min(release, upcoming.get(p, end)), bytes([128 + ch, p, 0])))
                ms.append((t, bytes([144 + ch, p, v])))
                upcoming[p] = t
            ms.sort(key=lambda a: (a[0], {192: 0, 176: 1, 128: 2, 144: 3}[a[1][0] & 240]))
            tracks.append(_track(label, ms, end))
        data = pack(">4sIHHH", b"MThd", 6, 1, len(tracks), PPQ) + b"".join(tracks)
        return data
