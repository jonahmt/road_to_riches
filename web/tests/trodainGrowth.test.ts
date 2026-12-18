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
  // Expose the component's own bundled clock so speed changes reach its timers.
  plugins: [{
    name: "growth-clock",
    transform(code, id) {
      if (id.endsWith("/trodain/Growth.tsx")) return code + '\nexport { gameClock };';
    },
  }],
  build: {
    ssr: "./src/trodain/Growth.tsx",
    write: false,
    rolldownOptions: { output: { paths: id => import.meta.resolve(id) } },
  },
});
assert.ok("output" in bundle && bundle.output[0].type === "chunk");
function load(code: string): Promise<typeof import("../src/trodain/Growth.tsx") & typeof import("../src/trodain/gameClock.ts")> {
  return import("data:text/javascript;base64," + Buffer.from(code + "\n//# sourceURL=growth.mjs").toString("base64"));
}
const source = bundle.output[0].code;
const { Growth, purchaseTour } = await load(source);

const first: PresentationState = {
  type: "shop_purchase", requestId: "first", playerId: 0,
  requiresAcknowledgment: true, acknowledgmentPending: false,
  data: { buyer_id: 0, district_id: 4, owned_count: 1, district_total: 4, stop_ms: 850, square_id: 10, shops: [
    { square_id: 10, old_price: 38, new_price: 38, old_max_capital: 105, new_max_capital: 105 },
  ] },
};
const expansion: PresentationState = {
  ...first, requestId: "expansion",
  data: { buyer_id: 0, district_id: 0, owned_count: 4, district_total: 4, intro_ms: 1650, stop_ms: 2550, square_id: 16, shops: [
    { square_id: 1, old_price: 61, new_price: 123, old_max_capital: 570, new_max_capital: 1710 },
    { square_id: 2, old_price: 0, new_price: 0, old_max_capital: 1410, new_max_capital: 4230 },
    { square_id: 17, old_price: 172, new_price: 345, old_max_capital: 1080, new_max_capital: 3240 },
    { square_id: 16, old_price: 40, new_price: 200, old_max_capital: 100, new_max_capital: 1800 },
  ] },
};
const aiExpansion = { ...expansion, playerId: 2, data: { ...expansion.data, buyer_id: 2 } };
function render(presentation: PresentationState, index = 0, playerId = 0) {
  return renderToStaticMarkup(createElement(Growth, { presentation, index, playerId, onAdvance() {} }));
}

test("district banner then prior holdings, ending at the purchase with no extra stop", () => {
  const intro = purchaseTour(expansion, 0);
  assert.ok(intro.active && intro.intro && !intro.stop && !intro.last);
  assert.equal(intro.step, -1);
  assert.deepEqual(intro.stops, expansion.data.shops);
  assert.deepEqual([1,2,3,4].map(i => purchaseTour(expansion, i).stop?.square_id), [1,2,17,16]);
  assert.equal(purchaseTour(expansion, 1).step, 0);
  assert.ok(purchaseTour(expansion, 4).last);
  assert.equal(render(expansion, 5), "");
  const legacy = { ...expansion, data: { ...expansion.data, shops: [intro.stops[3], ...intro.stops.slice(0, 3)] } };
  assert.deepEqual(purchaseTour(legacy, 0).stops, intro.stops);
  for (const other of [null, undefined, { ...first, type: "rent_payment" }, { ...first, data: {} },
    { ...first, data: { shops: [null, {}, { square_id: 1, old_price: 0, new_price: NaN }] } }]) {
    assert.equal(purchaseTour(other, 0).active, false);
  }
});

test("a single shop has no extra step or confirmation", () => {
  const single = purchaseTour(first, 0);
  assert.ok(single.active && !single.intro && single.last && single.stop?.square_id === 10);
  const html = render(first);
  assert.match(html, /You bought your.*first.*shop in District E/);
  assert.doesNotMatch(html, /<button|#10/);
});

test("the centered ordinal banner contains no shop IDs or stat overlays", () => {
  const human = render(expansion);
  assert.match(human, /data-stage="intro".*You bought your.*growth-count.*fourth.*District A/);
  assert.match(human, /aria-keyshortcuts="Space Enter" aria-label="Continue"/);
  assert.doesNotMatch(human, /#16|Rent|Max capital/);
  assert.match(render({ ...expansion, acknowledgmentPending: true }), /<button[^>]+disabled/);
  const ai = render(aiExpansion);
  assert.match(ai, /Player 2 bought their.*fourth.*District A/);
  assert.doesNotMatch(ai, /<button|Space|Continue/);
});

test("human confirmations follow the glow, while AI tours end without a human ACK", async t => {
  // Run the component effects and state transitions against a fake clock without a DOM.
  const hooks = "data:text/javascript," + encodeURIComponent(`
    export const useEffectEvent = fn => fn;
    export let effect;
    export const useEffect = fn => { effect = fn; };
    let cursor = 0;
    const values = [];
    export function reset() { cursor = 0; }
    export function useState(value) {
      const id = cursor++;
      return [values[id] ?? value, v => values[id] = v];
    }
  `);
  const mounted = await load(source.replace(import.meta.resolve("react"), hooks));
  const effects = await import(hooks);
  t.mock.timers.enable({ apis: ["Date", "setTimeout"], now: 1000 });
  t.mock.method(performance, "now", () => Date.now());
  let calls = 0;
  function draw(presentation: PresentationState, index = 0) {
    effects.reset();
    const view = mounted.Growth({ presentation, playerId: 0, index, onAdvance: () => calls++ });
    return renderToStaticMarkup(view);
  }
  function start(presentation: PresentationState, index = 0) {
    draw(presentation, index);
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
  t.mock.timers.tick(10_000);
  assert.equal(calls, 1);

  start(expansion, 1);
  t.mock.timers.tick(499);
  assert.doesNotMatch(draw(expansion, 1), /Rent|<button/);
  t.mock.timers.tick(1);
  const stats = draw(expansion, 1);
  assert.match(stats, /Rent rises by <b>62G.*to <strong>123G/);
  assert.match(stats, /Max capital rises by <b>1,140G.*to <strong>1,710G/);
  assert.doesNotMatch(stats, /Shop #|<button/);
  t.mock.timers.tick(849);
  assert.doesNotMatch(draw(expansion, 1), /<button/);
  t.mock.timers.tick(1);
  assert.match(draw(expansion, 1), /aria-label="Continue"/);
  start(expansion, 2);
  assert.doesNotMatch(draw(expansion, 2), /<button/);
  t.mock.timers.tick(500);
  assert.match(draw(expansion, 2), /Rent stays at <strong>0G.*Max capital rises by/);
  t.mock.timers.tick(5000);
  assert.equal(calls, 1);

  const capped = { ...expansion, requestId: "capped", data: { ...expansion.data,
    shops: purchaseTour(expansion, 0).stops.map(shop => ({ ...shop, old_max_capital: 0 })) } };
  start(capped, 1);
  t.mock.timers.tick(500);
  assert.match(draw(capped, 1), /Max capital is now <strong>1,710G<\/strong>\./);
  assert.doesNotMatch(draw(capped, 1), /Max capital rises by/);

  for (let index = 0; index < 4; index++) {
    start(aiExpansion, index);
    t.mock.timers.tick(index === 0 ? 1649 : 2549);
    assert.doesNotMatch(draw(aiExpansion, index), /<button/);
    assert.equal(calls, index + 1);
    t.mock.timers.tick(1);
    assert.equal(calls, index + 2);
  }
  start(aiExpansion, 4);
  start({ ...first, playerId: 2, data: { ...first.data, buyer_id: 2 } });
  t.mock.timers.tick(10_000);
  assert.equal(calls, 5);
  start({ ...aiExpansion, requiresAcknowledgment: false }, 4);
  t.mock.timers.tick(2550);
  assert.equal(calls, 6, "the offline AI gallery advances on its own");

  start(first);
  t.mock.timers.tick(250);
  mounted.gameClock.setSpeed(2);
  t.mock.timers.tick(299);
  assert.equal(calls, 6);
  t.mock.timers.tick(1);
  assert.equal(calls, 7, "only the remaining 600 game milliseconds run at double speed");

  const sped = { ...expansion, requestId: "accelerated" };
  start(sped, 1);
  t.mock.timers.tick(249);
  assert.doesNotMatch(draw(sped, 1), /Rent/);
  t.mock.timers.tick(1);
  assert.match(draw(sped, 1), /Rent/);
  mounted.gameClock.setSpeed(1.5);
  t.mock.timers.tick(566);
  assert.doesNotMatch(draw(sped, 1), /<button/);
  t.mock.timers.tick(1);
  assert.match(draw(sped, 1), /aria-label="Continue"/);
  assert.equal(calls, 7, "speed changes never confirm a human purchase");
});
