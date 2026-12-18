"""A drowned shell temple with a tidewheel and living reefs."""

from math import cos, hypot, pi, sin, tau

from sculpt import (
    arc,
    band,
    beam,
    box,
    choice,
    circ,
    cyl,
    feather,
    lathe,
    layer,
    line,
    mix,
    pearl,
    place,
    point,
    poly,
    rand,
    ridges,
    rock,
    spire,
    star,
    strip,
    terrain,
    wheel,
)

shore = "f8e6bf"
marble = "e4ecdc"
teal = "339daa"
lagoon = "114268"
deep = "16305d"
gilt = "ffb355"
vivid = "ff5b66"


def manta():
    # The wings arch in span and fold down at the tip.
    for j in [-1, 1]:
        span = [
            (0, -1.5, 2.18, 0.53),
            (0.52, -1.48, 1.5, 0.39),
            (1.04, -1.02, 0.93, 0.23),
            (2.14, -0.48, 0.68, 0.4),
            (3.27, 0.04, 0.55, 0.89),
            (4.36, 0.46, 0.33, 1.18),
            (5, 0.99, 0.05, 1.1),
        ]
        prev = None
        keel = None
        for i, (x, start, chord, h) in enumerate(span):
            pts = [
                (
                    x * j,
                    start + (chord + 1.22 * min(1, (5.1 - x) * 0.51)) * k / 7,
                    h + 0.11 * chord * sin(k * pi / 7),
                )
                for k in range(8)
            ]
            a = [
                point(p, deep if k in (0, 7) else mix(lagoon, teal, k / 10))
                for k, p in enumerate(pts)
            ]
            b = [
                point((u, v, w - chord * 0.33 * sin(k * pi / 7)), marble)
                for k, (u, v, w) in enumerate(pts)
            ]
            if prev:
                strip(prev, a, False, j == 1)
                strip(keel, b, False, j != 1)
            prev = a
            keel = b
            if i in [1, 2, 3, 4]:
                for p in pts[1:-1:2]:
                    rock(p, (0.055, 0.098, 0.062), marble, 4, 0)
        line(
            [(j * 0.52, -1.13, 0.42), (j * 0.68, -1.84, 0.39), (j * 0.59, -2.16, 0.52)],
            0.15,
            lagoon,
        )
        rock((j * 0.61, -1.17, 0.54), (0.099, 0.11, 0.105), gilt, 6)
        beam((0, 1, 0.27), (0.47 * j, 1.55, 1.06), 0.28, deep, 5, 0.01)
    line(
        [(0, 1, 0.35), (0, 2.47, 0.05), (0.34, 3, -0.21), (1.29, 4, -0.53), (1.61, 5.24, -1.12)],
        0.068,
        deep,
        5,
    )


def fish():
    for j in range(15):
        x = rand(-4, 4)
        y = rand(-1.2, 1.2)
        z = rand(-1.38, 1.38)
        with place((x, y, z), -0.29, rand(0.46, 0.92)):
            c = choice(["ffd652", "ffb13b", "ff9156"])
            beam((-0.54, 0, 0), (0, 0, 0.02), 0.04, marble, 6, 0.38, c)
            beam((0, 0, 0.02), (0.57, 0, -0.04), 0.38, c, 6, 0.06, c)
            poly([(-0.44, 0, 0), (-0.84, 0, 0.31), (-0.73, 0, -0.29)], c)
            rock((0.27, -0.17, 0.082), (0.08, 0.09, 0.08), deep, 4, 0)


def column(x, y, h):
    with place((x, y, 0)):
        box((0, 0, 0.56), (2.78, 2.78, 1.25), lagoon)
        lathe(
            (0, 0, 1),
            [
                (0, 1.37, marble),
                (0.35, 1.17, gilt),
                (0.43, 1.24, gilt),
                (0.97, 0.86, marble),
                (h, 0.68, marble),
            ],
            12,
        )
        for j in range(9):
            a = tau * j / 9
            beam(
                circ((0, 0, 2.1), 0.83, a),
                circ((0, 0, h + 0.86), 0.68, a),
                0.086,
                "84b8bc",
                4,
                0.069,
            )
        for u in [2.24, h + 0.3]:
            cyl((0, 0, u), 0.98, 0.25, gilt, 12, 0.96)
        lathe(
            (0, 0, h + 0.93),
            [(0, 0.83, marble), (0.6, 1.26, marble), (0.81, 1.34, gilt), (1.09, 1.28, marble)],
            12,
        )


def conch():
    # Tiered, ridged scallop over the gateway.
    for j in range(13):
        a = pi * 0.014 + j * 0.248
        p = (0, 0, 8.22)
        q = wheel(p, 6.86 + 3.36 * sin(a), a, 1.6)
        beam(p, q, 0.17, marble, 10, 1.17, mix("ff977d", shore, 0.54))
        beam(p, wheel(q, 0.43, a, -0.85), 0.096, gilt, 5, 0.127)
        rock(q, (1.18, 1.04, 1.32), marble, 9, jitter=0.06)
    arc((0, -0.66, 8.35), 5.25, 0.49, lagoon, 0, pi, 28, True, 9)
    arc((0, -0.72, 8.35), 4.76, 0.21, gilt, 0, pi, 28, True, 8)
    for i in range(7):
        a = i * pi / 6
        rock(wheel((0, -1, 8.35), 5.16, a), (0.57, 0.51, 0.65), vivid, 7)
    with layer("Heartpearl", glow="78ffec"):
        rock((0, -0.84, 9.93), (1.81, 1.48, 1.74), pearl, 18, jitter=0.014)
    for j in range(9):
        x = -4 + j
        feather((0, -1.84, 7.67), (x, -2.81, 8.81 + abs(x) * 0.43), 0.74, "41bdaf", gilt)


def palace():
    for j in range(12):
        box((0, 15 + 0.76 * j, 0.32 * j), (9 - j * 0.26, 2, 0.58), marble)
        box((0, 14.17 + 0.76 * j, 0.32 * j + 0.28), (8.98 - j * 0.26, 0.28, 0.11), gilt)
    for i in range(-3, 4):
        x = i * 5
        if i == 0:
            continue
        y = 23 + abs(i) * 0.37
        h = 6 if abs(i) == 1 else 8 - abs(i)
        column(x, y, h)
        if abs(i) < 3:
            s = 1 if i > 0 else -1
            with place((x + 2.5 * s, y + 0.23, h - 0.15), s * 0.074):
                arc((0, 0, 0), 2.5, 0.48, marble, 0, pi, 22, True, 8)
                arc((0, -0.32, 0), 2.83, 0.18, gilt, 0, pi, 22, True, 6)
        if abs(i) >= 2:
            lathe(
                (x, y, h + 2),
                [(0, 1.29, teal), (0.86, 1.03, teal), (1.81, 0.23, lagoon), (2.41, 0.07, gilt)],
                10,
            )
    with place((0, 23.1, 0)):
        conch()
    for j in [-1, 1]:
        for i in range(4):
            x = j * (9 + 3 * i)
            y = 13 - i * 6
            column(x, y, [8, 4, 2, 5][i] if j < 0 else [5, 3, 6, 2][i])
        for i in range(5):
            x = j * (8 + i * 5)
            y = rand(29, 39)
            h = rand(6, 11)
            lathe(
                (x, y, 0),
                [
                    (0, 4, teal),
                    (h, 3, marble),
                    (h + 0.21, 3.4, gilt),
                    (h + 0.41, 3, teal),
                    (h + 2.92, 2.12, teal),
                    (h + 4, 0.41, lagoon),
                ],
                12,
            )
            spire((x, y, h + 3.81), 0.36, 3, gilt, pearl)
            for k in range(5):
                a = pi + pi * k / 4
                beam(circ((x, y, h - 4), 2.91, a), circ((x, y, h - 0.81), 2.91, a), 0.6, lagoon)


def fan(h, c):
    def branch(p, a, s, n):
        x, y, z = p
        q = (x + s * sin(a), y + rand(-0.14, 0.14), z + s * cos(a))
        beam(p, q, 0.12 * s, c, 5, 0.083 * s, mix(c, pearl, 0.18))
        if n:
            for j in [-1, 1]:
                branch(q, a * 0.64 + j * rand(0.27, 0.89), s * 0.74, n - 1)

    for a in [-0.89, 0, 0.89]:
        branch((0, 0, 0), a, h * 0.36, 3)


def reef(x, y, scale):
    with place((x, y, 0.11), rand(-0.55, 0.55), scale):
        for j in range(5):
            p = (rand(-1.8, 1.8), rand(-1.2, 1.2), 0.24)
            rock(p, (1.47, 1.56, 1.16), choice([lagoon, "2c6f85", "6981ad"]), 7)
        with place((-1, 0, 0.67)):
            fan(rand(2.38, 3.82), choice([vivid, "fa445f", "f58a56"]))
        for i in range(6):
            p = (1 + rand(-0.6, 0.63), rand(-0.68, 0.6), 0.78)
            h = rand(0.48, 2.03)
            r = rand(0.22, 0.42)
            lathe(
                p,
                [
                    (0, r * 0.68, "773f94"),
                    (h - 0.12, r, "eb709a"),
                    (h, r, pearl),
                    (h, r * 0.74, pearl),
                    (h - 0.15, r * 0.69, "722862"),
                ],
                7,
            )
        for j in range(9):
            a = j * 2.39
            p = circ((1.57, 0, 0.31), 1.09, a)
            feather(
                p,
                circ(p, 1.83, a, rand(1, 2.85)),
                0.38,
                choice(["089d8b", "52caac", "439982"]),
                pearl,
            )
        for j in range(5):
            p = circ((0, -1, 0.74), 0.64, j * 1.46, j * 0.17)
            cyl(p, rand(0.41, 0.99), 0.13, "f62c63", 9, top="ff9156")


def compose():
    terrain(
        lambda x, y: 0.28 * sin(x * 0.35 + y * 0.31) + 0.11 * cos(y * 1.6),
        lambda x, y, z: mix("2c809f", "d5f4ce", max(0, 0.93 - hypot(x, y) * 0.027)),
        44,
    )
    with layer("Haze"):
        ridges(["0e3d61", "267c93", "95e5dd"], 48, 49, 16)
        for j in range(54):
            x = rand(22, 42) * choice([-1, 1])
            y = rand(-27, 27)
            rock(
                (x, y, 1),
                (rand(3, 6), rand(3, 6), rand(3, 12)),
                choice(["31788a", "227991", "375782"]),
                7,
            )
    with layer("Temple"):
        palace()
    with layer("Tidewheel"):
        z = 0.57
        cyl((0, 1, -0.41), 8.42, 1, teal, 28)
        for i in range(24):
            a = i * tau / 24
            band((0, 1, 0.61), 7.79, 0.92, marble, a + 0.023, a + 0.24, 4)
            band((0, 1, 0.61), 6.73, 0.31, gilt, a + 0.01, a + 0.25, 4)
            band((0, 1, 0.64), 4.76, 0.11, marble, a + 0.01, a + 0.25, 4)
            if i % 2 == 0:
                star(circ((0, 1, 0.69), 5.49, a), 0.71, 0.32, gilt, 5, a)
        star((0, 1, 0.66), 5.33, 2.49, lagoon, 8)
        star((0, 1, 0.69), 4.86, 2.32, gilt, 8)
        star((0, 1, 0.72), 3.42, 1.71, vivid, 8)
        arc((0, 1, 0.75), 1.51, 0.13, marble)
        rock((0, 1, 0.88), (1.35, 1.35, 0.77), marble, 10)
    with layer("Living reef"):
        for j in [-1, 1]:
            for k in range(10):
                reef(j * rand(17, 26), k * 5 - 23, rand(1, 2.28))
        for x, y, r in [
            (11, 9, 1.23),
            (-9, 11, 1.64),
            (-5, 18, 0.82),
            (7, 18, 1.31),
            (-12, -7, 1.03),
            (-4, -14, 1.15),
            (10, -8, 0.83),
            (13, -17, 1.29),
            (1, -22, 1.22),
            (-8, 2, 0.72),
        ]:
            reef(x, y, r)
    with layer("Sand ripples"):
        for i in range(150):
            x = rand(-15, 15)
            y = rand(-21, 15)
            if hypot(x, y - 1) < 8.9:
                continue
            for j in range(3):
                a = []
                b = []
                for k in range(6):
                    u = x + k * 0.47
                    v = y + j * 0.49 + 0.18 * sin(u * 1.52 + y * 0.5)
                    z = 0.28 * sin(u * 0.35 + v * 0.31) + 0.11 * cos(v * 1.6) + 0.09
                    a.append(point((u, v, z), "97dace"))
                    b.append(point((u, v + 0.16 * sin(k * pi / 5), z + 0.01), "ccffdc"))
                strip(a, b, False)
    with layer("Current"):
        for i in range(305):
            x = rand(-27, 27)
            y = rand(-26, 19)
            if hypot(x, y - 1) < 8.2:
                continue
            r = rand(0.16, 1.22)
            rock(
                (x, y, 0.084),
                (r * 1.21, r * 0.83, r * 0.65),
                choice(["87d4ce", "428f9a", pearl]),
                6,
                0,
            )
            if i % 3 == 0:
                star((x + 0.64, y + 0.68, 0.31), 0.74, 0.29, vivid, 5, x)
    for j, p in enumerate([(-11, 5, 9.49), (8, -3, 7), (-3, -14, 5)]):
        with layer(f"Drifter_Manta{j}", p), place(p, [0.56, -0.83, 1.14][j], [1.2, 0.87, 0.55][j]):
            manta()
    for j, p in enumerate([(-6, -6, 5), (14, 15, 8), (-21, -12, 5), (15, -11, 4)]):
        with layer(f"Drifter_School{j}", p), place(p):
            fish()
    with layer("Drifter_Bubbles", glow="79bbcf"):
        for p in [(-6, 13, 2), (11, 4, 3), (-14, -2, 1), (6, -12, 1), (-21, -16, 5), (21, 20, 3)]:
            for j in range(14):
                q = circ(p, rand(0.15, 1.81), rand(0, tau), rand(0, 8))
                r = rand(0.052, 0.22)
                arc(q, r, 0.028, marble, 0, 5.59, 9, True, 3)
