import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import { fileURLToPath } from "node:url";
import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { build } from "vite";
import type { GameState, InputRequest } from "../src/protocol.ts";

// Compile the same co-located picker, amount display and quotation code as the HUD.
const bundle = await build({
  root: fileURLToPath(new URL("../", import.meta.url)), configFile: false, logLevel: "error",
  build: {
    ssr: "./src/trodain/Investment.tsx", write: false,
    rolldownOptions: { output: { paths: id => import.meta.resolve(id) } },
  },
});
assert.ok("output" in bundle && bundle.output[0].type === "chunk");
const source = bundle.output[0].code;
function load(code: string): Promise<typeof import("../src/trodain/Investment.tsx")> {
  return import("data:text/javascript;base64," + Buffer.from(code).toString("base64"));
}
const { investmentOffers, investmentOrder, adjustDigit, Amount } = await load(source);
const state: GameState = JSON.parse(readFileSync(new URL("../src/trodain/showcase.json", import.meta.url),"utf8"));
state.players[0].position = 22;
const request: InputRequest = {
  type: "INVEST", player_id: 0, data: {
    cash: 10, spendable_cash: 415,
    investable: [
      { square_id: 8, max_capital: 1073 },
      { square_id: 22, max_capital: 45 },
      { square_id: 13, max_capital: 0 },
    ],
  },
};

test("start on the landing and cap each offered shop by its capital and spendable cash", () => {
  const { offers, first } = investmentOffers(state,request);
  assert.equal(first,22);
  assert.deepEqual(offers.map(o=>[o.square.id,o.max]),[[8,415],[22,45]]);
  assert.equal(investmentOffers(state,{ ...request, data:{ ...request.data, spendable_cash:0 }}).first,null);
  assert.equal(investmentOffers(state,{ ...request, data:{ ...request.data, spendable_cash:undefined }}).offers[0].max,10);
});

test("digit adjustments retain a legal whole investment and submit the exact wire pair", () => {
  assert.equal(adjustDigit(235,1,-1,235),225);
  assert.equal(adjustDigit(225,2,1,235),235);
  assert.equal(adjustDigit(90,2,-1,90),1);
  assert.deepEqual(investmentOrder(22,45,45),[22,45]);
  for (const invalid of [0,-1,46,3.5,NaN,Infinity]) assert.equal(investmentOrder(22,invalid,45),null);
});

test("the amount defaults to maximum, with leading zeros, all four comparisons and a shortfall", () => {
  const html = renderToStaticMarkup(createElement(Amount,{
    state, square:state.board.squares[22], max:45, cash:10, back(){}, onSubmit(){},
  }));
  assert.match(html,/Investment amount 45 of 45 gold/);
  assert.deepEqual([...html.matchAll(/Edit \d+G digit, (\d)/g)].map(m=>m[1]),["0","4","5"]);
  assert.match(html,/Shop value.*90.*135.*Shop price.*Max. capital.*45.*iv-down.*0.*Stock price/);
  assert.match(html,/Sell stock to cover 35G/);
  const high = renderToStaticMarkup(createElement(Amount,{
    state, square:state.board.squares[8], max:1073, cash:1100, back(){}, onSubmit(){},
  }));
  assert.equal([...high.matchAll(/Edit \d+G digit/g)].length,4);
  assert.doesNotMatch(high,/Sell stock|NaN|undefined/);
});

test("a replaced or reopened prompt resets the selected shop and amount stage", async () => {
  // Exercise the live hook without a DOM or WebGL. Store its sole state slot
  // across renders just as React would for the mounted court.
  const hooks = "data:text/javascript," + encodeURIComponent(`
    let step;
    export function useState() { return [step, v => { step = typeof v === "function" ? v(step) : v; }]; }
    export function useEffect(fn) { fn(); }
    export function useLayoutEffect() {}
    export function useRef() {}
    export const useEffectEvent = fn => fn;
  `);
  const { useInvestment } = await load(source.replace(import.meta.resolve("react"),hooks));
  const draw = (r=request) => useInvestment(state,r)!;
  assert.equal(draw().phase,"ask");
  draw().change("select");
  assert.equal(draw().square?.id,22);
  draw().change("select",8);
  draw().change("amount");
  assert.equal(draw().phase,"amount");
  assert.equal(draw().offer?.max,415);
  draw().change("select");
  assert.equal(draw().square?.id,8);
  draw().change("ask");
  assert.equal(draw().square?.id,22);
  draw().change("amount",8);
  assert.equal(draw({...request}).phase,"ask");
  draw().change("amount",8);
  assert.equal(useInvestment(state,null),undefined);
  assert.equal(draw().phase,"ask");
  assert.equal(draw().square?.id,22);
});
