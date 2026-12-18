"""Check standalone Wilds exports from the command line, without Blender."""

import json
import math
import struct
from pathlib import Path

REALMS = Path(__file__).resolve().parents[3] / "web/public/atlas/realms"
FOOTPRINT = [(0, -1, 18.5), (0, 1, 18.5), (2, -1, 16), (2, 1, 21)]
LIMIT = 11.6


def intersecting(poly):
    # Clip to the board rectangle. Tall surrounding peaks are intentional.
    for axis, sign, bound in FOOTPRINT:
        if not poly:
            break
        prev = poly[-1]
        d = sign * prev[axis] - bound
        inside = []
        for v in poly:
            e = sign * v[axis] - bound
            if (e > 0) != (d > 0):
                a = d / (d - e)
                inside.append(tuple(x + (y - x) * a for x, y in zip(prev, v)))
            if e <= 0:
                inside.append(v)
            prev, d = v, e
        poly = inside
    return any(v[1] > LIMIT for v in poly)


def validate(slug):
    data = (REALMS / f"{slug}.glb").read_bytes()
    assert data[:4] == b"glTF"
    end = 20 + struct.unpack_from("<I", data, 12)[0]
    gltf = json.loads(data[20:end])
    verts = memoryview(data)[end + 8 :]

    def accessor(i):
        value = gltf["accessors"][i]
        view = gltf["bufferViews"][value["bufferView"]]
        start = view.get("byteOffset", 0) + value.get("byteOffset", 0)
        fmt = struct.Struct(
            {5121: "<B", 5123: "<H", 5125: "<I", 5126: "<3f"}[value["componentType"]]
        )
        step = view.get("byteStride", fmt.size)
        return (fmt.unpack_from(verts, start + step * j) for j in range(value["count"]))

    assert not gltf.get("images")
    for mat in gltf["materials"]:
        if mat["name"] != "Luminescence none":
            assert any(mat.get("emissiveFactor", []))

    tri = 0
    calls = 0
    collisions = {}
    for n in gltf["nodes"]:
        if "mesh" not in n:
            continue
        assert not {"matrix", "rotation", "scale", "children"}.intersection(n)
        tx, ty, tz = n.get("translation", [0, 0, 0])
        for p in gltf["meshes"][n["mesh"]]["primitives"]:
            assert "COLOR_0" in p["attributes"]
            calls += 1
            coords = [(x + tx, y + ty, z + tz) for x, y, z in accessor(p["attributes"]["POSITION"])]
            assert all(math.isfinite(x + y + z) for x, y, z in coords)
            # Bound the full continuous sweep for all moving pivots.
            if n["name"].startswith("Drifter_"):
                coords = [(x, y + 0.22, z) for x, y, z in coords]
            if n["name"].startswith("Rotor_"):
                r = max(math.hypot(x - tx, y - ty) for x, y, z in coords)
                if ty + r > LIMIT and abs(tx) - r <= 18.5 and max(q[2] for q in coords) >= -16:
                    collisions[n["name"] + " sweep"] = 1
            if n["name"].startswith("Orbiter_"):
                r = max(math.hypot(x - tx, z - tz) for x, y, z in coords)
                if max(q[1] for q in coords) > LIMIT and abs(tx) - r <= 18.5 and tz + r >= -16:
                    collisions[n["name"] + " sweep"] = 1
            indices = [i for (i,) in accessor(p["indices"])]
            assert len(indices) % 3 == 0
            tri += len(indices) // 3
            for i in range(0, len(indices), 3):
                a, b, c = (coords[t] for t in indices[i : i + 3])
                if max(a[1], b[1], c[1]) > LIMIT and intersecting([a, b, c]):
                    collisions[n["name"]] = collisions.get(n["name"], 0) + 1
    print(f"{slug:15s} {tri:6d} tris {calls:2d} calls {len(data):8d} bytes", collisions or "")
    return not collisions and 0 < tri < 120000 and calls < 60


if __name__ == "__main__":
    results = [validate(path.stem) for path in sorted(Path(__file__).parent.glob("*.blend"))]
    if len(results) != 9 or not all(results):
        raise SystemExit(1)
