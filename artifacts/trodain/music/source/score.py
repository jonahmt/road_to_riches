"""Pennants in the Sun • a 6/8 air in D. Durations in quavers."""

from random import Random

import export_midi

R = Random(755)
events = []
pan = {
    "flute": -0.14,
    "clarinet": 0.16,
    "horn": 0.31,
    "trumpet": 0.32,
    "strings": -0.30,
    "cello": 0.24,
    "pizz": -0.25,
    "bass": 0.03,
    "lute": -0.41,
    "harp": 0.41,
    "bell": -0.14,
    "rim": 0.28,
    "roll": -0.2,
    "tabor": 0.04,
    "tamb": 0.43,
    "shaker": -0.43,
}


def note(x):
    return {"C": 60, "D": 62, "E": 64, "F": 66, "G": 67, "A": 69, "B": 71, "K": 61}[
        x.upper()
    ] + 12 * x.islower()


def add(ins, b, t, d, m, v, p=None):
    if v > 0:
        events.append(
            (ins, 6 * b + t, d, m, round(v), pan[ins.removesuffix("_short")] if p is None else p)
        )


def phrase(b, ins, text, v: int | list[int] = 66, transpose=0, p=None, gate=0.94):
    for i, bar in enumerate(text.strip().split("|")):
        at = 0
        for token in bar.split():
            n = token[0]
            d = float(token[1:] or 1)
            if n != "-":
                vv = (
                    (v if isinstance(v, int) else v[i])
                    + (2 if at == 0 else 0 if at == 3 else -4)
                    + R.uniform(-2, 2)
                )
                add(ins, b + i, at, max(0.12, d * gate - 0.055), note(n) + transpose, vv, p)
            at += d
        assert at == 6, (ins, b + i, bar, at)


# F means F sharp. C natural is the modal seventh, K the cadential leading tone.
intro = "D Gd Df A"
harmony = [
    "D D C G D Bm Em A",
    "D Am G Df G D Em/A D",
    "Bm Fm G D Em Bm G A",
    "G Df Em Bm C G Em A",
    "Bm G D A Bm G C A",
    "D D C G D Bm Em A",
    "G Df Em Bm G D A D",
]
# root and alternate bass, then five strings of the lute in open voicings
ch = {
    "D": (38, 45, 50, 57, 62, 66, 69),
    "Df": (42, 45, 54, 57, 62, 66, 69),
    "G": (43, 38, 50, 55, 59, 62, 67),
    "Gd": (38, 43, 50, 55, 59, 62, 67),
    "A": (45, 40, 52, 57, 61, 64, 69),
    "Am": (45, 40, 52, 57, 60, 64, 69),
    "Em": (40, 47, 52, 55, 59, 64, 67),
    "Bm": (35, 42, 50, 54, 59, 62, 66),
    "Fm": (42, 37, 49, 54, 57, 61, 66),
    "C": (36, 43, 48, 55, 60, 64, 67),
}
# The closing four notes answer the first four of the flute refrain.
phrase(0, "horn", "D3 A2 F | G3 B2 A | F2 E D3 | E4 -2", 43)
phrase(0, "flute", "-6 | -3 D E G | A3 d2 A | B2 A -2 A", 51)
phrase(0, "strings", "A5 - | B3 G3 | A3 F3 | E2 D K3", 34)
phrase(0, "bell", "d3 -3 | -6 | -6 | -6", 29)
a = "d2 A B2 A | F3 - D E | G2 E C2 E | D3 -2 A | d2 A B A F | D2 F B3 | A G F E2 D | E4 - A"
phrase(4, "flute", a, [70, 66, 64, 61, 73, 69, 66, 62])
phrase(4, "clarinet", "-6 | -3 A2 F | E4 -2 | -2 B A G E | F4 -2 | -3 D3 | B3 G3 | A4 -2", 43, -12)
phrase(4, "horn", "-6 | D4 -2 | -6 | G3 D3 | -6 | F5 - | E3 -3 | K4 -2", 35, -12)
phrase(
    12,
    "flute",
    "d2 e f2 d | c3 A2 G | B2 A G2 E | F3 - D E | G2 A B d B | A2 F D2 F | E G B A2 K | D4 -2",
    [70, 64, 66, 59, 69, 65, 65, 60],
)
phrase(12, "strings", "F3 A3 | E5 - | G3 D2 E | D5 - | B2 A G3 | F3 A2 F | G3 E3 | F4 -2", 41)
phrase(12, "clarinet", "-6 | -3 C2 E | D4 -2 | -3 A2 F | G4 -2 | -6 | B3 A2 G | F3 E D A", 43, -12)
# Broad, warm bowed line, answered in the woodwinds.
phrase(
    20,
    "strings",
    "B3 d2 B | A3 F2 E | G2 A B2 G | F4 - A | B2 G E2 G | F2 D B3 | A G F G2 B | A4 -2",
    [56, 54, 56, 50, 59, 55, 55, 49],
    p=-0.21,
)
phrase(
    20,
    "clarinet",
    "D2 F B3 | K2 E F3 | D4 -2 | -2 D E F A | G3 B2 A | D3 F3 | B3 D3 | K3 A2 G",
    43,
    -12,
)
phrase(20, "flute", "-6 | -3 B2 k | d4 -2 | -3 A d e | e3 -3 | -2 B d2 B | d4 -2 | -2 A B k e", 51)
phrase(20, "horn", "F4 -2 | -3 E3 | D3 B3 | A5 - | -6 | B3 D3 | -6 | E4 -2", 33, -12)
# Lanterns across the bridge. A second line moves in contrary motion.
phrase(
    28,
    "clarinet",
    "B2 A G2 B | A2 F D2 A | G2 E B2 A | F4 - D | C2 D E2 G | B2 A G2 D | E2 F G A B | A4 -2",
    [65, 61, 64, 60, 63, 66, 65, 59],
)
phrase(
    28, "flute", "d4 -2 | -2 A d e f | e3 d2 B | d4 -2 | -3 G A c | d3 -3 | B3 e2 d | k3 A2 E", 52
)
phrase(28, "strings", "G3 D3 | F3 A3 | B3 G3 | F4 -2 | E3 C3 | D3 G3 | E4 -2 | E5 -", 41)
phrase(28, "horn", "-6 | D4 -2 | E3 G3 | F4 -2 | C5 - | B3 D3 | E3 -3 | A4 -2", 36, -12)
# Smaller chamber texture; brief rest from the flute.
phrase(
    36,
    "harp",
    "B2 d f2 d | B2 A G2 B | A2 F D2 A | E5 - | F2 B d2 B | G2 B d2 e | c3 G2 E | A4 -2",
    71,
)
phrase(
    36, "clarinet", "-3 D2 F | G4 -2 | F2 E D3 | K4 -2 | B3 A2 F | D3 G3 | E3 C2 D | E4 -2", 52, -12
)
phrase(36, "flute", "-6 | -6 | -6 | -6 | -6 | -3 B2 A | G3 E2 G | A3 - E A", 54)
phrase(36, "horn", "-6 | -6 | -6 | E3 A3 | -6 | D3 B3 | G3 C3 | A3 -3", 33, -12)
phrase(44, "flute", a, [74, 65, 67, 63, 73, 70, 68, 66])
phrase(
    44,
    "strings",
    "A2 F G2 F | D5 - | E2 C G2 E | B3 G2 F | A2 F G F D | F3 D2 F | E2 D B2 G | K4 - E",
    48,
)
phrase(44, "horn", "D3 A3 | F3 D3 | C4 -2 | G3 B3 | D5 - | B3 F3 | G3 E3 | A5 -", 40, -12)
phrase(44, "clarinet", "-6 | -3 F2 A | G4 -2 | -3 D E G | F3 -3 | D4 -2 | -6 | E3 K2 A", 44, -12)
phrase(
    52,
    "flute",
    "B2 d g2 f | e d A F2 A | B2 G E2 G | F3 - D E | G2 A B d B | A2 F D2 F | E2 D K2 E | D4 - A",
    [67, 62, 64, 58, 63, 61, 57, 54],
)
phrase(52, "strings", "G2 B d3 | A4 -2 | G3 B3 | F5 - | D3 G3 | F3 A3 | A3 E3 | F5 -", 43)
phrase(52, "clarinet", "-6 | -3 D2 F | G3 E3 | D4 -2 | B3 G3 | D4 -2 | K4 -2 | D3 -3", 42, -12)
# Roll each pluck independently and leave gaps under exposed wind phrases.
prog = (intro + " " + " ".join(harmony)).split()
assert len(prog) == 60
for b, symbol in enumerate(prog):
    k = (b - 4) % 8
    part = (b - 4) // 8
    h = [ch[x] for x in symbol.split("/")]
    voicing = h[0]
    ev = [0.88, 1, 0.97, 1.02, 0.79, 1.04, 0.90, 0.83][part]
    phraseGain = [1, 0.92, 0.96, 0.88, 1.04, 0.98, 0.94, 0.80][k]
    energy = ev * phraseGain
    # Slow string swells. Each bar has its own bow, lifted through the cadences.
    for half, v in enumerate(h):
        t = half * 3
        d = 6 / len(h)
        root, alt, low, mid, a1, a2, top = v
        add("cello", b, t, d - 0.20, root + 12, 49 * energy, 0.27)
        if b == 3:
            continue
        if part not in [1, 2, 3, 5, 6] or (k in (1, 3) and part != 4):
            if not any(
                i == "strings" and start == 6 * b + t and m == a1 for i, start, _, m, _, _ in events
            ):
                add("strings", b, t + 0.04, d - 0.24, a1, 34 * energy, -0.35)
            if part in (0, 4):
                add("strings", b, t + 0.02, d - 0.31, a2, 30 * energy, 0.06)
        elif k not in (3, 7) and mid != root + 12:
            add("strings", b, t + 0.04, d - 0.26, mid, 30 * energy, 0.04)
        if b > 1 and (part != 4 or k >= 4):
            add("bass", b, t, 2.55, root, 53 * energy)
            if len(h) == 1 and k not in (3, 7) and part in (1, 2, 3, 5):
                add("pizz", b, 3, 1.6, alt + 12, 51 * energy, 0.08)
    # Lute and harp trade the main arpeggio across the stereo image.
    primary = "harp" if part in (-1, 2, 4) else "lute"
    patterns = [[2, 3, 4, 5, -1, 4], [2, -1, 3, 4, 5, -1], [2, 4, 5, 6, 5, 4], [2, 3, 4, 5, -1, -1]]
    pattern = patterns[(b + part) % 4]
    if k == 7:
        pattern = [2, 3, 4, 5, -1, -1]
    if part == 4:
        pattern = [2, -1, 3, 4, -1, -1]
    if b == 0:
        pattern = [2, 3, 4, 5, 6, -1]
    for t, idx in enumerate(pattern):
        if idx < 0:
            continue
        voice = h[-1] if t >= 3 else voicing
        add(primary, b, t, 1.96, voice[idx], energy * [62, 47, 52, 57, 42, 47][t])
    if part != 4 and (k in [0, 2, 4, 6] or part == 5):
        for t, idx in [(0, 3), (0.112, 4), (0.222, 5)]:
            add(
                "harp" if primary == "lute" else "lute",
                b,
                t,
                3.6,
                voicing[idx] + (12 if k in (0, 4) else 0),
                energy * (40 if idx == 5 else 35),
            )
    if k in (1, 5) and part in (0, 1, 3, 5, 6):
        for j, idx in enumerate([5, 4, 3]):
            add("harp", b, 3 + j, 1.35, voicing[idx] + 12, 43 - j * 3)
    if b in (4, 12, 28, 44, 52):
        add("bell", b, 0, 3.55, 86 if b not in (28, 52) else 83, 23)
    if b in (3, 19, 43):
        add("roll", b, 1.8, 4.3, 46, 29)
    # Light frame drum, almost absent in the middle eight.
    if part in (0, 1, 2, 3, 5, 6) and b < 59:
        strength = energy * (1 if part in (1, 3, 5) else 0.83)
        add("tabor", b, 0.01, 1.4, 39, 53 * strength)
        if k != 7:
            add("rim", b, 3.015, 1, 45, 36 * strength)
            if k % 2 == 0:
                add("tamb", b, 3.015, 0.8, 54, 23 * strength)
        if part in (1, 3, 5) or k in (2, 5):
            for t, v in ((2, 21), (3, 14), (5, 19)):
                add("shaker", b, t + 0.014, 1, 70, v * strength)
        if k in (3, 7) and part in (1, 2, 3, 5):
            add("tabor", b, 4, 0.6, 43, 26)
            add("tabor", b, 5, 0.7, 41, 32)
# The overlap repeats the opening phrase of the dance, never the fanfare.
events.sort(key=lambda e: e[1])
if __name__ == "__main__":
    extended = events + [(i, t + 336, d, m, v, p) for i, t, d, m, v, p in events if 24 <= t < 48]
    export_midi.write("Pennants.mid", extended, bars=64)
    print(len(events))
