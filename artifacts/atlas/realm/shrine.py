"""Garden of the Moon Moth. Carp, wild cherry and lacquered vermilion."""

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
    hills,
    layer,
    line,
    pi,
    pick,
    pine,
    profile,
    r,
    radial,
    rect,
    rock,
    sin,
    tau,
    timber,
    tint,
    wall,
)

lacquer = "c73321"
coral = "e45230"
sumi = "322637"
cedar = "673738"
porcelain = "feeccb"
brass = "bd7435"
copper = "478a83"
jade = "285460"
water = "418f92"
peony = ["ea7f98", "ec96aa", "f7c4cc", "f4afba", "eda3ab"]


def sakura(x, y, z, k):
    with at(x, y, z, r(0, tau), k):
        stem = [
            (0, 0, 0),
            (0.21, 0.17, 1.3),
            (-0.24, -0.04, 2.03),
            (0.12, -0.18, 3.41),
            (0.63, 0, 4.61),
        ]
        line(stem, 0.39, cedar, 6)
        for i in range(6):
            a = i * tau / 6
            ex = r(1.62, 2.83) * cos(a)
            ey = r(1.7, 2.39) * sin(a)
            h = r(3.31, 5.2)
            line([stem[2], (0.67 * ex, 0.67 * ey, 2.73), (ex, ey, h)], 0.193, cedar, 5)
            rock(ex, ey, h, 1.87, 1.72, 1.42, pick(peony))
            rock(ex * 1.19, ey * 1.19, h + 0.71, 1.12, 1.09, 0.97, pick(peony[2:]))
        rock(0.26, -0.13, 5.58, 2.31, 2.32, 1.54, pick(peony[2:]), 7)
        for i in range(19):
            disk(r(-3, 3), r(-3, 3), 0.044, 0.163, pick(peony), 5, 0.51)


def toro(x, y, z, k=1):
    with at(x, y, z, scale=k):
        cyl(0, 0, 0, 0.57, 0.24, sumi, 6)
        cyl(0, 0, 0.24, 0.33, 0.89, "786570", 6, 0.26)
        cyl(0, 0, 1.13, 0.54, 0.16, sumi, 6)
        cyl(0, 0, 1.29, 0.456, 0.71, "ffc77f", 6)
        for i in range(6):
            with at(rot=i * tau / 6):
                cyl(0.451, 0, 1.31, 0.048, 0.71, sumi, 5)
        cyl(0, 0, 2, 0.78, 0.45, jade, 6, 0.16)
        cyl(0, 0, 2.44, 0.23, 0.17, brass, 6, 0.04)


def gate(x, y, z, k):
    with at(x, y, z, scale=k):
        for s in (-1, 1):
            cyl(3.27 * s, 0, 0, 0.59, 0.69, sumi, 8)
            cyl(3.27 * s, 0, 0.69, 0.423, 6.68, lacquer, 9, 0.32)
            cyl(3.27 * s, 0, 6.84, 0.47, 0.36, gold, 9)
            cyl(3.27 * s, 0, 0.71, 0.51, 0.22, gold, 9)
        box(0, 0, 5.16, 8.58, 0.56, 0.41, lacquer)
        box(0, 0, 6.89, 9.87, 0.72, 0.49, coral)
        line([(i, 0, 7.62 + 0.017 * i * i) for i in range(-5, 6)], 0.47, sumi, 4)
        box(0, 0, 5.48, 1.02, 0.81, 1.56, brass)
        box(0, -0.43, 5.56, 0.79, 0.09, 1.38, sumi)
        with at(0, -0.5, 6.25, pi / 2, axis="X"):
            radial(0, 0, 0, 0.37, 6, gold)
        pts = [(i * 0.51, 0, 4.34 + 0.019 * i * i) for i in range(-6, 7)]
        line(pts, 0.148, "f7cd7e")
        for i in range(1, 12, 2):
            u, v, h = pts[i]
            wall(
                [
                    (u - 0.13, h - 0.2),
                    (u + 0.05, h - 0.88),
                    (u + 0.26, h - 0.83),
                    (u + 0.11, h),
                    (u - 0.18, h),
                ],
                -0.022,
                0.05,
                porcelain,
            )


def roof(z, w, d, h):
    # Two quadrants of double-curved eave per side. The ridge remains straight.
    for s in (-1, 1):
        with at(rot=0 if s < 0 else pi):

            def crown(t, u, v=0):
                return (
                    t * (w * (1 - u) + w * 0.52 * u),
                    d * (u - 1),
                    z + h * (u**1.69) + 0.88 * t**4 * (1 - u) + v,
                )

            def cheek(t, u, v=0):
                return (
                    w * (1 - 0.48 * u),
                    d * t * (1 - u),
                    z + h * (u**1.69) + 0.88 * t**4 * (1 - u) + v,
                )

            for loc in [crown, cheek]:
                m = 16 if loc == crown else 10
                for i in range(m):
                    t = -1 + 2 * i / m
                    tp = t + 2 / m
                    for j in range(6):
                        a = j / 6
                        b = a + 1 / 6
                        pts = [loc(t, a), loc(tp, a), loc(tp, b)]
                        if j < 5 or loc == crown:
                            pts.append(loc(t, b))
                        flat(pts, tint(jade, 1.15 - 0.27 * j / 6))
                    flat([loc(t, 0, -0.43), loc(tp, 0, -0.43), loc(tp, 0), loc(t, 0)], sumi)
                    if loc == crown:
                        line([loc(t, j / 6, 0.07) for j in range(7)], 0.12, copper)
                    beam(loc(t, 0, -0.33), loc(tp, 0, -0.33), 0.074, gold)
                    beam(loc(t, 0, 0.08), loc(tp, 0, 0.08), 0.22, copper)
                line([loc(-1, j / 6, 0.08) for j in range(7)], 0.29, copper)
            acorn(w, -d, z + 1.06, 0.49)
    box(0, 0, z + h - 0.19, w * 1.2, 0.46, 0.62, jade)
    for s in [-1, 1]:
        acorn(0.6 * w * s, 0, z + h + 0.39, 0.52)


def lantern(x, y, h):
    with at(x, y, h):
        profile(0, 0, [(0.29, 0), (0.54, 0.32), (0.61, 0.77), (0.51, 1.22), (0.27, 1.53)], "f8663c")
        for dz in [0, 1.47]:
            cyl(0, 0, dz, 0.37, 0.148, sumi, 9)
        cyl(0, 0, -0.52, 0.105, 0.53, gold, 7)
        cyl(0, 0, 1.59, 0.054, 0.83, timber, 7)


def pagoda(x, y, z, k, principal=False):
    with at(x, y, z, scale=k):
        box(0, 0, -0.11, 12.43, 8.36, 1.32, "866569")
        box(0, 0, 1.18, 12.77, 8.91, 0.32, cedar)
        for i in range(5):
            box(0, -6.6 + i * 0.49, i * 0.29, 4.8, 0.63, 0.32, "bda391")
        wall([(-5.5, 1.5), (5.5, 1.5), (5.5, 6.58), (-5.5, 6.58)], -0.06, 3.52, sumi)
        for s in [-1, 1]:
            box(3.76 * s, -1.93, 1.51, 3.42, 3.89, 4.95, porcelain)
            for j in range(5):
                box(s * (2.1 + 0.78 * j), -3.93, 1.47, 0.175, 0.26, 5.14, cedar)
            for j in range(4):
                box(s * 3.73, -3.93, 1.8 + 0.99 * j, 3.21, 0.24, 0.145, cedar)
            for u in [2.04, 5.59]:
                cyl(u * s, -4.07, 1.5, 0.29, 5.24, lacquer)
                cyl(u * s, -4.07, 1.55, 0.36, 0.4, sumi)
                box(u * s, -4.07, 5.93, 0.86, 0.93, 0.25, gold)
            lantern(s * 5.66, -4.94, 3.48)
        box(0, -3.97, 5.66, 11.92, 0.46, 0.66, lacquer)
        box(0, -3.96, 6.2, 12.14, 0.69, 0.56, coral)
        box(0, 0, 6.03, 12.13, 8.6, 0.74, lacquer)
        roof(6.63, 7.58, 5.68, 3.02)
        if principal:
            box(0, 0, 7.83, 7.42, 5.23, 3.91, coral)
            for i in range(-4, 5):
                box(0.81 * i, -2.63, 9.13, 0.49, 0.22, 1.65, sumi)
                box(0.81 * i, -2.84, 9.13, 0.08, 0.12, 1.65, brass)
            roof(11.2, 5.8, 4.48, 2.71)
            acorn(0, 0, 14.24, 0.81)
            with layer("Bell", (x, y - 2.06 * k, z + 5.61 * k)), at(0, -2.06, 5.61):
                profile(
                    0,
                    0,
                    [
                        (1.25, -3.24),
                        (1.27, -2.94),
                        (1.07, -2.72),
                        (0.97, -1.11),
                        (0.59, -0.61),
                        (0.28, -0.41),
                        (0.16, 0),
                    ],
                    copper,
                    16,
                )
                for v, w in [(-3.06, 1.31), (-2.68, 1.11), (-1.23, 1.02)]:
                    cyl(0, 0, v, w, 0.116, gold, 16)
                acorn(0, 0, -3.71, 0.33, brass)


def bridge():
    with layer("Arch of wishes"):
        for i in range(28):
            a = i * 0.53 - 7.42
            b = a + 0.53

            def curve(u):
                return 2.21 - 0.038 * u * u

            beam((a, 0, curve(a)), (b, 0, curve(b)), 5.1, cedar if i % 2 else timber, 0.31)
            for s in [-1, 1]:
                y = 2.36 * s
                for dz, width, c in [
                    (-0.16, 0.38, lacquer),
                    (0.76, 0.134, coral),
                    (1.35, 0.23, lacquer),
                ]:
                    beam((a, y, curve(a) + dz), (b, y, curve(b) + dz), width, c)
                if i % 2 == 0 or i == 27:
                    box(a, y, curve(a) - 0.16, 0.19, 0.22, 1.81, lacquer)
                    if i % 4 == 0:
                        acorn(a, y, curve(a) + 1.59, 0.24)
                    else:
                        cyl(a, y, curve(a) + 1.6, 0.16, 0.17, sumi, 7)


def koi(x, y, z, k, rot, c):
    with at(x, y, z, rot, k):
        flat(
            [
                (-1, 0.21, 0.01),
                (-0.71, 0, 0.01),
                (-1, -0.21, 0.01),
                (-0.45, -0.05, 0.01),
                (-0.45, 0.05, 0.01),
            ],
            c,
        )
        disk(0, 0, 0.02, 0.67, c, 10, 0.34)
        for u in (-0.31, 0.1, 0.39):
            disk(u, 0, 0.032, 0.172, "fe6c25", 7, 0.76)


def garden():
    with layer("Moss and water"):
        rect(0, 0, -0.74, 280, 280, "689975")
        disk(0, 0, -0.22, 11.7, "447c7d", 48, 1.25)
        disk(0, 0, -0.19, 10.43, water, 48, 1.31)
        disk(0, 0, -0.16, 8.84, "4d9b9b", 48, 1.29)
        for i in range(90):
            a = i * tau / 90
            x = 11.49 * cos(a)
            y = 14.4 * sin(a)
            rock(
                x,
                y,
                -0.12,
                r(0.74, 1.22),
                r(0.72, 1.23),
                r(0.39, 1.13),
                pick(["887b76", "645c61", "ab9684", "708251"]),
            )
            if i % 4 == 1:
                rock(x, y, 0.4, 1.16, 1.2, 1.08, "778f4f")
        for i in range(142):
            a = r(0, tau)
            d = r(0.1, 9.93)
            disk(d * cos(a), 1.28 * d * sin(a), -0.123, r(0.15, 0.76), "81c9bd", 6, r(0.07, 0.2))
        for i in range(21):
            a = r(0, tau)
            x = 8.87 * cos(a)
            y = 10.33 * sin(a)
            koi(x, y, -0.123, r(0.61, 1.1), a + 1.57, pick([porcelain, gold]))
            if i % 4:
                continue
            for j in range(4):
                t = x + r(-1.26, 1.26)
                u = y + r(-1.44, 1.44)
                disk(t, u, 0.013 * j, r(0.41, 0.8), pick(["89b45a", "679b49"]), 11, 0.76)
                if not j:
                    radial(t, u, 0.12, 0.52, 7, porcelain, 0.52)
                    disk(t, u, 0.15, 0.188, "fdac46")
    with layer("Petals", (0, 0, 0)):
        for i in range(45):
            a = r(0, tau)
            d = r(1, 8.22)
            x = d * cos(a)
            y = d * sin(a)
            for j in range(3):
                disk(
                    x + r(-0.53, 0.53),
                    y + r(-0.53, 0.53),
                    -0.072 + 0.009 * j,
                    r(0.08, 0.23),
                    pick(peony[2:]),
                    6,
                    0.52,
                )
    with layer("Lantern walk"):
        for side in [-1, 1]:
            box(side * 35, 0, -0.86, 46, 70, 0.85, "7d9e64")
            box(0, side * 33, -0.91, 24.1, 35, 0.88, "80a360")
            for j in range(-32, 20):
                for i in [-1, 0, 1]:
                    rect(
                        side * 14.67 + i * 1.33,
                        j * 1.35,
                        0.02,
                        1.27,
                        1.27,
                        pick(["bbab90", "d1c2a4", "c8b09b"]),
                    )
            for i in range(-9, 10):
                rect(i * 1.3, side * 17.11, 0.03, 1.26, 3.02, pick(["bbab90", "d1c2a4", "c8b09b"]))
            for y in (-21, -13, -4, 4, 12.8, 19):
                toro(12.56 * side, y, 0, 1.07)
            gate(side * 14.62, 9.84, 0, 0.86)
            gate(side * 14.62, -7.5, 0, 0.76)
            for j in range(14):
                box(side * (6.98 + j * 0.458), 0, -0.56, 0.492, 5.1, 0.83 - 0.019 * j, "aa9184")
            for j in range(48):
                x = r(17, 28) * side
                y = r(-27, 18)
                rock(
                    x,
                    y,
                    0.35,
                    r(0.63, 1.37),
                    r(0.62, 1.39),
                    r(0.53, 1.29),
                    pick(["739050", "5e8746", "7e9958"]),
                )
            for j in range(7):
                sakura(r(18.8, 22.3) * side, -27 + j * 7.12, 0, r(0.81, 1.52))
            for j in range(14):
                sakura(r(25, 42) * side, r(-27, 33), 0, r(1.29, 1.92))
            for j in range(31):
                x = side * r(14, 43)
                y = r(25, 43)
                pine(x, y, -0.51, r(7.26, 18.41))
            for j in range(37):
                pine(r(27, 47) * side, r(-28, 24), -0.81, r(6, 14))
            sakura(8.62 * side, -17.51, 0, 1.02)
            sakura(9.74 * side, 15.32, 0, 0.88)


def shrine():
    hills(51, -1, ["607a8a", "55778b", "7b96a3"])
    garden()
    bridge()
    with layer("Sanctuary and pavilions"):
        pagoda(0, 24.79, 0, 1.37, True)
        for s in [-1, 1]:
            pagoda(s * 16.73, 24.5, 0, 0.92)
            for y in (-15, 15):
                toro(s * 5.8, y, -0.36, 1.21)
        for j in range(14):
            box((j - 6.5) * 1.21, 35.93, -1, 1.4, 17, 4.6, "6b8d6a")
            pine((j - 6.5) * 1.21, 33.73, 2.8, r(6, 17))
        for i in range(6):
            box(0, 15.53 + 0.4 * i, -0.8, 6.64, 0.45, 0.92 + 0.021 * i, "c19e81")
        gate(0, -17.94, 0.04, 0.86)
        for j in range(12):
            for i in range(-2, 3):
                rect(
                    i * 1.32,
                    -19.31 - j * 1.39,
                    0.041,
                    1.27,
                    1.33,
                    pick(["bbab90", "d1c2a4", "c8b09b"]),
                )
            if j % 3 == 2:
                for side in (-1, 1):
                    toro(side * 4.12, -19.31 - j * 1.39, 0.03, 0.91)
        for s in [-1, 1]:
            for i in range(18):
                x = s * r(5.6, 11.74)
                y = r(-36, -20)
                rock(x, y, 0.16, 1.47, 1.52, 0.97, pick(["8fa554", "699448", "547441"]))
