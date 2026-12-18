import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import { readFileSync } from "node:fs";
import { registerHooks } from "node:module";
import { test, type TestContext } from "node:test";
import { Box3, BoxGeometry, Group, Mesh, MeshStandardMaterial, Texture } from "three";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import type { GameState, SquareInfo } from "../src/protocol.ts";

// Use the actual Vite asset paths without starting a server or opening a GPU context.
const hooks = registerHooks({
  resolve(path, context, next) {
    if (context.parentURL?.endsWith("/trodain/models.ts") && path.startsWith(".")) {
      if (path.endsWith(".glb?url")) return { url: new URL(path, context.parentURL).href, shortCircuit: true };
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
const { loadModels, makeTile, updateTile } = await import("../src/trodain/models.ts");
hooks.deregister();

const { board }: GameState = JSON.parse(readFileSync(new URL("../src/trodain/showcase.json", import.meta.url), "utf8"));
const shop = board.squares[13];

function fixture(t: TestContext) {
  const labels: string[] = [];
  const context = { fillRect() {}, strokeText() {}, fillText(text: string) { labels.push(text); } };
  Object.defineProperty(globalThis, "document", {
    configurable: true, value: { createElement: () => ({ getContext: () => context }) },
  });
  t.after(() => { Reflect.deleteProperty(globalThis, "document"); });

  const mesh = new Mesh(new BoxGeometry(), new MeshStandardMaterial({ name: "Owner" }));
  const template = new Group().add(mesh);
  const assets = new Map([["s1", template], ["s2", template]]);
  const tile = makeTile();
  const draw = (sq: SquareInfo, rent = 40) => updateTile(tile, assets, sq, rent, true);
  assert.equal(draw(shop), true);
  const map = tile.surface.material.map;
  const piece = tile.piece;
  assert.ok(map && piece);
  return { tile, labels, draw, piece, map };
}

test("price-only updates reuse one canvas, texture and model without shadow invalidation", t => {
  const { labels, tile, draw, piece, map } = fixture(t);
  const version = map.version;
  const program = tile.surface.material.version;
  map.addEventListener("dispose", () => assert.fail("replaced the texture"));
  for (let i = 0; i < 50; i++) assert.equal(draw({ ...shop }), false);
  assert.equal(map.version, version);
  assert.equal(draw(shop, 44), false);
  assert.equal(draw({ ...shop, statuses: [{ type: "price_hike", modifier: 25, remaining_turns: 1 }] }, 44), false);
  const closed = (n: number) => ({ ...shop, statuses: [{ type: "closed", modifier: 0, remaining_turns: n }] });
  assert.equal(draw(closed(2)), false);
  const firstClosed = map.version;
  assert.equal(draw(closed(1), 46), false);
  assert.equal(map.version, firstClosed);
  assert.equal(draw(shop, 46), false);
  assert.deepEqual(labels, ["40", "44", "55", "CLOSED", "46"]);
  assert.equal(map.version, version + 4);
  assert.equal(tile.surface.material.map, map);
  assert.equal(tile.surface.material.version, program);
  assert.equal(tile.piece, piece);
  assert.equal(tile.birth, 0);
});

test("rank, owner and position changes invalidate shadows while placement keeps the mesh", t => {
  const { tile, draw, piece, map } = fixture(t);
  let discarded = 0;
  piece.traverse(node => {
    if (node instanceof Mesh) node.material.addEventListener("dispose", () => discarded++);
  });
  assert.equal(draw(shop, 50), true);
  assert.equal(discarded, 1);
  assert.equal(piece.parent, null);
  const promoted = tile.piece;
  assert.ok(promoted && promoted !== piece && tile.birth > 0);
  const birth = tile.birth;
  assert.equal(draw(shop, 51), false);
  assert.equal(tile.birth, birth);
  const transfer = { ...shop, property_owner: 2 };
  tile.birth = 0;
  const before = map.version;
  assert.equal(draw(transfer, 51), true);
  assert.notEqual(tile.piece, promoted);
  assert.ok(tile.birth > 0);
  assert.equal(map.version, before + 1, "repaint the owner even at identical rent");
  const sold = tile.piece;
  assert.equal(draw({ ...transfer, position: [8, 12] }, 51), true);
  assert.equal(tile.piece, sold);
  assert.equal(tile.surface.material.map, map);
  assert.equal(map.version, before + 1);
});

test("bank and four suits use byte-identical parchment and share one texture per court", async t => {
  const names = ["bank", "heart", "spade", "diamond", "club"];
  const signatures = new Set<string>();
  t.mock.method(GLTFLoader.prototype, "loadAsync", async (url: string) => {
    const scene = new Group();
    if (!url.includes("/landmarks/glb/")) return { scene };
    const glb = readFileSync(new URL(url));
    const end = 20 + glb.readUInt32LE(12);
    const data = JSON.parse(glb.toString("utf8", 20, end));
    const binding = data.materials.find((m: any) => m.pbrMetallicRoughness?.baseColorTexture)
      .pbrMetallicRoughness.baseColorTexture;
    const texture = data.textures[binding.index];
    const image = data.images[texture.source];
    assert.equal(image.name, "Parchment");
    const view = data.bufferViews[image.bufferView];
    const start = end + 8 + (view.byteOffset ?? 0);
    const png = glb.subarray(start, start + view.byteLength);
    signatures.add(createHash("sha256").update(png).update(JSON.stringify([data.samplers[texture.sampler], binding])).digest("hex"));
    const map = new Texture();
    map.name = image.name;
    scene.add(new Mesh(new BoxGeometry(), new MeshStandardMaterial({ map })));
    return { scene };
  });
  async function sharedTexture() {
    const assets = await loadModels();
    const maps = names.map(name => (assets.get(name)!.children[0] as Mesh<BoxGeometry, MeshStandardMaterial>).material.map);
    assert.ok(maps[0] && maps.every(map => map === maps[0]));
    return maps[0];
  }
  assert.notEqual(await sharedTexture(), await sharedTexture());
  assert.equal(signatures.size, 1, "divergent landmark images or samplers must not be shared");
});

test("bank stays centered inside the inset and leaves its front row free", t => {
  fixture(t);
  const glb=readFileSync(new URL("../../artifacts/star_shops/landmarks/glb/bank.glb",import.meta.url));
  const data=JSON.parse(glb.toString("utf8",20,20+glb.readUInt32LE(12)));
  const bank=new Group();
  for(const p of data.meshes[0].primitives) {
    const {min,max}=data.accessors[p.attributes.POSITION];
    const box=new Mesh(new BoxGeometry(max[0]-min[0],max[1]-min[1],max[2]-min[2]));
    box.position.set((min[0]+max[0])/2,(min[1]+max[1])/2,(min[2]+max[2])/2);
    bank.add(box);
  }
  const tile=makeTile();
  updateTile(tile,new Map([["bank",bank]]),board.squares[0],0,false);
  const {min,max}=new Box3().setFromObject(tile.piece!);
  assert.ok(Math.abs(max.x+min.x)<1e-5);
  assert.ok(max.x<1.665 && min.z> -1.665 && max.z<.33);
  assert.ok(Math.abs(min.y-.109)<1e-5);
});
