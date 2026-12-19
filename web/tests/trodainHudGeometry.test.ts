import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import { fileURLToPath } from "node:url";
import { preprocessCSS, resolveConfig } from "vite";

// Run the project's CSS processor against the real styles. Compare the
// desktop declarations to the measured 880×495 frames. Gallery checks
// separately cover intrinsic text widths, wrapping and the full cascade.
const rules = new Map<string, Record<string, string>>();
const config = await resolveConfig({ configFile: false, css: { postcss: { plugins: [{
  postcssPlugin: "hud-geometry",
  Rule(rule) {
    const media = rule.parent;
    if (media?.type === "atrule" && !media.params.match(/^\(min-width:\s*780px\) and \(aspect-ratio > 13\/10\)$/)) return;
    const block = rules.get(rule.selector) ?? {};
    rule.walkDecls(d => { block[d.prop] = d.value; });
    rules.set(rule.selector, block);
  },
}] } } }, "build");
for (const sheet of ["hud", "court", "die", "speed", "notice"]) {
  const file = fileURLToPath(new URL("../src/trodain/" + sheet + ".css", import.meta.url));
  await preprocessCSS(readFileSync(file, "utf8"), file, config);
}

const match = ".th-hud[data-view=match]";
function pixels(selector: string, property: string, relative = 1) {
  const value = rules.get(selector)?.[property];
  assert.ok(value, selector + " " + property);
  const units: Record<string, number> = { px: 1, vw: 8.8, vh: 4.95, dvh: 4.95, em: relative, "%": relative / 100 };
  const terms = [...value.matchAll(/([.\d]+)(px|vw|d?vh|em|%)/g)].map(([, n, unit]) => Number(n) * units[unit]);
  // For the 16:9 baseline the paired viewport dimensions agree.
  if (value.startsWith("clamp(")) return Math.max(terms[0], Math.min(...terms.slice(1)));
  return Math.min(...terms);
}
function near(actual: number, target: number) {
  assert.ok(Math.abs(actual - target) <= 1, "expected " + target + "px, got " + actual);
}

test("turn and question windows share the left margin and type scale", () => {
  const turn = match + " .th-slot:has(> .th-menu)";
  const question = match + " .th-slot[data-prompt]:has(.th-board-ask)";
  for (const panel of [turn, question, ".trodain button.td-release"]) {
    near(pixels(panel, "left"), 55);
    near(pixels(panel, "top"), 28);
    near(pixels(panel, "font-size"), 20);
  }
  near(pixels(turn, "width"), 245);
  near(pixels(match + " .th-menu button", "min-height", 20), 31);
  const back = match + " .th-shop-back";
  near(pixels(turn, "left") + pixels(back, "left"), 251);
  near(pixels(turn, "top") + pixels(back, "top"), 435);
  near(pixels(back, "width"), 187);
  near(pixels(back, "min-height"), 20);
  near(pixels(question, "width"), 318);
  near(pixels(".th-board-ask .iv-question", "min-height", 20), 45);
  near(pixels(".th-board-ask .th-panel.th-choice", "width", 318), 245);
  near(pixels(".th-board-ask .th-panel.th-choice", "min-height", 20), 80);
  near(pixels(match + " .th-status", "min-height"), 72);
});

test("the shop, ledger and roster share an edge and the fully occupied roster clears the shop", () => {
  const roster = match + " .th-roster";
  const buyer = match + " .th-buyer";
  const shop = ".court-shop:not([data-investing])";
  for (const panel of [roster, buyer, shop]) near(pixels(panel, "right"), 55);
  const em = pixels(roster, "font-size");
  const height = 4 * pixels(match + " .th-player", "height", em) + 3 * pixels(roster, "gap", em);
  near(height, 168);
  near(pixels(match, "--tray"), 261);
  near(pixels(match + " .th-name strong", "font-size", em), 17);
  near(pixels(roster + " .th-value b", "font-size", em), 17);
  near(pixels(buyer, "width"), 180);
  near(pixels(shop, "width"), 225);
  near(pixels(shop, "height"), 177);
  near(pixels(shop, "font-size"), 16);
  const rosterTop = 495 - pixels(roster, "bottom") - height;
  near(rosterTop, 266);
  assert.ok(pixels(shop, "top") + pixels(shop, "height") < rosterTop);
  near(pixels(match, "--locator"), 138);
  near(495 - pixels(match, "--locator-bottom") - pixels(match, "--locator"), 296);
});

test("the result face and route arrows match the board scale before and after docking", () => {
  const cube = ".td-movement, .td-counter, .td-windup, .td-event";
  near(pixels(cube, "--td-side") * 7 / 6.5, 80);
  near(pixels(cube, "--td-floor"), 330);
  near(pixels(cube, "--td-left"), 122);
  near(pixels(cube, "--td-top"), 69);
  near(pixels(".court-route::before, .court-route::after", "width"), 66);
});
