"""Chasing the thunder across the windswept meadows of a fallen observatory."""

from math import cos, hypot, pi, sin, tau

from sculpt import (
    V,
    arc,
    band,
    beam,
    box,
    carpet,
    choice,
    circ,
    cyl,
    feather,
    glint,
    gold,
    ink,
    lathe,
    layer,
    line,
    mix,
    pearl,
    place,
    poly,
    rand,
    ridges,
    rock,
    spire,
    star,
    terrain,
    wheel,
)


def ridge(x, y):
    return abs(x - 5 * sin(0.21 * y) - 3 * cos(0.4 * y)) - 3.2 - 0.8 * sin(y * 0.28)


def ground(x, y):
    dist = ridge(x, y)
    z = 1.2 + 0.41 * cos(0.35 * x + 0.12 * y) + 0.5 * sin(y * 0.46 + 0.15 * x) + 0.26 * cos(0.8 * y)
    if hypot(x - 1, y - 3) < 7.4 or hypot(x + 6, y + 12) < 4.5:
        return -0.61
    return (z + max(0, hypot(x, y) - 21) * 0.093) * min(1, max(-1, 0.33 * dist)) - 0.32


def grass(x, y, z):
    c = mix("325694", "3d8092", 0.5 + 0.5 * sin(0.22 * y + 0.18 * x))
    c = mix(c, "829b52", min(1, max(0, 0.75 * z + 0.2)))
    return mix(c, "64799a", min(0.66, max(0, hypot(x, y) - 27) * 0.06))


def mill(x, y, r, index):
    """Masonry towers with folded, ribbed canvas vanes."""
    with place((x, y, ground(x, y) - 1.15), scale=r):
        lathe(
            (0, 0, 0),
            [
                (0, 2.5, ink),
                (2, 2.35, "586580"),
                (3, 2.3, "667891"),
                (3.08, 2.02, "998a85"),
                (9.7, 1.15, "d0bea0"),
                (9.77, 1.4, ink),
                (10.2, 1.4, "314370"),
                (12, 0.2, "3e609a"),
            ],
            12,
        )
        for z, s in [(2.85, 2.38), (6, 1.75), (8.9, 1.39), (10.1, 1.45)]:
            cyl((0, 0, z), s, 0.18, "925134", 14, top=gold)
        for j in range(6):
            a = tau * j / 6
            beam(circ((0, 0, 3), 2, a), circ((0, 0, 9), 1.3, a), 0.12, "62453c", 4)
        for h in (4, 7):
            box((-0.13, -2 + h * 0.091 - 0.19, h), (0.58, 0.24, 0.91), ink)
        spire((0, 0, 11.8), 0.21, 1.6, gold, pearl)
        p = (0, -1.93, 9.25)
        beam((0, 0, 9.25), p, 0.32, ink)
        with layer("Rotor_" + str(index), p):
            with place(p):
                for j in range(4):
                    with place((0, 0, 0), roll=j * pi / 2 + 0.24 * index):
                        beam((0, 0, 0), (0, 0, 6), 0.12, "633c3c", 5, top=gold)
                        poly(
                            [
                                (0, 0.03, 1.25),
                                (-0.68, 0.03, 1.46),
                                (-1.46, 0.02, 5.78),
                                (0, 0.03, 5.8),
                            ],
                            "ffe8b4",
                        )
                        for k in range(1, 6):
                            z = 1.38 + 0.85 * k
                            beam((0, 0, z), (-0.44 - 0.18 * z, 0, z), 0.04, "b68058", 4)
                        poly(
                            [
                                (0, -0.02, 4.7),
                                (-1.25, -0.02, 4.7),
                                (-1.43, -0.02, 5.4),
                                (0, -0.02, 5.4),
                            ],
                            "ab4951",
                        )
                beam((0, 0.2, 0), (0, -0.3, 0), 0.65, ink, 10, 0.5)
                rock((0, -0.35, 0), (0.39, 0.34, 0.39), gold)


def fork(path, r, c):
    """Branching bolt with irregular kinks and a tapered point."""
    pts = [path[0]]
    for a, b in zip(path, path[1:]):
        pts.append(
            tuple((V(a) + V(b)) * 0.5 + V((rand(-0.62, 0.6), rand(-0.32, 0.4), rand(-0.45, 0.4))))
        )
        pts.append(b)
    for i, (a, b) in enumerate(zip(pts, pts[1:])):
        k = 1 - i / len(pts)
        beam(a, b, r * (0.48 + k), c, 4, r * (0.34 + k))


def pylon(x, y, t, id):
    with place((x, y, 0), scale=t):
        # Stone base and buttresses clad in brass and dark glazed ceramic
        lathe(
            (0, 0, 0),
            [
                (-1, 4, ink),
                (4, 3.6, "637090"),
                (4.15, 3.75, "c19065"),
                (4.4, 3.66, ink),
                (4.5, 2.4, "64628b"),
                (9.8, 1.35, "2c4374"),
                (10.1, 2.12, gold),
                (10.48, 1.85, ink),
                (10.56, 1.2, gold),
                (11, 0.91, "8ed4ff"),
            ],
            8,
            pi / 8,
        )
        for j in range(8):
            a = tau * j / 8
            lathe(
                circ((0, 0, 0), 3.6, a),
                [
                    (0, 0.8, ink),
                    (3.6, 0.67, "636c88"),
                    (6, 0.33, "626691", (-cos(a) * 1.54, -sin(a) * 1.54)),
                ],
                4,
                a,
            )
            beam(circ((0, 0, 4.2), 2.38, a), circ((0, 0, 10), 1.38, a), 0.13, gold)
        for h, w in [(5.36, 2.43), (7.25, 2.04), (9, 1.74)]:
            cyl((0, 0, h), w, 0.17, "ad6938", 12, top=gold)
        p = (0, 0, 14)
        for rad, sz, c in [(4.7, 0.14, gold), (4.44, 0.09, ink), (3.48, 0.18, "a86853")]:
            arc(p, rad, sz, c, n=40, vertical=True)
        for j in range(24):
            a = tau * j / 24
            beam(wheel(p, 4.42, a), wheel(p, 5.22 if j % 3 == 0 else 4.82, a), 0.106, gold, 4)
        for j in range(4):
            rock(wheel(p, 4.66, j * pi / 2), (0.56, 0.5, 0.59), gold, 6)
        with layer("Orbiter_" + str(id), p):
            with place(p, pitch=0.44):
                arc((0, 0, 0), 3.85, 0.18, "fff18b")
                for j in range(8):
                    rock(circ((0, 0, 0), 3.85, j * pi / 4), (0.37, 0.37, 0.37), "73d7f6", 6, 0)
        with layer("SkyGlass", glow="91caff"):
            star(p, 3, 0.78, "fffbd0", 4, vertical=True)
            spire((0, 0, 12.65), 1.19, 1.6, "b3b6fd", "fffcd3", 6)
            spire((0, 0, 14.2), 1.19, 1.9, "7edbff", pearl, 6)
        spire((0, 0, 18.6), 0.47, 2.2, gold, pearl)
    x1 = x + (-4 if id != 2 else 5)
    z = 20.75 * t
    with layer("Bolt_" + str(id), glow="cbdcff"):
        path = [
            (x1 - 4, 35, 32),
            (x1 + 2, 31, 26),
            (x1, 29, 23),
            (x1 + 4, 28, 21),
            (x + 1, y + 2, z + 2),
            (x, y, z),
        ]
        if id == 0:
            path = [
                (x - 2, 27, 32),
                (x + 6, 25, 25),
                (x + 3, 24, 23),
                (x + 4, 23, 21),
                (x - 1, 22, 19),
                (x, y, z),
            ]
        if id == 2:
            path = [
                (x + 7, 32, 28),
                (x + 1, 29, 25),
                (x + 4, 26, 22),
                (x, 24, 18),
                (x + 2, 21, 17),
                (x, y, z),
            ]
        if z < 16:
            path.insert(4, (x - 2, y + 3, 15))
        fork(path, 0.27 if id == 0 else 0.19, "fffde4")
        fork(
            [path[2], (x1 - 5, 28, 21), (x1 - 3, 26, 20), (x1 - 7, 26, 17), (x1 - 8, 25, 14)],
            0.081,
            "dceaff",
        )
        fork([path[3], (x1 + 8, 27, 19), (x1 + 14, 26, 16)], 0.062, pearl)


def compass(x, y, s):
    """A lightning conductor cut into a flooded stone star chart."""
    with place((x, y, 0.18), scale=s):
        cyl((0, 0, -1.8), 6.6, 1.9, "566585", 32, top="a0aa9b")
        for i in range(24):
            a = tau * i / 24
            band(
                (0, 0, 0.13),
                5.84,
                1.32,
                choice(["768da1", "79849d", "a3aeaa"]),
                a + 0.012,
                a + tau / 24 - 0.012,
                2,
            )
        cyl((0, 0, 0.12), 5.4, 0.07, "2a365e", 36)
        for r in (5.31, 4.86, 3.26, 2.97, 0.9):
            band((0, 0, 0.23), r, 0.109, gold, n=40)
        for i in range(16):
            a = i * tau / 16
            r = 5.2 if i % 4 == 0 else (4.38 if i % 2 == 0 else 2.79)
            for k in [-1, 1]:
                poly(
                    [
                        (0, 0, 0.254),
                        circ((0, 0, 0.254), 1.55, a + k * 0.19),
                        circ((0, 0, 0.254), r, a),
                    ],
                    "d89850" if k == 1 else "ffed97",
                )
        with layer("SkyGlass", glow="91caff"):
            for i in range(8):
                star(circ((0, 0, 0.28), 4.14, pi / 8 + i * tau / 8), 0.42, 0.12, "7cbdff")
            cyl((0, 0, 0.26), 0.74, 0.42, "a5acfc", 8, 0.35, top="fff6c4")


def compose():
    terrain(ground, grass)
    carpet((0, 0, -0.14), 141, "307cab")
    for _ in range(195):
        y = rand(-37, 37)
        x = 5 * sin(y * 0.21) + 3 * cos(y * 0.4) + rand(-3.8, 3.8)
        w = rand(0.2, 1.7)
        poly(
            [(x - w, y, -0.107), (x, y - 0.11, -0.107), (x + w, y, -0.107), (x, y + 0.08, -0.107)],
            choice(["56a4c2", "61b5bc", "235c8a", "2189ae"]),
        )
    with layer("Estuary currents", glow="657fff"):
        for k in range(-2, 3):
            path = []
            for j in range(83):
                y = -35 + j * 0.83
                x = 5 * sin(y * 0.21) + 3 * cos(y * 0.4) + k * 0.93 + rand(-0.56, 0.56)
                path.append((x, y, -0.085))
            line(path, 0.076 if k == 0 else 0.032, "c9e8ff" if k == 0 else "779fff", 4)
    with layer("Stone dial"):
        compass(1, 3, 0.97)
        compass(-6, -12, 0.55)
    with layer("Columns of the tempest"):
        for i, values in enumerate([(-2, 21, 0.79), (-23, 20, 0.72), (22, 15, 0.6)]):
            pylon(*values, i)
    with layer("Thunderheads"):
        ridges(["464a73", "4e547f", "8287b3"], 36, 53, 12)
        for j in range(4):
            for i in range(19):
                x = i * 7 - 63 + rand(-2, 2)
                y = 40 + j * 7 + rand(-3, 3)
                h = (21, 30, 16, 11)[j] + rand(-2, 2)
                rock(
                    (x, y, h),
                    (rand(6, 12), 5, rand(3, 7)),
                    choice(["9d94ce", "8f83b1", "7882b7"]),
                    10,
                    1,
                    0.09,
                    "35325c",
                )
                rock(
                    (x + 3, y - 2, h - 3),
                    (rand(4, 9), 4, rand(2, 5)),
                    "7d79ae",
                    8,
                    1,
                    0.14,
                    "484570",
                )
    with layer("Canvas mills"):
        for i, values in enumerate(
            [
                (-12, 13, 0.69),
                (10, 9, 0.72),
                (-27, -3, 1.17),
                (27, -2, 0.75),
                (-34, 3, 0.73),
                (35, 20, 1.42),
            ]
        ):
            mill(*values, i)
    with layer("Wayside stones"):
        for i in range(92):
            x = rand(-40, 40)
            y = rand(-27, 27)
            if ridge(x, y) < 1 or hypot(x - 1, y - 3) < 7:
                continue
            z = ground(x, y)
            r = rand(0.23, 1.23)
            for j in range(3):
                rock(
                    (x + rand(-1, 1), y + rand(-0.8, 0.8), z - 0.13),
                    (r * 1.25, r, r * 0.82),
                    choice(["5e7382", "667183", "657886"]),
                    6,
                    0,
                )
                r *= 0.66
        for x, y in [(-12, -5), (13, -6), (-21, -22), (29, -16)]:
            h = rand(3, 4)
            prev = None
            for i in range(6):
                a = i * 0.88
                u = x + cos(a) * 3
                v = y + sin(a) * 3
                h *= rand(0.89, 1.14)
                cyl((u, v, ground(u, v) - 0.7), 0.53, h, "455474", 6, 0.42, top="bfbda3")
                cyl((u, v, ground(u, v) + h - 0.8), 0.72, 0.31, "94a2ac", 6)
                cyl((u, v, ground(u, v) + h - 1), 0.6, 0.15, "aa8652", 6)
                if prev is not None and i in (1, 2, 5):
                    here = V((u, v, ground(u, v) + h - 0.58))
                    beam(prev, here, 0.43, "889a9a", 5)
                    beam(prev + V((0, 0, 0.39)), here + V((0, 0, 0.39)), 0.08, gold, 5)
                prev = V((u, v, ground(u, v) + h - 0.58))
    with layer("Sirocco"):
        for x, y, z in [
            (-18, 3, 2),
            (12, -13, 2.15),
            (16, 14, 5),
            (-27, 14, 5),
            (-16, -15, 2.5),
            (2, 7, 4),
        ]:
            for radius in (1.27, 1.7):
                spiral = [
                    (x + cos(t * 0.24) * radius, y + sin(t * 0.24) * radius * 0.61, z + 0.12 * t)
                    for t in range(19)
                ]
                line(
                    [
                        (x - 12, y - 2, z - 0.6),
                        (x - 8, y - 0.6, z - 0.3),
                        (x - 4, y - 0.87, z - 0.2),
                    ]
                    + spiral[::-1],
                    0.035,
                    "d1f9cd",
                    4,
                )
    with layer("Wind in rye"):
        for i in range(280):
            x = rand(-39, 39)
            y = rand(-23, 24)
            if ridge(x, y) < 2 or hypot(x - 1, y - 3) < 6:
                continue
            for j in range(7):
                u = x + rand(-1.6, 1.6)
                v = y + rand(-1, 1)
                z = ground(u, v) - 0.4
                m = rand(0.53, 1.21)
                feather(
                    (u, v, z),
                    (u + m, v + 0.2, z + m * 1.23),
                    0.155,
                    choice(["ccbb63", "cee572", "8aaa52", "fed284"]),
                )
    with layer("Drifter_Sparks", glow="edef93"):
        for i in range(72):
            x = rand(-29, 29)
            y = rand(-20, 21)
            glint((x, y, rand(1.5, 5.7)), rand(0.08, 0.25), pearl)
