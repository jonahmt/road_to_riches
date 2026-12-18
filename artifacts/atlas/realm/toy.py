"""Puffin Express. An entire nursery has become the station."""

from studio import (
    at,
    beam,
    box,
    circ,
    cos,
    cyl,
    disk,
    flat,
    gold,
    ink,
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
    timber,
    wall,
)

navy = "234367"
red = "d13d3c"
mint = "3bad93"
honey = "ffbd46"
ocean = "438cd2"
rose = "dc7178"
wood = "e3aa68"
green = "67984e"
pastel = [navy, red, mint, honey, ocean, rose]
fur = "b96939"
biscuit = "ffda9c"


def oval(x, y, z, a, b, h, c, n=12):
    with at(x, y, z, scale=(a, b, h)):
        profile(
            0, 0, [(cos(0.5 * pi * i / 4.08), sin(0.5 * pi * i / 4.08)) for i in range(-4, 5)], c, n
        )


def block(x, y, z, k, a, c, glyph):
    # Painted wooden blocks, beveled at the silhouette.
    with at(x, y, z, a, k):
        pts = [
            (-0.46, -0.5),
            (0.46, -0.5),
            (0.5, -0.46),
            (0.5, 0.46),
            (0.46, 0.5),
            (-0.46, 0.5),
            (-0.5, 0.46),
            (-0.5, -0.46),
        ]
        slab(pts, 0, 1, c)
        for i in range(4):
            with at(rot=i * pi / 2):
                box(0, -0.5, 0.09, 0.79, 0.022, 0.82, ivory)
                with at(0, -0.525, 0.49, 0.5 * pi, axis="X"):
                    symbol(glyph, c)
        rect(0, 0, 1.005, 0.79, 0.79, ivory)
        with at(0, 0, 1.013):
            symbol(glyph, c)


def symbol(glyph, c):
    if glyph == 0:
        radial(0, 0, 0, 0.36, 5, c, 0.5, 0.5 * pi)
    elif glyph == 1:
        ring(0, 0, 0, 0.29, 0.109, c, 16)
    elif glyph == 2:
        flat([(-0.31, -0.23, 0), (0.31, -0.23, 0), (0, 0.32, 0)], c)
    elif glyph == 3:
        for i in [-1, 1]:
            beam((0, 0.25, 0.01), (0.23 * i, -0.25, 0.01), 0.11, c, 0.045)
        box(0, -0.15, 0.025, 0.27, 0.07, 0.035, c)
    else:
        rect(0, 0, 0, 0.19, 0.62, c)
        rect(0, 0, 0.013, 0.62, 0.19, c)


def bear(x, y, z, k):
    with at(x, y, z, scale=k):
        oval(0, 0, 3.1, 2.61, 2.19, 2.84, fur, 16)
        oval(0, -1.41, 3.31, 1.86, 1, 2.17, biscuit, 16)
        oval(0, 0, 7.14, 3.22, 2.64, 2.93, fur, 16)
        for s in [-1, 1]:
            oval(2.46 * s, 0, 9.12, 1.21, 0.93, 1.23, fur)
            oval(2.46 * s, -0.49, 9.12, 0.83, 0.67, 0.84, biscuit)
            oval(1.11 * s, -2.42, 7.79, 0.37, 0.255, 0.43, "302336")
            oval(1.04 * s, -2.62, 7.91, 0.113, 0.09, 0.127, ivory, 8)
            with at(s * 2.49, -0.71, 3.74, s * 0.42, axis="Y"):
                oval(0, 0, 0, 1.01, 0.97, 1.81, fur)
            oval(1.88 * s, -2.19, 1.67, 1.35, 1.21, 1.67, fur)
            oval(1.88 * s, -2.94, 1.67, 1, 0.65, 1.12, biscuit)
            oval(1.88 * s, -3.46, 1.39, 0.47, 0.23, 0.42, fur)
            for i in range(-1, 2):
                oval(1.88 * s + i * 0.41, -3.42, 2.04, 0.16, 0.128, 0.21, fur, 8)
        oval(0, -2.19, 6.68, 1.24, 0.91, 0.92, biscuit)
        oval(0, -3.01, 7.08, 0.53, 0.31, 0.32, timber)
        line(
            [(0, -3.11, 6.96), (0, -3.11, 6.58), (-0.32, -3.08, 6.42), (-0.61, -3, 6.61)],
            0.069,
            timber,
        )
        line([(0, -3.11, 6.58), (0.32, -3.08, 6.42), (0.61, -3, 6.61)], 0.069, timber)
        for s in [-1, 1]:
            wall([(0, 5.08), (s * 1.31, 4.41), (s * 1.31, 5.75)], -2.74, 0.59, red)
        oval(0, -2.74, 5.08, 0.45, 0.37, 0.42, red)


def airplane():
    with layer("Airplane"), at(14.35, 0, 8.42, pi):
        with at(rot=-pi * 0.5, axis="X"):
            profile(0, 0, [(0.24, -2.44), (0.74, -0.23), (0.72, 1.34), (0.38, 1.83)], honey, 12)
            cyl(0, 0, 1.83, 0.39, 0.37, navy)
            with at(rot=0.39):
                box(0, 0, 2.16, 0.22, 2.83, 0.17, red)
                cyl(0, 0, 2.32, 0.17, 0.18, gold)
        for dz in [-0.56, 0.81]:
            box(0, 0.35, dz, 6.11, 1.43, 0.22, red)
            for s in [-1, 1]:
                cyl(3 * s, 0.35, dz, 0.71, 0.22, red, 14)
                disk(2.64 * s, 0.35, dz + 0.23, 0.55, ivory, 14)
                radial(2.64 * s, 0.35, dz + 0.24, 0.48, 5, navy, 0.52)
                box(1.95 * s, 0.35, -0.49, 0.096, 0.16, 1.41, navy)
        box(0, -1.95, 0, 2.3, 0.81, 0.14, navy)
        box(0, -2.24, 0, 0.136, 0.84, 1.09, red)
        for s in [-1, 1]:
            beam((0, 0, -0.47), (0.81 * s, 0, -1.11), 0.12, navy)
            with at(0.75 * s, 0, -1.11, pi / 2, axis="Y"):
                cyl(0, 0, -0.19, 0.32, 0.4, ink, 12)


def vehicle(c, engine, index):
    box(0, 0, 0.93, 2.62, 4.71, 0.39, c)
    box(0, 0, 0.71, 1.11, 5.36, 0.26, timber)
    for side in [-1, 1]:
        for j in [-1, 1]:
            with at(side * 1.03, 1.43 * j, 0.81, side * pi / 2, axis="Y"):
                cyl(0, 0, -0.26, 0.59, 0.51, navy, 12)
                cyl(0, 0, 0.25, 0.49, 0.086, red, 12)
                cyl(0, 0, 0.336, 0.213, 0.112, honey, 8)
        box(1.41 * side, 0, 0.78, 0.12, 2.82, 0.186, ivory)
    if engine:
        with at(0, 0.81, 2.22, -pi * 0.5, axis="X"):
            cyl(0, 0, -1.39, 0.966, 2.76, red, 16)
            for z in [-1.13, 0.04, 1.3]:
                cyl(0, 0, z, 1.02, 0.18, navy, 16)
            cyl(0, 0, 1.5, 0.86, 0.23, honey, 16)
            radial(0, 0, 1.74, 0.72, 5, red, 0.52)
        box(0, -1.34, 1.23, 2.44, 2.09, 2.94, mint)
        box(0, -1.34, 2.56, 2.51, 1.62, 1.08, navy)
        box(0, -1.34, 4.14, 2.86, 2.37, 0.31, red)
        cyl(0, 1.27, 3.04, 0.41, 1.23, navy)
        cyl(0, 1.27, 4.21, 0.572, 0.54, honey, 10, 0.67)
        cyl(0, 1.27, 4.75, 0.684, 0.21, red)
        disk(0, 1.27, 4.97, 0.48, navy)
    elif index == 2:
        for j in [-1, 1]:
            block(0, j * 1.07, 1.31, 2, 0, pick([mint, red]), 0 if j == 1 else 1)
    else:
        box(0, 0, 1.31, 2.46, 4.32, 1.99, c)
        for j in [-1, 0, 1]:
            box(0, j * 1.38, 2.01, 2.53, 1.18, 0.97, navy)
            box(0, j * 1.38, 2.04, 2.63, 0.109, 0.94, honey)
        box(0, 0, 3.3, 2.76, 4.61, 0.33, ivory)


def train():
    with layer("Wooden railway"):
        for j in range(88):
            with at(rot=tau * j / 88):
                box(12, 0, 0.32, 3.34, 0.47, 0.19, timber)
        for a in [11.18, 12.89]:
            ring(0, 0, 0.531, a, 0.24, honey, 96)
            surface(circ(0, 0, 0.365, a, 96), circ(0, 0, 0.531, a, 96), "a4693a")
    with layer("Locomotive"):
        for i, c in enumerate([red, honey, green, ocean]):
            with at(rot=-0.61 - i * 0.431), at(12, 0, 0.3):
                vehicle(c, i == 0, i)


def rocket(x, y, z, k):
    with at(x, y, z, scale=k):
        profile(0, 0, [(0.61, 0.32), (1.01, 1.23), (1.09, 2.95), (0.73, 3.89)], ivory, 12)
        cyl(0, 0, 3.89, 0.74, 1.23, red, 12, 0.061)
        cyl(0, 0, 1.24, 1.03, 0.34, rose, 12)
        for j in range(3):
            with at(rot=j * tau / 3):
                wall([(0.73, 0.76), (1.73, 0.06), (1.41, 1.24), (0.89, 1.73)], -0.18, 0.36, red)
        with at(0, -1.01, 2.61, pi / 2, axis="X"):
            cyl(0, 0, -0.14, 0.57, 0.24, navy, 12)
            disk(0, 0, 0.12, 0.41, ocean)
            disk(-0.16, 0.15, 0.14, 0.11, ivory, 8)


def nursery():
    with layer("Nursery"):
        rect(0, 0, -1.25, 320, 320, "d79970")
        for i in range(41):
            y = (i - 20) * 2.3
            for j in range(-4, 5):
                box(
                    j * 13.2 + (i % 2) * 6.6,
                    y,
                    -0.96,
                    13.16,
                    2.25,
                    0.96,
                    pick(["e1ac75", "e7b278", "dc9860", "da996a"]),
                )
        box(0, 36.81, -1.42, 198, 0.77, 48, "85b8be")
        for i in range(-22, 23):
            box(3.8 * i, 36.41, 0.06, 1.91, 0.08, 46, "a8d5d1")
        box(0, 36.12, 0, 192, 0.62, 2.3, ivory)
        box(0, 36.08, 4.27, 192, 0.63, 0.61, mint)
        box(0, 35.92, 8.42, 23, 0.67, 23.39, ivory)
        box(0, 35.49, 9.14, 21.43, 0.26, 21.88, "78bddb")
        for i in range(9):
            with at(r(-10, 10), 35.26, r(10, 27), pi / 2, axis="X"):
                for j in range(-1, 2):
                    disk(j * 1.03, 0, 0, 1.6 if not j else 1.14, ivory, 12, 0.71)
        for x in [-10.68, 0, 10.68]:
            box(x, 35, 8.62, 0.5, 0.68, 22.67, ivory)
        box(0, 35.01, 18.82, 22, 0.73, 0.56, ivory)
        for s in [-1, 1]:
            for i in range(5):
                cyl((9.1 + i * 1.29) * s, 34.3, 7.52, 0.86, 24.81, "386594" if i % 2 else navy, 8)
            for i in range(8):
                with at(12.14 * s, 33.42, 8.36 + 3.16 * i, pi / 2, axis="X"):
                    radial(0, 0, 0, 0.58, 5, ivory)
            for j in range(2):
                with at(35.61 * s, (1 - 2 * j) * 15.52, 0, -s * pi / 2):
                    box(0, 0, 0, 31, 8, 16.51, "ce804f")
                    box(0, -4.14, 0.57, 30.23, 0.48, 15.39, timber)
                    for u in [-7.61, 0, 7.61]:
                        box(u, -7.71, 0.46, 0.63, 7.1, 15.6, wood)
                    for v in [0, 7.71, 15.41]:
                        box(0, -7.71, v, 31, 7.2, 0.81, wood)
                    for i in range(4):
                        x = (i - 1.5) * 7.61
                        block(x, -7.91, 0.81, 4.89, r(-0.26, 0.26), pick(pastel), i)
                        if i % 2 == 0:
                            rocket(x, -7.87, 8.52, 1.31)
                        else:
                            oval(x, -7.72, 11.57, 3.05, 3.05, 3.05, pick([red, mint, ocean, honey]))
    with layer("Counting blocks"):
        bear(0, 25.31, 0, 2.13)
        for s in (-1, 1):
            for row in range(3):
                for i in range(3 - row):
                    block(
                        s * (10.32 + (i + row * 0.5) * 5.38),
                        22.43,
                        5.26 * row,
                        5.26,
                        r(-0.024, 0.024),
                        pastel[(i + 2 * row + (2 if s == 1 else 0)) % 6],
                        (i + row) % 5,
                    )
            rocket(s * 23.92, 13.45, 0, 2.42)
            for i in range(6):
                block(
                    s * r(20, 24),
                    -16.47 + i * 4.34,
                    0.04,
                    3.66,
                    r(-0.39, 0.39),
                    pick(pastel),
                    i % 5,
                )
            for i in range(6):
                block(s * (i + 1) * 4.27, -23.61, 0, 3.31, r(-0.31, 0.31), pick(pastel), i % 5)
            for j in range(3):
                oval(s * 19.44, -4.14 + 9.81 * (j - 1), 2.22, 2.16, 2.16, 2.16, pick(pastel))


def toy():
    nursery()
    with layer("Quilted playmat"):
        cyl(0, 0, 0.011, 17.16, 0.18, navy, 96)
        for i, (a, w, c) in enumerate(
            [
                (16.88, 0.25, ivory),
                (16.22, 1.61, mint),
                (14.45, 0.23, honey),
                (13.91, 3.87, "b18659"),
                (9.64, 0.23, honey),
            ]
        ):
            ring(0, 0, 0.219 + i * 0.011, a, w, c, 96)
        for i in range(48):
            with at(rot=i * tau / 48):
                radial(0, 15.39, 0.27, 0.62, 5, ivory if i % 2 else honey, 0.54)
        for i in range(24):
            with at(rot=i * tau / 24):
                flat(
                    [
                        (0, 8.97, 0.289),
                        (0.67, 5.83, 0.289),
                        (0.04, 2.44, 0.289),
                        (-0.57, 5.83, 0.289),
                    ],
                    ocean if i % 2 else mint,
                )
        disk(0, 0, 0.298, 5.41, ivory, 48)
        disk(0, 0, 0.302, 4.99, red, 48)
        radial(0, 0, 0.31, 4.72, 5, honey, 0.52, 0.5 * pi)
        radial(0, 0, 0.32, 3.45, 5, ivory, 0.52, 0.5 * pi)
    train()
    airplane()
