import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import { fileURLToPath } from "node:url";
import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { build } from "vite";
import {
  dismissNonblockingPresentation,
  enqueuePresentation,
  resolvePresentation,
  type PresentationState,
} from "../src/presentationQueue.ts";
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
  plugins: [{
    name: "ceremony-clock",
    transform(code, id) {
      if (id.endsWith("/trodain/CourtEvent.tsx")) return code + "\nexport { gameClock };";
    },
  }],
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
  export const useEffect = (fn, deps) => { if (!deps) mount(fn); };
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
  const timed = presentation.type === "shop_investment";
  const canAdvance = !timed && viewer === presentation.playerId && !presentation.acknowledgmentPending;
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
    assert.equal((html.match(/<button\b/g) ?? []).length, timed ? 0 : 1);
    assert.equal(calls, 0, "initial display and promotion page turn cannot acknowledge the event");
    for (const shiftKey of [false, true]) {
      focused = "";
      assert.equal(press("Tab", { shiftKey }), true);
      assert.equal(focused, canAdvance ? "continue" : "dialog");
    }
    if (timed) {
      assert.equal(press(" "), true);
      assert.equal(press("Enter"), true);
      assert.equal(calls, 0, "keyboard input cannot skip an investment receipt");
    } else if (canAdvance) {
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
      assert.ok(html.includes(presentation.acknowledgmentPending ? "Continuing" : "Waiting for Player " + presentation.playerId));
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
  assert.match(first, /ce-promotion ce-level.*class="ce-suits".*class="ce-rise"/);
  assert.match(first, /Promotion!.*Level 4 to Level 5.*View salary/);
  assert.doesNotMatch(first, /Total promotion salary/);
  const second = exercise(p, 0, " ");
  assert.match(second, /ce-promotion ce-payday.*class="ce-bank-title".*class="ce-salary"/);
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
  assert.match(payouts, /Stock dividends · District C.*Player 2, \+126G.*Commissions.*Player 1 · 20%.*\+126G/);
  // Extra payees belong below the fixed-size receipt, never between the names and amount.
  assert.match(payouts, /ce-rent-receipt.*ce-payment.*ce-amount.*<\/header><div class="ce-dividends"/);
  const strip = payouts.split('class="ce-dividends"')[1].split('class="ce-payouts"')[0];
  assert.equal((strip.match(/class="th-knight"/g) ?? []).length, 4);
  assert.equal((strip.match(/data-paid="false">—/g) ?? []).length, 3);
  assert.equal((strip.match(/data-paid="true">\+126<small>G/g) ?? []).length, 1);
});

test("dividends follow seat order and never infer amounts from holdings or commissions", () => {
  const payment = example("rent_payment-shop");
  const html = exercise({ ...payment, data: {
    ...payment.data, dividends: [{ player_id: 3, amount: 5 }, { player_id: 0, amount: 8 }],
  } });
  assert.match(html, /You, \+8G.*Player 1, no dividend.*Player 2, no dividend.*Player 3, \+5G/);
  assert.doesNotMatch(html, /ce-payouts|Commissions/);
  const commission = exercise({ ...payment, data: {
    ...payment.data, commissions: [{ player_id: 2, amount: 13, percent: 20 }],
  } });
  assert.match(commission, /Commissions.*Player 2 · 20%.*\+13G/);
  assert.doesNotMatch(commission, /ce-dividends|Stock dividends/);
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

test("a buy receipt shows the traded quantity, district and execution cost", () => {
  const receipt: PresentationState = {
    requestId: "stock-buy", type: "stock_trade", playerId: 0,
    requiresAcknowledgment: true, acknowledgmentPending: false,
    data: { player_id: 0, district_id: 3, side: "buy", quantity: 1, unit_price: 9,
      total: 9, shares_after: 19, cash_after: 100 },
  };
  assert.match(exercise(receipt), /ce-trade.*You bought 1 share in District D for 9G\./);
  assert.match(exercise(receipt, 1), /Player 0 bought 1 share in District D for 9G\./);
  assert.match(exercise({ ...receipt, acknowledgmentPending: true }), /Continuing/);
});

async function timedScreen(t: import("node:test").TestContext) {
  // Retain state between server renders and run the receipt's timed effect
  // without the browser keyboard listener.
  const timers = "data:text/javascript," + encodeURIComponent(`
    export * from "${react}";
    export const useEffectEvent = fn => fn;
    export let effect;
    export const useEffect = (fn, deps) => { if (deps) effect = fn; };
    let index, values;
    export function reset(start) { index = 0; if (start) values = []; }
    export function useState(initial) {
      const slot = index++;
      return [values[slot] ?? initial, v => values[slot] = v];
    }
  `);
  const effects = await import(timers);
  const code = bundle.output[0].code.replace(react, timers);
  const { default: Screen, gameClock } = await import("data:text/javascript;base64," + Buffer.from(code).toString("base64"));
  gameClock.setSpeed(1);
  t.mock.timers.enable({ apis: ["Date", "setTimeout"], now: 1000 });
  t.mock.method(performance, "now", () => Date.now());
  return { effects, Screen, gameClock };
}

test("investment shows value, then price and capital, releasing only the owner on game time", async t => {
  exercise(example("shop_investment"));
  const { effects, Screen, gameClock } = await timedScreen(t);
  let calls = 0;
  function draw(start = false, playerId = 0, acknowledgmentPending = false, price = 53) {
    effects.reset(start);
    return renderToStaticMarkup(createElement(Screen, {
      presentation: {
        type: "shop_investment", requestId: "investment", playerId,
        acknowledgmentPending, requiresAcknowledgment: true,
        data: {
          player_id: playerId, square_id: 1, old_value: 190, new_value: 250, amount: 60,
          old_price: 33, new_price: price, old_max_capital: 95, new_max_capital: 35,
          intro_ms: 2000, stop_ms: 2000,
        },
      },
      state, assignedPlayerId: 0, onContinue: () => calls++,
    }));
  }
  const first = draw(true);
  assert.match(first, /ce-investment.*Shop value rises by 60G to 250G!/);
  assert.doesNotMatch(first, /<button|Max capital|Continue/);
  const cleanup = effects.effect();
  t.mock.timers.tick(1000);
  gameClock.setSpeed(2);
  t.mock.timers.tick(499);
  assert.equal(draw(), first);
  t.mock.timers.tick(1);
  const second = draw();
  assert.match(second, /Shop price rises by 20G to 53G.*Max capital is now 35G/);
  assert.doesNotMatch(second, /<button|Shop value|Continue/);
  assert.match(draw(false, 0, false, 33), /Shop price stays at 33G/);
  t.mock.timers.tick(999);
  assert.equal(calls, 0);
  t.mock.timers.tick(1);
  assert.equal(calls, 1);
  cleanup();
  draw(true);
  const cancel = effects.effect();
  cancel();
  draw(true, 2);
  const remote = effects.effect();
  t.mock.timers.tick(2500);
  const observed = draw(false, 2);
  assert.match(observed, /Shop price rises by 20G to 53G.*Max capital is now 35G/);
  assert.doesNotMatch(observed, /<button|Continue/);
  remote();
  draw(true, 0, true);
  const pending = effects.effect();
  t.mock.timers.tick(2500);
  pending();
  assert.equal(calls, 1, "unmounted, CPU and pending receipts cannot acknowledge");
});

test("signed stock quotes below zero still show their actual direction", () => {
  const event = example("stock_price_changed-fall");
  const html = exercise({ ...event, data: { ...event.data, old_price: 0, new_price: -1, holdings: [] } });
  assert.match(html, /data-direction="fall".*ce-market-trail.*0 to -1.*<strong>-1<small>G/);
});

// Same District B settlement as tests/test_trodain_stock_sales.py.
for (const playerId of [0, 1]) {
  test(`a ${playerId === 0 ? "human" : "CPU"} sale still presents a falling quote when the last shares are sold`, () => {
    // The price settles at turn end. The seller no longer has a position,
    // and the server reports all four holdings after the sale.
    const sale: PresentationState = {
      requestId: "settlement-" + playerId,
      type: "stock_price_changed", playerId,
      requiresAcknowledgment: true, acknowledgmentPending: false,
      data: {
        player_id: playerId, district_id: 1, cause_event: "StockFluctuationEvent",
        old_price: 5, new_price: 4, delta: -1,
        holdings: [0, 1, 2, 3].map(player_id => ({ player_id, quantity: 0, value_change: 0 })),
      },
    };
    const receipt: PresentationState = {
      requestId: "receipt-" + playerId, type: "stock_trade", playerId,
      requiresAcknowledgment: true, acknowledgmentPending: false,
      data: { player_id: playerId, district_id: 1, side: "sell", quantity: 10, unit_price: 5,
        total: 50, shares_after: 0, cash_after: 1 },
    };
    const suit = example("suit_collected-heart");
    const orders = dismissNonblockingPresentation(enqueuePresentation([suit], receipt), suit.requestId);
    const confirmation = exercise(orders[0]);
    assert.ok(confirmation.includes((playerId ? "Player 1" : "You") + " sold 10 shares in District B for 50G."));
    assert.doesNotMatch(confirmation, /ce-market|Game Event/);
    const queue = enqueuePresentation(resolvePresentation(orders, receipt.requestId), sale);
    assert.deepEqual(queue, [sale]);
    const html = exercise(queue[0]);
    assert.match(html, /data-direction="fall".*ce-market-trail.*District B stock price falls!/);
    assert.match(html, /<b>5<small>G<\/small><\/b>.*<strong>4<small>G<\/small><\/strong>/);
    assert.equal((html.match(/data-gain="0"/g) ?? []).length, 4);
    assert.deepEqual(resolvePresentation(queue, sale.requestId), []);
  });
}

test("the illustrated card retains the server name, number and description, with a generic fallback", () => {
  const card = example("venture_card_revealed");
  const html = exercise(card);
  assert.match(html, /aria-labelledby="venture-card-title".*№ 004.*tv-engraving.*id="venture-card-title">Lucky Roll/);
  assert.ok(html.includes(String(card.data.description)));
  assert.match(html, /class="tv-replay" aria-hidden="true"/);
  assert.equal(html.match(/data-owner="/g)?.length, state.venture_grid.cells.flat().filter((id: number | null) => id != null).length);
  const fallback = exercise({ ...example("festival_begins"), data: { description: "The gates are open." } });
  assert.match(fallback, /Game Event.*Festival Begins.*The gates are open/);
  assert.doesNotMatch(fallback, /tv-engraving/);
});

test("an AI promotion automatically turns from the level change to salary on game time", async t => {
  const remote = example("promotion_completed");
  const presentation = { ...remote, data: { ...remote.data, intro_ms: 1700, stop_ms: 2500 } };
  const first = exercise(presentation, 2, "Enter");
  assert.match(first, /Player 0 returned.*Promotion!.*Level 4 to Level 5/);
  assert.doesNotMatch(first, /View salary|Total promotion salary/);
  const { effects, Screen, gameClock } = await timedScreen(t);
  function draw(start = false) {
    effects.reset(start);
    return renderToStaticMarkup(createElement(Screen, {
      presentation, state, assignedPlayerId: 2, onContinue: () => assert.fail("AI owns the release"),
    }));
  }
  assert.equal(draw(true), first);
  const cleanup = effects.effect();
  t.mock.timers.tick(500);
  gameClock.setSpeed(1.5);
  t.mock.timers.tick(400);
  gameClock.setSpeed(2);
  t.mock.timers.tick(299);
  assert.equal(draw(), first);
  t.mock.timers.tick(1);
  assert.match(draw(), /Player 0’s salary.*Total promotion salary.*Waiting for Player 0/);
  cleanup();
});

test("a remote human promotion immediately shows the new level and salary without granting control", () => {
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
