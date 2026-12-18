"""The broken crown of a blue glacier, with a river of fire under the ice."""

from math import cos, pi, sin, tau

from sculpt import (
    arc,
    beam,
    carpet,
    choice,
    circ,
    cyl,
    glint,
    ink,
    lathe,
    layer,
    line,
    mix,
    place,
    point,
    rand,
    ridges,
    rock,
    spire,
    strip,
    tint,
)

dark = "202345"
charcoal = "413759"
slate = "3c517b"
permafrost = "4b9ebb"
ice = "8fe1f5"
snow = "edffff"
lava = "ff3716"
ember = "ff9911"


def path(y):
    return -3 + 5.25 * sin(0.22 * (y - 3)) + 1.88 * sin(0.49 * (y - 3))


def fissure(y):
    return 3.7 + 1.23 * cos(y * 0.47) + 0.99 * sin(y * 0.78)


def wall():
    """Folded strata, ring by ring. Incandescent facets are reserved for the active flues."""
    count = 66
    with place((-3, 27.3, 0)):
        rows = [
            (-2, 24, "213153"),
            (2, 21, "403755"),
            (3.4, 17.6, "503c52"),
            (4.24, 17.2, "655671"),
            (4.7, 15.62, ink),
            (7.5, 13.33, "4b577d"),
            (8, 12.92, "8bb8d8"),
            (8.42, 12.35, dark),
            (11.9, 10, "53638c"),
            (13, 9.4, "568cb4"),
            (16.2, 8, ice),
            (17.3, 7.37, snow),
            (17.2, 6, snow),
            (16.51, 5.78, "cd6052"),
            (15.52, 5.32, "ef3c21"),
        ]
        ridges = [rand(0.88, 1.11) for _ in range(count)]
        old = None
        for k, (h, r, c) in enumerate(rows):
            new = []
            for i, t in enumerate(ridges):
                a = tau * i / count - pi / 2
                flue = min(abs(i - j) for j in (0, 9, 26, 37, 56, 66))
                f = 1 + (0.17 * sin(a * 5) + t - 1) * 0.76
                rr = r * f + rand(-0.31, 0.31)
                hh = h + 0.6 * sin(a * 4 + 2) + rand(-0.41, 0.41) + 6 * (t - 1)
                if flue <= 1:
                    hh -= 1.2
                    rr += 0.32
                cc = tint(c, rand(0.72, 1.13))
                if k >= 5 and flue <= 1:
                    cc = ember if flue == 0 else "af3435"
                if k >= 8 and flue == 2:
                    cc = "432a44"
                if k >= 5 and k < 11 and t > 1.05 and flue > 2:
                    cc = mix(cc, snow, 0.54)
                new.append(point((rr * cos(a), rr * sin(a), hh), cc))
            if old:
                strip(old, new)
            old = new
        with layer("Lake of fire", glow="ed4317"):
            cyl((0, 0, 10), 4.7, 5.55, "a62826", 29, 6.31, top=ember)
            for i in range(6):
                arc(
                    (0, 0, 15.61 + i * 0.018),
                    1.28 + i * 0.76,
                    0.12,
                    choice([lava, "ffe652"]),
                    rand(0, 1),
                    rand(4, 6),
                    24,
                )
            for a in [0, 0.82, -0.99, 2.97]:
                sn, cs = sin(a), cos(a)
                rx, ry = sn * 19, -cs * 19
                if a == 0:
                    rx, ry = 0, -22
                for j in range(8):
                    offset = rand(0.2, 1.98)
                    dx = cos(tau * j / 8) * offset
                    dy = sin(tau * j / 8) * offset
                    rock(
                        (rx + dx, ry + dy, 1.55 if a != 0 else 1.71),
                        (rand(0.83, 1.2), rand(0.64, 1.1), rand(0.34, 1.1)),
                        choice([ember, lava]),
                        6,
                        0,
                    )
                beam((rx, ry, 1.38), (rx * 0.98, ry * 0.98, 2.17), 1.12, lava, 8, 0.26)
                for j in range(5):
                    dx = rand(-1.5, 1.5)
                    points = [
                        (rx, ry, 1.98),
                        (rx + dx * 0.76, ry - 0.65, 2.32 + rand(0.12, 0.48)),
                        (rx + dx, ry - 1.15, 1.92 + rand(-0.74, 0.08)),
                    ]
                    line(points, 0.086, ember, 4)
                for d in [-0.63, 0.0, 0.54]:
                    coords = []
                    for i, (h, r) in enumerate(
                        [
                            (15.52, 5.12),
                            (16.94, 7.5),
                            (14.44, 8.6),
                            (11.77, 10.7),
                            (9.18, 12.22),
                            (8.22, 13.01),
                            (6.22, 14.64),
                            (4.73, 17.2),
                            (4.15, 18),
                            (2.13, 20.42),
                            (1.4, 21.33),
                            (0.18, 22.57),
                        ]
                    ):
                        ang = a + sin(i * 0.9) * 0.036
                        offset = 1 + 0.112 * sin((a - pi / 2) * 5)
                        x = sin(ang) * r * offset + d + 0.15 * sin(i)
                        y = -cos(ang) * r * offset + d * sin(ang)
                        if h < 4:
                            y += (ry - y) * (1 - h / 4)
                        coords.append((x, y, h + 0.13))
                    line(coords, 0.47 if not d else 0.35, "ffda34" if not d else lava, 7)
            for j in range(22):
                a = rand(0, tau)
                p = circ((0, 0, 15.55), rand(0.5, 3.86), a)
                d = rand(0.18, 1.4)
                line(
                    [p, circ(p, 0.42, a, d), circ(p, 0.76, a, d * 1.12), circ(p, 1.1, a, d * 0.62)],
                    0.076,
                    "ffec72",
                    4,
                )
        # The rim slopes towards the viewer to expose a molten lake.
        for i in range(25):
            a = i * tau / 25
            if sin(a) < -0.37:
                continue
            r = rand(0.81, 2.4)
            spire(
                circ((0, 0, 12.5), 7.38, a),
                r,
                rand(4.2, 8.6),
                permafrost,
                snow,
                6,
                (cos(a) * 2, sin(a) * 2),
            )
        for i in range(175):
            a = rand(0, tau)
            if min(abs(a - u) for u in (4.71, 5.53, 3.72)) < 0.18:
                continue
            p = circ((0, 0, 0), 1, a)
            r, h = choice([(17, 4.16), (14.21, 6.81), (12.76, 8), (9.89, 11.9), (8.58, 14)])
            q = r * (1 + 0.13 * sin(a * 5))
            rock(
                (p[0] * q, p[1] * q, h - 0.7),
                (rand(0.4, 1.7), rand(0.4, 1.4), rand(0.5, 1.4)),
                choice([slate, ice, snow]) if h > 7 else charcoal,
                5,
                0,
            )
        for i in range(92):
            a = rand(0, tau)
            if min(abs(a - u) for u in (4.71, 5.53, 3.72)) < 0.18:
                continue
            p = circ((0, 0, -1.4), rand(16.7, 20.2), a)
            r = rand(0.71, 2.12)
            h = rand(3, 6)
            cyl(p, r, h, ink, 6, r * 0.85, top=slate)
            cyl((p[0], p[1], p[2] + h - 0.15), r * 0.86, 0.34, ice, 6, r * 0.76, top=snow)
    with layer("Drifter_Ash", glow="f65022"):
        for i in range(90):
            glint((rand(-9, 2), rand(17, 29), rand(16, 24)), rand(0.06, 0.27), ember)


def flow():
    with layer("Lava channel", glow="b22d0d"):
        steps = (-1, -0.78, -0.61, -0.22, 0, 0.27, 0.68, 0.89, 1)
        colors = (
            "a3212a",
            "d82516",
            "ff6217",
            "ffb311",
            "ffe25c",
            "ffb21d",
            "ef4318",
            "c4241a",
            "8a222d",
        )
        last = None
        for t in range(109):
            y = 10 - 0.6 * t
            row = [
                point(
                    (path(y) + k * fissure(y), y, -0.82 + 0.62 * abs(k)),
                    tint(colors[i], rand(0.73, 1.12)),
                )
                for i, k in enumerate(steps)
            ]
            if last:
                strip(last, row, False, True)
            last = row
    with layer("Pumice"):
        for i in range(88):
            y = rand(-36, 4)
            x = path(y) + rand(-0.86, 0.86) * fissure(y)
            r = rand(0.14, 0.98)
            cyl((x, y, -1.63), r, rand(1.2, 1.67), dark, 6, r * 0.75, a=rand(0, tau), top="833334")
        for i in range(45):
            y = rand(-34, 5)
            u = choice([-1, 1])
            x = path(y) + u * (fissure(y) - 0.52)
            line(
                [
                    (x, y, 0.01),
                    (x + rand(-2, 1), y + 0.55, 0.01),
                    (x + rand(-1, 1), y + 1.05, 0.01),
                ],
                0.055,
                "ffb632",
                4,
            )
    with layer("Drifter_Embers", glow="ff8028"):
        for i in range(112):
            y = rand(-26, 5)
            x = path(y) + rand(-1, 1) * fissure(y)
            glint((x, y, rand(0.03, 2.64)), rand(0.078, 0.26), "fff78d")


def glacier():
    # Ice shelves follow both banks of the curved lava stream.
    for side in (-1, 1):
        old = None
        for j in range(88):
            y = 29 - j * 1.15
            shelf = path(y) + side * fissure(y)
            levels = [
                (-1.2, -1.3, "331639"),
                (-1.2, -0.36, "742b42"),
                (-0.86, 0.36, "462442"),
                (-0.71, 0.64, "803e45"),
                (-0.54, 1.19, "477897"),
                (-0.52, 1.36, ice),
                (0.3, 1.59, snow),
                (2, 1.4, "9bcfe5"),
                (4, 1.26, "59b0d9"),
                (7, 1.21, "71bede"),
                (10, 1.23, "90d5ec"),
                (15, 1.24, "89ccea"),
                (19, 1.32, "9bd5ef"),
                (22, 1.86, snow),
                (26, 3.02, "cff4ff"),
                (36, 3.4, "93d5f3"),
                (95, 3, "88bed6"),
            ]
            row = []
            for i, (w, h, c) in enumerate(levels):
                amp = 0.18 if i < 8 else 0.08
                row.append(
                    point(
                        (shelf + side * (w + rand(-0.12, 0.12)), y, h + rand(-amp, amp)),
                        tint(c, rand(0.8, 1.12)),
                    )
                )
            if old:
                strip(old, row, False, side > 0)
            old = row
    # Bright fissures through the surface, breaking up the ice into irregular plates.
    for i in range(158):
        y = rand(-36, 13)
        x = rand(-32, 32)
        if abs(x - path(y)) < fissure(y) + 2 or abs(x) > 24:
            continue
        a = rand(0, tau)
        stroke = []
        for j in range(5):
            if abs(x - path(y)) < fissure(y) + 1.01:
                break
            stroke.append((x, y, 1.38 + rand(-0.09, 0.12)))
            x += cos(a) * rand(0.4, 1.74)
            y += sin(a) * rand(0.4, 1.75)
            a += rand(-0.64, 0.64)
        if len(stroke) > 1:
            line(stroke, rand(0.021, 0.059), choice([snow, "3997b4", "cbf9ff"]), 3)


def crystals(x, y, z, h):
    for j in range(8):
        a = tau * j / 8
        length = h * (1 if j == 0 else rand(0.3, 0.78))
        w = length * rand(0.11, 0.235)
        p = circ((x, y, z), rand(0, h * 0.18), a)
        tilt = (cos(a) * length * 0.41, sin(a) * length * 0.4)
        lathe(
            p,
            [
                (0, w, "174c8e"),
                (0.18 * length, w, "3188bb", (0.18 * tilt[0], 0.18 * tilt[1])),
                (0.73 * length, w * 0.86, "51c5e8", (0.7 * tilt[0], 0.7 * tilt[1])),
                (length, 0.02, snow, tilt),
            ],
            5,
            a,
        )
        if length > 4:
            line(
                [
                    (p[0] + w, p[1], p[2]),
                    (p[0] + w * 0.85 + tilt[0] * 0.71, p[1] + 0.7 * tilt[1], p[2] + length * 0.73),
                    (p[0] + tilt[0], p[1] + tilt[1], p[2] + length),
                ],
                0.034,
                "dbfcff",
                3,
            )


def fir(x, y, z, s):
    with place((x, y, z), rand(0, tau), s):
        cyl((0, 0, 0), 0.25, 3, ink, 5)
        for k in range(3):
            r = 1.34 - 0.27 * k
            lathe(
                (0, 0, 1 + k * 1.11),
                [(0, r, ink), (0.38, r * 0.97, "446383"), (0.48, r, "bdebf1"), (2.5, 0.047, snow)],
                7,
                twist=0.13,
            )


def compose():
    carpet((0, 0, -2), 158, "3b4a6c")
    with layer("Ice shelf"):
        glacier()
    flow()
    with layer("Obsidian crown"):
        wall()
    with layer("Icefalls"):
        ridges(["3c6a9b", "82badd", "eefbff"], 38, 49, 18)
        for side in (-1, 1):
            for i in range(14):
                x = side * rand(22, 39)
                y = i * 4 - 20
                h = rand(5, 18) * min(1, 0.42 + 0.02 * (y + 20))
                lathe(
                    (x, y, -0.5),
                    [
                        (0, 8, slate),
                        (0.32 * h, 5.8, "326899"),
                        (0.68 * h, 3.6, "7cb3d8"),
                        (0.76 * h, 3.2, snow),
                        (h, 0.26, "c6ecfa", (side * 1.85, 0)),
                    ],
                    7,
                    rand(0, 2),
                    twist=0.08,
                )
    with layer("Frostwood"):
        for i in range(110):
            x = rand(11, 34) * choice([-1, 1])
            y = rand(-26, 23)
            if abs(x - path(y)) < fissure(y) + 3:
                continue
            fir(x, y, 0.9 if abs(x) < 22 else 1.6, rand(0.4, 1.16))
    with layer("Azurite"):
        for x, y, h in [
            (-25, 18, 13),
            (-20, 3, 8),
            (20, 9, 8),
            (-11, -6, 4),
            (20, -6, 5),
            (13, -7, 3),
            (-16, -15, 5),
            (5, -15, 3.4),
            (21, -22, 5),
            (-5, -1, 2.8),
            (-23, -5, 6),
            (26, 6, 15),
            (28, -12, 9),
        ]:
            crystals(x, y, 1, h)
    with layer("Shattered floes"):
        for x, y in [(2, -3), (12, -18), (-12, -13), (13, 2), (20, -17), (-13, 0)]:
            for j in range(8):
                a = j * tau / 8 + rand(-0.21, 0.21)
                chain = [(x, y, 1.42)]
                for k in range(1, 6):
                    u = x + k * 1.13 * cos(a) + rand(-0.34, 0.34)
                    v = y + k * 1.13 * sin(a) + rand(-0.34, 0.34)
                    if abs(u - path(v)) <= fissure(v) + 0.24:
                        break
                    chain.append((u, v, 1.4))
                for p, q in zip(chain, chain[1:]):
                    beam(p, q, 0.051, choice(["2587b9", "fcffff"]), 3, 0.027)
    with layer("Causeway"):
        for y in [-13.5, -2.5]:
            for j in range(11):
                x = path(y) + (j - 5) * 1.26
                h = 3.27 + 0.51 * sin(pi * j / 10)
                p = (x, y + 0.53 * sin(j * 1.67), -1.48)
                cyl(p, 0.84, h, ink, 6, 0.72, pi / 6, top="80628a")
                cyl((p[0], p[1], h - 1.5), 0.74, 0.13, "acb8cc", 6, 0.71, pi / 6, top="f2dbbf")
    with layer("Snow drift"):
        for i in range(202):
            x = rand(-27, 28)
            y = rand(-28, 18)
            if abs(x - path(y)) < fissure(y) + 1:
                continue
            r = rand(0.12, 0.86)
            rock((x, y, 1.29), (r * 1.26, r, r * 0.74), snow, 6, 0, low="7391b5")
