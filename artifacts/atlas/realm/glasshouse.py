"""Palace of the Swallowtail. Cast-iron conservatory of giant waterlilies."""

from studio import (
    acorn,
    at,
    beam,
    blend,
    box,
    cos,
    cyl,
    disk,
    flat,
    gold,
    hills,
    ivory,
    layer,
    line,
    math,
    mesh,
    pi,
    pick,
    pine,
    profile,
    r,
    radial,
    rect,
    ring,
    rock,
    sin,
    slab,
    tau,
    tint,
)

iron = "295055"
patina = "4b8478"
brass = "c49343"
cream = "f1ce91"
water = "398e94"
greens = ["31825e", "7ba84a", "759c3f", "409560", "417a4d", "438763"]
petals = ["e54a6e", "fa815a", "e95d82", "efac36", "fa8458"]
glass = ["7fbdb4", "79bdc4", "92cac5", "91c5bb", "a2d5c9", "95bfcc"]


def leaf(x, y, z, k, a, rise, c):
    with at(x, y, z, a, k):
        pts = []
        for i in range(6):
            u = i / 5
            t = 0.029 + 0.238 * sin(u * pi) ** 0.71
            h = u * rise + 0.26 * sin(u * pi)
            pts.extend([(u, -t, h - 0.76 * t), (u, 0, h), (u, t, h - 0.62 * t)])
        mesh(
            pts,
            [
                (3 * i + j, 3 * i + j + 3, 3 * i + j + 4, 3 * i + j + 1)
                for i in range(5)
                for j in range(2)
            ],
            [tint(c, 1.15 if j % 2 else 0.86) for j in range(10)],
        )


def bloom(x, y, z, k, c):
    with at(x, y, z, r(0, pi), k):
        for i in range(12):
            with at(rot=i * tau / 12, scale=(1 if i % 2 == 0 else 0.81)):
                a = 0.21 if i % 2 == 0 else 0.59
                path = [
                    (0.04, 0, 0),
                    (0.39, -0.21, 0.08),
                    (0.71, -0.29, 0.14 + a * 0.39),
                    (0.97, -0.22, 0.23 + a * 0.67),
                    (1.23, 0, 0.33 + a),
                    (0.97, 0.22, 0.23 + a * 0.67),
                    (0.71, 0.29, 0.14 + a * 0.39),
                    (0.39, 0.21, 0.08),
                    (0.69, 0, 0.16 + a * 0.3),
                ]
                mesh(
                    path,
                    [(8, j, (j + 1) % 8) for j in range(8)],
                    [blend(c, ivory, w) for w in (0.13, 0.04, 0.18, 0.49, 0.54, 0.26, 0.06, 0.13)],
                )
        cyl(0, 0, 0.07, 0.23, 0.27, brass, 10, 0.34)
        cyl(0, 0, 0.33, 0.34, 0.11, "ffdb68", 10, 0.23)
        for i in range(7):
            cyl(
                0.19 * cos(i * tau / 7), 0.19 * sin(i * tau / 7), 0.43, 0.044, 0.16, cream, 5, 0.073
            )


def stem(x, y, z, h, k, c):
    ex = x + r(-0.43, 0.43)
    ey = y + r(-0.6, 0.6)
    line([(x, y, z), (x + 0.38, y + 0.79, z + 0.51 * h), (ex, ey, z + h)], 0.19 * k, "497a39", 6)
    leaf(x + 0.35, y + 0.71, z + 0.49 * h, k * 1.34, r(0, pi), 0.18, pick(greens))
    with at(ex, ey, z + h, r(0, tau)), at(rot=0.42, axis="X"):
        bloom(0, 0, 0, k, c)


def pad(x, y, z, k, flower):
    with at(x, y, z, r(0, tau), k):
        c = pick(greens)
        rim = [(cos(tau * i / 14), sin(tau * i / 14), 0.028) for i in range(14)]
        mesh(
            [(0, 0, 0.01), *rim],
            [(0, i + 1, i + 2) for i in range(13)],
            [tint(c, 0.84 + i % 3 * 0.115) for i in range(13)],
        )
        for a, b in zip(rim, rim[1:]):
            flat([a, b, (b[0], b[1], 0.099), (a[0], a[1], 0.099)], "8daa46")
        if flower:
            bloom(0, 0, 0.13, 0.65, pick(petals))


def butterfly(x, y, z, k, rot):
    with at(x, y, z, rot, k):
        beam((0, -0.76, 0), (0, 0.79, 0), 0.16, iron, n=6)
        c = pick(["fab934", "49c9db", "fc7353"])
        for s in [-1, 1]:
            with at(rot=-s * 0.47, axis="Y"):
                points = [
                    (s * 0.05, 0.39, 0),
                    (s * 0.68, 1.13, 0),
                    (s * 1.43, 1.37, 0),
                    (s * 1.49, 0.69, 0),
                    (s * 1, 0.02, 0),
                    (s * 1.15, -0.45, 0),
                    (s * 0.57, -1.04, 0),
                    (s * 0.41, -0.63, 0),
                    (s * 0.02, -0.24, 0),
                ]
                flat(points if s < 0 else points[::-1], iron)
                flat(
                    [
                        (u * 0.81 + 0.09 * s, v * 0.76, 0.053)
                        for u, v, w in (points if s < 0 else points[::-1])
                    ],
                    c,
                )
                disk(0.58 * s, -0.32, 0.07, 0.23, iron, 9)
                disk(0.58 * s, -0.32, 0.08, 0.15, cream, 8)
                for i in range(3):
                    disk((1.1 - i * 0.14) * s, 0.65 + 0.13 * i, 0.067, 0.085, cream, 6)
                beam((0, 0.61, 0), (0.32 * s, 0.97, 0.11), 0.057, iron)


def bay(w, h):
    # Glazed barrel-vault end wall. The standing iron frame is open overhead.
    r0 = w / 2
    box(0, 0, -0.15, w + 0.26, 0.5, 1.3, iron)
    for i in range(8):
        x = -r0 + (i + 0.5) * w / 8
        for j in range(3):
            box(x, 0, 1 + j * (h - 1) / 3, w / 8, 0.18, (h - 1) / 3, pick(glass))
        box(x - w / 16, -0.14, 1, 0.137, 0.18, h - 1, patina)
    for j in range(4):
        box(0, -0.16, 1 + j * (h - 1) / 3, w, 0.24, 0.207, iron)

    def arc(t, a, y):
        return (r0 * a * cos(t * pi / 20), y, h + r0 * a * sin(t * pi / 20))

    for i in range(20):
        flat([(0, 0, h), arc(i, 1, 0), arc(i + 1, 1, 0)], pick(glass))
        beam(arc(i, 1, -0.16), arc(i + 1, 1, -0.16), 0.41, iron)
        beam(arc(i, 0.87, -0.19), arc(i + 1, 0.87, -0.19), 0.13, brass)
        if i % 2 == 0:
            beam((0, -0.18, h), arc(i, 1, -0.18), 0.097, iron)
    with at(0, -0.37, h, pi / 2, axis="X"):
        cyl(0, 0, -0.12, w * 0.129, 0.21, iron, 16)
        ring(0, 0, 0.118, w * 0.123, 0.108, brass, 16)
        radial(0, 0, 0.124, w * 0.1, 8, gold, 0.58)
    for s in [-1, 1]:
        x = r0 * s
        cyl(x, -0.24, 0, 0.34, h + 0.29, iron, 8)
        for j in [0.41, h * 0.66, h - 0.19]:
            cyl(x, -0.24, j, 0.47, 0.37, brass, 8)
        acorn(x, -0.24, h + 0.29, 0.56)
        line(
            [
                (
                    x,
                    -0.24 - 3.61 * (1 - cos(0.5 * pi * j / 9)),
                    h * 0.61 + 4.9 * sin(0.5 * pi * j / 9),
                )
                for j in range(10)
            ],
            0.18,
            iron,
        )
        for i in range(2):
            line(
                [
                    (x, -3.84 + 0.39 * sin(pi * i), h * 0.61 + 4.9),
                    (x - s * (i + 0.52), -3.84, h * 0.61 + 4.9 + 0.37 * i),
                ],
                0.17,
                iron,
            )
    line(
        [(r0 * cos(pi * j / 18), -3.86, h * 0.61 + 4.9 + r0 * sin(pi * j / 18)) for j in range(19)],
        0.215,
        iron,
    )


def basin():
    with layer("Cisterns"):
        rect(0, 0, -0.51, 260, 260, "528760")
        rect(0, 0, 0, 62, 63, water)
        for i in range(430):
            disk(r(-22, 22), r(-28, 22), 0.012, r(0.17, 0.88), "74c5b3", 6, 0.12)
        for s in [-1, 1]:
            box(0, 21 * s, 0, 53, 5, 0.52, "ab9064")
            box(19.69 * s, 0, 0, 5.38, 38, 0.61, "c58356")
            for j in range(-14, 15):
                rect(j * 1.89, s * 20.24, 0.54, 1.79, 2.93, cream)
                for i in [-1, 1]:
                    rect(
                        s * 19.64 + i * 1.29, j * 1.64, 0.63, 2.23, 1.58, pick(["e6be7e", "dcb280"])
                    )
            for i in range(38):
                x = s * r(6, 15.86)
                y = r(-17, 18)
                if math.hypot(x, y) < 10.3 or abs(y) < 3.2:
                    continue
                pad(x, y, 0.09 + i * 0.011, r(0.78, 1.84), i % 3 == 0)
    with layer("Promenade"):
        for i in range(48):
            t = i * tau / 48
            u = (i + 1) * tau / 48 - 0.006

            def knot(a, rad):
                return (rad * cos(a), rad * sin(a))

            slab(
                [knot(t, 6), knot(t, 8.91), knot(u, 8.91), knot(u, 6)],
                -0.17,
                1.02,
                pick([cream, "deb97d", "dbb373"]),
            )
            cyl(*knot(t, 7.4), 0.859, 0.48, 0.053, iron, 4)
            disk(*knot(t, 7.4), 0.922, 0.23, brass, 4)
            if i % 12 in range(2, 10):
                cyl(*knot(t, 8.63), 0.85, 0.082, 1.04, iron, 7)
                beam((*knot(t, 8.63), 1.82), (*knot(t + tau / 48, 8.63), 1.82), 0.14, iron)
        for j in range(4):
            with at(rot=j * pi / 2):
                for i in range(11):
                    box(9.19 + i * 0.893, 0, 0, 0.86, 3.34, 0.86, cream)
                    for s in [-1, 1]:
                        cyl(9.2 + i * 0.893, s * 1.51, 0.87, 0.09, 1.13, iron, 6)
                        cyl(9.2 + i * 0.893, s * 1.51, 2, 0.14, 0.13, brass, 7)
                for s in [-1, 1]:
                    box(13.74, 1.51 * s, 1.87, 9.54, 0.15, 0.18, iron)
                for x in [-1, 1]:
                    pad(3.7, x * 1.51, 0.12, 1.13, x == 1)
        profile(0, 0, [(1.5, 0), (1.32, 0.83), (0.73, 1.11), (0.49, 1.84)], patina, 12)
        bloom(0, 0, 1.84, 2.68, "df356e")


def garden_bed(x, y, z, k, h):
    with at(x, y, z, scale=k):
        profile(0, 0, [(1.13, 0), (1.61, 1.46), (1.78, 1.52), (1.78, 1.79)], "a75b48", 12)
        cyl(0, 0, 1.51, 1.8, 0.14, brass, 12)
        for j in range(11):
            leaf(0, 0, 1.77, r(2.14, 4.5), j * tau / 11, r(0.06, 0.92), pick(greens))
        stem(0, 0, 1.79, h, 1.79, pick(petals))
        for s in [-1, 1]:
            stem(s * 0.85, 0, 1.81, h * 0.51, 0.91, pick(petals))


def glasshouse():
    basin()
    hills(60, -1, ["568c7c", "81a889", "5b9985"])
    with layer("Palm court"):
        for j in range(-1, 2):
            with at(j * 18, 25.4):
                bay(18, 13.87 if j else 16.14)
        for s in [-1, 1]:
            with at(s * 27, 0, 0, -s * pi / 2):
                for j in range(-2, 2):
                    with at((j + 0.5) * 12.66, 0):
                        bay(12.66, 12.11)
                box(0, -1.47, -0.77, 53, 6.19, 1.34, "786240")
    with layer("Hothouse"):
        for s in [-1, 1]:
            for i in range(7):
                garden_bed(23.8 * s, i * 6.61 - 19.8, 0.63, r(0.95, 1.31), r(2.82, 7.17))
            garden_bed(4.6 * s, 21.7, 0.52, 1.48, 5.93)
            garden_bed(12.13 * s, 21.34, 0.52, 1.29, 4.63)
            garden_bed(17.87 * s, 19.27, 0.52, 1.07, 5.43)
            for j in range(5):
                garden_bed((j * 4.15 + 3.75) * s, -20.61, 0.62, r(0.61, 0.84), r(1.53, 2.63))
            for j in range(46):
                leaf(
                    24.73 * s,
                    r(-23, 22),
                    0.61,
                    r(3.14, 7.1),
                    r(-0.42, 0.42) + (pi if s > 0 else 0),
                    r(0.21, 1.38),
                    pick(greens),
                )
            for j in range(56):
                leaf(
                    14.71 * s,
                    r(-18, 18),
                    0.12,
                    r(1.16, 2.9),
                    r(0, tau),
                    r(0.02, 0.89),
                    pick(greens),
                )
        for j in range(55):
            leaf(
                r(-23, 23), 23.61, 0.62, r(3.19, 6.14), r(-2.4, -0.61), r(0.13, 1.31), pick(greens)
            )
    with layer("Botanical park"):
        for s in [-1, 1]:
            for i in range(115):
                x = s * r(30, 57)
                y = r(-31, 41)
                rock(x, y, 0.89, r(2, 4), r(2, 4), r(3, 9), pick(greens))
            for i in range(31):
                pine(s * r(0, 33), r(29, 43), -0.54, r(4, 17))
    with layer("Swallowtails"):
        for i in range(9):
            a = i * tau / 9
            d = r(3.72, 12.1)
            butterfly(d * cos(a), d * sin(a), r(3.68, 5.94), r(0.41, 0.92), a)
