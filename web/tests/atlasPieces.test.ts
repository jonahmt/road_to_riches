import assert from "node:assert/strict";
import { readFileSync, readdirSync } from "node:fs";
import { test } from "node:test";
import { Box3, Mesh, MeshStandardMaterial, Vector3 } from "three";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { live, models, portalColor, squareModel } from "../src/atlas/catalog.ts";

const atlas = new URL("../public/atlas/", import.meta.url);
const pieces = new URL("pieces/", atlas);
const owners = new Set([
  "checkpoint", "tax-office", "circus", "balloonport", "home", "woodshop", "shrine", "pet-shop",
  "royal-carriage", "flying-carpet", "gondola", "minecart", "sleigh", "airship", "locomotive", "longship",
]);
const portals = new Set(["doorway", "backstreet"]);
const glass = new Set(["hourglass", "ship-in-a-bottle"]);
const dice = new Set([
  "die-ivory", "die-royal", "die-fire", "die-glacier", "die-floral", "die-celestial",
  "die-haunted", "die-mechanical",
]);

test("the board uses the twelve special pieces, with per-suit dials and a fallback", () => {
  const expected = {
    CANNON: "cannon", STOCKBROKER: "stockbroker", VACANT_PLOT: "vacant-plot",
    VP_CHECKPOINT: "checkpoint", VP_TAX_OFFICE: "tax-office", SWITCH: "switch",
    ROLL_ON: "roll-on", BACKSTREET: "backstreet", DOORWAY: "doorway", BOOM: "boom",
    SUIT_YOURSELF: "suit-yourself", CHANGE_OF_SUIT: "change-of-suit",
  };
  assert.deepEqual(live, expected);
  for (const [type, slug] of Object.entries(expected)) {
    assert.equal(squareModel({ type, suit: null }), slug);
    assert.ok(models.includes(slug));
  }
  for (const suit of ["SPADE", "Heart", "diamond", "CLUB"]) {
    const slug = "change-of-suit-" + suit.toLowerCase();
    assert.equal(squareModel({ type: "CHANGE_OF_SUIT", suit }), slug);
    assert.equal(squareModel({ type: "SUIT_YOURSELF", suit }), "suit-yourself");
    assert.ok(models.includes(slug));
  }
  assert.equal(squareModel({ type: "CHANGE_OF_SUIT", suit: "wild" }), "change-of-suit");
  for (const type of ["SHOP", "BANK", "VP_PET_SHOP", "toString", "__proto__"]) {
    assert.equal(squareModel({ type, suit: "HEART" }), undefined);
  }
});

test("each portal uses only its own six-digit color override", () => {
  const custom_vars = { doorway_color: "#Aa9934", backstreet_color: "#58c315" };
  assert.equal(portalColor({ type: "DOORWAY", custom_vars }), "#Aa9934");
  assert.equal(portalColor({ type: "BACKSTREET", custom_vars }), "#58c315");
  assert.equal(portalColor({ type: "CANNON", custom_vars }), undefined);
  for (const slug of portals) {
    const type = slug.toUpperCase();
    for (const bad of [undefined, null, 34, "#ab3", "#ffffzz", "#12345678", "red"]) {
      assert.equal(portalColor({ type, custom_vars: { [slug + "_color"]: bad } }), "#56cfff");
    }
  }
});

test("all 48 miniatures have a GLB and a transparent picker image", () => {
  assert.equal(models.length, 48);
  assert.equal(new Set(models).size, models.length);
  assert.deepEqual(readdirSync(pieces).filter(f => f.endsWith(".glb")).sort(),
    models.map(slug => slug + ".glb").sort());
  for (const slug of [...owners, ...glass, ...portals, ...dice]) assert.ok(models.includes(slug), slug);
  for (const slug of models) {
    const png = readFileSync(new URL("plates/" + slug + ".png", atlas));
    assert.equal(png.toString("hex", 0, 8), "89504e470d0a1a0a", slug);
    assert.deepEqual([png.readUInt32BE(16), png.readUInt32BE(20), png[25]], [180, 146, 6], slug);
  }
});

// Count disconnected discs in the actual pip mesh. This remains independent of
// Blender's triangulation and the number of vertices used for each dot.
function checkPips(mesh: Mesh, center: Vector3) {
  const points = mesh.geometry.getAttribute("position");
  const triangles = mesh.geometry.index;
  assert.ok(triangles);
  const parent = Array.from({ length: points.count }, (_, i) => i);
  function root(i: number): number {
    while (i !== parent[i]) i = parent[i];
    return i;
  }
  for (let i = 0; i < triangles.count; i += 3) {
    const a = root(triangles.getX(i));
    parent[root(triangles.getX(i + 1))] = a;
    parent[root(triangles.getX(i + 2))] = a;
  }
  const sides = new Map<number, string>();
  for (let i = 0; i < points.count; i++) {
    const p = new Vector3().fromBufferAttribute(points, i).applyMatrix4(mesh.matrixWorld).sub(center);
    const faces = (["x", "y", "z"] as const).filter(axis => Math.abs(p[axis]) > 0.95);
    assert.equal(faces.length, 1);
    const axis = faces[0];
    assert.ok(Math.abs(p[axis]) < 1, "pip protrudes through the landing rim");
    const side = (p[axis] > 0 ? "+" : "-") + axis;
    const id = root(i);
    if (sides.has(id)) assert.equal(sides.get(id), side);
    sides.set(id, side);
  }
  const counts = Array.from(sides.values()).reduce<Record<string, number>>((result, face) => {
    result[face] = (result[face] ?? 0) + 1;
    return result;
  }, {});
  // Same orientation as TrodainDie, including opposite pairs summing to seven.
  assert.deepEqual(counts, { "+z": 1, "-z": 6, "+y": 2, "-y": 5, "+x": 3, "-x": 4 });
}

// Exercise the same loader as the viewer. Use the actual vertex positions,
// including all primitive transforms, rather than trusting accessor extrema.
for (const slug of models) {
  test("board bounds and paint slots for " + slug, async () => {
    const bytes = readFileSync(new URL(slug + ".glb", pieces));
    const { scene } = await new GLTFLoader().parseAsync(Uint8Array.from(bytes).buffer, "");
    const bounds = new Box3().setFromObject(scene, true);
    const center = bounds.getCenter(new Vector3());
    const size = bounds.getSize(new Vector3());
    assert.ok(Math.abs(center.x) < 1e-5 && Math.abs(center.z) < 1e-5);
    assert.ok(Math.abs(bounds.min.y) < 1e-5);
    assert.ok(size.x > 0 && size.x <= 2.95 && size.y > 0 && size.y <= 2.7 && size.z > 0 && size.z <= 2.12);
    if (dice.has(slug)) assert.deepEqual(size.toArray(), [2, 2, 2]);

    const materials: string[] = [];
    scene.traverse(obj => {
      if (!(obj instanceof Mesh)) return;
      const mat = obj.material;
      assert.ok(mat instanceof MeshStandardMaterial && mat.vertexColors);
      materials.push(mat.name);
      assert.equal(mat.transparent, mat.name === "Glass");
      const colors = obj.geometry.getAttribute("color");
      assert.equal(colors.count, obj.geometry.getAttribute("position").count);
      if (mat.name === "Pips") checkPips(obj, center);
      if (mat.name === "Owner" || mat.name === "Portal") {
        assert.equal(mat.color.getHexString(), mat.name === "Owner" ? "99a4b0" : "56cfff");
        // Recoloring replaces the base color. Tinted vertices must stay neutral.
        for (let i = 0; i < colors.count; i++) {
          assert.equal(colors.getX(i) + colors.getY(i) + colors.getZ(i), 3);
        }
      }
      mat.dispose();
      obj.geometry.dispose();
    });
    const expected = ["Paint"];
    if (owners.has(slug)) expected.push("Owner");
    if (portals.has(slug)) expected.push("Portal");
    if (glass.has(slug)) expected.push("Glass");
    if (dice.has(slug)) expected.push("Pips");
    assert.deepEqual(materials.sort(), expected.sort());
  });
}
