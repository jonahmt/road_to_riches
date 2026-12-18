"""Ticker Tape • 96 BPM. Each bar is divided into sixteen slots."""

from random import Random

BPM = 96
BARS = 8
rng = Random(14222)
events = []


def add(inst, at, length, midi, vel, pan=0.0):
    # The sixteenths sit just behind the beat. Keep the downbeats firm.
    delay = 0.063 if int(at) % 2 else 0
    if inst in ("ep", "mallet", "solo"):
        delay += 0.049
    if inst in ("rim", "shaker", "conga", "tumba"):
        delay += 0.04
    if at:
        delay += rng.uniform(-0.023, 0.022)
    events.append((inst, (at + delay) / 4, length / 4, midi, vel, pan))


# The first four bars answer F major with A minor. A borrowed minor iv
# colours the second phrase before the turnaround.
changes = [
    ((57, 60, 64, 67),),  # Fmaj9
    ((56, 59, 62, 65),),  # E7 flat 9
    ((55, 59, 60, 64),),  # Am9
    ((58, 62, 63, 67), (57, 62, 63, 67)),  # Cm9 / F13
    ((57, 60, 62, 65),),  # Bbmaj9
    ((55, 60, 61, 65),),  # Bbm6/9
    ((55, 59, 60, 64), (54, 59, 60, 64)),  # Am9 / D13
    ((53, 57, 58, 62), (52, 57, 58, 62)),  # Gm9 / C13
]
# Soft right-hand offbeats against an independent bass.
for b, chords in enumerate(changes):
    pattern = [(0, 4.3, 57), (6, 1.45, 48), (9, 3.5, 53), (14, 1.3, 44)]
    if b in (1, 5):
        pattern = [(0, 2.4, 51), (3, 2.2, 45), (7, 4.6, 53), (12, 1.6, 48)]
    if len(chords) == 2:
        pattern = [(0, 2.4, 56), (3, 3.6, 47), (8, 2.4, 55), (11, 3, 46)]
    if b == 7:
        pattern = [(0, 4.3, 55), (6, 1.5, 45), (8, 4, 57), (14, 1.3, 46)]
    for t, d, v in pattern:
        notes = chords[-1 if t >= 8 else 0]
        for i, m in enumerate(notes):
            add(
                "ep",
                b * 16 + t + i * 0.032,
                d - i * 0.022,
                m,
                v + rng.randint(-3, 3),
                -0.43 + 0.18 * i,
            )
bass = [
    [(0, 29, 5), (6, 36, 1.4), (8, 41, 2.0), (11, 36, 2.2), (14, 40, 1.4)],
    [(0, 28, 4.2), (5, 35, 1.4), (7, 40, 4.0), (12, 35, 1.5), (15, 32, 0.8)],
    [(0, 33, 4.6), (6, 40, 1.4), (8, 45, 2.4), (11, 40, 1.6), (14, 35, 1.25)],
    [(0, 36, 3.7), (6, 43, 1.3), (8, 29, 4.2), (13, 41, 1.3), (15, 33, 0.8)],
    [(0, 34, 4.9), (6, 41, 1.3), (8, 46, 2.3), (11, 41, 2.1), (14, 38, 1.6)],
    [(0, 34, 3.5), (5, 41, 1.3), (7, 46, 3.2), (12, 41, 1.3), (14, 34, 1.3)],
    [(0, 33, 4.3), (6, 40, 1.5), (8, 38, 3.8), (13, 36, 1.2), (15, 30, 0.8)],
    [(0, 31, 4.5), (6, 38, 1.4), (8, 36, 2.8), (12, 31, 1.3), (14, 36, 1.38)],
]
for b, bar in enumerate(bass):
    for t, m, d in bar:
        add("bass", 16 * b + t, d, m, 89 if t == 0 else 83 if t in (7, 8) else 65 if d > 1 else 48)
# A short marimba hook. Let the electric piano finish each answer.
theme = [
    [(0, 72, 2.5), (3, 76, 2), (6, 79, 3.3), (10, 76, 1.4), (12, 69, 2.2)],
    [(2, 71, 1.3), (4, 74, 2), (7, 68, 3.3)],
    [(0, 71, 2.6), (3, 72, 2.3), (6, 76, 3.5), (10, 72, 1.5), (12, 67, 2)],
    [(2, 70, 1.4), (4, 74, 1.6), (7, 75, 1.8), (10, 72, 2.1)],
    [(0, 72, 2.4), (3, 77, 2.2), (6, 81, 3.4), (10, 77, 1.5), (12, 74, 2.1)],
    [(2, 72, 1.3), (4, 73, 2.2), (7, 67, 3.2)],
    [(0, 71, 1.6), (2, 72, 1.8), (5, 76, 1.6), (8, 78, 3.1), (12, 76, 1.4), (14, 72, 1.4)],
    [(0, 70, 2.4), (3, 69, 1.7), (6, 67, 2), (8, 64, 3.4)],
]
for b, bar in enumerate(theme):
    for t, m, d in bar:
        add(
            "mallet",
            16 * b + t,
            d * 1.07,
            m,
            79 if t in (6, 7, 8) else 74 if t == 0 else 66 + rng.randint(-3, 3),
            0.05,
        )
for b, answer in [
    (1, [(10, 64), (12, 68), (14, 71), (15, 74)]),
    (3, [(12, 69), (14, 67)]),
    (5, [(11, 65), (12, 67), (14, 72), (15, 73)]),
    (7, [(11, 67), (12, 69), (14, 70)]),
]:
    for t, m in answer:
        add("solo", b * 16 + t, 1.45 if t < 14 else 0.87, m, 62 + rng.randint(-4, 3), -0.17)
# Cross-stick and hand drums trace a two-bar pattern around the downbeats.
for b in range(BARS):

    def hit(inst, t, v, pan=0.0):
        add(inst, 16 * b + t, 0.6, 0, v, pan)

    for t, v in (
        [(0, 88), (6, 62), (8, 73), (11, 58)]
        if b % 2 == 0
        else [(0, 82), (7, 69), (10, 50), (14, 55)]
    ):
        hit("kick", t, v)
    for t, v in [(3, 53), (9, 44), (12, 61)] if b % 2 == 0 else [(4, 57), (10, 46), (12, 56)]:
        hit("rim", t, v, -0.13)
    if b in (3, 7):
        hit("click", 15, 31, 0.28)
    for t in range(16):
        if t % 4 == 0 and b != 5:
            hit("hat", t, 30, 0.27)
        if t % 4 == 2:
            hit("open" if t == 14 and b in (1, 3, 7) else "hat", t, 39, 0.27)
        if t % 4 != 0:
            hit("shaker", t, [0, 18, 26, 17][t % 4] + rng.randint(-3, 3), -0.34)
    if b % 2:
        hit("conga", 2, 35, 0.23)
        hit("tumba", 6, 40, 0.21)
        hit("conga", 13, 37, 0.23)
        if b in (3, 7):
            hit("tumba", 15, 43, 0.22)
    else:
        hit("tumba", 5, 33, 0.2)
        hit("conga", 10, 42, 0.23)
        hit("conga", 14, 31, 0.23)
events.sort(key=lambda e: e[1])
