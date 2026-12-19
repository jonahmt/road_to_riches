import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import { fileURLToPath } from "node:url";
import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { build } from "vite";
import type { GameState, InputRequest } from "../src/protocol.ts";

const bundle = await build({
  root: fileURLToPath(new URL("../", import.meta.url)), configFile: false, logLevel: "error",
  build: {
    ssr: "./src/trodain/AiExchange.tsx", write: false,
    rolldownOptions: { output: { paths: id => import.meta.resolve(id) } },
  },
});
assert.ok("output" in bundle && bundle.output[0].type === "chunk");
const { financeSteps, FinanceView }: typeof import("../src/trodain/AiExchange.tsx") = await import(
  "data:text/javascript;base64," + Buffer.from(bundle.output[0].code).toString("base64")
);
const state: GameState = JSON.parse(readFileSync(new URL("../src/trodain/showcase.json", import.meta.url),"utf8"));
state.players[2].position = 22;
const buy: InputRequest = {
  type: "BUY_STOCK", player_id: 2,
  data: {cash: 400, stocks: [30, 25, 50, 16, 20].map((price, district_id) => ({price, district_id}))},
};

function playback(request: InputRequest, response: unknown) {
  const before = structuredClone(state);
  const steps = financeSteps(state, request, response);
  const html = steps.map(step => {
    assert.ok(step.ms > 0);
    const view = renderToStaticMarkup(createElement(FinanceView, {state, request, playerId: 0, step}));
    assert.match(view, /<section [^>]*inert=""/);
    assert.doesNotMatch(view, /NaN|undefined|Infinity/);
    return view;
  });
  assert.deepEqual(state, before);
  return {steps, html};
}

test("the accepted AI order shows the invitation, each district, max quantity and confirmation", () => {
  const {steps, html} = playback(buy, [3, 25]);
  assert.match(html[0], /Buy stocks\?.*data-court-focus="true">Yes/);
  assert.deepEqual(steps.flatMap(s => s.kind === "market" && !s.cursor.quantity ? [s.cursor.district] : []), [0,1,2,3]);
  assert.match(html[4], /aria-label="District D, 16 per share. You: .*Player 2: [^"]+".*data-court-focus="true">Choose/);
  assert.match(html.at(-2)!, /data-court-focus="true">Max 25/);
  assert.match(html.at(-1)!, /16G × 25.*400G.*0G.*cx-rise">18G.*data-court-focus="true">Buy/);
});

test("the opening quantity is the human default, adjusted to the actual accepted amount", () => {
  const {steps} = playback(buy, [1, 10]);
  const quantities = steps.flatMap(s => s.kind === "market" && s.cursor.quantity ? [s.cursor.quantity] : []);
  assert.deepEqual(quantities, [16,15,14,13,12,11,10,10]);
  assert.deepEqual(playback(buy, null).steps.map(s => s.kind === "offer" && s.accept), [true, false]);
});

test("sales and liquidation display the actual shares and projected drop before the receipt", () => {
  const stock = {1: {price: 16, quantity: 25}};
  const sell: InputRequest = {type: "SELL_STOCK", player_id: 2, data: {holdings: stock, cash: 0}};
  const forced: InputRequest = {type: "LIQUIDATION", player_id: 2, data: {cash: -144, options: {stock, cash_deficit:144}}};
  assert.match(playback(sell, null).html[0], /data-court-focus="true">Skip/);
  for (const {html} of [playback(sell,[1,10]), playback(forced,["stock",1,10])]) {
    assert.match(html[0], /Sell in which district/);
    assert.match(html.at(-1)!, /16G × 10.*160G.*cx-fall">14G.*data-court-focus="true">Sell/);
  }
});

test("investment follows the same initial shop, picker, preview and exact funding gap", () => {
  const request: InputRequest = {
    type:"INVEST", player_id:2, data:{cash:10,spendable_cash:130,
      investable:[{square_id:22, max_capital:45}, {square_id:27, max_capital:60}]},
  };
  const {steps, html} = playback(request,[27, 54]);
  assert.deepEqual(steps.flatMap(s => s.kind === "invest" && s.flow.phase === "select" ? [s.flow.square?.id] : []), [22,27]);
  assert.match(html.at(-1)!, /Investment amount 54 of 60 gold.*Stock price.*Sell stock to cover 44G.*data-court-focus="true">/);
  assert.match(playback(request, null).html.at(-1)!, /data-court-focus="true">No/);
});
