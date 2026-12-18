"""Snowbell Pass. The gondolas trace two parallel cables above a slalom run."""

from studio import (
    at,
    beam,
    box,
    cos,
    cyl,
    disk,
    flat,
    garland,
    gold,
    hills,
    ivory,
    layer,
    line,
    math,
    pi,
    pick,
    pine,
    r,
    radial,
    rect,
    rock,
    sin,
    slab,
    tau,
    timber,
    wall,
)

snow = "e7f3ff"
frost = "b4d6e4"
berry = "d83938"
cedar = "985536"
coal = "374055"
ice = "78bacf"


def height(x, y):
    return 0.096 * (y + 16) + min(7, max(0, abs(x) - 20) * 0.235)


def piste():
    with layer("Snowpack"):
        rect(0, 0, -3.2, 300, 300, frost)
        for i in range(-22, 22):
            for j in range(-12, 22):
                t = []
                for u, v in ((0, 0), (1, 0), (1, 1), (0, 1)):
                    x = 4 * (i + u)
                    y = 4 * (j + v)
                    t.append((x, y, height(x, y)))
                if j < -9:
                    continue
                col = (
                    pick(["ccdee8", "cedfea", "ccdfed", "d4e5ee"])
                    if abs(i) < 5
                    else pick(["c2d8e7", "bdd6e7", "cde5ed"])
                )
                flat(t, col)
        for _ in range(185):
            x = r(-27, 27)
            y = r(-20, 25)
            disk(x, y, height(x, y) + 0.018, r(0.08, 0.24), snow, 6, 0.5)
    with layer("Slalom"):

        def run(t):
            return (7.3 * sin(2.37 * t + 1.28) + t * 1.52, t * 9)

        def point(t, d, shift):
            x, y = run(t)
            dx, dy = run(t + 0.001)
            a = math.atan2(dy - y, dx - x) - 0.5 * pi
            x += d * cos(a)
            y += d * sin(a)
            return (x, y, height(x, y) + shift)

        for d, w, c, shift in [
            (0, 1.86, "a4cbe4", 0.055),
            (0, 1.74, "c6deef", 0.077),
            (-0.34, 0.083, "8ebfda", 0.095),
            (0.34, 0.083, "8ebfda", 0.095),
        ]:
            knots = [
                (point(i / 32, d - w, shift), point(i / 32, d + w, shift)) for i in range(-109, 90)
            ]
            for (a, b), (u, v) in zip(knots, knots[1:]):
                flat([a, b, v, u], c)
        for i in range(-2, 3):
            t = i * pi / 2.37
            x, y = run(t)
            with at(x, y, height(x, y)):
                c = berry if i % 2 else "3268ae"
                for s in [-1, 1]:
                    cyl(1.54 * s, 0, -0.13, 0.078, 2.36, c, 6)
                    cyl(1.54 * s, 0, 2.23, 0.115, 0.16, coal, 6)
                box(0, 0, 1.48, 3.12, 0.06, 0.72, c)
                box(0, 0, 1.78, 1, 0.09, 0.13, snow)
                box(0, 0, 1.56, 0.15, 0.09, 0.57, snow)
        prev = None
        for i in range(18):
            x = -14.75 + 0.53 * cos(i * 0.6)
            y = i * 1.7 - 18
            z = height(x, y)
            beam((x, y, z), (x, y, z + 1.42), 0.123, timber)
            if prev is not None:
                for dz in [0.47, 1.16]:
                    a, b, c = prev
                    beam((a, b, c + dz), (x, y, z + dz), 0.19, cedar)
            prev = (x, y, z)
    with layer("Glacier tarn"):
        for i, (a, c) in enumerate([(6.8, snow), (6.3, frost), (6.1, ice)]):
            disk(13.4, -11, 1.16 + i * 0.065, a, c, 30, 0.85)
        for i in range(32):
            t = i * tau / 32
            x = 13.4 + 6.06 * cos(t)
            y = -11 + 5.36 * sin(t)
            rock(x, y, 1.14, 0.97, 0.85, r(0.45, 0.91), pick([snow, frost, "cadbe3"]))
        for i in range(36):
            a = r(0, tau)
            k = r(0, 4.6)
            disk(13.4 + k * cos(a), -11 + 0.81 * k * sin(a), 1.314, r(0.42, 1.3), "b0e6f2", 7, 0.12)
        for i in (-1, 1):
            for x in (-1, 1):
                beam((13.4 + x, -11 + 3.2 * i, 1.3), (13.4 + x, -11 + 3.2 * i, 2.18), 0.13, berry)
            beam((12.4, -11 + 3.2 * i, 2.18), (14.4, -11 + 3.2 * i, 2.18), 0.13, berry)


def chalet(x, y, k, rot=0, grand=False):
    with at(x, y, height(x, y) - 1.12, rot, k):
        box(0, 0, -2, 10.2, 7.3, 3.41, coal)
        wall([(-5, 1.4), (5, 1.4), (5, 7), (0, 11), (-5, 7)], -3.5, 7, cedar)
        box(0, 0, 1.41, 10.06, 7.1, 3.23, "efcc9e")
        for j in range(8):
            box(0, 0, 4.47 + 0.32 * j, 10.12, 7.18, 0.085, timber)
        for s in [-1, 1]:
            pts = [(0, 11.32), (s * 6.4, 6.27), (s * 6.4, 6.65), (0, 11.7)]
            if s < 0:
                pts.reverse()
            wall(pts, -4.84, 9.38, coal)
            wall([(u, v + 0.42) for u, v in pts], -4.96, 9.66, snow)
            beam((0, -5, 11.84), (s * 6.4, -5, 6.83), 0.23, berry)
            box(3.85 * s, -4.12, -0.12, 0.27, 0.27, 8.38, timber)
            beam((3.85 * s, -4.17, 6.39), (1.29 * s, -4.17, 9.6), 0.27, timber)
        for a in range(-4, 5, 2):
            for b in [1.83, 5.06]:
                if not a and b < 5:
                    continue
                box(a, -3.67, b, 1.31, 0.29, 1.47, timber)
                box(a, -3.81, b + 0.1, 1.07, 0.17, 1.25, "384e65")
                box(a, -3.93, b + 0.1, 0.083, 0.11, 1.25, ivory)
                box(a, -3.93, b + 0.76, 1.07, 0.11, 0.093, ivory)
        for s in [-1, 1]:
            for y1 in (-2, 0, 2):
                box(5.04 * s, y1, 2.01, 0.25, 1.29, 1.64, coal)
                box(5.21 * s, y1, 2.79, 0.12, 1.29, 0.12, ivory)
        box(0, -4.04, 4.17, 10.62, 1.45, 0.26, timber)
        for j in range(22):
            box((j - 10.5) * 0.49, -4.73, 4.41, 0.21, 0.18, 0.99, cedar)
        box(0, -4.73, 5.32, 10.73, 0.29, 0.19, timber)
        box(0, -4.73, 5.51, 10.76, 0.33, 0.11, snow)
        box(0, -3.67, 0.91, 1.68, 0.29, 3.12, timber)
        box(0, -3.83, 0.91, 1.32, 0.11, 2.81, berry)
        for j in range(4):
            box(0, -5.45 + j * 0.46, -1, 2.78 - j * 0.09, 1, 1.46 + j * 0.33, coal if j else snow)
        box(-2.97, 0.93, 7, 1.19, 1.32, 3.84, coal)
        box(-2.97, 0.93, 10.81, 1.51, 1.63, 0.42, snow)
        with at(0, -3.86, 8.6, pi / 2, axis="X"):
            cyl(0, 0, -0.39, 1.58, 0.41, timber, 16)
            cyl(0, 0, 0, 1.38, 0.06, berry, 16)
            radial(0, 0, 0.08, 1.19, 8, snow)
            disk(0, 0, 0.11, 0.29, gold)
        if grand:
            box(0, 2.28, 10, 2.63, 2.63, 3.53, timber)
            box(0, 2.28, 11.51, 2.78, 2.78, 0.97, coal)
            for s in [-1, 1]:
                for b in [-1, 1]:
                    box(s * 1.21, 2.28 + b * 1.21, 11.46, 0.28, 0.28, 1.19, gold)
            cyl(0, 2.28, 12.82, 2.96, 3.66, berry, 4, 0.23, pi / 4)
            cyl(0, 2.28, 13.59, 2.62, 3.26, snow, 4, 0.19, pi / 4)
            cyl(0, 2.28, 16.79, 0.089, 2.46, timber, 6)
            flat([(0, 2.28, 17.47), (2.61, 2.28, 18.26), (0, 2.28, 19.26)], berry)


def gondola(name, y, c):
    with layer(name, (0, y, 8.2)), at(0, y, 8.2, math.atan(0.5)):
        beam((0, 0, 0), (0, 0, -1.04), 0.15, coal)
        box(0, 0, -0.1, 0.92, 0.24, 0.21, coal)
        outline = [
            (-1.05, -1.04),
            (1.05, -1.04),
            (1.41, -0.64),
            (1.41, 0.64),
            (1.05, 1.04),
            (-1.05, 1.04),
            (-1.41, 0.64),
            (-1.41, -0.64),
        ]
        slab(outline, -3.56, 0.73, c)
        slab(outline, -2.83, 1.62, "304960")
        slab(outline, -1.21, 0.29, c)
        slab([(x * 0.8, v * 0.8) for x, v in outline], -3.86, 0.3, coal)
        for x, v in outline:
            box(x, v, -2.86, 0.12, 0.12, 1.68, c)
        for s in [-1, 1]:
            box(0, 1.04 * s, -2.86, 0.11, 0.11, 1.67, ivory)
            box(0, 1.04 * s, -2.92, 2.14, 0.07, 0.094, ivory)
            box(1.41 * s, 0, -2.92, 0.07, 1.34, 0.094, ivory)


def ski():
    hills(56, 4, ["6a7da2", "88a5be", "7284a2"], True)
    piste()
    with layer("Pine ridges"):
        for s in [-1, 1]:
            for i in range(115):
                x = s * r(16, 54)
                y = r(-34, 42)
                if 14 < y < 31 and abs(x) < 32:
                    continue
                if abs(x) < 23 and abs(y - 4 - 0.5 * x) < 4.53:
                    continue
                if abs(abs(x) - 26) < 6.3 and abs(y - 1.2) < 5.84:
                    continue
                if x > 0 and x < 21 and -18 < y < -5:
                    continue
                pine(x, y, height(x, y) - 0.39, r(2.73, 8.51), True)
            for i in range(47):
                x = r(-44, 44)
                y = r(31, 53)
                pine(x, y, height(x, y) - 0.53, r(5.92, 12.71), True)
        for i in range(24):
            x = pick([-1, 1]) * r(11.6, 16.1)
            y = r(-21, 18)
            if x > 0 and (-19 < y < -4 or 7 < y < 18):
                continue
            if abs(y - 4 - 0.5 * x) < 4.45:
                continue
            pine(x, y, height(x, y) - 0.25, r(2.2, 5.5), True)
    with layer("Piste markers"):
        for x, y in [(-17, -11), (13, 5), (-12, 9)]:
            with at(x, y, height(x, y)):
                cyl(0, 0, -0.28, 0.13, 3.46, timber, 7)
                cyl(0, 0, 3.18, 0.24, 0.31, snow, 7, 0.04)
                for i in range(2):
                    with at(0, -0.2, 2.48 - i * 0.61, i * pi):
                        wall(
                            [(-1.3, 0), (1, 0), (1.51, 0.26), (1, 0.52), (-1.3, 0.52)],
                            -0.09,
                            0.18,
                            berry if i else "22629b",
                        )
                        for side in [-1, 1]:
                            wall(
                                [
                                    (side * 0.35 - 0.3, 0.1),
                                    (side * 0.35 + 0.3, 0.1),
                                    (side * 0.35, 0.43),
                                ],
                                -0.13,
                                0.26,
                                snow,
                            )
        for x, y, rot in [(-10, -11, 0.23), (-9.1, -14, -0.32), (15.14, 4, 0.5), (17.21, 3, 0.82)]:
            with at(x, y, height(x, y) + 0.14, rot):
                for side in (-1, 1):
                    line(
                        [
                            (side * 0.54, -1.31, -0.08),
                            (side * 0.54, 1.1, 0.13),
                            (side * 0.54, 1.51, 0.58),
                        ],
                        0.12,
                        coal,
                    )
                    for j in [-1, 1]:
                        box(0.54 * side, 0.84 * j, 0, 0.12, 0.12, 0.53, timber)
                for i in range(-2, 3):
                    box(0.26 * i, 0, 0.42, 0.23, 2.41, 0.14, berry if abs(i) == 2 else gold)
    with layer("Chalet village"):
        chalet(0, 24.6, 1.125, grand=True)
        for s in [-1, 1]:
            chalet(s * 15.7, 23, 0.99, -0.16 * s)
            chalet(s * 25.9, 21, 0.79, -0.42 * s)
            chalet(s * 26, 1.2, 0.84, -0.51 * s)
            for x in [8, 18]:
                pine(s * x, 17, height(s * x, 17) - 0.28, 6.43, True)
        garland(-18, 0, 17.5, 9.38, 2.7, [berry, snow, "386699", gold])
        garland(0, 18, 17.5, 9.38, 2.7, [berry, snow, "386699", gold])
        for x in [-18, 0, 18]:
            cyl(x, 17.5, 2, 0.13, 7.72, cedar)
    with layer("Lift"):
        for v in [-1.6, 1.6]:
            beam((-20, -6 + v, 6.2), (20, 14 + v, 10.2), 0.073, coal)
        for s in [-1, 1]:
            x = s * 20
            y = 4 + s * 10
            z = 8.2 + s * 2
            with at(x, y, z):
                box(0, 0, -6.7, 0.48, 0.48, 6.75, coal)
                box(0, 0, -0.24, 0.38, 4.53, 0.27, coal)
                for k in [-1, 1]:
                    beam((0, 0, -2.36), (0, k * 1.6, -0.16), 0.18, coal)
                    box(0, k * 1.6, -0.24, 0.93, 0.56, 0.46, berry)
    gondola("GondolaA", 2.4, berry)
    gondola("GondolaB", 5.6, "f1a72d")
