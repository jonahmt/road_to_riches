import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { registerHooks } from "node:module";
import { test } from "node:test";
import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import ts from "typescript";
import type { PresentationState } from "../src/presentationQueue.ts";

// Load just the JSX presentation in Node, without opening a Vite listener.
const hooks = registerHooks({
  resolve(path, context, next) {
    if (path === "./Locator") return next(path + ".tsx", context);
    if (path === "../boardColors" || path === "../format" || path === "./gameClock") return next(path + ".ts", context);
    return next(path, context);
  },
  load(url, context, next) {
    if (url.endsWith(".css")) return { format: "module", source: "", shortCircuit: true };
    if (!url.endsWith(".tsx")) return next(url, context);
    const { outputText } = ts.transpileModule(readFileSync(new URL(url), "utf8"), {
      compilerOptions: { module: ts.ModuleKind.ESNext, jsx: ts.JsxEmit.ReactJSX, target: ts.ScriptTarget.ES2022 },
    });
    return { format: "module", source: outputText, shortCircuit: true };
  },
});
const { default: Arcade } = await import("../src/trodain/Arcade.tsx");
hooks.deregister();

const intro: PresentationState = {
  requestId: "welcome", type: "arcade_intro", playerId: 2,
  acknowledgmentPending: false, requiresAcknowledgment: true,
  data: { level: 4, pair_prize: 73, triple_prize: 436 },
};
const result: PresentationState = {
  ...intro, requestId: "spin", type: "arcade_result",
  data: { level: 4, reels: ["CLUB", "HEART", "CLUB"], amount: 137 },
};
function render(presentation: PresentationState, assignedPlayerId: number | null = 2) {
  return renderToStaticMarkup(createElement(Arcade, {
    presentation, assignedPlayerId, onContinue() { assert.fail("Rendering must not acknowledge the presentation"); },
  }));
}

test("arcade introduction presents the supplied prizes and only allows the owner to spin", () => {
  const html = render(intro);
  assert.match(html, /You · Level 4/);
  assert.match(html, /Two alike <b>73/);
  assert.match(html, /Three alike <b>436/);
  assert.match(html, /Spin the reels/);
  assert.doesNotMatch(html, /disabled|ta-rolling/);
  assert.match(render(intro, null), /Waiting for Player 2/);
  assert.doesNotMatch(render(intro, 0), /<button/);
  assert.match(render({ ...intro, acknowledgmentPending: true }), /disabled=""[^>]*>Continuing/);
});

test("the three reels stop in order and the amount stays hidden during the spin", t => {
  Object.defineProperty(globalThis, "window", { configurable: true, value: { matchMedia: () => ({ matches: false }) } });
  t.after(() => { Reflect.deleteProperty(globalThis, "window"); });
  const html = render(result);
  assert.match(html, /Reels spinning/);
  assert.match(html, /Good luck!/);
  assert.match(html, /disabled=""[^>]*>Continue/);
  assert.deepEqual([...html.matchAll(/ta-rolling" style="animation-duration:(\d+)ms/g)].map(m => +m[1]), [1200, 1700, 2200]);
  assert.doesNotMatch(html, /\+137|club, heart, club/);
  assert.match(html, /data-stage="spin"/);
});

test("the result keeps the chart and highlights the supplied center line, with no invented prizes", () => {
  const html = render({ ...result, data: { ...intro.data, ...result.data } });
  assert.match(html, /data-stage="result"/);
  assert.equal(html.match(/class="ta-window"/g)?.length, 3);
  assert.match(html, /Three alike <b>436.*Two alike <b>73/);
  assert.match(html, /club, heart, club/);
  assert.match(render(result), /Three alike <b>—.*Two alike <b>—/);
  assert.doesNotMatch(render(result), /NaN|undefined/);
});

test("reduced motion reveals exact reel order and result without delay, including no prize", t => {
  Object.defineProperty(globalThis, "window", { configurable: true, value: { matchMedia: () => ({ matches: true }) } });
  t.after(() => { Reflect.deleteProperty(globalThis, "window"); });
  const html = render(result);
  assert.match(html, /club, heart, club/);
  assert.match(html, /You win/);
  assert.match(html, /\+137/);
  assert.doesNotMatch(html, /disabled|ta-rolling/);
  assert.doesNotMatch(render(result, null), /<button/);
  const miss = render({ ...result, data: { level: 1, amount: 0, reels: ["SPADE", "HEART", "DIAMOND"] } });
  assert.match(miss, /No prize this time/);
  assert.doesNotMatch(miss, /\+0/);
});
