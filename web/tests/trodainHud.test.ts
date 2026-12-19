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
const { exchangeMarket, exchangeOrder, ExchangeQuantity, exchangeKey } = await import("../src/trodain/Exchange.tsx");
const { investmentOffers } = await import("../src/trodain/Investment.tsx");
const { AiHudActions, hudFrames } = await import("../src/trodain/AiHudActions.tsx");
const { TrodainHud, bindHudKeys, useStockOffer } = await import("../src/trodain/TrodainHud.tsx").finally(() => hooks.deregister());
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
    return { label, attributes, disabled: /\bdisabled/.test(attributes) };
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

test("computer menus show the real selection without taking human focus", () => {
  const play = (request: InputRequest, response: unknown) =>
    renderToStaticMarkup(createElement(AiHudActions, { state, request, response, onDone: noop }));
  const plan = (request: InputRequest, response: unknown) => hudFrames({state, request, response});
  assert.match(play(turn, "roll"), /th-menu.*inert="".*th-roll.*data-court-focus="true"/);
  assert.deepEqual(plan(turn, "roll").map(f => [f.action, !!f.confirmed, !!f.windup]), [
    ["roll", false, false], ["roll", true, false], [undefined, false, true],
  ]);
  const manage = plan(make("PRE_ROLL", { has_stock: false, has_shops: true }), "trade");
  assert.deepEqual(manage.map(f => f.action), ["roll", "overview", "shops", "buy_shop", "sell_shop", "trade", "trade"]);
  assert.equal(manage.at(-1)?.confirmed, true);
  assert.equal(play(fork, 28), ""); // arrows live in the scene
  for (const request of [stop, buy]) {
    assert.match(play(request, false), /inert="".*th-board-ask.*data-court-focus="true"/);
    assert.deepEqual(plan(request, false).map(f => f.choice), [true, false, false]);
    assert.deepEqual(plan(request, true).map(f => f.choice), [true, true]);
    assert.equal(plan(request, false).at(-1)?.confirmed, true);
  }
  assert.deepEqual(plan(buyout, false).map(f => f.choice), [false, false]);
  assert.deepEqual(plan(buyout, true).map(f => f.choice), [false, true, true]);
});

test("opponent buyouts open on Pass while unowned shops open on Buy", () => {
  const [purchase, pass] = buttons(render(buyout));
  assert.doesNotMatch(purchase.attributes, /th-gold|data-menu-first/);
  assert.equal(pass.label, "Pass");
  assert.match(pass.attributes, /th-gold/);
  assert.match(pass.attributes, /data-menu-first/);
  assert.match(buttons(render(buy))[0].attributes, /th-gold/);
  assert.doesNotMatch(buttons(render(buy))[1].attributes, /data-menu-first/);
});

test("computer venture cursor travels from first free cell to its exact answer", () => {
  const cells = grid(null);
  cells[0][0] = cells[1][2] = 1;
  const request = make("CHOOSE_VENTURE_CELL", { cells });
  const frames = hudFrames({state, request, response: [2,2]});
  assert.deepEqual(frames.map(f => f.cell), [[0,1], [0,2], [1,2], [2,2], [2,2]]);
  assert.equal(frames.at(-1)?.confirmed, true);
  const markup = renderToStaticMarkup(createElement(AiHudActions, { state, request, response: [2,2], onDone: noop }));
  assert.match(markup, /inert="".*th-venture.*aria-label="A2" aria-pressed="true".*Claim A2/);
});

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

test("only qualifying worth pulses, and the wild card always precedes the four fixed slots", () => {
  const match = structuredClone(state);
  match.board.target_networth = 12345;
  const cash = [1402, 12344, 12345, 12346];
  for (const [i, player] of match.players.entries()) {
    player.ready_cash = cash[i];
    player.owned_properties = [];
    player.owned_stock = {};
    player.suits.WILD = i % 3;
  }
  const rows = render(turn, { state: match }).match(/<article .*?<\/article>/gs)!;
  assert.equal(rows.length, 4);
  rows.forEach((row, i) => {
    assert.equal(row.includes('data-at-target="true"'), i >= 2);
    assert.match(row, /Cash<\/span><b>[\d,]+<\/b>/);
    if (i >= 2) assert.match(row, /Worth<\/span><b data-at-target="true">12,34[56]<\/b>/);
    const slots = row.slice(row.indexOf('class="th-suits"'));
    assert.match(slots, /class="th-wild".*data-hud-suit="SPADE".*HEART.*DIAMOND.*CLUB/);
    assert.doesNotMatch(slots, /★/);
    assert.equal(slots.includes("Wild cards ×"), i % 3 !== 0);
    if (i === 2) assert.match(slots, /Wild cards × 2"><b>2<\/b>/);
  });
  match.players[2].ready_cash--;
  assert.equal(render(turn, {state: match}).match(/data-at-target/g)?.length, 1);
});

test("buying and forced buyouts replace the roster with the buyer’s live balances", () => {
  for (const prompt of [buy, buyout]) {
    const html = render(prompt);
    assert.match(html, /class="th-buyer" aria-label="Buyer summary"/);
    assert.doesNotMatch(html, /class="th-roster"/);
    assert.equal((html.match(/class="th-knight"/g) ?? []).length, 1);
    assert.match(html, /<strong>You<\/strong>.*Stocks<\/span><b>11,532<\/b>.*Ready cash<\/span><b>120<\/b>.*Net worth<\/span><b>24,051<\/b>/);
  }
});

test("board questions occupy a separate row above the controls without repeating the shop card", () => {
  for (const [prompt, title] of [[stop, "Stop here?"], [buy, "Buy this shop?"], [buyout, "Buy out this shop?"]] as const) {
    const html = render(prompt);
    assert.ok(html.includes('<h2 class="iv-question">' + title + '</h2><div class="th-panel th-choice">'));
    assert.match(html, /class="th-map"/);
    assert.equal((html.match(/data-menu-back/g) ?? []).length, 1);
  }
  assert.doesNotMatch(render(make("CONFIRM_STOP", { ...stop.data, can_undo: false })), /data-menu-back/);
  assert.match(render(make("CONFIRM_STOP", { square_id: 0 })), /Bank #0/);
});

test("a purchase flyover follows the buyer, including a nonlocal buyer and an empty portfolio", () => {
  const remote = render(null, { buyerId: 2, busy: true });
  assert.match(remote, /<strong>Player 2<\/strong>.*Stocks<\/span><b>6,990<\/b>.*Ready cash<\/span><b>496<\/b>.*Net worth<\/span><b>9,816<\/b>/);
  assert.deepEqual(actions(remote), []);
  const fresh = { ...state, players: state.players.map(p => ({ ...p, ready_cash: 270, owned_stock: {}, owned_properties: [] })) };
  const empty = render(null, { state: fresh, buyerId: 0, busy: true });
  assert.match(empty, /Stocks<\/span><b>0<\/b>.*Ready cash<\/span><b>270<\/b>.*Net worth<\/span><b>270<\/b>/);
  assert.match(render(turn), /class="th-roster"/);
  assert.match(render(null, { onStart: noop, buyerId: 0 }), /class="th-roster"/);
  assert.match(render(null, { buyerId: -1 }), /class="th-roster"/);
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

test("the bank offer is local, can reopen after Back, and resets for a new request", () => {
  function offer(...steps: ("open" | "back" | "replace")[]) {
    let request = stock;
    function Stage() {
      const stockOffer = useStockOffer(request);
      const step = steps.shift();
      if (step === "replace") {
        stockOffer.open();
        request = { ...stock };
      } else if (step) {
        assert.equal(stockOffer.asking, step === "open");
        stockOffer[step]();
      }
      return createElement(TrodainHud, {
        state, playerId: 0, request, stockOffer, overview: false,
        onSubmit: () => assert.fail("opening and closing the market must not place an order"),
        onOverview: noop, onReset: noop,
      });
    }
    const html = renderToStaticMarkup(createElement(Stage));
    assert.equal(steps.length, 0);
    return html;
  }
  for (const html of [offer(), offer("open", "back"), offer("replace")]) {
    assert.match(html, /Buy stocks\?/);
    assert.deepEqual(actions(html), ["Yes", "No"]);
    assert.doesNotMatch(html, /court-exchange/);
  }
  const reopened = offer("open", "back", "open");
  assert.match(reopened, /class="court-exchange".*data-phase="district"/);
  assert.ok(actions(reopened).includes("EscBack"));
  assert.doesNotMatch(reopened, /Buy stocks\?|Skip/);
  assert.deepEqual(actions(render(stock, { busy: true, stockOffer: { asking: true, open: noop, back: noop } })), []);
});

test("share purchase selects first affordable district and enforces cash and 99-share caps", () => {
  const html = render(stock);
  assert.match(html, /data-phase="district"/);
  assert.match(html, /Invest in which district/);
  assert.equal(buttons(html)[0].disabled, true);
  assert.match(html, /data-max="2" aria-pressed="true"/);
  assert.deepEqual(exchangeMarket(state, stock).rows.map(row => row.initial), [0, 2, 0, 0, 0]);
  assert.doesNotMatch(html, /aria-label="Shares"/);
  assert.match(render(make("BUY_STOCK", { ...stock.data, cash: 4000 })), /data-max="99"/);
  const funded = make("BUY_STOCK", { ...stock.data, cash: 175 });
  assert.deepEqual(exchangeMarket(state, funded).rows.map(row => row.initial), [5, 10, 0, 0, 0]);
  const unaffordable = render(make("BUY_STOCK", { ...stock.data, cash: 16 }));
  assert.deepEqual(actions(unaffordable), ["EscSkip"]);
  assert.match(unaffordable, /No affordable shares/);
});

test("exchange retains the complete district table, highlights the map and calls live shop rules", () => {
  const html = render(stock, { rent: () => 9876, capital: () => 8765 });
  const panel = html.slice(html.indexOf('class="court-exchange"'));
  assert.equal(panel.match(/class="cx-row"/g)?.length, state.stock.stocks.length);
  assert.equal(panel.match(/class="th-knight"/g)?.length, state.players.length + 1);
  assert.match(panel, /class="cx-bond" aria-label="Stock price"/);
  assert.equal(panel.match(/ · Level 7 · /g)?.length, 4);
  assert.equal(render(stock, { rent: () => 9876, baseRent: () => 10 }).match(/ · Level 1 · /g)?.length, 4);
  assert.equal(panel.match(/width="10.8"/g)?.length, 4);
  assert.equal(panel.match(/class="cx-estate"/g)?.length, 4);
  assert.match(panel, /9,876/);
  assert.match(panel, /8,765/);
});

test("quantity stage displays bounded input, exact order total and cash after each mode", () => {
  function quantity(mode: "buy" | "sell" | "liquidate", amount: string) {
    return renderToStaticMarkup(createElement(ExchangeQuantity, {
      mode, amount, max: 2, price: 17, id: 1, cash: mode === "liquidate" ? -40 : 34, deficit: 40, setAmount: noop
    })).replace(/<span>([^<>]*)<\/span>/g,"$1");
  }
  const order = quantity("buy", "2");
  assert.match(order, /min="1" max="2" step="1"/);
  assert.match(order, /17G × 2 = 34G/);
  assert.match(order, /34G → 0G/);
  assert.match(quantity("sell", "1"), /34G → 51G/);
  assert.match(quantity("liquidate", "2"), /Still needed<\/dt><dd>6/);
  for (const invalid of ["0", "3", "1.5", ""]) assert.match(quantity("buy", invalid), /aria-invalid="true"/);
});

test("exchange projections include pending trades without repricing the current order", () => {
  function preview(mode: "buy" | "sell" | "liquidate", amount: string, pendingFluctuation: number) {
    return renderToStaticMarkup(createElement(ExchangeQuantity, {
      mode, amount, max: 40, price: 14, pendingFluctuation, id: 0,
      cash: mode === "liquidate" ? -40 : 260, deficit: 40, setAmount: noop
    })).replace(/<span>([^<>]*)<\/span>/g,"$1");
  }
  const forced = preview("liquidate", "3", 0);
  assert.match(forced, />003<\/span>/);
  assert.match(forced, /14G × 3 = 42G/);
  assert.match(forced, /-40G → 2G/);
  assert.match(forced, /14G → <strong>14G/);
  assert.doesNotMatch(forced, /Still needed/);
  for (const mode of ["sell", "liquidate"] as const) {
    const sale = preview(mode, "10", -1);
    assert.match(sale, /14G → <strong class="cx-fall">12G/);
    assert.match(sale, /14G × 10 = 140G/);
  }
  assert.match(preview("buy", "10", 1), /14G → <strong class="cx-rise">16G/);
  assert.match(preview("buy", "9", 1), /14G → <strong class="cx-rise">15G/);
});

test("exchange keys separate navigation, quantity adjustment, confirmation and cancellation across held keys", () => {
  const log: string[] = [];
  const keys = {
    editing: false, quantity: 3, max: 7, previous: "", busy: false,
    choose: (step: number) => log.push("move " + step),
    adjust: (n: number) => { keys.quantity = n; log.push("shares " + n); },
    activate: () => log.push("confirm"),
    back: () => log.push("back")
  };
  function press(key: string, repeat = false, ctrlKey = false) {
    const e = Object.assign(new Event("keydown", { cancelable: true }), { key, repeat, ctrlKey });
    keys.previous = exchangeKey(e as KeyboardEvent, keys) ?? "";
    return e.defaultPrevented;
  }
  assert.equal(press("w", false, true), false);
  assert.equal(press("Tab"), false);
  press("W");
  press("s");
  press(" ");
  keys.editing = true;
  press(" ", true);
  press("s", true);
  assert.deepEqual(log, ["move -1", "move 1", "confirm"]);
  log.length = 0;
  press("d");
  press("d", true);
  press("w");
  press("d");
  press("a");
  press("s");
  press("a");
  assert.deepEqual(log, ["shares 4","shares 5","shares 7","shares 7","shares 6","shares 1","shares 1"]);
  log.length = 0;
  press("Escape");
  press("Escape", true);
  keys.busy = true;
  press(" ");
  press("w");
  assert.deepEqual(log, ["back"]);
});

test("forced stock sales default to covering the deficit and retain their distinct protocol", () => {
  const forced = make("LIQUIDATION", { cash: -41, options: { cash_deficit: 41, stock: {
    "0": { price_per_share: 10, quantity: 17 }, "1": { price_per_share: 12, quantity: 2 }
  } } });
  const market = exchangeMarket(state, forced);
  assert.equal(market.mode, "liquidate");
  assert.deepEqual(market.rows.map(row => row.initial), [5, 2, 0, 0, 0]);
  assert.deepEqual(exchangeOrder(market.mode, 0, 5), ["stock", 0, 5]);
  assert.deepEqual(exchangeOrder("buy", 4, 3), [4, 3]);
  assert.deepEqual(exchangeOrder("sell", 3, 150), [3, 150]);
  const html = render(forced, { onBack: noop });
  assert.match(html, /Raise 41 in cash/);
  assert.ok(actions(html).includes("EscBack"));
  assert.doesNotMatch(html, /Skip/);
});

test("sales use exact district holdings, investments respect stock liquidation and capital limits", () => {
  const sale = render(sell);
  assert.match(sale, /District D/);
  assert.match(sale, /data-max="150" aria-pressed="true"/);
  assert.deepEqual(exchangeMarket(state, sell).rows[3], { id: 3, price: 15, maximum: 150, initial: 1 });
  const investment = render(invest);
  assert.deepEqual(actions(investment), ["Yes", "No"]);
  assert.match(investment, /Would you like to invest/);
  assert.match(investment, /Buyer summary/);
  assert.doesNotMatch(investment, /th-roster|th-tools|iv-counter/);
  assert.equal(investmentOffers(state, invest).offers[0].max, 120);
  assert.equal(investmentOffers(state, make("INVEST", { ...invest.data, spendable_cash: 300 })).offers[0].max, 200);
  assert.deepEqual(actions(render(make("INVEST", { ...invest.data, spendable_cash: 0 }))), ["Skip"]);
});

test("empty markets retain a working exit", () => {
  for (const request of [
    make("BUY_STOCK", { stocks: [], cash: 100 }), make("SELL_STOCK", { holdings: {}, cash: 100 }),
    make("INVEST", { investable: [], cash: 100, spendable_cash: 100 }),
  ]) assert.deepEqual(actions(render(request)), [request.type === "INVEST" ? "Skip" : "EscSkip"]);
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
