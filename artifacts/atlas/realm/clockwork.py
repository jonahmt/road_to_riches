"""The Chronometer Works, where canals wind the tidal clock."""

from studio import (
    acorn,
    at,
    beam,
    box,
    circ,
    cos,
    cyl,
    disk,
    flat,
    hills,
    ivory,
    layer,
    line,
    pi,
    pick,
    profile,
    r,
    radial,
    rect,
    ring,
    sin,
    slab,
    surface,
    tau,
    wall,
)

teal = "337877"
dark = "253844"
noir = "253345"
pipe = "ab6638"
patina = "56a392"
bronze = "b7824e"
honey = "f8bd52"
indigo = "293d62"
brick = "995241"
clay = "c46c44"
brass = "ce8b3e"
cream = "f1d7a8"


def flange(x, y, z, a, h, c):
    cyl(x, y, z, a, h, c, 16)
    for i in range(8):
        t = i * tau / 8
        cyl(x + 0.84 * a * cos(t), y + 0.84 * a * sin(t), z + h, a * 0.066, 0.089, noir, 6)


def bearing(x, y, z, k):
    with at(x, y, z, scale=k):
        cyl(0, 0, -0.12, 1, 0.32, bronze, 18)
        cyl(0, 0, 0.2, 0.78, 0.18, dark, 18)
        cyl(0, 0, 0.38, 0.43, 0.14, honey, 8)
        cyl(0, 0, 0.52, 0.21, 0.04, indigo, 6)


def gear(teeth, c, phase=0):
    radius = teeth * 0.15
    with at(rot=phase):
        for j in range(teeth):
            with at(rot=j * tau / teeth):
                slab(
                    [
                        (radius - 0.29, -0.21),
                        (radius + 0.169, -0.139),
                        (radius + 0.169, 0.139),
                        (radius - 0.29, 0.21),
                    ],
                    0,
                    0.45,
                    c,
                )
        # Pierced plate with an actual opening between each of six spokes.
        n = 2 * teeth
        outer = radius - 0.17
        inner = radius - 0.58
        for h in [0, 0.45]:
            ring(0, 0, h, outer, outer - inner, c, n)
        surface(circ(0, 0, 0, outer, n), circ(0, 0, 0.45, outer, n), c)
        surface(circ(0, 0, 0.45, inner, n), circ(0, 0, 0, inner, n), pipe)
        ring(0, 0, 0.46, outer - 0.095, 0.078, honey, n)
        for i in range(6):
            with at(rot=i * tau / 6):
                box(0, inner * 0.5, 0.037, 0.26, 0.09 + inner, 0.37, c)
                cyl(0, outer - 0.28, 0.45, 0.099, 0.069, dark, 7)
        bearing(0, 0, 0.28, radius * 0.25)


def dial(radius, z):
    with at(0, 0, z, scale=radius):
        for i, (a, c) in enumerate(
            [
                (1.07, dark),
                (1.01, bronze),
                (0.965, honey),
                (0.933, indigo),
                (0.671, teal),
                (0.62, noir),
            ]
        ):
            cyl(0, 0, i * 0.026, a, 0.025, c, 60)
        for i in range(60):
            with at(rot=i * tau / 60):
                if i % 5:
                    rect(0, 0.897, 0.142, 0.009, 0.046, cream)
                else:
                    flat(
                        [
                            (-0.036, 0.821, 0.145),
                            (0, 0.697, 0.145),
                            (0.036, 0.821, 0.145),
                            (0, 0.936, 0.145),
                        ],
                        cream,
                    )
                    disk(0, 0.634, 0.149, 0.024, honey, 8)
        ring(0, 0, 0.157, 0.51, 0.015, bronze, 48)
        radial(0, 0, 0.161, 0.57, 12, bronze, 0.46)
        radial(0, 0, 0.165, 0.47, 12, indigo, 0.46)
        radial(0, 0, 0.172, 0.32, 6, honey, 0.38)


def clocktower():
    with layer("The tidal clock"):
        box(0, 25, 0, 16.4, 8.51, 11.62, brick)
        box(0, 20.71, 0.51, 15.14, 0.49, 9.35, dark)
        for x in (-7.61, 7.61):
            box(x, 20.24, 0, 1.47, 1.47, 12.4, clay)
            for z in (1.42, 8, 10.81):
                box(x, 20.24, z, 1.68, 1.7, 0.47, cream)
            box(x, 20.24, 12.4, 1.63, 1.66, 0.84, noir)
            acorn(x, 20.24, 13.23, 0.74)
        for dz, c in [(0, pipe), (0.69, cream), (9.47, brass), (9.98, cream)]:
            box(0, 20.35, dz, 15.54, 1.24, 0.49, c)
        box(0, 25, 10, 11.87, 7.85, 7.19, clay)
        for i in range(3):
            box(
                0,
                25,
                16.89 + i * 0.56,
                11.46 - i * 1.02,
                8.04 - i * 0.25,
                0.57,
                cream if i == 1 else dark,
            )
        cyl(0, 25, 18.57, 6.75, 4.84, teal, 4, 1.18, pi / 4)
        acorn(0, 25, 23.41, 0.82)
        for i in [-1, 1]:
            cyl(i * 4.24, 25, 17.31, 0.43, 3.21, bronze, 8)
            acorn(i * 4.24, 25, 20.52, 0.58)
        with at(0, 20.86, 15.48, pi / 2, axis="X"):
            cyl(0, 0, -2.86, 5.84, 2.92, brick, 48)
            dial(5.52, 0.09)
            bearing(0, 0, 1.64, 0.79)
        for x, teeth in [(0, 24), (-6, 16), (5.4, 12)]:
            with at(x, 20.4, 5.24, pi / 2, axis="X"):
                cyl(0, 0, -0.54, 0.25, 1.43, bronze, 8)
    for name, x, count, c in [
        ("GearA", 0, 24, honey),
        ("GearB", -6, 16, bronze),
        ("GearC", 5.4, 12, bronze),
    ]:
        with layer(name, (x, 19.27, 5.24)), at(x, 19.27, 5.24, pi / 2, axis="X"):
            gear(count, c, 0 if x == 0 else pi / count)
    for name, reach, angle, depth in [
        ("MinuteHand", 4.88, -0.97, 19.36),
        ("HourHand", 3.18, 1.13, 19.54),
    ]:
        with layer(name, (0, depth, 15.48)), at(0, depth, 15.48, pi / 2, axis="X"), at(rot=angle):
            slab(
                [
                    (-0.21, -1.05),
                    (0.21, -1.05),
                    (0.11, reach * 0.63),
                    (0.31, reach * 0.68),
                    (0, reach),
                    (-0.31, reach * 0.68),
                    (-0.11, reach * 0.63),
                ],
                0,
                0.15,
                ivory,
            )
            box(0, reach * 0.32, 0.156, 0.077, reach * 0.73, 0.03, pipe)


def workshop(x, y, z, k, rot):
    with at(x, y, z, rot, k):
        brickcol = pick([clay, brick, "ba7558"])
        box(0, 0, 0, 8.02, 7.42, 7.52, brickcol)
        for u in [-3.74, 3.74]:
            box(u, -3.7, 0, 0.81, 0.72, 8.1, brick)
        for h in [0.53, 4.14, 7.64]:
            box(0, 0, h, 8.45, 7.9, 0.45, cream)
        for u in [-2.35, 0, 2.35]:
            for h in [1.33, 4.87]:
                box(u, -3.78, h, 1.8, 0.29, 2.31, dark)
                for i in [-1, 1]:
                    box(u + i * 0.35, -3.96, h + 0.07, 0.086, 0.12, 2.22, bronze)
                box(u, -3.93, h - 0.15, 2.06, 0.41, 0.26, cream)
                box(u, -3.95, h + 1.38, 1.85, 0.14, 0.1, bronze)
        box(0, 0, 8.09, 8.33, 7.71, 0.31, teal)
        for j in range(3):
            x1 = -4.12 + 2.77 * j
            wall([(x1, 8.38), (x1 + 2.73, 8.38), (x1 + 2.73, 10.14)], -3.79, 7.58, dark)
            beam((x1, 0, 8.42), (x1 + 2.76, 0, 10.23), 8.05, patina, 0.19)
        smokestack(-2.2, 1.84, 9, r(4.61, 9.36) if k > 0.8 else r(2.25, 3.46), 1.01)
        for s in [-1, 1]:
            line(
                [(3.75 * s, -4.15, 0.09), (3.75 * s, -4.15, 6.75), (3.75 * s, -3.54, 7.34)],
                0.35,
                pipe,
                7,
            )
            for h in (2, 4.76, 6.41):
                cyl(3.75 * s, -4.15, h, 0.264, 0.27, honey, 7)


def smokestack(x, y, z, h, k):
    with at(x, y, z, scale=k):
        cyl(0, 0, 0, 1.03, h, brick, 10, 0.72)
        for dz in [0.56, h * 0.48, h - 0.98]:
            a = 1.1 - dz * 0.26 / h
            cyl(0, 0, dz, a, 0.31, cream)
        cyl(0, 0, h - 0.36, 1.04, 0.49, noir)
        disk(0, 0, h + 0.15, 0.81, "100f18")


def boiler(x, y, z, k):
    with at(x, y, z, scale=k):
        profile(0, 0, [(1.82, 0), (2.14, 0.57), (2.14, 5.2), (1.68, 6.26), (1.12, 6.7)], pipe, 16)
        for i in [0.57, 1.69, 4.12, 5.2]:
            cyl(0, 0, i, 2.24, 0.27, dark, 16)
            cyl(0, 0, i + 0.11, 2.25, 0.09, bronze, 16)
        flange(0, 0, 6.73, 1.22, 0.25, honey)
        cyl(0, 0, 7, 0.44, 1.26, teal)
        with at(0, -2.12, 3.05, pi / 2, axis="X"):
            cyl(0, 0, -0.27, 0.97, 0.42, dark, 16)
            disk(0, 0, 0.17, 0.83, ivory, 16)
            radial(0, 0, 0.22, 0.65, 4, pipe, 0.3, 0.55)
            disk(0, 0, 0.24, 0.22, dark, 8)


def viaduct():
    for j in range(13):
        box(8.57 + j * 0.48, 0, 1.57, 0.46, 3.42, 0.26, bronze if j % 2 else pipe)
    for s in [-1, 1]:
        v = s * 1.66
        box(11.48, v, 1.26, 6.58, 0.26, 0.53, noir)
        for j in range(5):
            u = 8.4 + 1.52 * j
            box(u, v, 1.81, 0.11, 0.13, 1, dark)
            cyl(u, v, 2.79, 0.145, 0.21, bronze, 8)
            if j:
                beam((u - 1.52, v, 2.79), (u, v, 2.79), 0.124, honey)


def plaza():
    with layer("Canals"):
        rect(0, 0, 0, 280, 280, "39888a")
        disk(0, 0, 0.02, 13.51, "439999", 64)
        for i in range(430):
            x = r(-24, 24)
            y = r(-29, 21)
            disk(x, y, 0.05, r(0.15, 1.13), "77c4b9", 6, 0.12)
        for j in range(4):
            with at(rot=j * pi / 2):
                box(23.4, 0, -0.11, 18.83, 11, 1.74, dark)
                for i in range(17):
                    box(
                        14.53 + i * 1.1,
                        0,
                        1.6,
                        1.07,
                        10.43,
                        0.21,
                        pick(["816155", "915e48", "885851"]),
                    )
                viaduct()
                box(31.52, 31.52, -0.16, 50.65, 50.65, 1.18, "794439")
                for u in (-1, 1):
                    with at(rot=0 if u == 1 else pi / 2):
                        box(21 * u, 6.24, 1, 29, 0.86, 0.36, bronze)
                        box(21 * u, 6.24, 1.36, 29, 0.93, 0.21, cream)
                        for j1 in range(10):
                            cyl((7.72 + j1 * 2.76) * u, 6.25, 1.59, 0.187, 0.72, dark, 7)
                            cyl((7.72 + j1 * 2.76) * u, 6.25, 2.25, 0.23, 0.17, honey, 7)
                        beam((7 * u, 6.25, 2.23), (34 * u, 6.25, 2.23), 0.117, noir)
                for i in range(11):
                    for j1 in range(12):
                        rect(
                            7.57 + i * 1.96,
                            7.57 + j1 * 1.96,
                            1.034,
                            1.93,
                            1.93,
                            pick(["bb8e6b", "c69b78", "a67a62"]),
                        )
        for y in [20.17]:
            box(0, y, -0.21, 16.11, 3.53, 1.8, brick)
    with layer("Astrolabe square"):
        cyl(0, 0, 0, 8.67, 1.81, dark, 48)
        cyl(0, 0, 1.83, 8.37, 0.29, bronze, 48)
        cyl(0, 0, 2.12, 7.97, 0.23, teal, 48)
        for i in range(48):
            with at(rot=tau * i / 48):
                rect(0, 7.51, 2.36, 0.13, 0.63 if i % 3 == 0 else 0.32, ivory)
                if i % 3 == 1:
                    cyl(0, 8.16, 2.13, 0.124, 0.1, dark, 7)
        for a, w, c in [(6.7, 0.16, cream), (6.3, 0.46, indigo), (5.62, 0.14, bronze)]:
            ring(0, 0, 2.36, a, w, c, 48)
        for i in range(8):
            with at(rot=tau * i / 8):
                flat(
                    [(0, 2.66, 2.394), (0.56, 4.16, 2.394), (0, 5.25, 2.394), (-0.56, 4.16, 2.394)],
                    honey,
                )
                with at(rot=pi / 8):
                    cyl(0, 4.78, 2.389, 0.57, 0.21, dark, 12)
                    cyl(0, 4.78, 2.599, 0.38, 0.14, patina, 10)
                    disk(0, 4.78, 2.747, 0.188, cream)
        with at(0, 0, 2.36):
            gear(24, bronze)
        acorn(0, 0, 3.12, 0.84)


def clockwork():
    hills(77, -2, ["778490", "6d7d90", "746c80"])
    plaza()
    with layer("Foundries"):
        for s in [-1, 1]:
            workshop(s * 15.78, 24, 1, 1.31, -0.13 * s)
            workshop(s * 25.65, 22, 1, 1.04, -0.34 * s)
            for j in range(3):
                workshop(s * 27.72, j * 11 - 14, 1.67, 0.99, -1.39 * s)
            for j in range(2):
                workshop(s * 18.32, 11 - j * 25, 1, 0.75, -0.19 * s)
            for j in range(5):
                workshop(s * (j + 0.5) * 9.14, 34 + s * 1.2, 1, r(0.82, 1.29), 0)
                with at(35 * s, (j - 2) * 9, 1):
                    box(0, 0, 0, 6.94, 8.37, 4.8, brick)
                    box(0, 0, 4.8, 7.41, 8.64, 0.49, bronze)
                    smokestack(0, 0, 5.31, r(6, 15), 1.54)
                    for u in [-1, 1]:
                        cyl(u * 2.4, 0, 5.31, 0.37, 2.8, teal)
                        beam((u * 2.4, 0, 8.1), (0, 0, 8.1), 0.74, teal, n=7)
            for i in range(3):
                boiler(s * (8.2 + 4.45 * i), -22.76, 1, 0.77)
                workshop(s * (9 + 9 * i), -32.3, 1, 0.76, 0.26 * s)
            for v in [-1, 1]:
                with at(17.38 * s, v * 7.4, 1.1):
                    line([(0, 0, 0), (0, 0, 3.71), (3 * s, 0, 3.71), (3 * s, 0, 0)], 0.54, teal, 8)
                    for u in (0, 3 * s):
                        cyl(u, 0, 0, 0.75, 0.63, dark)
                        for h in (1.6, 3.38):
                            cyl(u, 0, h, 0.36, 0.38, bronze)
    with layer("Steam pipes"):
        for s in [-1, 1]:
            for j in [-1, 1]:
                x = 10.69 * s
                y = 11.2 * j
                boiler(x, y, 1.02, 0.83)
                x2 = x + 4.27 * s
                y2 = y + 4.31 * j
                boiler(x2, y2, 1.03, 0.63)
                line(
                    [(x, y, 7.42), (x, y, 8.31), (x2, y, 8.31), (x2, y2, 8.31), (x2, y2, 5.87)],
                    0.62,
                    patina,
                    9,
                )
                for u, v in [(x, y), (x2, y), (x2, y2)]:
                    cyl(u, v, 7.93, 0.46, 0.82, bronze, 9)
                    cyl(u, v, 8.56, 0.47, 0.22, dark, 9)
    clocktower()
