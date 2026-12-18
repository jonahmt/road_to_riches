"""The Sapphire Foundry, powered by a single immense tilt hammer."""

from math import cos, pi, sin, tau

from sculpt import (
    arc,
    beam,
    box,
    choice,
    circ,
    cyl,
    face,
    glint,
    ink,
    lathe,
    layer,
    mix,
    pearl,
    place,
    point,
    rand,
    ridges,
    rock,
    spire,
    star,
    strip,
    terrain,
)

iron = "3e3251"
slate = "574765"
steel = "9fa1bf"
bronze = "b75523"
brass = "f3a436"
oak = "8b4333"
fire = "ff5d16"
azure = "38cbff"
amethyst = "a751e7"


def point_cut(p, s, c):
    with place(p, rand(0, tau), scale=s):
        for j in range(6):
            a = rand(0, tau)
            x, y, z = circ((0, 0, 0), rand(0.4, 1.3), a)
            h = rand(2.1, 4.15) if j else 5.41
            with place((x, y, z), a, roll=rand(0.19, 0.72) if j else 0.14):
                r = rand(0.41, 0.84) if j else 1.13
                lathe(
                    (0, 0, 0),
                    [
                        (-0.94, r, ink),
                        (0.48, r, iron),
                        (0.61 * h, r * 0.94, c),
                        (0.78 * h, r * 0.91, c),
                        (h, 0.04, "d4fdff"),
                    ],
                    6,
                    twist=0.021,
                )
                with layer("Emerald sparks", glow="239efd"):
                    beam((r * 0.97, 0, h * 0.57), (r * 0.91, 0, h * 0.78), 0.071, "d4fdff", 4)
                    beam((r * 0.91, 0, h * 0.78), (0, 0, h), 0.061, "d4fdff", 4, 0.01)


def gear(p, r, j):
    with layer(f"Rotor_Gear{j}", p), place(p, pitch=pi / 2):
        for i in range(18):
            a = i * tau / 18
            box(circ((0, 0, 0), r, a), (0.25 * r, 0.13 * r, 0.24 * r), bronze, a)
            if i % 3 == 0:
                beam((0, 0, 0), circ((0, 0, 0), r * 0.98, a), 0.081 * r, bronze, 6)
        arc((0, 0, 0), 0.89 * r, 0.13 * r, brass, n=36, sides=6)
        arc((0, 0, 0.12 * r), 0.91 * r, 0.046 * r, bronze, n=36)
        cyl((0, 0, -0.34 * r), 0.27 * r, 0.61 * r, brass, 10, top=slate)
        cyl((0, 0, 0.21 * r), 0.14 * r, 0.134 * r, bronze, 6, top=iron)


def anvil():
    lathe(
        (0, 0, 0),
        [(0, 6, ink), (1.4, 6, iron), (1.53, 6, brass), (1.88, 5.82, brass), (2, 5.83, steel)],
        8,
        pi / 8,
    )
    # Extruded concave side plates, flat striking face, tapered conical horn.
    profile = [
        (-4, 2),
        (-4, 2.91),
        (-2.57, 3.63),
        (-1.81, 4.83),
        (-1.81, 5.44),
        (-2.82, 6.12),
        (-5.14, 6.63),
        (-5.14, 7.82),
        (5.12, 7.82),
        (5.12, 6.78),
        (3.29, 6.13),
        (2.12, 5.19),
        (2.18, 4.24),
        (3.98, 2.95),
        (4.01, 2),
    ]
    lower = [point((x, -2.34, z), iron) for x, z in profile]
    upper = [point((x, 2.34, z), slate) for x, z in profile]
    face(lower[::-1])
    face(upper)
    strip(lower, upper)
    box((0, 0, 7.86), (10.58, 4.88, 0.76), steel)
    beam((-5, 0, 7.01), (-10, 0, 7.79), 1.44, steel, 10, 0.16, ink)
    for j in [-1, 1]:
        box((3.89 * j, 0, 7.38), (0.69, 4.99, 1.76), brass)
        box((3.89 * j, 0, 2.68), (1.13, 5.14, 1.94), iron)
    arc((0, -2.41, 5.32), 1.16, 0.19, brass, vertical=True, n=8)
    with layer("Emerald sparks", glow="239efd"):
        star((0, -2.43, 5.31), 1, 0.38, pearl, 4, vertical=True)
    with layer("Billet", glow="ff770f"):
        box((0, -0.26, 8.48), (5.1, 1.88, 0.53), "ffca42")


def furnace(x, y, s):
    with place((x, y, 0), scale=s):
        lathe(
            (0, 0, 0),
            [
                (-3, 5, iron),
                (0.74, 5, slate),
                (1.42, 4.71, iron),
                (7, 4.22, oak),
                (9, 4.62, slate),
                (11, 3, iron),
                (12, 2.6, bronze),
                (15, 2.4, ink),
            ],
            14,
        )
        for z, r in [(1.67, 4.78), (6.51, 4.68), (8.78, 4.76), (11.82, 3.03), (15, 2.86)]:
            cyl((0, 0, z), r, 0.44, bronze, 14, top=brass)
        for i in range(15):
            p = circ((0, 0, 1.92), 4.62, i * tau / 15)
            q = circ((0, 0, 6.48), 4.37, i * tau / 15)
            beam(p, q, 0.19, iron, 5)
        box((0, -4.51, 3.36), (4.68, 1.16, 5.13), ink)
        with layer("Furnace fire", glow="ff570f"):
            box((0, -5.11, 2.97), (3.87, 0.16, 4.36), fire)
            for k in range(20):
                h = rand(0.61, 4)
                spire((rand(-1.74, 1.74), -5.18, 1.12), 0.43, h, brass, pearl, 5)
        for i in range(5):
            box(((i - 2) * 0.91, -5.34, 3.31), (0.21, 0.34, 5.17), iron)
        for x in [-2.21, 2.21]:
            cyl((x, -5.12, 0.72), 0.37, 5.31, bronze, 7)
        for j in range(17):
            rock(
                (rand(-1.7, 1.71), rand(-1.67, 1.67), rand(14.5, 15.1)),
                (0.71, 0.63, 1.21),
                fire,
                6,
                0,
            )


def compose():
    with layer("Molten sea", glow="d93609"):
        terrain(
            lambda x, y: -2 + 0.27 * sin(x + y * 0.79),
            lambda x, y, z: mix("d3201c", "fca62b", 0.5 + 0.5 * sin(x * 0.92 - y * 0.4)),
            50,
        )
    with layer("Basalt strata"):
        ridges([ink, slate, "925275"], 54, 50, 19)
        lathe((0, 0, -4), [(0, 67, ink), (51, 64, slate)], 44, cap=False)
        for i in range(116):
            a = rand(0, tau)
            x, y, z = circ((0, 0, -4), rand(31, 52), a)
            h = rand(7, 27) * max(0.16, 1 + y * 0.021)
            cyl((x, y, z), rand(3.13, 6.5), h, ink, 6, rand(2.02, 5.4), top=slate)
        for j in range(-7, 8):
            for i in range(-7, 8):
                x = i * 4.58 + (j % 2) * 2.29
                y = j * 3.99
                if (
                    abs(x - 5 * sin(y * 0.27) - 4.6) < 3.41
                    or abs(x + 11.2 - 4 * sin(0.18 * y)) < 2.33
                ):
                    continue
                h = min(0.93, 0.51 * cos(x + y) + rand(-0.57, 0.81) + 0.13 * max(0, abs(x) - 12))
                if y > 16:
                    h = min(h, 0.15)
                lathe(
                    (x, y, -2.63),
                    [
                        (0, 2.74, bronze),
                        (2.1 + h, 2.58, ink),
                        (2.44 + h, 2.62, iron),
                        (2.68 + h, 2.53, choice([iron, slate, "79506b"])),
                    ],
                    6,
                    pi / 6,
                )
    with layer("Silversmith"):
        with place((0, 22, 0), scale=1.24):
            anvil()
        for i, p in enumerate([(13, 4, 0.49), (-14, -9, 0.56)]):
            with place((p[0], p[1], 0.21), -0.22, p[2]):
                anvil()
        for x, y, s in [(-21, 23, 1.23), (19, 23, 1.16), (25, 0, 0.75), (-26, 2, 0.68)]:
            furnace(x, y, s)
    for j, p in enumerate(
        [(-12, 22, 9.12, 4), (-15, 23, 14.42, 2), (12, 22, 8, 4), (13, 23, 14.11, 2)]
    ):
        gear(p[:3], p[3], j)
    with layer("Drifter_Hammer", (0, 22, 15.54)), place((0, 22, 15.54)):
        box((0, 0, 0), (5.56, 4.02, 5.81), iron)
        for z in [-2.56, -1.48, 1.48, 2.56]:
            box((0, 0, z), (5.81, 4.28, 0.63), brass)
        box((0, 0, -3.21), (6.24, 4.56, 0.76), steel)
        arc((0, -2.24, 0), 1.13, 0.15, brass, n=8, vertical=True)
        star((0, -2.28, 0), 1.04, 0.46, azure, 4, vertical=True)
        cyl((0, 0, 2.93), 1.61, 11, bronze, 10)
    with layer("Press"):
        for j in [-1, 1]:
            cyl((7 * j, 25, -4), 1.63, 27, ink, 10, top=slate)
        box((0, 25, 22.9), (18, 6.4, 3), iron)
        box((0, 24, 21.9), (18.38, 7.4, 0.44), brass)
        cyl((0, 22, 20.94), 2.21, 4, iron, 12)
        for i in range(7):
            cyl((0, 22, 21.1 + i * 0.54), 2.29, 0.17, bronze, 12)
    with layer("Transport chains"):
        for j in [-1, 1]:
            for i in range(27):
                x = 19 * j
                y = 24 - i * 2.16
                z = 1.84 + 0.014 * (y + 2) ** 2
                with place((x, y, z), roll=(pi / 2 if i % 2 else 0)):
                    arc((0, 0, 0), 1.22, 0.21, bronze, n=11, sides=4)
    with layer("Gem seams"):
        for j in [-1, 1]:
            for i in range(13):
                x = j * rand(22.9, 26)
                y = rand(-26, 26)
                point_cut((x, y, 1), rand(1.24, 1.94), choice([azure, amethyst]))
        for x, y in [
            (-9, 14),
            (9, 4.5),
            (3, 4),
            (12, -11),
            (-11, -12.24),
            (1, -21),
            (-5, -8),
            (-15, 4),
        ]:
            point_cut((x, y, 0.26), rand(0.52, 1), choice([azure, amethyst]))
    with layer("Rails"):
        for y in [9, -4, -16]:
            for i in range(22):
                x = i * 1.57 - 16.48
                box((x, y, 1.42), (1.28, 3.8, 0.37), bronze)
            for j in [-1, 1]:
                box((0, y + j * 1.24, 1.78), (34, 0.33, 0.55), steel)
        for x, y in [(8, -4), (-7, 9), (11, -16)]:
            for i in [-1, 1]:
                beam((x + i, y - 1.62, 2.51), (x + i, y + 1.62, 2.51), 0.57, ink, 9)
            box((x, y, 2.94), (3.91, 2.88, 0.37), iron)
            for j in [-1, 1]:
                box((x + 1.89 * j, y, 3.77), (0.21, 2.93, 1.91), slate)
                box((x, y + 1.41 * j, 3.77), (3.91, 0.29, 1.91), bronze)
            point_cut((x, y, 3.23), 0.61, azure)
    with layer("Drifter_Cinders", glow="ffab36"):
        for i in range(303):
            glint((rand(-26, 26), rand(-28, 25), rand(0.24, 9.29)), rand(0.057, 0.19), brass)
