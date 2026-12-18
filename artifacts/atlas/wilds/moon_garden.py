"""Midnight at the Lunar Conservatory."""

from math import cos, sin, tau

from sculpt import (
    arc,
    band,
    beam,
    choice,
    circ,
    cyl,
    face,
    feather,
    glint,
    gold,
    lathe,
    layer,
    mix,
    pearl,
    place,
    point,
    rand,
    ridges,
    rng,
    rock,
    spire,
    star,
    strip,
    terrain,
)

slate = "333364"
slate2 = "625690"
petal = "ffb1e9"
violet = "ab78e8"
lake = "1888ab"
mint = "76f5d3"
gilt = "ffd98b"
flax = "ffc850"
jade = "4fd3ae"
blush = "e24496"


def water(x, y, z):
    k = 0.53 + 0.24 * sin(0.12 * y - 0.32 * x) + 0.16 * cos(x * 0.67 + y * 0.23)
    return mix("1c244c", "196c9f", k)


def crescent():
    # Outer and inner arcs meet at the two horns. Inlaid edges frame a broad concave band.
    def profile(t, d, y):
        # Match the ends exactly and tip the horns.
        outer = 1.04 + t * (tau - 2.08)
        inset = 1.55 + t * (tau - 3.1)
        vx = (cos(inset) - cos(1.55)) * sin(1.04) / sin(1.55)
        return (
            7.22 * (cos(outer) * (1 - d) + (cos(1.04) + vx) * d),
            y,
            7.22 * (sin(outer) * (1 - d) + sin(inset) * sin(1.04) / sin(1.55) * d),
        )

    edges = [
        (0, 0.49, bronze),
        (0, -0.54, gold),
        (0.08, -0.59, gilt),
        (0.48, -0.96, "ffffcb"),
        (0.9, -0.59, gilt),
        (1, -0.54, gold),
        (1, 0.49, bronze),
        (0, 0.49, bronze),
    ]
    last = None
    for d, y, c in edges:
        row = [point(profile(i / 52, d, y), c) for i in range(53)]
        if last:
            strip(last, row, False, True)
        last = row
    for j in range(9):
        p = profile(0.16 + j * 0.085, 0.48, -1.03)
        star(p, 0.54 if j % 2 == 0 else 0.29, 0.11, "c7774e", 4, vertical=True)
    with layer("Starfire", glow="ffcb53"):
        star((1.9, -0.43, 0.41), 2.53, 0.63, pearl, 4, vertical=True)
        arc((1.9, -0.45, 0.41), 1.71, 0.065, gilt, vertical=True)
        for j in range(3):
            glow = (5.06 - j * 1.11, -0.5, 2.67 + j * 0.91)
            glint(glow, 0.44 + j * 0.18, pearl)


bronze = "b66a4a"


def shrine():
    with place((0, 22, 0)):
        for i in range(4):
            r = 8.1 - i * 0.91
            lathe(
                (0, 0, i * 0.71),
                [
                    (0, r, slate),
                    (0.56, r, slate2),
                    (0.64, r + 0.17, bronze),
                    (0.78, r + 0.17, gilt),
                ],
                16,
            )
        for i in range(7):
            x = (i - 3) * 0.96
            spire((x, 1, 3), 0.64, 4.33 - abs(x) * 0.61, slate, violet)
        with place((0, 0, 11.11), pitch=-0.13, roll=-0.33), layer("Moon silver", glow="a16824"):
            crescent()
        for i in [1, -1]:
            p = (i * 8.2, 0.23, 1)
            lathe(
                p,
                [
                    (0, 1.42, slate),
                    (0.84, 1.37, gold),
                    (1.28, 0.96, slate2),
                    (5, 0.58, slate),
                    (5.21, 0.86, gold),
                    (5.82, 1.5, slate2),
                    (6.06, 1.47, gold),
                ],
                8,
            )
            with layer("Starfire", glow="ffcb53"):
                rock((p[0], p[1], 7.9), (1.12, 1.12, 1.23), gilt, 10, jitter=0.05)
            for k in range(6):
                feather(
                    (p[0], p[1], 7), circ((p[0], p[1], 7), 1.45, tau * k / 6, 2), 0.55, gold, pearl
                )


def willow(x, y, s):
    with place((x, y, 0.18), rand(-0.44, 0.44), s):
        lathe(
            (0, 0, 0),
            [
                (0, 2.11, "172447"),
                (1.73, 0.91, "5e375d", (0.71, 0.28)),
                (4, 0.66, "9f638b", (-0.32, 0.26)),
                (7, 0.36, "634670", (-1.21, 0)),
            ],
            8,
            twist=0.18,
        )
        for i in range(6):
            a = i * 2.398
            p = circ((0, 0, 0), rand(2.13, 3.63), a, rand(5.36, 9.36))
            q = circ(p, 1.02, a, -0.58)
            beam((-0.63, 0.34, 4.32), q, 0.47, slate, 6, 0.17, slate2)
            rock(p, (3.68, 3.28, 2.36), choice(["955bba", "d879be", "8a72c9"]), 8, low="443070")
            for j in range(7):
                t = rand(0, tau)
                u, v, w = circ(p, rand(1.45, 2.58), t, 0.38)
                h = rand(3, 6)
                lathe(
                    (u, v, w),
                    [
                        (-h, 0.035, "ddb4fd"),
                        (-h * 0.38, 0.38, "9157b5", (0.33, -0.09)),
                        (0, 0.67, "513076"),
                    ],
                    5,
                )
                if j % 3 == 0:
                    with layer("Starfire", glow="ffcb53"):
                        glint((u, v, w - h), 0.29, gilt)


def mushroom(p, s, c):
    with place(p, rand(0, tau), s):
        lathe(
            (0, 0, 0),
            [
                (0, 0.81, slate),
                (0.94, 0.42, violet),
                (2.16, 0.32, petal, (0.24, 0.29)),
                (3.18, 0.69, pearl),
            ],
            9,
        )
        lathe(
            (0, 0, 2.74),
            [
                (0, 2.14, "10568a"),
                (0.39, 2.16, c),
                (1.18, 1.61, c),
                (1.55, 0.76, mint),
                (1.68, 0.14, pearl),
            ],
            15,
        )
        with layer("Bioluminescence", glow="4cbfad"):
            lathe((0, 0, 2.35), [(0, 0.72, pearl), (0.38, 2.13, mint), (0.56, 2.18, pearl)], 15)
            for j in range(9):
                a = tau * j / 9
                r = rand(0.14, 0.29)
                rock(circ((0, 0, 3.69), 1.62, a), (r, r, r), pearl, 5, 0)
        for j in range(12):
            a = tau * j / 12
            beam((0, 0, 2.18), circ((0, 0, 2.73), 2.08, a), 0.047, pearl, 4)
            if j % 3 == 1:
                p = circ((0, 0, 2.71), 1.88, a)
                q = circ(p, 0.04, a, -rand(0.44, 1.35))
                beam(p, q, 0.029, gold, 4)
                with layer("Starfire", glow="ffcb53"):
                    glint(q, 0.23, pearl)


def lily(x, y, s):
    with place((x, y, 0.115 + rand(0.01, 0.12)), rand(0, tau), s):
        pt = point((0, 0, 0.016), "176f71")
        ring = [
            point(circ((0, 0, 0.024), 1, tau * i / 16), choice(["4bc4a3", "33bb9a", "2c9982"]))
            for i in range(16)
        ]
        for i in range(15):
            face([pt, ring[i], ring[i + 1]])
        if rng.random() < 0.61:
            return
        for j in range(12):
            a = tau * j / 12
            feather(
                (0, 0, 0.06),
                circ((0, 0, 0.06), 0.66 if j % 2 else 0.43, a, 0.76 if j % 2 == 0 else 0.42),
                0.188,
                blush,
                petal,
                -0.086,
            )
        with layer("Starfire", glow="ffcb53"):
            glint((0, 0, 0.57), 0.35, pearl)


def compose():
    terrain(lambda x, y: 0.031 * sin(x * 0.56 + y * 0.26), water, 48)
    with layer("Veil of night"):
        ridges(["201b48", "382259", "8549ac"], 46, 52, 22)
        for i in range(120):
            x = rand(-42, 42)
            y = rand(32, 44)
            h = rand(6, 22)
            spire((x, y, 0), rand(2, 4), h, "231543", "773d92", 7)
    with layer("Starcourt"):
        shrine()
    with layer("Dream willows"):
        for x, y, s in [
            (-21, 26, 1.46),
            (20, 26, 1.39),
            (-29, -2, 1.02),
            (28, -4, 1.09),
            (-31, 19, 1.05),
            (34, 15, 1.35),
            (13, 15, 0.59),
        ]:
            willow(x, y, s)
    with layer("Moss islands"):
        for x, y, r in [
            (-19, 13, 6),
            (18, 15, 7),
            (-22, -6, 8),
            (22, -13, 7),
            (1, -6, 3.7),
            (-9, 5, 4.7),
            (11, 1, 3.6),
            (-13, -16, 4),
            (-4, -22, 4),
            (8, -18, 3),
        ]:
            rock((x, y, 0.13), (r, r * 0.78, 1.29), "2a9993", 11, low=slate)
            for i in range(11):
                p = circ((x, y, 0.19), r * 0.74, rand(0, tau))
                rock(p, (1.27, 1.12, 0.87), choice(["276972", "256477", "654b83"]), 6, 0)
                for j in range(6):
                    feather(
                        p, circ(p, rand(0.6, 1.4), j * 2.398, rand(0.64, 1.44)), 0.28, jade, mint
                    )
    with layer("Lantern caps"):
        for x, y, s in [
            (-19, 11, 2.14),
            (-13, 15, 1.64),
            (-23, -7, 2.24),
            (21, 9, 2.16),
            (22, -11, 1.56),
            (-9, 6, 1.06),
            (11, 1, 0.89),
            (8, -17, 0.73),
            (-13, -15, 0.85),
        ]:
            for i, t in enumerate([1, 0.61, 0.36, 0.27]):
                mushroom(
                    circ((x, y, 0.44), 2.51 * s if i else 0, 2.39 * i),
                    s * t,
                    choice(["2759cd", "3973dd", "aa44c4", "d32c8a"]),
                )
    with layer("Lotus"):
        for i in range(185):
            x = rand(-23, 24)
            y = rand(-26, 19)
            lily(x, y, rand(0.54, 1.7))
            if i % 4 == 0:
                arc(
                    (x, y, 0.097),
                    rand(1.37, 2.71),
                    0.038,
                    "4ebbbd",
                    rand(-1, 1),
                    rand(2, 5),
                    12,
                    sides=3,
                )
    with layer("Star path"):
        for j in range(21):
            y = 15 - j * 1.98
            x = sin(j * 0.55) * 4
            p = (x, y, 0.03)
            r = rand(0.94, 1.21)
            cyl(p, r, 0.66, slate, 9, r * 0.88, top=slate2)
            band((x, y, 0.7), r * 0.72, 0.061, gold, n=12)
            if j % 3 == 0:
                star((x, y, 0.72), r * 0.59, 0.19, gilt, 4)
    with layer("Drifter_Fireflies", glow="f9ac4c"):
        for i in range(189):
            glint((rand(-27, 27), rand(-24, 22), rand(1, 9)), rand(0.061, 0.23), gilt)
