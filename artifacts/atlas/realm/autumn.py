"""Maplewake Fair. A harvest festival high above an amber forest."""

from studio import (
    Vector,
    acorn,
    at,
    beam,
    box,
    cos,
    cyl,
    flat,
    garland,
    gold,
    hills,
    ink,
    ivory,
    layer,
    math,
    pi,
    pick,
    placard,
    profile,
    r,
    rect,
    rock,
    sin,
    tau,
    timber,
    tint,
    wall,
)

leaves = ["b44826", "b53a23", "e48024", "c54f21", "dca52e", "dd712a", "b03929", "da8427"]
bark = "673a36"
branch = "955235"
honey = "e6aa53"
mahogany = "873530"
cloth = ["b63237", "307a71", "315f7c", "8c345b"]
plank = ["a15d40", "aa6445", "bd784d", "af6548"]


def pumpkin(x, y, z, k):
    c = pick(["ed7027", "eb912f", "e5a438"])
    with at(x, y, z, r(0, tau), k):
        for i in range(6):
            with at(rot=i * tau / 6):
                profile(0.33, 0, [(0.21, 0), (0.43, 0.37), (0.36, 0.79), (0.11, 0.96)], c, 5)
        beam((0, 0, 0.81), (0.19, 0, 1.24), 0.19, "658440", n=5)


def tree(x, y, z, h):
    with at(x, y, z, r(0, tau), h / 10):
        cyl(0, 0, 0, 0.85, 7, bark, 7, 0.36)
        for i in range(5):
            with at(rot=tau * i / 5):
                ez = r(5.93, 8.11)
                beam((0, 0, 3.4), (2.41, 0, ez), 0.61, branch, n=6)
                rock(2.41, 0, ez, 3.04, 2.81, 3.16, pick(leaves))
        rock(0, 0, 9.23, 3.64, 3.57, 3.76, pick(leaves))


def maple(x, y, z, k, rot, c):
    with at(x, y, z, rot, k):
        flat(
            [
                (u, v, 0)
                for u, v in [
                    (-0.79, -0.28),
                    (-0.056, -0.11),
                    (-0.08, -0.57),
                    (0.072, -0.57),
                    (0.064, -0.11),
                    (0.76, -0.27),
                    (0.57, 0),
                    (0.98, 0.29),
                    (0.57, 0.37),
                    (0.68, 0.81),
                    (0.23, 0.51),
                    (0, 1.36),
                    (-0.18, 0.57),
                    (-0.55, 0.86),
                    (-0.53, 0.44),
                    (-1, 0.39),
                    (-0.66, 0),
                ]
            ],
            c,
        )


def steed(c):
    # Silhouette of a hand-carved carousel horse. Nose faces counterclockwise.
    outline = [
        (-0.68, 0.54),
        (-0.96, 0.18),
        (-1.17, 0.03),
        (-0.93, 0.54),
        (-0.81, 0.89),
        (-0.46, 1.03),
        (0.24, 0.96),
        (0.56, 1.57),
        (0.51, 1.87),
        (0.92, 1.62),
        (1.36, 1.4),
        (1.2, 1.18),
        (0.84, 1.26),
        (0.71, 0.88),
        (0.57, 0.57),
        (0.89, 0.57),
        (1.03, 0.18),
        (0.85, 0.19),
        (0.73, 0.39),
        (0.34, 0.29),
        (-0.31, 0.34),
        (-0.62, 0.03),
        (-0.82, 0.08),
        (-0.59, 0.43),
    ]
    wall(outline[::-1], -0.224, 0.448, c)
    box(0.01, 0, 0.74, 0.77, 0.72, 0.29, mahogany)
    box(0.01, 0, 0.46, 0.56, 0.75, 0.33, "2a7a77")
    for s in [-1, 1]:
        cyl(0.89, 0.22 * s, 1.46, 0.067, 0.107, ink, 6)
        box(0.01, 0.38 * s, 0.51, 0.11, 0.06, 0.24, gold)
        beam((0.66, 0.218 * s, 1.6), (0.32, 0.214 * s, 0.92), 0.166, branch)
        beam((0.83, 0.229 * s, 1.37), (1.06, 0.229 * s, 1.52), 0.08, gold)


def carousel():
    with layer("Roundabout"):
        for i, (a, c) in enumerate([(5.43, bark), (5.19, gold), (4.99, mahogany)]):
            cyl(0, 0, 0.15 + i * 0.19, a, 0.21, c, 32)
        cyl(0, 0, 0.78, 0.85, 5.03, mahogany, 16)
        for i in range(5):
            cyl(0, 0, 0.87 + i, 0.91, 0.26, gold, 16)
        for i in range(24):
            a = i * tau / 24
            b = (i + 1) * tau / 24

            def p(t, r, z):
                return (r * cos(t), r * sin(t), z)

            c = ivory if i % 2 else "c53436"
            flat([p(a, 5.51, 4.39), p(b, 5.51, 4.39), p(b, 1.6, 5.78), p(a, 1.6, 5.78)], c)
            flat([p(a, 1.6, 5.78), p(b, 1.6, 5.78), (0, 0, 6.55)], c)
            flat(
                [
                    p(a, 5.51, 4.4),
                    p(a, 5.51, 4.03),
                    p((a + b) * 0.5, 5.51, 3.67),
                    p(b, 5.51, 4.03),
                    p(b, 5.51, 4.4),
                ],
                c,
            )
            beam(p(a, 5.51, 4.46), p(b, 5.51, 4.46), 0.14, honey)
            acorn(*p(a, 5.51, 4.48), 0.17)
        acorn(0, 0, 6.34, 0.56)
        cyl(0, 0, 7.36, 0.074, 1.49, branch)
        flat([(0, 0, 7.56), (1.84, 0, 8.19), (0, 0, 8.79)], "db393b")
    with layer("Carousel"):
        cyl(0, 0, 0.74, 4.78, 0.19, "d89a58", 32)
        for i in range(9):
            with at(rot=i * tau / 9):
                cyl(0, -3.73, 0.93, 0.092, 3.89, gold, 7)
                cyl(0, -3.73, 0.94, 0.184, 0.21, bark, 7)
                with at(0, -3.73, 1.28 + 0.4 * (i % 2), scale=0.96):
                    steed([ivory, "f1bf79", "b96739"][i % 3])


def treehouse(x, y, h, k, rot):
    with at(x, y, h, rot, k):
        cyl(0, 0, -17, 2.79, 17, bark, 10, 1.53)
        for i in range(8):
            with at(rot=i * tau / 8):
                beam((0, 0, -6.32), (4.01, 0, -0.46), 0.63, branch, n=6)
                rock(4.84, 0.38, -1.95, 2.18, 2.53, 1.89, pick(leaves))
        cyl(0, 0, -0.61, 5.41, 0.62, branch, 16)
        cyl(0, 0, -0.42, 5.48, 0.19, honey, 16)
        cyl(0, 0, 0, 3.36, 4.76, "efc689", 10, phi=pi / 10)
        for i in range(10):
            with at(rot=i * tau / 10):
                box(0, -3.16, 0.67, 1.34, 0.26, 2.63, bark)
                box(0, -3.31, 0.84, 1, 0.18, 2.31, ink)
                box(0, -3.44, 1.93, 1.26, 0.14, 0.14, honey)
                box(0, -3.42, 0.91, 0.115, 0.14, 2.17, honey)
                cyl(1, -3.11, 0, 0.14, 4.67, branch, 6)
        box(0, -3.48, 0.01, 1.61, 0.24, 3.38, mahogany)
        box(0, -3.67, 0.21, 1.27, 0.23, 2.93, branch)
        with at(0, -3.81, 2.06, pi / 2, axis="X"):
            maple(0, 0, 0, 0.48, 0, gold)
        roofcol = pick(["356563", "237675", "904037", "5f5767"])
        for j in range(3):
            cyl(0, 0, 4.33 + j * 1.24, 4.19 - j, 1.46, tint(roofcol, 1 + j * 0.12), 12, 2.97 - j)
        for i in range(16):
            with at(rot=i * tau / 16):
                cyl(0, -4.97, 0, 0.11, 1.26, timber, 6)
                cyl(0, -4.97, 1.23, 0.16, 0.17, honey, 6)
                if i % 4 not in (0, 3):
                    beam((0, -4.97, 1.14), (1.91, -4.59, 1.14), 0.124, branch)
        acorn(0, 0, 8.19, 0.82)
        cyl(0, 0, 9.57, 0.09, 1.91, bark, 7)
        flat([(0, 0, 10.29), (2.29, 0, 10.9), (0, 0, 11.47)], "e04935")


def ropeway(a, b):
    n = 22

    def pt(u, side, h):
        x, y, z = Vector(a).lerp(Vector(b), u / n)
        return (x, y + side * 1.21, z - 1.27 * sin(u * pi / n) + h)

    for i in range(n):
        beam(pt(i, 0, -0.14), pt(i + 0.94, 0, -0.14), 2.62, pick(plank), 0.24)
        for s in [-1, 1]:
            beam(pt(i, s, 1.16), pt(i + 1, s, 1.16), 0.103, honey)
            if i % 2 == 0:
                beam(pt(i, s, 0), pt(i, s, 1.23), 0.107, timber)


def stall(x, y, angle):
    with at(x, y, 0.27, angle):
        c = pick(cloth)
        for u in [-1, 1]:
            for v in [-1, 1]:
                box(2.14 * u, 1.35 * v, 0, 0.143, 0.143, 3.26 + v * 0.46, bark)
        for i in range(7):
            col = c if i % 2 == 0 else ivory
            u = (i - 3) * 0.73
            beam((u, -1.71, 2.85), (u, 1.71, 3.95), 0.73, col, 0.13)
            placard(u, -1.68, 2.34, 0.72, 0.54, col)
            box(u, 0, 0.06, 0.7, 2.41, 1.16, pick(plank))
        box(0, 0, 1.22, 5.23, 2.58, 0.16, branch)
        for i in range(5):
            pumpkin((i - 2) * 0.95, -0.31, 1.39, 0.67)
        for u in [-2.43, 2.39]:
            for v in [-2.19, -3.01]:
                pumpkin(u + r(-0.49, 0.49), v, 0.03, r(0.56, 1.05))


def autumn():
    hills(66, -16, ["9a7374", "826b75", "936574"])
    with layer("Sunset canopy"):
        rect(0, 0, -15, 270, 270, "753832")
        for s in [-1, 1]:
            for i in range(36):
                tree(s * r(32, 54), r(-36, 44), -12, r(10, 23))
            for i in range(23):
                tree(s * r(0, 26), r(34, 49), -12, r(16, 24))
            for i in range(56):
                x = s * r(18.5, 28)
                y = r(-34, 26)
                rock(x, y, -1.44, 3.28, 3.19, r(2.1, 4.66), pick(leaves))
            for i in range(18):
                rock(s * r(0, 20), r(-33, -20), -0.88, 3.81, 3.94, r(1, 4.18), pick(leaves))
    with layer("Sky market"):
        cyl(0, 0, -1.32, 20.81, 1.38, bark, 42)
        for i in range(-24, 25):
            x = i * 0.83
            box(x, 0, 0, 0.801, 2 * math.sqrt(20.7**2 - x * x), 0.24, pick(plank))
        for i in range(62):
            with at(rot=i * tau / 62):
                cyl(0, 20.31, 0, 0.145, 1.51, bark, 7)
                beam((0, 20.3, 1.38), (-2.05, 20.21, 1.38), 0.117, honey)
                if i % 4 == 1:
                    acorn(0, 20.31, 1.48, 0.36)
        for i in range(180):
            t = r(0, tau)
            u = r(5.46, 18.92)
            maple(u * cos(t), u * sin(t), 0.25, r(0.09, 0.39), r(0, tau), pick(leaves))
        for s in [-1, 1]:
            for j in range(4):
                stall(
                    s * (12.38 + 2.19 * int(0 < j < 3)),
                    (j - 1.5) * 6.74,
                    -s * (pi / 2 - 0.31 * (1.5 - j)),
                )
            for j in range(2):
                stall((j + 0.79) * s * 6.13, 14.23, 0)
            for y in [-10, 10]:
                cyl(10 * s, y, 0, 0.17, 4.54, bark, 6)
                acorn(10 * s, y, 4.49, 0.46)
        for y in [-10, 10]:
            garland(-10, 10, y, 4.51, 1.57, [ivory, "c54323", honey, "234f53"])
        for i in range(4):
            with at((i - 1.5) * 5.83, -14.9, 0.24):
                for j in [-1, 1]:
                    box(0, 0.91 * j, 0.56, 4.11, 0.42, 0.19, bark)
                    for u in (-1, 1):
                        box(u * 1.62, j * 0.91, 0, 0.19, 0.36, 0.56, timber)
                box(0, 0, 0.82, 4.22, 1.17, 0.26, branch)
                for s in [-1, 1]:
                    box(s * 1.31, 0, 0, 0.26, 0.87, 0.83, bark)
                pumpkin(0, 0, 1.08, 0.84)
    with layer("Crown village"):
        treehouse(0, 24.55, 7.72, 1.32, 0)
        for s in [-1, 1]:
            treehouse(s * 18.68, 22.71, 5.17, 1.04, -0.22 * s)
            treehouse(s * 25.93, 5.1, 4.68, 0.99, -0.73 * s)
            treehouse(s * 26.74, -9.21, 4.12, 1.07, -1.08 * s)
            ropeway((5.63 * s, 23.18, 7.72), (15.14 * s, 22.34, 5.17))
            with at(0, 0, 0, pi * 0.5):
                ropeway((9.29, -25.9 * s, 4.68), (19.53, -20.31 * s, 5.17))
                ropeway((-4.51, -26.74 * s, 4.12), (1.31, -25.9 * s, 4.68))
        for i in range(21):
            box(0, 14.42 + 0.36 * i, 0.24, 4.18, 0.41, (i + 1) * 0.354, branch if i % 2 else bark)
    carousel()
