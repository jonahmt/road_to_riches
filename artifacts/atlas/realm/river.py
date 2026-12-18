"""Kingfisher Quay. A double bridge, riverside market and flour mill."""

from studio import (
    acorn,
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
    ink,
    ivory,
    layer,
    pi,
    pick,
    pine,
    placard,
    r,
    radial,
    rect,
    ring,
    rock,
    sin,
    slab,
    tau,
    timber,
    tint,
    wall,
)

shale = "49596b"
roof = ["aa4032", "346e7e", "9a473b", "47607d", "bc5a35", "506d76"]
tile = "ecaa66"


def gable(w, d, h, a, c, variant):
    trim = [ivory, timber, "be8142", "965932", "cd9164"][variant]
    # Ridge runs north/south. Verge mounted over the fascia.
    wall([(-w * 0.5, h), (w * 0.5, h), (0, h + a)], -d / 2, d, "f2cc91")
    for sign in (-1, 1):
        p = (w * 0.5 + 0.33) * sign
        for j in range(3):
            u = j / 3
            v = (j + 1) / 3
            xs = p * (1 - u)
            xe = p * (1 - v)
            z = h - 0.23 + u * (a + 0.33)
            ze = h - 0.23 + v * (a + 0.33)
            pts = [(xs, z - 0.15), (xe, ze - 0.15), (xe, ze + 0.08), (xs, z + 0.08)]
            wall(
                pts if sign == 1 else pts[::-1],
                -d * 0.5 - 0.44 - j * 0.035,
                d + 0.88 + j * 0.07,
                tint(c, 0.85 + 0.12 * j),
            )
        beam((p, -d * 0.5 - 0.55, h - 0.24), (0, -d * 0.5 - 0.55, h + a + 0.12), 0.16, trim)
    box(0, 0, h + a, 0.26, d + 1.23, 0.24, timber)
    box(0, -d * 0.5 - 0.06, h, 0.23, 0.18, a, timber)
    if variant in [0, 3, 4]:
        x = (-0.21 if variant == 0 else 0.21) * w
        box(x, 0.19 * d, h + 0.55 * a, 0.58, 0.73, 0.59 * a, "b27a5d")
        box(x, 0.19 * d, h + 1.14 * a, 0.75, 0.84, 0.24, "683a37")
    if variant in [1, 2, 4]:
        for sign in [-1, 1]:
            for j in [-1, 1] if variant == 4 else [0]:
                u = 0.26 * w * sign
                y = 0.24 * d * j
                box(u, y, h + 0.27 * a, 1.28, 1.13, 0.45 * a, timber)
                box(u, y, h + 0.72 * a, 1.46, 1.38, 0.21, trim)
                box(u + 0.64 * sign, y, h + 0.41 * a, 0.126, 0.77, 0.23 * a, ink)
                box(u + 0.71 * sign, y, h + 0.41 * a, 0.08, 0.083, 0.23 * a, ivory)


def dormer(x, y, z):
    box(x, y, z, 0.83, 0.17, 1.22, ink)
    box(x, y - 0.12, z - 0.07, 1.07, 0.23, 0.14, ivory)
    for i in [-1, 1]:
        box(x + i * 0.36, y - 0.1, z + 0.07, 0.09, 0.13, 1.11, timber)
    box(x, y - 0.1, z + 0.66, 0.8, 0.12, 0.07, ivory)
    box(x, y - 0.13, z + 0.07, 0.066, 0.12, 1.1, ivory)


def home(x, y, z, w, d, h, angle=0, rich=True):
    with at(x, y, z, angle):
        wallcol = pick(["f0d7a3", "efb592", "efcf8d", "ffc387", "f5e1ae"])
        box(0, 0, 0, w, d, h, wallcol)
        v = -d * 0.5
        for s in (-1, 1):
            box(s * (w * 0.5 - 0.1), 0, 0, 0.23, d + 0.17, h, timber)
        for level in [0, 2.42, h - 0.19]:
            box(0, 0, level, w + 0.19, d + 0.26, 0.24, timber)
        box(-0.2 * w, v, 0.1, 1, 0.26, 2, timber)
        box(0.21 * w, v, 0.84, 0.94, 0.13, 1.14, ink)
        c = pick(roof)
        variant = int((abs(x) * 7 + y * 11 + 2000) * 1.39) % 5
        gable(w, d, h, w * [0.62, 0.51, 0.66, 0.59, 0.72][variant], c, variant)
        for level in [3] + ([5.38] if h > 6.8 else []):
            for sign in [-1, 1]:
                if rich:
                    dormer(sign * w * 0.23, v, level)
                    beam(
                        (sign * (w * 0.5 - 0.2), v - 0.07, level - 0.28),
                        (sign * 0.3, v - 0.07, level + 1.5),
                        0.135,
                        timber,
                    )
                    box(sign * w * 0.23, v - 0.15, level - 0.2, 1.28, 0.37, 0.18, "99433e")
                    for j in [-0.38, 0, 0.38]:
                        cyl(
                            sign * w * 0.23 + j,
                            v - 0.24,
                            level - 0.06,
                            0.19,
                            0.27,
                            pick(["739142", "ec8737", "b4514b"]),
                            5,
                            0.24,
                        )
                else:
                    box(sign * w * 0.23, v, level, 0.86, 0.21, 1.28, ink)
        if rich:
            box(0, v, h + 0.36, 0.54, 0.3, 0.77, ink)
            for j in range(-1, 2):
                box(0, d * j * 0.31, h - 1.75, w + 0.05, 0.96, 1.25, "384757")
                box(0, d * j * 0.31, h - 1.8, w + 0.31, 1.23, 0.14, timber)


def turret(x, y, z, w, h, c):
    cyl(x, y, z, w, h, "dfbc90", 10)
    for i in range(10):
        with at(x, y, z + h - 2, tau * (i + 0.5) / 10):
            box(0, -w * 0.94, 0, 0.46, 0.15, 1.65, ink)
    cyl(x, y, z + h - 0.18, w + 0.22, 0.4, ivory)
    for i in range(3):
        radius = w + 0.47
        cyl(
            x,
            y,
            z + h + i * w * 0.69,
            radius * (1 - i * 0.333),
            w * 0.73,
            c,
            10,
            radius * (0.74 - i * 0.333),
        )
    acorn(x, y, z + h + w * 2.12, 0.46)
    flat(
        [
            (x, y, z + h + w * 2.12 + 0.7),
            (x + 2.3, y, z + h + w * 2.12 + 0.27),
            (x, y, z + h + w * 2.12 - 0.37),
        ],
        "d34e38",
    )


def wheel(x, y, z, a):
    with layer("MillWheel", (x, y, z)), at(x, y, z, pi / 2, axis="X"):
        cyl(0, 0, -1.4, 0.52, 2.9, timber)
        cyl(0, 0, 1.32, 0.31, 0.24, gold)
        for d in [-1, 1]:
            ring(0, 0, d * 1.17, a, 0.3, timber, 20)
            ring(0, 0, d * 1.18, a - 0.12, 0.08, tile, 20)
            for i in range(10):
                with at(rot=i * tau / 10):
                    box(0, a * 0.48, d - 0.13, 0.29, 0.89 * a, 0.31, "93583d")
        for i in range(20):
            with at(rot=(i + 0.5) * tau / 20):
                box(0, a - 0.09, -1.1, 0.24, 0.74, 2.2, pick(["995136", "ab6435", "c58149"]))


def bridge(y, w, stone):
    with at(0, y, 0):
        for sign in [-1, 1]:
            for i in range(8):
                a = pi * 0.5 * i / 8
                b = a + pi * 0.5 / 8

                # Keystone vault.
                def arch_pt(t, dr):
                    return (sign * (5.5 + dr) * sin(t), (2.52 + dr) * cos(t) - 0.65)

                pts = [arch_pt(a, 0), arch_pt(b, 0), arch_pt(b, 0.64), arch_pt(a, 0.64)]
                wall(
                    pts if sign == 1 else pts[::-1],
                    -w * 0.5 - 0.04,
                    w + 0.08,
                    pick(["c9b090", "dcc3a6", "dfcdb0"]) if stone else "694130",
                )
                u = arch_pt(a, 0.61)
                v = arch_pt(b, 0.61)
                pts = [u, v, (v[0], 2.68), (u[0], 2.68)]
                wall(pts if sign == 1 else pts[::-1], -w * 0.5, w, stone or "9c6947")
        for i in range(-13, 14):
            h = 2.68 - max(0, abs(i) - 8) * 0.33
            box(
                i * 0.74,
                0,
                h,
                0.739,
                w + 0.32,
                0.24,
                pick(["dcbe91", "efcf9e", "ebccab"])
                if stone
                else pick(["c48d58", "b57648", "c9905a"]),
            )
            for s in (-1, 1):
                if i % 2 == 0:
                    box(i * 0.74, s * w * 0.5, h + 0.18, 0.25, 0.24, 1.06, shale)
                    cyl(i * 0.74, s * w * 0.5, h + 1.22, 0.2, 0.16, gold, 6)
                if i != 13:
                    end = 2.68 - max(0, abs(i + 1) - 8) * 0.33
                    beam(
                        (i * 0.74, s * w * 0.5, h + 1),
                        ((i + 1) * 0.74, s * w * 0.5, end + 1),
                        0.14,
                        timber,
                    )


def market(x, y, c):
    with at(x, y, 0.96):
        box(0, 0, 0, 3.32, 1.6, 0.84, timber)
        for i in range(-3, 4):
            col = c if i % 2 else ivory
            wall(
                [
                    (-0.28 + i * 0.55, 2.17),
                    (0.28 + i * 0.55, 2.17),
                    (0.28 + i * 0.55, 2.41),
                    (-0.28 + i * 0.55, 2.41),
                ],
                -1.25,
                0.14,
                col,
            )
            for sign in [-1, 1]:
                a = i * 0.55
                flat(
                    [
                        (a - 0.275, 0, 3),
                        (a + 0.275, 0, 3),
                        (a + 0.275, sign * 1.25, 2.42),
                        (a - 0.275, sign * 1.25, 2.42),
                    ],
                    col,
                )
        for sign in [-1, 1]:
            box(sign * 1.55, 0, 0.8, 0.1, 0.15, 2.16, timber)
        for i in [-1, 0, 1]:
            box(i, 0, 0.84, 0.94, 1.3, 0.17, "885638")
            col = pick(["a0bc32", "e55436", "fed153"])
            for j in range(5):
                cyl(i + r(-0.29, 0.29), r(-0.36, 0.36), 1, 0.18, 0.22, col, 5, 0.135)


def boat(x, y, z, a, colour):
    with at(x, y, z, a):
        shape = [(-0.87, -1.54), (0, -2.86), (0.87, -1.54), (1, 1.4), (0, 2.78), (-1, 1.4)]
        slab(shape, 0, 0.61, timber)
        slab([(u * 0.9, v * 0.93) for u, v in shape], 0.61, 0.12, "d9a76c")
        cyl(0, 0, 0.7, 0.075, 4.8, timber, 7)
        for i in range(5):
            a0 = i * pi / 5
            a1 = a0 + pi / 5

            def corner(theta, s):
                return (s * (1.45 - 0.65 * theta / pi), -0.63 * sin(theta), 1 + theta * 1.25)

            flat(
                [corner(a0, -1), corner(a0, 1), corner(a1, 1), corner(a1, -1)],
                ivory if i % 2 == 0 else colour,
            )
        flat([(0, 0, 5.5), (0.95, 0, 5.1), (0, 0, 4.9)], colour)


def river():
    with layer("Rivermouth"):
        rect(0, 0, -0.49, 300, 300, "78a773")
        rect(0, 0, -0.05, 15, 300, "379699")
        for i in range(-18, 19):
            disk(
                0,
                i * 2.58,
                -0.041 + i * 0.0001,
                r(4, 6.5),
                pick(["338e95", "409ba8", "369ba4"]),
                8,
                0.69,
            )
        for i in range(258):
            x = r(-6.7, 6.7)
            y = r(-42, 35)
            flat(
                [(x - 0.61, y, 0), (x + 0.19, y + 0.065, 0), (x + 0.43, y, 0), (x, y - 0.025, 0)],
                pick(["a0d6c9", "77b6bc", "e9efd0"]),
            )
        for s in [-1, 1]:
            box(s * 65, 0, -0.43, 116, 120, 1.34, "929b57")
            for i in range(-18, 19):
                box(s * 7.7, i * 2.6, 0, 1.4, 2.59, 1.1, pick(["ac9786", "a39283", "c0ac97"]))
                box(s * 7.63, i * 2.6, 1.1, 1.46, 2.55, 0.13, "decfb5")
            rect(s * 13, -3, 0.93, 9.5, 71, "c29d76")
            rect(s * 21, -2, 0.92, 13, 11, "b59372")
            for i in range(-28, 29):
                for j in range(7):
                    x = s * (9.18 + 1.31 * j + 0.16 * (i % 2))
                    rect(
                        x,
                        i * 1.13,
                        0.943,
                        1.29,
                        1.1,
                        pick(["c6a783", "ceae87", "d8b990", "ddc198"]),
                    )
    with layer("Market bridges"):
        bridge(-6, 3, "a7958b")
        bridge(11, 2.4, None)
        for s in [-1, 1]:
            for i in range(4):
                if s < 0 and i == 1:
                    continue
                market(
                    s * 14.5, -3.1 + i * 4.26, ["b44138", "558693", "e1a637", "648855"][(i * s) % 4]
                )
            for y in [-8.9, -3.2, 8.4, 13.6]:
                for x in (s * 7.65, s * 11.15):
                    cyl(x, y, 1, 0.18, 3.7, timber, 7)
                    cyl(x, y, 4.39, 0.44, 0.63, gold, 6)
                    cyl(x, y, 5, 0.51, 0.52, shale, 6, 0.075)
        garland(-7.65, 7.65, -8.9, 4.74, 1.11, ["c44431", ivory, "327e8c", gold])
        garland(-7.65, 7.65, 8.4, 4.74, 1.11, ["c44431", ivory, "327e8c", gold])
        boat(1.72, 1.5, 0.015, -0.45, "de6139")
        boat(-1.4, -14, 0.015, 0.39, "367f97")
        boat(3, -22, 0.015, -0.23, "de6139")
        for i in [-1, 1]:
            for k in range(2):
                x = i * 10.8
                y = 2 + 4.17 * k
                box(x, y, 0.92, 2.6, 2.5, 0.27, "805435")
                rock(x, y, 2.3, 1.72, 1.66, 1.9, pick(["79a33c", "56884c"]))
                for s in [-1, 1]:
                    rock(x + 1.05 * s, y + 0.33, 2.7, 0.84, 1, 1.19, "83ac47")
    with layer("Docks"):
        for j in range(3):
            x, y = [(-14, 1), (12.5, -12.5), (-13, -13)][j]
            if j:
                s = 1 if x > 0 else -1
                for i in range(10):
                    box(
                        5.44 * s,
                        y - 2.52 + 0.55 * i,
                        0.76,
                        3.56,
                        0.51,
                        0.25,
                        pick(["96583f", "a36747", "b27b47"]),
                    )
                for v in (-2.52, 0, 2.42):
                    cyl(3.81 * s, y + v, 0, 0.28, 1.48, timber)
                    cyl(3.81 * s, y + v, 1.48, 0.24, 0.055, tile)
            for i in range(3):
                for k in range(i + 1):
                    cx = x + i - 0.5 * k
                    cy = y + 0.92 * k
                    cyl(cx, cy, 0.95, 0.54, 1.11, "99603a", 9)
                    for h in [1.03, 1.84]:
                        cyl(cx, cy, h, 0.568, 0.14, "453842", 9)
    with layer("Quayside"):
        for s in [-1, 1]:
            for i in range(10):
                if i in ([0, 4, 7] if s == 1 else [1, 4, 5]):
                    home(20.73 * s, -27 + i * 5.29, 0.915, 4.79, 4.21, r(4.75, 6.99), 0, True)
                else:
                    home(
                        20.71 * s, -27 + i * 5.29, 0.915, 4.52, 5.21, r(4.62, 5.54), -s * 1.57, True
                    )
            for i in range(8):
                home(s * 27.5, -18 + i * 6.1, 0.916, 5.3, 5.91, r(5.4, 9.52), -s * 1.57, False)
            for i in range(8):
                home(s * (9.98 + 5.7 * i), 27, 0.916, 5.45, 5.71, r(6.31, 9.76), 0, False)
            for i in range(60):
                pine(s * r(31, 49), r(-30, 26), 0.91, r(4.2, 10.85))
            for i in range(28):
                pine(s * r(11, 53), r(32, 47), 0.91, r(8, 18))
            for x in [9.58, 13.84]:
                home(s * x, -20, 0.916, 4.15, 6.3, r(3.72, 4.51), 0)
            for y in (-16, -11.4):
                rock(14.1 * s, y, 2.48, 2.35, 2.1, 2.32, pick(["97ab4b", "599361"]))
    with layer("Flour mill"):
        home(-11.88, 19.88, 0.94, 6.73, 6.38, 7.27)
        box(-6.82, 17.44, 0.31, 4.05, 3.64, 4.46, "cfa779")
        box(-6.8, 17.44, 4.73, 4.36, 4.22, 0.33, timber)
        wheel(-6.98, 14.38, 3.03, 3.19)
        home(11.85, 20.26, 0.94, 6.63, 6.98, 7.6)
    with layer("North gatehouse"):
        for s in [-1, 1]:
            turret(5.44 * s, 25, 0.49, 2.55, 13.8, "445775")
            turret(s * 14.83, 30, 0.93, 2.82, 12.08, "b14c36")
        box(0, 25, 7, 12, 4.9, 4.8, "e1c491")
        box(0, 25, 11.32, 12.3, 5.13, 0.27, "87503a")
        for x in range(-3, 4):
            box(x, 22.5, 8.87, 0.52, 0.28, 1.58, ink)
        for i in (-1, 1):
            wall([(i * 3, 7.01), (i * 3, 4.41), (i, 7.01)], 22.5, 4.93, "e1c491")
        box(0, 27, 11.79, 5.43, 5.4, 4.21, "f5d9a3")
        cyl(0, 27, 16, 4.31, 6.1, "974333", 4, 0.21, pi / 4)
        for s in (-1, 1):
            for k in (0, 3.35, 6.7, 12.28):
                cyl(s * 5.44, 25, k + 0.7, 2.61, 0.22, "ac8762", 10)
            placard(5.44 * s, 22.42, 5.4, 1.97, 5.8, "bc3929")
            with at(5.44 * s, 22.37, 9, pi / 2, axis="X"):
                radial(0, 0, 0, 0.81, 6, ivory)
            for i in (-1, 1):
                box(5.44 * s + 0.72 * i, 22.53, 11.7, 0.49, 0.2, 1.65, ink)
        box(0, 24.39, 12.2, 5.55, 0.32, 0.4, timber)
        with at(0, 24.21, 14.06, pi / 2, axis="X"):
            cyl(0, 0, 0, 1.69, 0.28, timber, 16)
            disk(0, 0, 0.29, 1.49, ink, 16)
            radial(0, 0, 0.31, 1.32, 8, ivory)
            ring(0, 0, 0.32, 0.68, 0.145, gold)
        box(0, 22.42, 7.08, 6.12, 0.32, 0.32, timber)
        acorn(0, 27, 22, 0.55)
    with layer("Orchards and hedgerows"):
        for side in (-1, 1):
            for i in range(9):
                x = side * (32.4 + i * 6.17)
                y = 33.1 + i * 0.21
                box(
                    x,
                    0,
                    0.9,
                    5.89,
                    95,
                    0.18 + i * 0.15,
                    pick(["648048", "71954f", "6e8140", "678f58"]),
                )
                for j in range(24):
                    rock(
                        x - 2.36,
                        3.7 * j - 43,
                        1.39 + i * 0.15,
                        1.13,
                        2.27,
                        1.02,
                        pick(["57703a", "628441", "397754"]),
                    )
                for j in range(12):
                    u = x + r(-1.2, 1.63)
                    v = j * 7.46 - 36.4
                    z = 1 + i * 0.15
                    cyl(u, v, z, 0.33, 3, timber, 5)
                    rock(
                        u,
                        v,
                        z + 3.16,
                        2.33,
                        2.27,
                        r(1.7, 3.4),
                        pick(["70a84d", "809a3b", "43885a", "b2b954"]),
                    )
            for j in range(29):
                rock(
                    side * r(9, 32),
                    r(-46, -25),
                    2.14,
                    r(1.8, 3.73),
                    r(1.6, 3.42),
                    r(2.2, 5.4),
                    pick(["619c58", "3b7753", "4f793a"]),
                )
    hills(56, 0.8, ["6da386", "96b18a", "769286", "6b9c88"])
