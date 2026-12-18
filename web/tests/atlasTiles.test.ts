import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { registerHooks } from "node:module";
import { test, type TestContext } from "node:test";
import { Box3, Mesh, MeshStandardMaterial, Vector3, type Object3D } from "three";
import { live } from "../src/atlas/catalog.ts";
import { DISTRICT_BORDER_COLORS } from "../src/boardColors.ts";
import type { GameState, SquareInfo } from "../src/protocol.ts";
import type { Assets } from "../src/trodain/models.ts";

// Resolve the Vite imports just for models.ts, as in trodainBorder.test.ts.
const hooks = registerHooks({
  resolve(path, context, next) {
    if (context.parentURL?.endsWith("/trodain/models.ts") && path.startsWith(".")) {
      if (path.endsWith(".glb?url")) {
        return { url: new URL(path, context.parentURL).href, shortCircuit: true };
      }
      if (!path.endsWith(".ts")) return next(path + ".ts", context);
    }
    return next(path, context);
  },
  load(url, context, next) {
    if (url.endsWith(".glb?url")) {
      return { format: "module", shortCircuit: true, source: `export default ${JSON.stringify(url.slice(0, -4))}` };
    }
    return next(url, context);
  },
});
const { loadPiece, makeTile, ownerColors, updateTile } = await import("../src/trodain/models.ts");
hooks.deregister();
const { board }: GameState = JSON.parse(
  readFileSync(new URL("../src/trodain/showcase.json", import.meta.url), "utf8"),
);

function square(type: string, overrides: Partial<SquareInfo> = {}): SquareInfo {
  return { ...board.squares[1], property_owner: null, property_district: 2, type, ...overrides };
}

// Keep Three's actual GLTFLoader, materials, geometry, tile canvas texture and
// scene graph. Only network delivery and the browser's text rasterizer are stubbed.
function setup(t: TestContext) {
  const labels: string[] = [];
  const context = {
    fillRect() {}, strokeText() {}, fillText(label: string) { labels.push(label); },
  };
  Object.defineProperty(globalThis, "document", {
    configurable: true,
    value: { createElement: () => ({ getContext: () => context }) },
  });
  t.after(() => { Reflect.deleteProperty(globalThis, "document"); });
  t.mock.method(globalThis, "fetch", async (path: string) => {
    assert.match(path, /^\/atlas\/pieces\/[a-z-]+\.glb$/);
    return new Response(readFileSync(new URL("../public" + path, import.meta.url)));
  });
  const assets: Assets = new Map();
  const load = async (slug: string) => assets.set(slug, await loadPiece(slug));
  return { labels, assets, load };
}

function part(root: Object3D | null, name: string) {
  assert.ok(root);
  const mesh = root.getObjectsByProperty("isMesh", true).find(
    o => o instanceof Mesh && o.material.name === name,
  );
  assert.ok(mesh instanceof Mesh && mesh.material instanceof MeshStandardMaterial, name);
  return mesh;
}

test("every special square mounts its real asset above the inset with a clear label strip", async t => {
  const { assets, labels, load } = setup(t);
  const propertyLabels = new Map([
    ["VACANT_PLOT", "1,230"], ["VP_CHECKPOINT", "60"], ["VP_TAX_OFFICE", "TAX OFFICE"],
  ]);
  for (const [type, slug] of Object.entries(live)) {
    await load(slug);
    const tile = makeTile();
    const sq = square(type, { shop_current_value: 1230, checkpoint_toll: 60 });
    assert.ok(updateTile(tile, assets, sq, 0, false), slug);
    assert.equal(tile.model, slug);
    assert.equal(labels.at(-1), propertyLabels.get(type) ?? type.replaceAll("_", " "));
    if (propertyLabels.has(type)) assert.equal(tile.edge, DISTRICT_BORDER_COLORS[2]);
    assert.ok(tile.piece && tile.piece.parent === tile.group);
    assert.equal(part(tile.piece, "Paint").geometry, part(assets.get(slug)!, "Paint").geometry);
    tile.group.updateMatrixWorld(true);
    const bounds = new Box3().setFromObject(tile.piece, true).translate(tile.group.position.clone().negate());
    const face = tile.surface.geometry.parameters.width;
    assert.ok(Math.abs(bounds.getCenter(new Vector3()).x) < 1e-5, slug);
    assert.ok(bounds.min.x > -face / 2 && bounds.max.x < face / 2, slug);
    assert.ok(bounds.min.z > -face / 2 && bounds.max.z < (359 / 512 - .5) * face, slug);
    assert.ok(Math.abs(bounds.min.y - tile.surface.position.y) < .001, slug);
    const pivot = tile.piece;
    assert.equal(updateTile(tile, assets, sq, 0, false), false);
    assert.equal(tile.piece, pivot);
  }
});

test("late loads fill an empty tile and a stale result cannot restore the previous piece", async t => {
  const { assets, labels, load } = setup(t);
  const tile = makeTile();
  const cannon = square("CANNON");
  const broker = square("STOCKBROKER");
  updateTile(tile, assets, cannon, 0, true);
  assert.equal(tile.group.children.length, 2);
  assert.equal(labels.at(-1), "CANNON");
  await load("cannon");
  assert.ok(updateTile(tile, assets, cannon, 0, true));
  const mounted = tile.piece;
  assert.ok(mounted);
  assert.equal(tile.birth, 0);
  updateTile(tile, assets, broker, 0, true);
  assert.equal(mounted.parent, null);
  assert.equal(tile.piece, null);
  updateTile(tile, assets, cannon, 0, true);
  const current = tile.piece;
  await load("stockbroker");
  assert.equal(updateTile(tile, assets, cannon, 0, false), false);
  assert.equal(tile.piece, current);
  assert.equal(tile.model, "cannon");
  assert.deepEqual(labels, ["CANNON", "STOCKBROKER", "CANNON"]);
});

test("checkpoint toll changes repaint only the label, ownership changes replace only local tint", async t => {
  const { assets, labels, load } = setup(t);
  await load("checkpoint");
  const tile = makeTile();
  const sq = square("VP_CHECKPOINT", { property_owner: 1, checkpoint_toll: 40 });
  updateTile(tile, assets, sq, 0, false);
  const original = tile.piece;
  const tint = part(original, "Owner").material;
  const paint = part(original, "Paint").material;
  const source = part(assets.get("checkpoint")!, "Owner").material;
  assert.notEqual(tint, source);
  assert.equal(tint.color.getHexString(), ownerColors[1].slice(1));
  const disposed = t.mock.fn();
  const paintDisposed = t.mock.fn();
  tint.addEventListener("dispose", disposed);
  paint.addEventListener("dispose", paintDisposed);
  sq.checkpoint_toll = 80;
  assert.equal(updateTile(tile, assets, sq, 0, false), false);
  assert.deepEqual(labels, ["40", "80"]);
  assert.equal(tile.piece, original);
  sq.property_owner = 3;
  assert.ok(updateTile(tile, assets, sq, 0, false));
  assert.equal(disposed.mock.callCount(), 1);
  assert.equal(paintDisposed.mock.callCount(), 0);
  assert.equal(part(tile.piece, "Paint").material, paint);
  assert.equal(part(tile.piece, "Owner").material.color.getHexString(), ownerColors[3].slice(1));
  assert.equal(source.color.getHexString(), "99a4b0");
});

test("portal overrides update in place without bleeding into a second tile", async t => {
  const { assets, load } = setup(t);
  for (const type of ["DOORWAY", "BACKSTREET"]) {
    const slug = type.toLowerCase();
    await load(slug);
    const left = makeTile(), right = makeTile();
    const sq = square(type);
    updateTile(left, assets, sq, 0, false);
    updateTile(right, assets, sq, 0, false);
    sq.custom_vars = { [slug + "_color"]: "#82b043" };
    assert.ok(updateTile(left, assets, sq, 0, false));
    assert.equal(part(left.piece, "Portal").material.color.getHexString(), "82b043");
    assert.equal(part(right.piece, "Portal").material.color.getHexString(), "56cfff");
    sq.custom_vars = {};
    assert.ok(updateTile(left, assets, sq, 0, false));
    assert.equal(part(left.piece, "Portal").material.color.getHexString(), "56cfff");
  }
});

test("display-only tiles preserve owner defaults and keep glass clear of opaque shadows", async t => {
  const { assets, load } = setup(t);
  const tile = makeTile();
  await load("circus");
  updateTile(tile, assets, square("CIRCUS"), 0, false);
  assert.equal(part(tile.piece, "Owner").material.color.getHexString(), "99a4b0");
  for (const slug of ["hourglass", "ship-in-a-bottle"]) {
    await load(slug);
    updateTile(tile, assets, square(slug.toUpperCase()), 0, false);
    const glass = part(tile.piece, "Glass");
    assert.ok(glass.material.transparent && glass.material.opacity < .5);
    assert.equal(glass.castShadow, false);
    assert.equal(glass.receiveShadow, false);
    assert.equal(part(tile.piece, "Paint").castShadow, true);
  }
});

test("a change of suit replaces the dial, updates its label and leaves no old mesh", async t => {
  const { assets, labels, load } = setup(t);
  const tile = makeTile();
  const sq = square("CHANGE_OF_SUIT");
  for (const suit of ["HEART", "CLUB", "SPADE", "DIAMOND", null]) {
    sq.suit = suit;
    const slug = suit ? "change-of-suit-" + suit.toLowerCase() : "change-of-suit";
    await load(slug);
    const old = tile.piece;
    assert.ok(updateTile(tile, assets, sq, 0, true));
    assert.equal(tile.model, slug);
    assert.equal(tile.spin, false);
    assert.equal(labels.at(-1), suit ?? "CHANGE OF SUIT");
    assert.equal(part(tile.piece, "Paint").geometry, part(assets.get(slug)!, "Paint").geometry);
    if (old) {
      assert.equal(old.parent, null);
      assert.ok(tile.birth > 0);
    }
  }
});
