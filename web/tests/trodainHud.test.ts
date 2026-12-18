import assert from "node:assert/strict";
import { existsSync, readFileSync } from "node:fs";
import { registerHooks } from "node:module";
import { test } from "node:test";
import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import ts from "typescript";
import type { GameState, InputRequest } from "../src/protocol.ts";
import type { TrodainHudProps } from "../src/trodain/TrodainHud.tsx";

// Load just the HUD with the project's JSX settings, without a browser or server.
const sourceRoot = new URL("../src/", import.meta.url).href;
const hooks = registerHooks({
  resolve(specifier, context, next) {
    if (specifier.startsWith(".") && context.parentURL?.startsWith(sourceRoot)) {
      for (const suffix of [".ts", ".tsx"]) {
        const file = new URL(specifier + suffix, context.parentURL);
        if (existsSync(file)) return { url: file.href, shortCircuit: true };
      }
    }
    return next(specifier, context);
  },
  load(url, context, next) {
    if (url.startsWith(sourceRoot) && url.endsWith(".css")) return { format: "module", source: "", shortCircuit: true };
    if (url.startsWith(sourceRoot) && url.endsWith(".tsx")) {
      const { outputText } = ts.transpileModule(readFileSync(new URL(url), "utf8"), {
        compilerOptions: { jsx: ts.JsxEmit.ReactJSX, module: ts.ModuleKind.ESNext, target: ts.ScriptTarget.ES2022 },
      });
      return { format: "module", source: outputText, shortCircuit: true };
    }
    return next(url, context);
  },
});
const { TrodainHud, bindHudKeys } = await import("../src/trodain/TrodainHud.tsx").finally(() => hooks.deregister());
const state: GameState = JSON.parse(readFileSync(new URL("../src/trodain/showcase.json", import.meta.url), "utf8"));
const make = (type: InputRequest["type"], data: InputRequest["data"]): InputRequest => ({ type, player_id: 0, data });
const noop = () => {};
function render(request: InputRequest | null, props: Partial<TrodainHudProps> = {}) {
  const html = renderToStaticMarkup(createElement(TrodainHud, {
    state, playerId: 0, request, overview: false, onSubmit: noop, onOverview: noop, onReset: noop, ...props,
  }));
  assert.doesNotMatch(html, /NaN|undefined|Infinity/);
  return html;
}
function buttons(html: string) {
  const slot = html.slice(html.indexOf('class="th-slot"'));
  return [...slot.matchAll(/<button([^>]*)>(.*?)<\/button>/gs)].map(([, attributes, body]) => {
    const label = body.replace(/<[^>]*>/g, "").trim();
    assert.ok(label || /aria-label="[^"]+"/.test(attributes), "every button needs a name");
    return { label, disabled: /\bdisabled/.test(attributes) };
  });
}
function actions(html: string) {
  return buttons(html).filter(b => !b.disabled).map(b => b.label);
}

// Follow server/server_input.py payloads, including the optional undo destination.
const turn = make("PRE_ROLL", { cash: 1200, level: 1, has_stock: true, has_shops: true });
const fork = make("CHOOSE_PATH", {
  current_position: [28, 16], remaining: 2, can_undo: true, undo_position: [24, 16],
  choices: [
    { square_id: 4, type: "SHOP", position: [32, 20] },
    { square_id: 28, type: "SHOP", position: [32, 12] },
  ],
});
const stop = make("CONFIRM_STOP", {
  square_id: 5, square_type: "SHOP", current_position: [32, 24], can_undo: true, undo_position: [32, 20],
});
const buy = make("BUY_SHOP", { square_id: 5, district: 3, cost: 570, cash: 1200 });
const buyout = make("FORCED_BUYOUT", { square_id: 4, cost: 700 });
const stock = make("BUY_STOCK", { cash: 34, stocks: [{ district_id: 0, price: 35 }, { district_id: 1, price: 17 }] });
const sell = make("SELL_STOCK", { cash: 20, holdings: { "3": { price: 15, quantity: 150 } } });
const invest = make("INVEST", {
  investable: [{ square_id: 4, district: 3, current_value: 280, max_capital: 200 }],
  cash: 0, spendable_cash: 120,
});
const grid = (fill: number | null) => Array.from({ length: 8 }, () => Array<number | null>(8).fill(fill));
const venture = make("CHOOSE_VENTURE_CELL", { cells: grid(null) });

test("preview, roll wind-up, and live menu expose the appropriate actions", () => {
  assert.deepEqual(actions(render(null, { onStart: noop })), ["Play match"]);
  assert.deepEqual(actions(render(null)), []);
  assert.deepEqual(actions(render(turn, { casting: true })), []);
  const html = render(turn);
  assert.match(html, /aria-expanded="false"/);
  assert.match(html, /aria-label="Shop actions" hidden/);
  assert.deepEqual(actions(html), ["Roll dice", "View board", "Sell stocks", "Manage shops",
    "Buy a shop", "Sell a shop", "Trade shops", "Auction a shop"]);
  const empty = { ...state, players: state.players.map(p => ({ ...p, owned_properties: [] })) };
  assert.deepEqual(actions(render(make("PRE_ROLL", { ...turn.data, has_shops: false, has_stock: false }),
    { state: empty, overview: true })), ["Roll dice", "Return to play", "Manage shops"]);
});

test("move prompts expose all choices to assistive technology without pointer actions", () => {
  const html = render(fork);
  assert.deepEqual(buttons(html), []);
  assert.match(html, /Move with WASD. 2 steps left/);
  for (const text of ["D+W Shop #28", "S+D Shop #4", "A Undo step"]) assert.ok(html.includes(text));
  assert.doesNotMatch(render(make("CHOOSE_PATH", { ...fork.data, can_undo: false })), /Undo step/);
});

function shortcuts(request: InputRequest) {
  const output: unknown[] = [];
  const target = Object.assign(new EventTarget(), { setTimeout, clearTimeout });
  const close = bindHudKeys(request, value => output.push(value), target as unknown as Window & typeof globalThis);
  const press = (key: string, props = {}) => target.dispatchEvent(
    Object.assign(new Event("keydown", { cancelable: true }), { key, ...props }));
  return { press, close, output };
}

test("movement ignores arrows, modified keys and repeats, accepts either ordering of a WASD chord", () => {
  const { press, close, output } = shortcuts(fork);
  for (const key of ["ArrowRight", "ArrowLeft", "ArrowUp", "ArrowDown", "Enter", " ", "x"]) assert.ok(press(key));
  press("a", { repeat: true });
  press("a", { ctrlKey: true });
  for (const key of ["D", "w", "w", "d", "s", "d", "d", "s", "a"]) assert.equal(press(key), false);
  close();
  press("a");
  assert.deepEqual(output, [28, 28, 4, 4, "undo"]);
});

test("keyboard shortcuts respect undo eligibility, stock-funded shops, and forced buyouts", () => {
  for (const [request, keys, expected] of [
    [turn, ["w", " ", "Enter", "e"], ["roll", "roll", "roll"]],
    [stop, ["Escape", " ", "Enter"], [false, true, true]],
    [make("CONFIRM_STOP", { ...stop.data, can_undo: false }), ["Escape", "Enter"], [true]],
    [buy, ["a", "d"], [false, true]],
    [buyout, ["d", "a"], [true, false]],
  ] as const) {
    const { press, output, close } = shortcuts(request);
    keys.forEach(key => press(key));
    close();
    assert.deepEqual(output, expected);
  }
  assert.deepEqual(actions(render(stop)), ["Stop here", "Undo step"]);
  assert.deepEqual(actions(render(make("CONFIRM_STOP", { ...stop.data, can_undo: false }))), ["Stop here"]);
  assert.deepEqual(actions(render(make("BUY_SHOP", { ...buy.data, cash: 100 }))), ["Buy for 570", "Pass"]);
  assert.deepEqual(actions(render(buyout)), ["Buy for 700", "Pass"]);
});

test("share purchase selects first affordable district and enforces cash and 99-share caps", () => {
  const html = render(stock);
  assert.equal(buttons(html)[0].disabled, true);
  assert.match(html, /min="1" max="2" step="1"/);
  assert.match(html, /Cash after 17/);
  assert.ok(actions(html).includes("Buy for 17"));
  assert.match(render(make("BUY_STOCK", { ...stock.data, cash: 4000 })), /max="99"/);
  const unaffordable = render(make("BUY_STOCK", { ...stock.data, cash: 16 }));
  assert.deepEqual(actions(unaffordable), ["Skip"]);
  assert.match(unaffordable, /No affordable shares/);
});

test("sales use exact district holdings, investments respect stock liquidation and capital limits", () => {
  const sale = render(sell);
  assert.match(sale, /District D/);
  assert.match(sale, /max="150"/);
  assert.match(sale, /Cash after 35/);
  assert.ok(actions(sale).includes("Sell for 15"));
  const investment = render(invest);
  assert.match(investment, /max="120"/);
  assert.match(investment, /Sell stock to cover 1/);
  assert.ok(actions(investment).includes("Invest 1"));
  assert.match(render(make("INVEST", { ...invest.data, spendable_cash: 300 })), /max="200"/);
  assert.deepEqual(actions(render(make("INVEST", { ...invest.data, spendable_cash: 0 }))), ["Skip"]);
});

test("empty markets retain a working exit", () => {
  for (const request of [
    make("BUY_STOCK", { stocks: [], cash: 100 }), make("SELL_STOCK", { holdings: {}, cash: 100 }),
    make("INVEST", { investable: [], cash: 100, spendable_cash: 100 }),
  ]) assert.deepEqual(actions(render(request)), ["Skip"]);
});

test("venture grid offers only free cells and accumulates line rewards on both axes", () => {
  assert.equal(actions(render(venture)).length, 65);
  const cells = grid(1);
  for (let k = 0; k < 8; k++) cells[k][7] = cells[7][k] = 0;
  cells[7][7] = null;
  const html = render(make("CHOOSE_VENTURE_CELL", { cells }));
  assert.equal(buttons(html).filter(b => b.disabled).length, 63);
  assert.match(html, /aria-label="H8" aria-pressed="true"/);
  assert.ok(actions(html).includes("Claim H8 · +840"));
  for (const cells of [grid(0), []]) {
    const full = render(make("CHOOSE_VENTURE_CELL", { cells }));
    assert.deepEqual(actions(full), []);
    assert.match(full, /No open venture cards/);
  }
});

test("pending responses cannot submit another action", () => {
  for (const request of [turn, stop, buy, buyout, stock, sell, invest, venture]) {
    const html = render(request, { busy: true });
    assert.ok(buttons(html).length, request.type);
    assert.deepEqual(actions(html), [], request.type);
  }
});
