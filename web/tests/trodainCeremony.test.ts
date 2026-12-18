import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import { fileURLToPath } from "node:url";
import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { build } from "vite";
import type { PresentationState } from "../src/presentationQueue.ts";
import { reviewEvents } from "../src/trodain/reviewEvents.ts";

const state = JSON.parse(readFileSync(new URL("../src/trodain/showcase.json", import.meta.url), "utf8"));
const example = (id: string) => {
  const event = reviewEvents.find(p => p.requestId === id);
  assert.ok(event, id);
  return event;
};

// Compile the real event component without the game, a server or a WebGL context.
// Server rendering normally skips effects. Run the keyboard binding in a test
// window so a first key can exercise the actual React transition to page two.
const bundle = await build({
  root: fileURLToPath(new URL("../", import.meta.url)),
  configFile: false,
  logLevel: "error",
  build: {
    ssr: "./src/trodain/CourtEvent.tsx",
    write: false,
    rolldownOptions: { output: { paths: id => import.meta.resolve(id) } },
  },
});
assert.ok("output" in bundle && bundle.output[0].type === "chunk");
const react = import.meta.resolve("react");
const hooks = "data:text/javascript," + encodeURIComponent(`
  export * from "${react}";
  export let mount, panel;
  export const setMount = (fn, node) => { mount = fn; panel = node; };
  export const useRef = () => ({current: panel});
  export const useEffect = fn => mount(fn);
`);
const { setMount } = await import(hooks);
const source = bundle.output[0].code.replace(react, hooks);
const { default: CourtEvent }: typeof import("../src/trodain/CourtEvent.tsx") =
  await import("data:text/javascript;base64," + Buffer.from(source).toString("base64"));

function exercise(presentation: PresentationState, viewer = 0, firstKey?: string) {
  const target = new EventTarget();
  // Node's removeEventListener requires the object form for capture listeners.
  const remove = target.removeEventListener.bind(target);
  target.removeEventListener = (name, listener, options) =>
    remove(name, listener, typeof options === "boolean" ? { capture: options } : options);
  const dataset = { gameplayHotkeysSuppressed: "false" };
  const canAdvance = viewer === presentation.playerId && !presentation.acknowledgmentPending;
  let focused = "";
  const panel = {
    focus() { focused = "dialog"; },
    contains() { return false; },
    querySelector(selector: string) {
      assert.equal(selector, "button:enabled");
      return canAdvance ? { focus() { focused = "continue"; } } : null;
    },
  };
  let calls = 0, cleanup: (() => void) | undefined;
  function press(key: string, options = {}) {
    const event = Object.assign(new Event("keydown", { cancelable: true }), { key, ...options });
    target.dispatchEvent(event);
    return event.defaultPrevented;
  }
  setMount((effect: () => () => void) => {
    cleanup?.();
    cleanup = effect();
    if (firstKey) {
      const key = firstKey;
      firstKey = undefined;
      press(key);
    }
  }, panel);
  Object.assign(globalThis, { window: target, document: { body: { dataset } } });
  try {
    const html = renderToStaticMarkup(createElement(CourtEvent, {
      presentation, state, assignedPlayerId: viewer, onContinue: () => calls++,
    }));
    assert.match(html, /class="ce-overlay[^"]*" role="dialog" aria-modal="true"/);
    assert.doesNotMatch(html, /promotion-overlay|payment-overlay|stock-price-change-overlay|venture-card-reveal|NaN/);
    assert.equal((html.match(/<button\b/g) ?? []).length, 1);
    assert.equal(calls, 0, "initial display and promotion page turn cannot acknowledge the event");
    for (const shiftKey of [false, true]) {
      focused = "";
      assert.equal(press("Tab", { shiftKey }), true);
      assert.equal(focused, canAdvance ? "continue" : "dialog");
    }
    if (canAdvance) {
      assert.match(html, /<kbd>Space<\/kbd>/);
      assert.equal(press("Enter", { altKey: true }), false);
      assert.equal(press(" ", { repeat: true }), true);
      assert.equal(press("ArrowUp"), true);
      dataset.gameplayHotkeysSuppressed = "true";
      assert.equal(press("Tab"), false);
      assert.equal(press("Enter"), false);
      dataset.gameplayHotkeysSuppressed = "false";
      assert.equal(calls, 0);
      if (presentation.type !== "promotion_completed" || html.includes("Total promotion salary")) {
        assert.equal(press("Enter"), true);
        assert.equal(calls, 1);
      }
    } else {
      assert.match(html, /<button[^>]*disabled/);
      assert.match(html, presentation.acknowledgmentPending ? /Continuing/ : /Waiting for Player 0/);
      press("Enter");
      press(" ");
      assert.equal(calls, 0);
    }
    return html;
  } finally {
    cleanup?.();
    Reflect.deleteProperty(globalThis, "window");
    Reflect.deleteProperty(globalThis, "document");
  }
}

test("promotion waits for Space, itemizes salary and only then acknowledges", () => {
  const p = example("promotion_completed");
  const first = exercise(p);
  assert.match(first, /Promotion!.*Level 4 to Level 5.*View salary/);
  assert.doesNotMatch(first, /Total promotion salary/);
  const second = exercise(p, 0, " ");
  assert.doesNotMatch(second, /View salary|Level 4 to Level 5/);
  assert.match(second, /Your salary.*Base salary.*\+300.*Level bonus.*\+400.*Shop bonus.*\+1,239.*Comeback bonus.*>0</);
  assert.match(second, /Total promotion salary.*\+1,939.*Ready cash.*2,059.*Continue/);
});

test("shop payment includes only applicable commission and dividend rows", () => {
  const simple = exercise(example("rent_payment-shop"));
  assert.match(simple, /Square #11.*You.*Player 3.*>65<small>G/);
  assert.doesNotMatch(simple, /Commissions|Stock dividends/);
  const payouts = exercise(example("rent_payment-payouts"));
  assert.match(payouts, /Square #25.*You.*Player 2.*>630<small>G/);
  assert.match(payouts, /Commissions.*Player 1 · 20%.*\+126.*Stock dividends.*Player 2.*\+126/);
});

test("both market directions preserve the district, share counts and signed impact", () => {
  for (const direction of ["rise", "fall"]) {
    const event = example("stock_price_changed-" + direction);
    const html = exercise(event);
    assert.ok(html.includes("District D stock price " + direction + "s!"));
    assert.ok(html.includes(`data-direction="${direction}"`));
    assert.match(html, /class="ce-market-sweep" aria-hidden="true".*class="ce-market-trail".*class="ce-quote".*class="ce-holdings"/);
    assert.equal((html.match(/class="ce-share-note"/g) ?? []).length, 5);
    assert.equal((html.match(/class="ce-glint"/g) ?? []).length, 12);
    assert.equal((html.match(/class="th-knight"/g) ?? []).length, 4);
    assert.ok(html.includes(direction === "rise" ? "Profit" : "Loss"));
    assert.ok(html.includes(event.data.old_price + " to 124"));
    const holdings = event.data.holdings as { quantity: number; value_change: number }[];
    for (const { quantity, value_change } of holdings) {
      const change = (value_change > 0 ? "+" : "") + value_change;
      assert.ok(html.includes(`<b>${quantity}</b><strong data-gain="${Math.sign(value_change)}">${change}<small>G</small></strong>`));
    }
  }
});

test("stock changes keep unaffected players neutral and an unchanged price has no arrow", () => {
  const base = example("stock_price_changed-fall");
  const event = {...base, data: {...base.data, old_price:9, new_price:7,
    holdings:[{player_id:1, quantity:59, value_change:-118}]}};
  const drop = exercise(event);
  assert.match(drop, /Player 1, 59 shares, -118G/);
  assert.equal((drop.match(/data-gain="0"/g) ?? []).length, 3);
  const flat = exercise({...event, data:{...event.data, new_price:9, holdings:[]}});
  assert.match(flat, /data-direction="flat".*District D stock price holds/);
  assert.doesNotMatch(flat, /ce-market-sweep|ce-market-trail|stock price falls|stock price rises/);
});

test("the illustrated card retains the server name, number and description, with a generic fallback", () => {
  const card = example("venture_card_revealed");
  const html = exercise(card);
  assert.match(html, /aria-labelledby="venture-card-title".*№ 004.*tv-engraving.*id="venture-card-title">Lucky Roll/);
  assert.ok(html.includes(String(card.data.description)));
  const fallback = exercise({ ...example("festival_begins"), data: { description: "The gates are open." } });
  assert.match(fallback, /Game Event.*Festival Begins.*The gates are open/);
  assert.doesNotMatch(fallback, /tv-engraving/);
});

test("a remote promotion immediately shows the new level and salary without granting control", () => {
  const remote = example("promotion_completed");
  const first = exercise(remote, 2);
  assert.match(first, /Level 5 · Royal bank.*Player 0’s salary.*Total promotion salary.*\+1,939.*Ready cash.*2,059/);
  assert.doesNotMatch(first, /View salary/);
  assert.equal(exercise(remote, 2, "Enter"), first);
});

test("spectators and pending acknowledgments cannot use Enter or Space to skip or turn a page", () => {
  for (const id of ["promotion_completed", "rent_payment-payouts", "stock_price_changed-fall", "venture_card_revealed", "festival_begins"]) {
    const p = example(id);
    assert.doesNotMatch(exercise(p, 2, "Enter"), /View salary|<kbd>Space<\/kbd>/);
    assert.doesNotMatch(exercise({ ...p, acknowledgmentPending: true }, 0, " "), /Total promotion salary/);
  }
});

// Read the Blender exports directly, including the bank's textured mesh,
// without instantiating an image decoder or WebGL renderer.
function landmark(path: string) {
  const file = readFileSync(new URL(path, import.meta.url));
  const end = 20 + file.readUInt32LE(12);
  const gltf = JSON.parse(file.toString("utf8", 20, end));
  const mesh = gltf.meshes[0].primitives[0];
  function accessor(id: number, componentType: number) {
    const a = gltf.accessors[id], view = gltf.bufferViews[a.bufferView];
    assert.equal(a.componentType, componentType);
    assert.equal(view.byteStride, undefined);
    return { count: a.count, offset: end + 8 + (a.byteOffset ?? 0) + (view.byteOffset ?? 0) };
  }
  const position = accessor(mesh.attributes.POSITION, 5126);
  const index = accessor(mesh.indices, 5123);
  const vertices = Array.from({ length: position.count }, (_, i) => {
    const offset = position.offset + 12 * i;
    return { x: file.readFloatLE(offset), y: file.readFloatLE(offset + 4), z: file.readFloatLE(offset + 8) };
  });
  const triangles = Array.from({ length: index.count / 3 }, (_, i) =>
    [0, 1, 2].map(j => vertices[file.readUInt16LE(index.offset + 6 * i + 2 * j)]));
  return { vertices, triangles };
}

test("the arcade plinth faces straight ahead with the cabinet centered on its tile", () => {
  const { vertices } = landmark("../public/trodain/arcade.glb");
  const base = vertices.filter(p => Math.abs(p.y) < 1e-5);
  for (const axis of ["x", "z"] as const) {
    const values = vertices.map(v => v[axis]);
    assert.ok(Math.abs(Math.min(...values) + Math.max(...values)) < 1e-5);
    assert.equal(new Set(base.map(v => v[axis].toFixed(4))).size, 2, "rotated base on " + axis);
  }
  const width = Math.max(...base.map(p => p.x)) - Math.min(...base.map(p => p.x));
  const depth = Math.max(...base.map(p => p.z)) - Math.min(...base.map(p => p.z));
  assert.ok(width > depth);
});

test("the two bank roof slopes and their ivory trims cover the gable exactly once", () => {
  const { triangles } = landmark("../../artifacts/star_shops/landmarks/glb/bank.glb");
  // In the Y-up export each slope runs from the ridge at 2.438 to a
  // 1.77-high eave. Its XZ projection is one rectangle, including the trim.
  for (const sign of [-1, 1]) {
    const slope = triangles.filter(face => face.every(({ x, y }) =>
      x * sign >= 0 && Math.abs(y - (2.438 - Math.abs(x) * .668 / 1.536)) < 1e-5));
    assert.ok(slope.length >= 4);
    const area = slope.reduce((sum, [a, b, c]) => sum + Math.abs(
      (b.x - a.x) * (c.z - a.z) - (b.z - a.z) * (c.x - a.x)
    ) / 2, 0);
    const z = slope.flat().map(p => p.z);
    const footprint = 1.536 * (Math.max(...z) - Math.min(...z));
    assert.ok(Math.abs(area - footprint) < 1e-5, "bank gable has overlapping faces or gaps");
  }
});
