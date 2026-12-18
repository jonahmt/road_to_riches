"""Pocket Change. Four bars of swung 4/4 in B flat."""

events = []


def note(inst, at, duration, pitch, v, pan: float = 0):
    events.append((inst, at, duration, pitch, v, pan))


def section(at, d, notes, v):
    for ins, delay, midi, vel, pan in zip(
        ("trombone", "sax", "trumpet"),
        (0, 0.005, 0.009),
        notes,
        (v, v - 3, v - 13),
        (-0.17, 0.11, 0.20),
    ):
        note(ins, at + delay, d, midi, vel, pan)


# B flat sixth, then D minor to a secondary dominant.
section(0.625, 0.225, (53, 62, 67), 85)
section(1.01, 0.19, (55, 60, 65), 66)
section(1.625, 1.44, (50, 58, 65), 82)
section(8.625, 0.225, (53, 62, 69), 86)
section(9.01, 0.19, (50, 57, 65), 67)
section(9.625, 1.46, (50, 59, 65), 81)
# The brass leave space for a short solo and a piano turnaround.
for t, d, p, v in [
    (5.21, 0.10, 62, 44),
    (5.32, 0.27, 63, 62),
    (5.68, 0.22, 67, 67),
    (6.025, 0.33, 60, 62),
    (6.68, 0.49, 57, 57),
]:
    note("sax", t, d, p, v, 0.16)
for t, d, notes, v in [
    (6.04, 0.26, (57, 63, 67), 38),
    (12.14, 0.38, (63, 67, 70), 36),
    (13.255, 0.23, (75, 79), 63),
    (13.62, 0.24, (77, 81), 61),
    (14.03, 0.48, (69, 75), 64),
    (14.68, 0.36, (67, 72), 53),
]:
    for j, p in enumerate(notes):
        note("keys", t + j * 0.009, d, p, v + j * 2, -0.21)
for t, d, p, v in [
    (0, 0.38, 34, 94),
    (0.622, 0.28, 41, 94),
    (1.017, 0.32, 39, 72),
    (1.62, 2.37, 34, 104),
    (4, 1.13, 36, 58),
    (5.625, 0.28, 42, 57),
    (6, 0.80, 41, 65),
    (7.625, 0.28, 45, 60),
    (8, 0.38, 38, 94),
    (8.622, 0.28, 41, 92),
    (9.02, 0.3, 38, 72),
    (9.62, 2.29, 43, 100),
    (12, 1, 36, 58),
    (13.62, 0.32, 43, 55),
    (14, 0.81, 41, 62),
    (15.62, 0.28, 33, 59),
]:
    note("bass", t, d, p, v)
for bar in range(4):

    def drum(ins, t, v, pan: float = 0):
        note(ins, 4 * bar + t, 0.12, 0, v, pan)

    if bar % 2 == 0:
        drum("kick", 0, 94)
        drum("kick", 0.625, 55)
        drum("kick", 1.625, 75)
        drum("hat", 0.008, 33, 0.29)
        drum("ride", 1.636, 34, 0.34)
        drum("brush", 2.53, 24, -0.12)
    else:
        drum("kick", 0, 28)
        drum("kick", 2, 22)
        drum("ride", 0.008, 31, 0.34)
        drum("hat", 1.656, 32, 0.27)
        drum("brush", 3.57, 24, -0.12)
    drum("snare", 1.028, 57 if bar % 2 == 1 else 51, -0.07)
    drum("snare", 3.024, 61 if bar != 3 else 54, -0.07)
    drum("hat", 2.014, 34, 0.29)
    drum("hat", 2.66, 30, 0.29)
    drum("hat", 3.63, 35, 0.29)
events.sort(key=lambda e: e[1])
