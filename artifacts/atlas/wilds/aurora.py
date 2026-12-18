"""The Emerald Sound, where winter light touches the fjord."""

from math import atan2, cos, hypot, pi, sin, sqrt, tau

from sculpt import (
    arc,
    beam,
    box,
    choice,
    cyl,
    glint,
    gold,
    ink,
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
    rng,
    rock,
    spire,
    star,
    strip,
    terrain,
    tint,
)

slate = "344668"
deep = "141d43"
pine = "125060"
snow = "c4f6fc"
lilac = "a3caf2"
wood = "8b4036"
oak = "4e2632"
bronze = "cb7a37"
red = "c83b3f"
mint = "40edc1"


def curtain(x):
    return 8.5 + 2.04 * sin(x * 0.26) + 1.8 * cos(0.11 * x), 39 + 6.52 * sin(x * 0.23)


def lights():
    last = None
    for i in range(221):
        x = i * 0.5 - 55
        z, y = curtain(x)
        t = rand(-0.3, 0.3)
        s = rand(6.2, 11.48)
        profile = [
            (0, "27ffd1"),
            (0.13, "5cfbb4"),
            (0.37, "38aabb"),
            (0.72, "4248a1"),
            (1, "1f2354"),
        ]
        row = [
            point((x + u * 3, y + u * 3, z + t + u * s), tint(c, rand(0.77, 1.14)))
            for u, c in profile
        ]
        if last:
            strip(last, row, False, True)
        last = row
    for i in range(108):
        x = rand(-46, 46)
        z, y = curtain(x)
        glint((x, y - 0.48, z + rand(-3, 3)), rand(0.086, 0.24), mint)


def stave(width, depth, z, h):
    # A tier of tarred timbers under a snow cap.
    x = width * 0.5
    y = depth * 0.5
    box((0, 0, z + 0.36 * h), (width, depth, 0.72 * h), wood)
    for j in [-1, 1]:
        for i in range(6):
            u = -y + 2 * y * i / 5
            box((j * x, u, z + 0.31 * h), (0.31, 0.34, 0.92 * h), oak)
        for side in [-1, 1]:
            beam(
                (j * x * 1.21, side * y * 1.22, z + 0.62 * h),
                (-j * 0.71, side * y * 1.22, z + 1.36 * h),
                0.21,
                bronze,
                5,
                0.16,
            )
        a = atan2(0.72 * h, 1.23 * x)
        with place((j * 0.61 * x, 0, z + 0.968 * h), roll=j * a):
            box((0, 0, 0), (hypot(1.32 * x, 0.78 * h), depth * 1.21, 0.36), pine)
            box((0, 0, 0.28), (hypot(1.33 * x, 0.81 * h), depth * 1.22, 0.27), snow)
        for i in range(4):
            u = (i - 1.5) * x * 0.47
            box((u, -y, z + 0.28 * h), (0.38, 0.24, 0.65 * h), oak)
        poly([(-x, j * y, z + 0.67 * h), (x, j * y, z + 0.67 * h), (0, j * y, z + 1.34 * h)], wood)
    beam((0, -y * 1.2, z + 1.39 * h), (0, y * 1.2, z + 1.39 * h), 0.29, bronze, 6)
    for j in [-1, 1]:
        p = (0, j * y * 1.2, z + 1.39 * h)
        line(
            [p, (0, j * (y * 1.2 + 0.42), p[2] + 0.12), (0, j * (y * 1.2 + 0.82), p[2] + 1)],
            0.19,
            bronze,
        )
        spire((0, j * (y * 1.2 + 0.73), p[2] + 0.74), 0.27, 0.54, gold, pearl)
    for j in [-1, 1]:
        box((j * x * 0.72, -y - 0.11, z + h * 0.27), (0.23 * x, 0.14, 0.41 * h), ink)
        with layer("Kilnlight", glow="ff8125"):
            box((j * x * 0.72, -y - 0.21, z + h * 0.26), (0.13 * x, 0.13, 0.36 * h), gold)


def hall():
    stave(10, 12, 1.2, 5.6)
    stave(6.61, 8, 7, 4.72)
    stave(4.1, 5, 11.99, 3.72)
    box((0, -6.07, 3.28), (3.71, 0.63, 4.46), oak)
    with layer("Kilnlight", glow="ff8125"):
        box((0, -6.45, 3.11), (2.31, 0.21, 3.54), gold)
    box((0, -6.64, 3.1), (0.15, 0.21, 3.61), oak)
    for j in [-1, 1]:
        beam((2.59 * j, -6.88, 4.72), (-0.41 * j, -6.88, 7.71), 0.29, bronze)
        spire((-0.39 * j, -6.88, 7.5), 0.29, 0.63, gold, pearl)
        for z in [2.71, 4.1]:
            box((j * 1.01, -6.65, z), (0.83, 0.15, 0.15), oak)
    for i in range(6):
        box((0, -7 - i * 0.58, 1.44 - i * 0.17), (4.86, 0.61, 0.39), wood)


def prow(j):
    p = [
        (5.81 * j, 0, 1.04),
        (7.24 * j, 0, 2.08),
        (7.7 * j, 0, 3.84),
        (7.43 * j, 0, 4.87),
        (8.72 * j, 0, 4.81),
    ]
    line(p, 0.36, bronze, 7)
    if j < 0:
        arc((-8.15, 0, 4.13), 0.73, 0.23, gold, 3.27, 6.6, 13, True)
    else:
        box((8.27, 0, 4.89), (1.23, 0.79, 0.67), gold)
        spire((7.71, 0, 5.06), 0.32, 1.03, bronze, pearl, lean=(-0.44, 0))
        beam((7.92, -0.39, 4.92), (7.92, -0.47, 4.92), 0.17, ink, 7)
        poly([(8.38, -0.24, 4.74), (8.82, -0.24, 4.74), (8.61, -0.24, 4.04)], pearl)
        for k in range(4):
            spire((7.46, 0, 4.49 - 0.58 * k), 0.28, 0.53, bronze, gold, 5, (-0.63, 0))


def boat():
    lathe(
        (0, 0, -0.41),
        [
            (0, 4.81, oak),
            (1.36, 6.31, wood),
            (1.54, 6.76, bronze),
            (1.76, 6.98, wood),
            (1.98, 7.04, oak),
            (2.11, 7.27, gold),
            (2.18, 6.91, oak),
            (1.71, 6.21, wood),
        ],
        18,
        aspect=0.29,
    )
    cyl((0, 0, 1.12), 0.147, 10, oak, 8, top=bronze)
    beam((-4.21, 0, 9.76), (4.21, 0, 9.76), 0.117, gold, 7)
    for j in [-1, 1]:
        prow(j)
        for i in range(9):
            x = (i - 4) * 1.29
            y = j * 2.02 * sqrt(1 - (x / 7.14) ** 2)
            for d, r, c in [
                (0, 0.66, bronze),
                (0.09, 0.54, red if i % 2 == 0 else pine),
                (0.16, 0.19, gold),
            ]:
                beam((x, y, 1.16), (x, y + (d + 0.16) * j, 1.16), r, c, 12)
            if i % 2 == 1:
                beam((x, y, 0.94), (x - 2, y + j * 3.34, -0.07), 0.079, bronze, 6)
                box((x - 1.93, y + j * 3.28, 0.08), (0.41, 1.32, 0.12), wood, j * 0.54)
        line([(7.07 * j, 0, 2.39), (0, 0, 10.51), (1.14 * j, 1.84, 1.64)], 0.043, oak, 4)
    for i in range(9):
        c = red if i % 2 == 0 else pearl

        def border(u):
            return [
                point(
                    (
                        u * (4.13 + 0.23 * k / 9),
                        -0.14 - 1.19 * sin(k * pi / 9),
                        9.64 - k * 0.68 - 0.17 * u * u,
                    ),
                    tint(c, 0.91 + 0.09 * cos(k * 0.49)),
                )
                for k in range(10)
            ]

        strip(border(i / 4.5 - 1), border((i + 1) / 4.5 - 1), False)
    beam((0, -1.19, 6.41), (0, -1.53, 6.41), 1.66, pine, 20)
    arc((0, -1.54, 6.41), 1.54, 0.092, gold, n=20, vertical=True)
    star((0, -1.61, 6.41), 1.34, 0.51, pearl, 8, vertical=True)
    poly([(0, 0, 11.1), (0, 0, 10.27), (-3.41, 0.13, 10.8)], red)


def tree(x, y, z, h):
    with place((x, y, z), rand(0, 1), h / 5):
        cyl((0, 0, 0), 0.23, 2.41, oak, 5)
        for i in range(3):
            r = 1.59 - i * 0.34
            lathe(
                (0, 0, 1 + i),
                [(0, r, deep), (0.44, r * 0.83, pine), (0.53, r * 0.98, lilac), (2.93, 0.05, snow)],
                7,
            )


def compose():
    def water(x, y, z):
        t = sin(y * 0.19 + x * 0.36) + cos(x * 0.37 - y * 0.12)
        return mix("192049", "24859e", 0.48 + 0.22 * t)

    terrain(lambda x, y: 0.1 * cos(x * 0.42 - y * 0.86), water, 54)
    with layer("Drifter_NorthernLights", glow="176265"):
        lights()
    with layer("Outer fjord"):
        ridges([deep, slate, "708bcd"], 44, 58, 18)
        # A distant face of rock hides the pale horizon through gaps in the peaks.
        lathe((0, 0, -2), [(0, 81, deep), (47, 83, "202451")], 49, cap=False)
        for i in range(34):
            x = -49 + i * 3.12
            h = rand(3, 9)
            lathe(
                (x, 31 + rand(-2, 2), 0),
                [(-3, 7, deep), (0.47 * h, 4, slate), (0.79 * h, 2.61, lilac), (h, 0.19, snow)],
                6,
                rand(0, tau),
            )
        for j in [-1, 1]:
            for i in range(22):
                x = rand(25, 41) * j
                y = rand(-27, 32)
                h = rand(2, 13)
                rock((x, y, 0.12), (rand(4, 6), 5, h), slate, 7)
                rock((x, y, 0.82 * h), (3.74, 4, h * 0.51), snow, 7, low=lilac)
    with layer("Longhouse"):
        rock((13, 20, -0.44), (13, 13, 2.51), snow, 16)
        with place((11, 22, 0), -0.26):
            hall()
        for p in [(18, 14, 0.64), (-20, 1, 0.51), (7, -14, 0.48)]:
            x, y, s = p
            rock((x, y, -0.21), (6.52, 6.18, 1.65), snow, 11)
            with place((x, y, 0.46), 0.41, s):
                stave(9, 10, 1, 5.81)
    with layer("Drifter_Longship", (-11, 21, 0.1)), place((-11, 21, -0.11), -0.18, 1.49):
        boat()
    with layer("Glacial groves"):
        for i in range(74):
            x = rand(18, 31) * choice([-1, 1])
            y = rand(-32, 29)
            if y > 8 and x < 0:
                continue
            rock((x, y, -0.51), (3.72, 3.63, 1.58), snow, 8)
            tree(x, y, 0.46, rand(3, 8))
        for x, y in [(5, 18), (4, 21), (7, 14), (11, -12), (3, -16), (-17, 4)]:
            tree(x, y, 0.63, rand(4, 7))
    with layer("Little landings"):
        for x, y, a in [(10, 9, -0.12), (-14, 0, 1.41), (6, -8, 2.78)]:
            with place((x, y, 0), a):
                for j in range(9):
                    box((0, j * 0.59 - 2.36, 0.58), (2.12, 0.55, 0.29), wood if j % 2 else oak)
                for j in (-1, 1):
                    for k in (-1, 1):
                        cyl((j, k * 1.82, -0.36), 0.18, 1.47, oak, 6)
                        cyl((j, k * 1.82, 1.11), 0.24, 0.14, snow, 6)
                    cyl((j, -1.82, 1.2), 0.11, 0.85, oak, 6)
                    with layer("Kilnlight", glow="ff8125"):
                        cyl((j, -1.82, 2), 0.24, 0.54, gold, 6)
                    cyl((j, -1.82, 2.52), 0.37, 0.28, bronze, 6, 0.06)
    with layer("Floe"):
        for i in range(147):
            x = rand(-24, 24)
            y = rand(-27, 14)
            if abs(x) < 11 and rng.random() < 0.69:
                continue
            r = rand(0.36, 2.7)
            cyl(
                (x, y, -0.31),
                r,
                0.44 + rand(0.08, 0.26),
                lilac,
                6,
                r * 0.93,
                rand(0, tau),
                0.61,
                snow,
            )
    with layer("Reflections", glow="175458"):
        for i in range(331):
            x = rand(-21, 21)
            y = rand(-22, 17)
            c = mix("277b9b", mint, 0.52 + 0.43 * sin(x * 0.41 + y * 0.17))
            poly(
                [(x, y, 0.13), (x + rand(0.45, 3.3), y + 0.14, 0.14), (x + 0.43, y + 0.28, 0.13)], c
            )
    with layer("Drifter_Snowfall", glow="9fc5eb"):
        for i in range(222):
            glint((rand(-28, 28), rand(-28, 27), rand(1, 9.53)), rand(0.057, 0.15), snow)
