import assert from "node:assert/strict";
import { test } from "node:test";
import { fileURLToPath } from "node:url";
import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { build } from "vite";
import type { PresentationState } from "../src/presentationQueue.ts";

// Compile just this component. No dev server or WebGL renderer is needed.
const bundle = await build({
  root: fileURLToPath(new URL("../", import.meta.url)),
  configFile: false,
  logLevel: "error",
  build: {
    ssr: "./src/trodain/Growth.tsx",
    write: false,
    rolldownOptions: { output: { paths: id => import.meta.resolve(id) } },
  },
});
assert.ok("output" in bundle && bundle.output[0].type === "chunk");
function load(code: string): Promise<typeof import("../src/trodain/Growth.tsx")> {
  return import("data:text/javascript;base64," + Buffer.from(code + "\n//# sourceURL=growth.mjs").toString("base64"));
}
const source = bundle.output[0].code;
const { Growth, purchaseStops } = await load(source);

const first: PresentationState = {
  type: "shop_purchase", requestId: "first", playerId: 0,
  requiresAcknowledgment: true, acknowledgmentPending: false,
  data: { buyer_id: 0, district_id: 4, square_id: 10, shops: [
    { square_id: 10, old_price: 38, new_price: 38 },
  ] },
};
const expansion: PresentationState = {
  ...first, requestId: "expansion",
  data: { buyer_id: 2, district_id: 0, square_id: 16, shops: [
    { square_id: 16, old_price: 40, new_price: 200 },
    { square_id: 1, old_price: 61, new_price: 123 },
    { square_id: 17, old_price: 172, new_price: 345 },
  ] },
};
function render(presentation: PresentationState, index = 0, playerId = 0) {
  return renderToStaticMarkup(createElement(Growth, { presentation, index, playerId, onAdvance() {} }));
}

test("purchase stops preserve the server order and reject incomplete or unrelated events", () => {
  assert.deepEqual(purchaseStops(expansion), expansion.data.shops);
  for (const other of [null, undefined, { ...first, type: "rent_payment" }, { ...first, data: {} },
    { ...first, data: { shops: [null, {}, { square_id: 1, old_price: 0, new_price: NaN }] } }]) {
    assert.deepEqual(purchaseStops(other), []);
  }
  assert.equal(render(expansion, 3), "");
});

test("single purchase states the buyer, shop, district and rent without an extra confirmation", () => {
  const html = render(first);
  assert.match(html, /court-growth.*District E · Shop #10 · 1 of 1.*Rent <strong>38<\/strong>.*You bought Shop #10/);
  assert.doesNotMatch(html, /<button|→/);
  assert.match(render({ ...first, data: { ...first.data, buyer_id: 2 } }), /Player 2 bought Shop #10/);
});

test("each rent increase shows one shop and one action for the human viewer of an AI purchase", () => {
  const firstStop = render(expansion);
  assert.match(firstStop, /District A · Shop #16 · 1 of 3.*40<\/span> → <strong>200/);
  assert.match(firstStop, /Player 2 bought Shop #16, raising rents here/);
  assert.match(firstStop, /aria-keyshortcuts="Space Enter" aria-label="Next shop"/);
  assert.doesNotMatch(firstStop, /disabled/);
  assert.match(render(expansion, 1), /Shop #1 · 2 of 3.*61<\/span> → <strong>123.*Next shop/);
  assert.match(render(expansion, 2), /Shop #17 · 3 of 3.*172<\/span> → <strong>345.*Continue/);
  assert.match(render(expansion, 0, 2), /<button[^>]+disabled/);
  assert.match(render({ ...expansion, acknowledgmentPending: true }), /<button[^>]+disabled/);
});

test("only a single purchase auto-advances at 850ms, and cleanup cancels the timer", async t => {
  // Capture the effect that server rendering normally omits and exercise it with a fake clock.
  const hooks = "data:text/javascript," + encodeURIComponent(`
    export const useEffectEvent = fn => fn;
    export let effect;
    export const useEffect = fn => { effect = fn; };
  `);
  const mounted = await load(source.replace(import.meta.resolve("react"), hooks));
  const effects = await import(hooks);
  t.mock.timers.enable({ apis: ["setTimeout"] });
  Object.defineProperty(globalThis, "window", { configurable: true, value: globalThis });
  t.after(() => { Reflect.deleteProperty(globalThis, "window"); });
  let calls = 0;
  function start(presentation: PresentationState, playerId = 0) {
    mounted.Growth({ presentation, playerId, index: 0, onAdvance: () => calls++ });
    return effects.effect();
  }
  start(first);
  t.mock.timers.tick(849);
  assert.equal(calls, 0);
  t.mock.timers.tick(1);
  assert.equal(calls, 1);
  const cleanup = start(first);
  cleanup();
  start(expansion);
  start({ ...first, acknowledgmentPending: true });
  start(first, 1);
  t.mock.timers.tick(10_000);
  assert.equal(calls, 1);
});
