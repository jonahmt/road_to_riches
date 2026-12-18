import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { registerHooks } from "node:module";
import { test } from "node:test";
import { Group, Mesh, Vector3 } from "three";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";

// Resolve Vite's asset imports to local files without running a dev server.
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
const { loadModels, makeTile, rankOf, updateTile } = await import("../src/trodain/models.ts");
hooks.deregister();

test("82° overview keeps each shop and its neighbours clear of every price strip", async t => {
  t.mock.method(GLTFLoader.prototype, "loadAsync", async (url: string) => {
    if (!url.includes("/level-")) return { scene: new Group() };
    const bytes = readFileSync(new URL(url));
    return new GLTFLoader().parseAsync(Uint8Array.from(bytes).buffer, "");
  });
  const models = await loadModels();
  const { board } = JSON.parse(readFileSync(new URL("../src/trodain/showcase.json", import.meta.url), "utf8"));
  const tile = makeTile();
  const face = tile.surface.geometry.parameters.width;
  const plane = tile.surface.position.y;
  // Shortest 3° lens distance at fit-to-board zoom. Allow for all ±16 tile
  // positions plus half a viewport of HUD offset in either direction.
  const angle = 82 * Math.PI / 180;
  const distance = 20 / Math.tan(1.5 * Math.PI / 180);
  const cameraHeight = distance * Math.sin(angle);
  const cameraZ = distance * Math.cos(angle);
  const offset = 16 + 20 / Math.sin(angle);
  const point = new Vector3();
  // The inner edge of the raised rim limits the safe area for painted text.
  const rim = tile.group.children.find(child => child instanceof Mesh && child.material === tile.border);
  assert.ok(rim instanceof Mesh);
  const positions = rim.geometry.attributes.position;
  let inset = face / 2;
  for (let i = 0; i < positions.count; i++) {
    point.fromBufferAttribute(positions, i);
    if (point.y < plane - 1e-6) continue;
    const k = (point.y - plane) / (cameraHeight - point.y);
    inset = Math.min(inset, Math.max(Math.abs(point.x), Math.abs(point.z)) - (cameraZ + offset) * k);
  }
  let strip = NaN, label = "";
  const context = {
    font: "", lineWidth: 0, textAlign: "", textBaseline: "",
    fillRect(_x: number, _y: number, _w: number, h: number) { strip = (h / canvas.height - .5) * face; },
    strokeText() {},
    fillText(text: string, x: number, y: number, width: number) {
      label = text;
      assert.equal(this.textAlign, "center");
      assert.equal(this.textBaseline, "alphabetic");
      const size = Number(this.font.match(/(\d+)px/)?.[1]);
      const pad = this.lineWidth / 2;
      const horizontal = Math.abs(x - canvas.width / 2) + width / 2 + pad;
      assert.ok(horizontal * face / canvas.width < inset);
      // Budget .85 em above the baseline for digits and .25 below for commas.
      assert.ok(((y - .85 * size - pad) / canvas.height - .5) * face > strip);
      assert.ok(((y + .25 * size + pad) / canvas.height - .5) * face < inset);
    },
  };
  const canvas = { width: 0, height: 0, getContext: () => context };
  Object.defineProperty(globalThis, "document", { configurable: true, value: { createElement: () => canvas } });
  t.after(() => { Reflect.deleteProperty(globalThis, "document"); });

  for (const [index, amount] of [9, 89, 123, 630, 1698, 4560, 10640].entries()) {
    const level = index + 1;
    assert.equal(rankOf(amount), level);
    updateTile(tile, models, board.squares[1], amount, false);
    assert.equal(label, amount.toLocaleString("en-US"));
    assert.ok(tile.piece);
    tile.group.updateMatrixWorld(true);
    let front = -Infinity, back = Infinity, side = 0;
    tile.piece.traverse(mesh => {
      if (!(mesh instanceof Mesh)) return;
      const vertices = mesh.geometry.attributes.position;
      for (let i = 0; i < vertices.count; i++) {
        point.fromBufferAttribute(vertices, i).applyMatrix4(mesh.matrixWorld).sub(tile.group.position);
        // Intersect the ray from the camera through this vertex with the face.
        // Every point on the triangle lands inside its projected vertex hull.
        const k = (point.y - plane) / (cameraHeight - point.y);
        front = Math.max(front, point.z + (point.z - cameraZ + offset) * k);
        back = Math.min(back, point.z + (point.z - cameraZ - offset) * k);
        side = Math.max(side, Math.abs(point.x) * (1 + k) + offset * k);
      }
    });
    assert.ok(Number.isFinite(front) && front < strip, `L${level} reaches its own strip`);
    assert.ok(back > -4 + face / 2, `L${level} covers the price behind it`);
    assert.ok(side < 4 - face / 2, `L${level} covers a lateral neighbour`);
    t.diagnostic(`L${level} clearance: own ${(strip - front).toFixed(3)}, rear ${(back + 4 - face / 2).toFixed(3)}, side ${(4 - face / 2 - side).toFixed(3)}`);
  }
});
