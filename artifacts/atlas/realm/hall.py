"""The Feast of Lanterns, court of the Orrery Queen."""

from studio import (
    acorn,
    at,
    beam,
    box,
    cos,
    cyl,
    disk,
    flat,
    gold,
    ivory,
    layer,
    line,
    pi,
    pick,
    placard,
    r,
    radial,
    rect,
    ring,
    sin,
    tau,
    timber,
    wall,
)

brass = "b57432"
onyx = "2c344a"
navy = "293f63"
blue = "44658f"
crimson = "9e283c"
rose = "c04447"
glaze = ["67c0ce", "60c4da", "558ab9", "386699", "488ab3", "8cd0cb"]
chisel = "ac9786"
stone = "dcc19c"


def arch(x, y, z, w, h, c):
    b = w / 2

    def arc(i):
        return (x + b * cos(pi * i / 12), z + h - b + sin(pi * i / 12) * b)

    wall([(x - b, z), (x + b, z), *[arc(i) for i in range(13)]], y, 0.16, c)


def rose_window(x, y, z, a, n):
    with at(x, y, z, pi / 2, a, "X"):
        for i, (radius, color) in enumerate(
            [(1.15, onyx), (1.07, ivory), (1.03, brass), (0.98, onyx), (0.93, navy)]
        ):
            cyl(0, 0, i * 0.034, radius, 0.03, color, 36)
        for j in range(n):
            with at(rot=j * tau / n):
                width = 1.72 / n
                disk(0.785, 0, 0.18, 0.149, pick(glaze), 8)
                flat(
                    [(0.29, 0, 0.188), (0.6, -width, 0.188), (0.92, 0, 0.188), (0.6, width, 0.188)],
                    "93e4ce",
                )
                flat(
                    [
                        (0.41, 0, 0.19),
                        (0.6, -width * 0.77, 0.19),
                        (0.84, 0, 0.19),
                        (0.6, width * 0.77, 0.19),
                    ],
                    "4677b4",
                )
                disk(0.586, 0, 0.195, 0.079, "f6b774", 8)
                disk(1, 0, 0.20, 0.035, ivory, 6)
                with at(rot=pi / n):
                    beam((0.2, 0, 0.20), (0.972, 0, 0.20), 0.028, brass)
        cyl(0, 0, 0.195, 0.36, 0.06, gold, 24)
        disk(0, 0, 0.26, 0.319, blue, 24)
        radial(0, 0, 0.27, 0.321, 8, ivory, 0.46)
        disk(0, 0, 0.29, 0.081, gold, 16)


def pane(x, y, z, w, h, minor=False):
    with at(x, y, z):
        arch(0, 0, -0.25, w + 0.72, h + 0.71, stone)
        arch(0, -0.08, -0.15, w + 0.32, h + 0.34, onyx)
        arch(0, -0.2, 0, w, h, "5895b9")
        n = 3 if minor else 4
        gap = w / n
        for i in range(n):
            xx = (i - (n - 1) / 2) * gap
            t = h - w * 0.63 - abs(xx) * 0.66
            arch(xx, -0.32, 0, gap - 0.034, t, navy)
            arch(xx, -0.4, 0.1, gap * 0.81, t - 0.35, pick(glaze))
            for j in range(4):
                center = 0.6 + (j + 0.5) * (t - 1.58) / 4
                ydim = (t - 1.58) / 8
                wall(
                    [
                        (xx - gap * 0.345, center),
                        (xx, center - ydim),
                        (xx + gap * 0.345, center),
                        (xx, center + ydim),
                    ],
                    -0.451,
                    0.045,
                    pick(glaze),
                )
                if j % 2 == 0:
                    box(xx, -0.49, center - 0.18, 0.245, 0.11, 0.4, "ffd986")
            if i:
                box(xx - gap * 0.5, -0.45, 0, 0.106, 0.17, t - 0.45, brass)
        box(0, -0.48, -0.31, w + 0.7, 0.8, 0.48, chisel)
        rose_window(0, -0.49, h - w * 0.38, w * 0.244, 8)


def pier(x, y, h, a=1):
    with at(x, y, scale=(a, a, h / 19)):
        box(0, 0, 0, 2.43, 2.43, 0.52, onyx)
        box(0, 0, 0.52, 2.18, 2.18, 0.37, gold)
        cyl(0, 0, 0.89, 1.24, 1.12, navy, 8, 0.87)
        cyl(0, 0, 2, 0.86, 14.6, chisel, 10)
        for i in range(8):
            with at(rot=tau * i / 8):
                cyl(0.84, 0, 2, 0.21, 14.7, stone, 6)
                cyl(0.84, 0, 16.7, 0.255, 0.46, gold, 6)
        for k in (2.14, 4.38, 12.78, 16.68):
            cyl(0, 0, k, 1.081, 0.21, brass, 10)
        cyl(0, 0, 16.98, 1.02, 1.45, stone, 8, 1.62)
        box(0, 0, 18.4, 3.17, 3.17, 0.6, gold)


def banner(x, y, z, c):
    with at(x, y, z):
        beam((-1.52, 0, 6), (1.52, 0, 6), 0.14, gold)
        placard(0, 0, 0, 2.52, 5.98, brass)
        placard(0, -0.05, 0.18, 2.25, 5.8, c)
        with at(0, -0.104, 3.45, pi / 2, axis="X"):
            ring(0, 0, 0, 0.82, 0.056, "f7bf4c")
            radial(0, 0, 0.022, 1, 6, ivory)
        wall([(-0.26, 1.5), (0, 0.51), (0.26, 1.5), (0, 2.1)], -0.112, 0.04, gold)


def arches(x, y, z, span, h):
    for s in (-1, 1):

        def point(i):
            return (x + s * span * 0.5 * cos(i * pi / 18), y, z + h * sin(i * pi / 20))

        for i in range(9):
            a = point(i)
            b = point(i + 1)
            beam(a, b, 0.72, pick([stone, chisel]))
            beam((a[0], y - 0.23, a[2] - 0.28), (b[0], y - 0.23, b[2] - 0.28), 0.22, gold)
        # Rib sweeps out of the gallery toward the open nave.
        line(
            [
                (x + s * span * 0.5 * (1 - (j / 9) ** 2), y - 2.6 * (j / 9) ** 2, z + h * j / 9)
                for j in range(10)
            ],
            0.42,
            chisel,
        )
    beam((x, y, z + h), (x, y - 2.72, z + h), 0.38, gold)
    acorn(x, y - 2.62, z + h - 0.36, 0.43)


def candle(x, y, z, k=1):
    with at(x, y, z, scale=k):
        cyl(0, 0, 0, 0.19, 0.11, brass, 7, 0.26)
        cyl(0, 0, 0.11, 0.123, 0.77, "ffe5af", 7)
        cyl(0, 0, 0.9, 0.063, 0.23, "ffc236", 5, 0.016)


def feast(x, y):
    with at(x, y):
        for s in (-1, 1):
            box(2.23 * s, 0, 0.65, 0.73, 12.2, 0.27, "914f34")
            for j in (-5.6, 0, 5.6):
                box(2.23 * s, j, 0, 0.69, 0.24, 0.66, timber)
                box(1.1 * s, j, 0, 0.32, 0.49, 1.54, timber)
        box(0, 0, 1.57, 3.18, 13, 0.31, timber)
        box(0, 0, 1.88, 3.11, 12.9, 0.06, "ffe6bd")
        box(0, 0, 1.94, 1.12, 13.12, 0.026, crimson)
        for s in (-1, 1):
            box(0, s * 6.52, 0.54, 1.12, 0.085, 1.41, crimson)
            box(0, s * 6.54, 0.72, 1.15, 0.09, 0.1, gold)
            for i in range(7):
                px = s * 0.985
                py = (i - 3) * 1.76
                cyl(px, py, 1.94, 0.528, 0.093, brass, 12, 0.588)
                disk(px, py, 2.041, 0.452, ivory, 12)
                cyl(px, py + 0.73, 1.94, 0.07, 0.34, gold, 6)
                cyl(px, py + 0.73, 2.24, 0.105, 0.24, gold, 8, 0.18)
                disk(px, py + 0.73, 2.49, 0.147, crimson, 8)
                box(px, py - 0.68, 1.96, 0.66, 0.074, 0.07, onyx)
        for i in range(-3, 4):
            py = 1.75 * i
            if i % 2 == 0:
                candle(0, py, 1.972)
            else:
                cyl(0, py, 1.97, 0.396, 0.27, brass, 10, 0.555)
                for j in range(8):
                    cyl(
                        r(-0.22, 0.22),
                        py + r(-0.31, 0.31),
                        2.23,
                        0.213,
                        r(0.11, 0.44),
                        pick([rose, "96a33f", "f6ac3c"]),
                        6,
                        0.12,
                    )


def lantern(x, y, z, k):
    with at(x, y, z, scale=k):
        cyl(0, 0, 0, 0.58, 0.35, onyx)
        cyl(0, 0, 0.34, 0.44, 0.54, gold, 8, 0.14)
        cyl(0, 0, 0.85, 0.13, 2.41, brass, 8, 0.17)
        cyl(0, 0, 3.25, 0.37, 0.14, gold)
        for i in [-1, 0, 1]:
            side = 0.73 * i
            beam((0, 0, 3.3), (side, 0, 3.7), 0.095, gold)
            candle(side, 0, 3.7, 1.17 if not i else 0.86)


def throne():
    with layer("Sanctuary"):
        for i in range(8):
            box(0, 17.3 + i * 0.38, i * 0.31, 20 - i * 0.43, 10.1 - i * 0.76, 0.33, stone)
            box(0, 17.3 + i * 0.38, 0.33 + i * 0.31, 8.04, 10.1 - i * 0.76, 0.028, crimson)
        platform = 2.53
        box(0, 20.52, platform, 6.73, 3.78, 0.47, onyx)
        box(0, 20.52, platform + 0.46, 5.06, 3.27, 0.53, brass)
        box(0, 20.52, 3.52, 4.14, 2.32, 0.6, rose)
        for i in (-1, 1):
            box(i * 2, 20.47, 3.42, 0.36, 2.34, 1.48, gold)
            acorn(i * 2, 19.46, 4.9, 0.36)
        wall([(-2.2, 3), (2.2, 3), (2.2, 7.8), (0, 10), (-2.2, 7.8)], 21.27, 0.38, gold)
        wall([(-1.86, 3), (1.86, 3), (1.86, 7.63), (0, 9.28), (-1.86, 7.63)], 21.17, 0.18, crimson)
        for j in range(-4, 5):
            cyl(j * 0.68, 21.93, 3.04, 0.205, 8.5 - abs(j) * 0.65, gold, 7)
            acorn(j * 0.68, 21.93, 11.4 - abs(j) * 0.65, 0.39)
        for x in [-7, 7]:
            lantern(x, 18.03, 2.53, 1.36)
        with layer("Pendulum", (0, 21.01, 9.22)):
            cyl(0, 21.01, 6, 0.085, 3.22, brass)
            with at(0, 21.01, 6, pi / 2, axis="X"):
                cyl(0, 0, -0.15, 0.88, 0.26, brass, 16)
                disk(0, 0, 0.125, 0.76, navy, 16)
                radial(0, 0, 0.15, 0.68, 8, ivory)


def hall():
    with layer("Porphyry and marble"):
        rect(0, 0, -0.06, 280, 280, onyx)
        for i in range(-15, 16):
            for j in range(-17, 14):
                color = (
                    pick(["7d7479", "837882", "726e7b"])
                    if (i + j) % 2
                    else pick(["a79b99", "b9a895", "c7b397"])
                )
                rect(2 * i, 2 * j, 0, 1.97, 1.97, color)
                if (i + j) % 2:
                    disk(2 * i, 2 * j, 0.009, 0.45, "ada299", 4)
        rect(0, 0, 0.04, 8.2, 61, crimson)
        for s in (-1, 1):
            rect(s * 3.84, 0, 0.044, 0.24, 61, gold)
            rect(s * 3.4, 0, 0.044, 0.11, 61, gold)
        for j in range(-10, 9):
            radial(0, j * 2.83, 0.049, 1.29, 4, rose, 0.6)
            radial(0, j * 2.83, 0.052, 0.73, 4, gold, 0.5)
        for i, (a, col) in enumerate(
            [(8.78, onyx), (8.61, gold), (8.47, blue), (7.34, gold), (7.18, navy), (6.78, onyx)]
        ):
            disk(0, 0, 0.059 + 0.005 * i, a, col, 64)
        for j in range(32):
            with at(rot=j * tau / 32):
                radial(0, 7.92, 0.096, 0.49, 4, ivory, 0.46)
                flat(
                    [(0, 6.9, 0.101), (-0.48, 5.61, 0.101), (0, 2.83, 0.101), (0.48, 5.61, 0.101)],
                    gold if j % 2 else blue,
                )
        ring(0, 0, 0.112, 4.41, 0.15, gold, 64)
        radial(0, 0, 0.122, 5.7, 8, gold, 0.42)
        radial(0, 0, 0.13, 5.16, 8, crimson, 0.39)
        radial(0, 0, 0.137, 2.96, 8, ivory, 0.42)
    with layer("Nave"):
        box(0, 25.49, 0, 67, 1.5, 29, "695866")
        box(0, 24.31, 0.07, 64, 0.93, 4.7, "4f3440")
        for h in (1.15, 4.41, 23.21):
            box(0, 23.87, h, 64, 0.95, 0.35, gold)
        for i in [-2, -1, 1, 2]:
            x = 12.5 * i
            pane(x, 24.39, 5.41, 7.26, 14.22)
            arches(x, 22.2, 15.4, 12.5, 8.14)
        rose_window(0, 24.43, 16.81, 5.54, 12)
        arches(0, 22.2, 16.79, 12.5, 7.82)
        for i in [0, 1]:
            for side in (-1, 1):
                x = (i + 0.5) * 12.5 * side
                pier(x, 22.86, 16.38)
                banner(x, 21.75, 6.86, crimson if not i else blue)
    with layer("West and east galleries"):
        for s in [-1, 1]:
            with at(28.2 * s, 0, 0, -s * pi / 2):
                box(0, 1, 0, 54, 1.69, 26, "6b5664")
                for i in range(-3, 3):
                    u = (i + 0.5) * 8.5
                    pane(u, -0.17, 4.26, 4.77, 13.92, True)
                    arches(u, -1.96, 15.2, 8.5, 6.13)
                    banner(u, -1.4, 1.8, blue)
                    pier(i * 8.5, -1.54, 16.18, 0.88)
                for h in (0.52, 3.81, 19.14, 24):
                    box(0, -0.23, h, 54, 1.39, 0.42, gold if h < 4 else stone)
    with layer("Banquet"):
        for s in [-1, 1]:
            for y in (5.06, -9.26):
                feast(14.62 * s, y)
                feast(21.22 * s, y)
            for y in (-16.4, -1.99, 12.2):
                lantern(10.03 * s, y, 0, 1.09)
                lantern(23.69 * s, y, 0, 1.41)
    throne()
