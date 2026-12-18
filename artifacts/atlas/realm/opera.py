"""The Night Voyage. A miniature opera house filled with a moving paper sea."""

from studio import (
    acorn,
    at,
    beam,
    box,
    cos,
    cyl,
    disk,
    flat,
    ink,
    ivory,
    layer,
    line,
    mesh,
    pi,
    pick,
    r,
    radial,
    rect,
    ring,
    sin,
    slab,
    tau,
    wall,
)

velvet = "9d1837"
red = "c5253f"
wine = "5c1836"
wood = "672c34"
golden = "f2b84f"
gilt = "c17b2c"
ebony = "21172b"
inkblue = "222149"
tiles = ["66283a", "652436", "852a3e", "633043"]


def drape(x, y, base, w, h):
    colors = [velvet, "c92843", "b8183b", wine]
    for i in range(24):

        def pt(j, fold):
            u = j / 24
            return (
                x + w * (u - 0.5) * (1 - 0.27 * fold),
                y + 0.32 * cos(j * pi * 0.5),
                base + h * fold,
            )

        flat([pt(i, 0), pt(i + 1, 0), pt(i + 1, 1), pt(i, 1)], colors[i % 4])
        beam(pt(i, 0.053), pt(i + 1, 0.053), 0.16, golden)


def mask(x, y, z, k, comedy):
    # Relief eye masks inspired by a bird of paradise.
    with at(x, y, z, pi / 2, k, axis="X"), at(rot=0.24 if comedy else -0.23):
        base = ivory if comedy else golden
        path = [
            (0, -1.58),
            (0.62, -1.32),
            (1.41, -0.19),
            (1.82, 1.58),
            (0.72, 1.04),
            (0, 1.36),
            (-0.72, 1.04),
            (-1.82, 1.58),
            (-1.41, -0.19),
            (-0.62, -1.32),
        ]
        slab(path, 0, 0.33, base)
        for s in [-1, 1]:
            with at(0.74 * s, 0.31, 0.34, -s * 0.29):
                disk(0, 0, 0, 0.54, ebony, 12, 0.42)
                beam((-0.46, 0.41, 0.1), (0.56, 0.42, 0.1), 0.098, gilt)
        mouth = [
            (0.19 * i, -0.88 + (0.31 if comedy else -0.28) * (i / 3) ** 2, 0.37)
            for i in range(-3, 4)
        ]
        line(mouth, 0.134, velvet)
        mesh(
            [(-0.21, -0.53, 0.35), (0.21, -0.53, 0.35), (0, 0.29, 0.35), (0, -0.42, 0.72)],
            [(0, 1, 3), (1, 2, 3), (2, 0, 3)],
            gilt,
        )
        for i in [-1, 0, 1]:
            with at(0, 1.19, 0, rot=i * 0.41):
                flat(
                    [(0, -0.04, 0.13), (0.36, 0.8, 0.13), (0, 1.91, 0.13), (-0.36, 0.8, 0.13)],
                    velvet if not i else "299d9b",
                )
                beam((0, 0.23, 0.16), (0, 1.42, 0.16), 0.07, golden)
        radial(0, 1.14, 0.38, 0.47, 5, gilt, 0.53)


def stage():
    with layer("The proscenium"):
        box(0, 29, 0, 65, 1.8, 27, ebony)
        box(0, 23.44, 0, 45.42, 12.9, 3.1, wood)
        apron = [(19 * sin(t * pi / 44), 17.08 - 4.29 * cos(t * pi / 44)) for t in range(-22, 23)]
        slab(apron, 0, 3.09, wood)
        slab(apron, 2.81, 0.17, gilt)
        slab(apron, 3.09, 0.11, "945138")
        for u, v in apron[::2]:
            cyl(u, v, 3.2, 0.25, 0.24, gilt, 7)
            cyl(u, v, 3.44, 0.17, 0.32, ivory, 7, 0.07)
        # The apron is shallow so the orchestra is visible from a high camera.
        for i in range(21):
            box(0, 17.38 + i * 0.53, 3.11, 43, 0.512, 0.1, pick(["834131", "a45c42", "98503e"]))
        box(0, 27.63, 3.22, 32, 0.47, 20.34, inkblue)
        for i in range(130):
            radial_x = r(-14, 14)
            h = r(4, 23)
            with at(radial_x, 27.34, h, pi / 2, axis="X"):
                radial(0, 0, 0, r(0.055, 0.33), 4, pick([golden, ivory, "cbbcef"]), 0.33)
        for s in (-1, 1):
            drape(16.98 * s, 22.79, 3.19, 9.59, 21.47)
            drape(21.57 * s, 20.74, 3.19, 6.87, 20.74)
            for x in [14.04, 22.81]:
                cyl(s * x, 19.13, 0.03, 0.87, 23.15, wood, 12)
                for b in [1.14, 3.11, 18.8, 21.16]:
                    cyl(s * x, 19.13, b, 1.07, 0.43, golden, 12)
                box(s * x, 19.13, 21.66, 2.46, 2.49, 1.27, gilt)
                acorn(s * x, 19.13, 22.94, 0.88, golden)
            box(18.55 * s, 19.12, 3.12, 7.43, 0.78, 18.61, wine)
            mask(18.45 * s, 18.54, 11.53, 1.83, s > 0)
            for j in range(5):
                with at((16.13 + j * 1.14) * s, 18.61, 6.74, pi / 2, axis="X"):
                    radial(0, 0, 0.16, 0.44, 5, golden)
        for x in [-9.4, 0, 9.4]:
            for i in range(18):

                def pt(u, frac):
                    return (
                        x + 9.48 * (u / 18 - 0.5),
                        19.39 - 0.22 * cos(u * pi),
                        24.23 - (1.69 + 2.35 * sin(pi * u / 18)) * frac,
                    )

                flat([pt(i, 1), pt(i + 1, 1), pt(i + 1, 0), pt(i, 0)], velvet if i % 2 else red)
                beam(pt(i, 1), pt(i + 1, 1), 0.18, golden)
            for dx in [-4.7, 4.7]:
                cyl(x + dx, 19.08, 20.51, 0.18, 2.83, golden, 8)
                cyl(x + dx, 19.08, 19.21, 0.48, 1.37, gilt, 8, 0.15)
        box(0, 19.53, 24.31, 48.62, 2.6, 0.63, gilt)
        box(0, 19.53, 23.87, 48.62, 2.64, 0.42, golden)
        for i in range(-13, 14):
            with at(i * 1.69, 18.15, 24.42, pi / 2, axis="X"):
                radial(0, 0, 0, 0.327, 4, ivory, 0.61)
        for i in range(-14, 15):
            u = i * 1.43
            cyl(u, 17.23, 3.12, 0.33, 0.31, gilt, 8)
            cyl(u, 17.23, 3.43, 0.27, 0.41, ivory, 8, 0.07)
    with layer("MoonBackdrop", (0, 26, 13.61)), at(0, 26, 13.61, pi / 2, axis="X"):
        cyl(0, 0, -0.41, 6.69, 0.42, inkblue, 48)
        ring(0, 0, 0.03, 6.66, 0.16, golden, 48)
        for i in range(24):
            with at(rot=tau * i / 24):
                radial(0, 5.84, 0.08, 0.54, 4, ivory, 0.39)
                if i % 2:
                    disk(0, 4.83, 0.088, 0.17, gilt, 8)
        disk(0, 0, 0.13, 4.14, ivory, 48)
        disk(1.32, 0.84, 0.18, 3.73, inkblue, 48)
        radial(1.81, 0.73, 0.21, 1.54, 5, golden, 0.42, 0.5 * pi)
        for i in [-1, 1]:
            radial(i * 1.57 + 1.21, 2.31, 0.23, 0.48, 4, ivory)
    with layer("Paper fleet"):
        for x, sail in [(-7.53, "dd6541"), (6.21, "8cbacb")]:
            with at(x, 22.61, 5.62):
                wall([(-2.26, 0), (2.72, 0), (4.21, 1.43), (-3.96, 1.43)], 0, 0.79, "ac5a35")
                box(0, -0.15, 1.12, 8.12, 0.38, 0.23, golden)
                cyl(0, 0, 0, 0.117, 6.79, golden, 8)
                flat([(0.17, 0, 1.81), (2.98, 0, 1.81), (0.17, 0, 6.61)], ivory)
                flat([(-2.86, 0, 1.81), (-0.18, 0, 1.81), (-0.18, 0, 5.83)], sail)
                flat([(0, 0, 6.86), (0, 0, 5.64), (2.27, 0, 6.14)], red)
    for i, (name, y, h, c) in enumerate(
        [("WaveFront", 20.32, 5.52, "4684ab"), ("WaveBack", 21.57, 6.62, "2b527a")]
    ):
        with layer(name):
            for j in range(-6, 6):
                with at(j * 2.42, y, h, 0.0):
                    wall(
                        [
                            (0, -3.11),
                            (2.43, -3.11),
                            (2.43, 0.07),
                            (1.91, 0.24),
                            (1.33, 0.68),
                            (1.84, 1.38),
                            (0.92, 1.14),
                            (0, 0.07),
                        ],
                        0,
                        0.23,
                        c,
                    )
                    line(
                        [(0.1, -0.06, 0.11), (0.99, -0.06, 1.14), (1.83, -0.06, 1.38)], 0.113, ivory
                    )


def gallery():
    # Three rings of gilded private boxes curve toward the open south cut.
    for sign in [-1, 1]:
        for i in range(-3, 3):
            with at(rot=i * 0.231 * sign), at(33.14 * sign, 0, 0, -sign * pi / 2):
                box(0, 1.16, 0, 7.72, 2.14, 21.21, ebony)
                drape(0, -0.23, 0.42, 7.78, 20.29)
                cyl(0, -2.34, 20.39, 4.01, 0.42, gilt, 16)
                cyl(0, -2.34, 20.81, 3.72, 0.32, wine, 16)
                cyl(0, -2.34, 21.14, 3.52, 0.21, golden, 16)
                cyl(0, -2.34, 21.35, 3.41, 0.12, wine, 16)
                radial(0, -2.34, 21.49, 2.91, 8, gilt, 0.51)
                disk(0, -2.34, 21.51, 0.82, velvet, 16)
                acorn(0, -2.34, 21.59, 0.71, golden)
                for h in [0, 6.81, 13.62]:
                    cyl(0, -2.34, h, 3.99, 0.42, golden, 12)
                    cyl(0, -2.34, h + 0.43, 3.86, 1.84, wine, 12)
                    cyl(0, -2.34, h + 2.27, 3.97, 0.34, gilt, 12)
                    for j in range(-2, 3):
                        with at(0, -2.34, h + 1.34, j * 0.49), at(0, -3.88, 0, pi / 2, axis="X"):
                            radial(0, 0, 0, 0.55, 5, golden, 0.54)
                    for j in [-1, 0, 1]:
                        box(j * 1.35, -2.52, h + 2.61, 1.22, 1.42, 0.46, red)
                        box(j * 1.35, -1.88, h + 3.07, 1.22, 0.27, 1.26, velvet)
                    for j in (-1, 1):
                        cyl(j * 3.34, -2.72, h + 2.6, 0.162, 4.18, gilt, 8)
                        cyl(j * 3.34, -2.72, h + 6.32, 0.31, 0.48, golden, 8)


def harp(x, y, z, k, rot):
    with at(x, y, z, rot, k):
        cyl(0, 0, 0, 1.65, 0.31, gilt, 12)
        box(0, 0, 0.26, 3.72, 1.12, 0.47, golden)
        cyl(1.62, 0, 0.68, 0.22, 5.61, gilt, 8)
        for i in range(4):
            cyl(1.62, 0, 0.81 + 1.55 * i, 0.29, 0.12, golden, 8)
        acorn(1.62, 0, 6.31, 0.51)
        beam((1.31, 0, 0.62), (-2.19, 0, 4.72), 0.49, gilt)

        def top(u):
            return 4.66 + 0.29 * sin(2.42 * u) + 0.66 * (u + 1.03)

        line([(i * 0.25, 0, top(i * 0.25)) for i in range(-9, 7)], 0.34, golden, 7)
        for i in range(-8, 6):
            u = 0.24 * i
            beam((u, 0, 2.16 - u * 1.17), (u, 0, top(u)), 0.05, ivory)


def piano(x, y, angle):
    with at(x, y, 0, angle):
        outline = [
            (-2.47, -2),
            (2.47, -2),
            (2.47, 0.62),
            (0.51, 0.74),
            (-0.19, 1.34),
            (-0.51, 3.61),
            (-1.11, 4.02),
            (-1.94, 4.02),
            (-2.47, 3.27),
        ]
        slab(outline, 1.1, 0.71, ebony)
        slab(outline, 1.83, 0.16, gilt)
        slab(outline, 1.99, 0.16, ebony)
        for u, v in [(-1.67, 3.1), (-1.98, -1.68), (1.98, -1.68)]:
            cyl(u, v, 0, 0.133, 1.23, ebony, 6, 0.26)
        box(0, -2.5, 1.01, 5, 1.13, 0.39, ebony)
        for i in range(25):
            u = (i - 12) * 0.19
            box(u, -2.52, 1.39, 0.172, 1.04, 0.15, ivory)
            if i % 7 not in [1, 5]:
                box(u + 0.09, -2.36, 1.56, 0.09, 0.63, 0.1, ink)
        box(0, -3.91, 0, 2, 0.81, 0.8, ebony)


def stand(x, y, angle):
    with at(x, y, 0, angle):
        cyl(0, 0, 0, 0.42, 0.12, gilt, 7)
        cyl(0, 0, 0.12, 0.066, 1.84, gilt, 7)
        with at(0, 0, 1.97, 0.72, axis="X"):
            box(0, 0, -0.11, 1.63, 1.14, 0.13, ebony)
            for s in [-1, 1]:
                rect(0.36 * s, 0, 0.05, 0.668, 0.984, ivory)
                for j in range(3):
                    rect(0.36 * s, (j - 1) * 0.24, 0.071, 0.54, 0.054, wood)
        cyl(0, -1.21, 0, 0.23, 0.74, wood, 8)
        cyl(0, -1.21, 0.74, 0.61, 0.22, velvet, 12)


def seat(x, y, z, rot):
    with at(x, y, z, rot):
        box(0, 0, 0, 1.31, 1.19, 0.48, wood)
        box(0, 0, 0.48, 1.43, 1.24, 0.29, red)
        box(0, -0.57, 0.43, 1.52, 0.32, 1.16, gilt)
        box(0, -0.58, 0.47, 1.44, 0.38, 1.21, velvet)
        box(0, -0.76, 1.19, 0.47, 0.074, 0.19, golden)
        for s in [-1, 1]:
            box(s * 0.736, 0, 0.51, 0.139, 1.14, 0.49, wood)


def opera():
    with layer("Auditorium"):
        rect(0, 0, -0.41, 260, 260, ebony)
        box(0, -7, -0.39, 68, 58, 0.38, wine)
        for i in range(-16, 17):
            for j in range(-18, 9):
                rect(i * 1.92, j * 1.84, 0, 1.89, 1.81, pick(tiles))
        rect(0, -9, 0.024, 5.53, 42, velvet)
        for s in [-1, 1]:
            for x in (2.07, 2.54):
                rect(s * x, -9, 0.053, 0.106, 42, golden)
            if s < 0:
                continue
            for j in range(-12, 3):
                with at(0, j * 2.73, 0.06):
                    ring(0, 0, 0, 1.11, 0.052, gilt, 16)
                    radial(0, 0, 0.026, 0.81, 6, "db604b", 0.51)
        for i in range(12):
            y = 2.61 - i * 2.31
            for side in [-1, 1]:
                for j in range(10):
                    x = side * (3.84 + j * 1.94 + 1.42 * (j > 5))
                    seat(x, y + 0.006 * x * x, 0, -x * 0.017)
        for s in [-1, 1]:
            for j in [0, 1]:
                for i in range(8):
                    seat(s * (18.62 + 2.21 * j), 3.12 + i * 1.81, 0, -s * 1.4)
    with layer("Orchestra pit"):
        prev = None
        for i in range(23):
            u = 15.65 * cos(i * pi / 22)
            v = 13.41 - 8.41 * sin(i * pi / 22)
            cyl(u, v, 0, 0.21, 1.13, gilt, 8)
            if prev is not None:
                beam(prev, (u, v, 1.13), 0.16, golden)
            prev = (u, v, 1.13)
        harp(-12.41, 10.85, 0, 1.01, -0.24)
        harp(12.41, 10.85, 0, 0.99, 0.21)
        piano(-5.32, 9.42, 0.39)
        for i in range(4):
            stand(i * 2.51 + 0.61, 7.76 + 0.47 * i, -0.22)
            stand(i * 2.51 + 1.12, 10.73 + 0.37 * i, -0.22)
    with layer("Gilded boxes"):
        gallery()
    stage()
