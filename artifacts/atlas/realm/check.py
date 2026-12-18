"""Inspect the exported GLBs directly, including the moving parts' swept heights."""

import json
import math
import struct
import sys
from pathlib import Path

base = Path(__file__).resolve().parents[3] / "web/public/atlas/realms"
motion = {
    "opera": ("MoonBackdrop", "WaveFront", "WaveBack"),
    "river-town": ("MillWheel",),
    "great-hall": ("Pendulum",),
    "shrine": ("Petals", "Bell"),
    "clockwork": ("MinuteHand", "HourHand", "GearA", "GearB", "GearC"),
    "glasshouse": ("Swallowtails",),
    "ski-resort": ("GondolaA", "GondolaB"),
    "autumn-fair": ("Carousel",),
    "toy-railway": ("Airplane", "Locomotive"),
}
vertical = {"WaveFront", "WaveBack", "Petals", "Swallowtails", "Carousel", "Airplane", "Locomotive"}
bounds = ((0, 1, 18.5), (0, -1, 18.5), (2, -1, 16), (2, 1, 21))
deck = 12.38


def clip(points, planes=bounds):
    # Sutherland-Hodgman contour clipping. A triangle crossing the board can
    # overlap even with all three vertices outside the footprint.
    for axis, sign, limit in planes:
        prev = points[-1]
        old = prev[axis] * sign - limit
        out = []
        for pt in points:
            d = pt[axis] * sign - limit
            if (old <= 0) != (d <= 0):
                t = old / (old - d)
                out.append(tuple(a + t * (b - a) for a, b in zip(prev, pt)))
            if d <= 0:
                out.append(pt)
            prev = pt
            old = d
        if not out:
            return -math.inf
        points = out
    return max(p[1] for p in points)


def verify(slug):
    raw = (base / (slug + ".glb")).read_bytes()
    magic, version, total, n = struct.unpack_from("<4sIII", raw)
    assert magic == b"glTF" and version == 2 and total == len(raw)
    doc = json.loads(raw[20 : 20 + n])

    def read(index):
        acc = doc["accessors"][index]
        view = doc["bufferViews"][acc["bufferView"]]
        fmt = struct.Struct(
            "<"
            + {5123: "H", 5125: "I", 5126: "f"}[acc["componentType"]]
            * {"VEC3": 3, "SCALAR": 1}[acc["type"]]
        )
        start = 28 + n + view.get("byteOffset", 0) + acc.get("byteOffset", 0)
        stride = view.get("byteStride", fmt.size)
        return [fmt.unpack_from(raw, start + stride * i) for i in range(acc["count"])]

    assert not doc.get("images") and not doc.get("animations")
    moving = motion[slug]
    assert set(moving) <= {ob["name"] for ob in doc["nodes"]}
    peaks = {}
    sight = {}
    draws = 0
    count = 0
    for ob in doc["nodes"]:
        assert not {"children", "rotation", "matrix", "scale"}.intersection(ob)
        name = ob["name"]
        x, y, z = ob.get("translation", (0, 0, 0))
        for prim in doc["meshes"][ob["mesh"]]["primitives"]:
            assert "COLOR_0" in prim["attributes"]
            ps = read(prim["attributes"]["POSITION"])
            ids = [i for (i,) in read(prim["indices"])]
            draws += 1
            count += len(ids) // 3
            if name in moving:
                if name in vertical or name.startswith("Gondola"):
                    # Rotation around vertical leaves all heights unchanged.
                    top = y + max(pt[1] for pt in ps) + (1.7 if name.startswith("Gondola") else 0)
                elif max(pt[2] for pt in ps) + z > -16:
                    # A complete spin around Z is conservative for swinging parts.
                    top = y + max(math.hypot(pt[0], pt[1]) for pt in ps)
                else:
                    top = -math.inf
            else:
                assert (x, y, z) == (0, 0, 0)
                top = max(clip([ps[ids[j + i]] for i in range(3)]) for j in range(0, len(ids), 3))
                # South-facing camera path. Any point above this 32-degree
                # plane can obscure the deck at the lowest camera elevation.
                slope = math.tan(math.radians(32))
                sight[name] = max(
                    (
                        clip(
                            [(a, b - slope * (c - 21), c) for a, b, c in triangle],
                            ((2, -1, -21), (0, -1, 18.5), (0, 1, 18.5)),
                        )
                        for j in range(0, len(ids), 3)
                        if max(ps[ids[j]][2], ps[ids[j + 1]][2], ps[ids[j + 2]][2]) >= 21
                        for triangle in ([ps[ids[j + i]] for i in range(3)],)
                    ),
                    default=-math.inf,
                )
            peaks[name] = top
    peak, name = max((v, k) for k, v in peaks.items())
    print(
        f"{slug:<14} {count:>6} triangles {draws:>2} draws {len(raw) / 1e6:.2f} MB. "
        f"Height {peak:.2f}, clearance {deck - peak:.2f} ({name})."
    )
    assert max(sight.values()) < deck, sight
    assert peak < 11.6 and count <= 120000 and draws < 60, peaks


if __name__ == "__main__":
    for item in sys.argv[1:] or motion:
        verify(item)
