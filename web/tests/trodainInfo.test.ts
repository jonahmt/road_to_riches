import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { registerHooks } from "node:module";
import { test } from "node:test";
import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import ts from "typescript";
import type { GameState, SquareStatus } from "../src/protocol.ts";

// Load the production shop panel and pricing helpers without a server or WebGL.
const hooks = registerHooks({
  resolve(path, context, next) {
    if (["./ShareStrip", "./Portrait", "./Locator"].includes(path)) return next(path + ".tsx", context);
    if (context.parentURL?.includes("/src/trodain/") && path.startsWith(".") && !path.endsWith(".ts") && !path.endsWith("?url")) {
      return next(path + ".ts", context);
    }
    return next(path, context);
  },
  load(url, context, next) {
    if (url.endsWith(".glb?url")) return { format: "module", source: "export default import.meta.url", shortCircuit: true };
    if (url.endsWith(".tsx")) {
      const { outputText } = ts.transpileModule(readFileSync(new URL(url), "utf8"), {
        compilerOptions: { jsx: ts.JsxEmit.ReactJSX, module: ts.ModuleKind.ESNext, target: ts.ScriptTarget.ES2022 },
      });
      return { format: "module", source: outputText, shortCircuit: true };
    }
    return next(url, context);
  },
});
const { ShopInfo } = await import("../src/trodain/ShopInfo.tsx").finally(() => hooks.deregister());

const read = (path: string) => readFileSync(new URL(path, import.meta.url), "utf8");
const snapshot: GameState = JSON.parse(read("../src/trodain/showcase.json"));
const prices = read("../../artifacts/star_shops/board/prices.csv").trim().split(/\r?\n/).slice(1)
  .map(row => {
    const [id, , , value, kind, amount, level] = row.split(",");
    const square = snapshot.board.squares[Number(id)];
    return {
      id: Number(id), value: Number(value), level: Number(level),
      // An unowned tile advertises the sale value. Its information panel shows rent separately.
      rent: kind === "purchase" ? square.shop_base_rent! : Number(amount),
    };
  });

function panel(id: number, mode: "inspect" | "buy" | "stop", state = snapshot) {
  const square = state.board.squares[id];
  const rent = prices.find(p => p.id === id)!.rent;
  const html = renderToStaticMarkup(createElement(ShopInfo, {
    state, square, rent, buying: mode === "buy", draw() {},
    dismiss: mode === "inspect" ? () => {} : undefined,
  }));
  assert.doesNotMatch(html, /undefined|NaN|Infinity/);
  assert.match(html, /aria-label="Shop information"/);
  return html;
}

test("all 20 shop panels show the correct district, property value, rent, owner and level", () => {
  assert.equal(prices.length, 20);
  for (const { id, value, rent, level } of prices) {
    const { property_district, property_owner } = snapshot.board.squares[id];
    const html = panel(id, "stop");
    assert.ok(html.includes("District " + String.fromCharCode(65 + property_district!)));
    assert.ok(html.includes("Shop #" + id + "<"));
    assert.ok(html.includes("<dt>Shop value</dt><dd>" + value.toLocaleString() + "</dd>"));
    assert.ok(html.includes("<dt>Shop price</dt><dd>" + rent.toLocaleString() + "</dd>"));
    assert.ok(html.includes('aria-label="Level ' + level + '">' + "★".repeat(level) + "</figcaption>"));
    assert.match(html, /<canvas[^>]*aria-hidden="true"/);
    if (property_owner === null) assert.doesNotMatch(html, /<footer/);
    else assert.ok(html.includes("Player " + property_owner + "</footer>"));
    assert.doesNotMatch(html, /court-stock-line|iv-shares|Close shop information/);
  }
});

test("the unowned shop separates its purchase price from rent and empty district holdings", () => {
  const html = panel(10, "buy");
  assert.match(html, /District E/);
  assert.match(html, /Shop value<\/dt><dd>210</);
  assert.match(html, /Shop price<\/dt><dd>38</);
  assert.match(html, /Share <b>11</);
  for (const id of [0, 1, 2, 3]) assert.ok(html.includes("P" + id + "<b>–</b>"));
  assert.doesNotMatch(html, /<footer|Close shop information/);
});

test("the purchase panel shows holdings while manual inspection identifies the selected shop", () => {
  const offer = panel(5, "buy");
  assert.match(offer, /District D/);
  assert.match(offer, /Share <b>124</);
  assert.match(offer, /class="iv-shares" aria-label="District D holdings"/);
  assert.match(offer, /124<small>G<\/small>/);
  assert.equal(offer.match(/class="th-knight"/g)?.length, 4);
  for (const [id, count] of [93, 52, 42, 62].entries()) {
    assert.ok(offer.includes("P" + id + "<b>" + count + "</b>"));
    assert.ok(offer.includes(`Player ${id} owns ${count} shares`));
  }
  const selected = panel(2, "inspect");
  assert.match(selected, /District A/);
  assert.match(selected, /Shop #2</);
  assert.match(selected, /Player 2<\/footer>/);
  assert.match(selected, /aria-label="Close shop information"/);
  assert.doesNotMatch(selected, /court-stock-line|iv-shares|District D|Shop #5</);
});

test("district stock prices follow district IDs and exclude pending fluctuations", () => {
  const state = structuredClone(snapshot);
  state.stock.stocks.reverse();
  const quote = state.stock.stocks.find(s => s.district_id === 3)!;
  quote.pending_fluctuation = 25;
  assert.match(panel(5, "buy", state), /Share <b>124</);
  state.stock.stocks = state.stock.stocks.filter(s => s.district_id !== 3);
  assert.doesNotMatch(panel(5, "buy", state), /court-stock-line|iv-shares/);
});

test("a closed shop masks adjusted rent, while reopening restores its price and keeps its rank", () => {
  const state = structuredClone(snapshot);
  const square = state.board.squares[2];
  const price = (...statuses: SquareStatus[]) => {
    square.statuses = statuses;
    const html = panel(2, "inspect", state);
    assert.match(html, /aria-label="Level 2">★★</);
    assert.match(html, /Shop value<\/dt><dd>470</);
    return html.match(/Shop price<\/dt><dd>([^<]+)</)?.[1];
  };
  const hike = { type: "price_hike", modifier: 25, remaining_turns: 2 };
  const discount = { type: "discount", modifier: 10, remaining_turns: 1 };
  const closed = { type: "closed", modifier: 0, remaining_turns: 1 };
  assert.equal(price(hike), "111");
  assert.equal(price(discount), "80");
  assert.equal(price(hike, discount), "102");
  assert.equal(price(hike, closed), "Closed");
  assert.equal(price(), "89");
});
