import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { registerHooks } from "node:module";
import { test, type TestContext } from "node:test";
import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import ts from "typescript";
import { gameClock } from "../src/trodain/gameClock.ts";

const hooks = registerHooks({
  resolve(name, context, next) {
    return next(name === "./gameClock" ? "./gameClock.ts" : name, context);
  },
  load(url, context, next) {
    if (url.endsWith("/speed.css")) return { format: "module", source: "", shortCircuit: true };
    if (!url.endsWith("/SpeedControl.tsx")) return next(url, context);
    const { outputText } = ts.transpileModule(readFileSync(new URL(url), "utf8"), {
      compilerOptions: { jsx: ts.JsxEmit.ReactJSX, module: ts.ModuleKind.ESNext, target: ts.ScriptTarget.ES2022 },
    });
    return { format: "module", source: outputText, shortCircuit: true };
  },
});
const { SpeedControl, bindSpeedKey } = await import("../src/trodain/SpeedControl.tsx")
  .finally(() => hooks.deregister());

function fixture(t: TestContext) {
  gameClock.setSpeed(1);
  const changes: number[] = [];
  let reporter = false;
  const doc = {
    body: { dataset: { gameplayHotkeysSuppressed: "false" } },
    activeElement: { closest: (_: string) => false },
    querySelector: (selector: string) => selector === ".bug-report-overlay" && reporter,
  };
  const target = Object.assign(new EventTarget(), { document: doc });
  const dispose = bindSpeedKey(target as unknown as Window, speed => {
    assert.equal(gameClock.speed, speed);
    changes.push(speed);
  });
  t.after(() => { dispose(); gameClock.setSpeed(1); });
  return {
    changes, target, doc, dispose,
    reporter() { reporter = true; },
    key(options: Partial<KeyboardEvent> = {}) {
      const event = Object.assign(new Event("keydown", { cancelable: true }), { key: "Tab" }, options);
      return !target.dispatchEvent(event);
    },
  };
}

test("plain Tab cycles once per press, even in a stock quantity dialog", t => {
  const { changes, target, key, doc, dispose } = fixture(t);
  const field = { closest: (selector: string) => !selector.includes('input:not([type="number"])') };
  doc.activeElement = field;
  let dialogTabs = 0;
  target.addEventListener("keydown", () => { dialogTabs++; }, true);
  assert.ok(key());
  assert.ok(key({ repeat: true }));
  assert.ok(key());
  assert.ok(key());
  assert.deepEqual(changes, [1.5, 2, 1]);
  assert.equal(doc.activeElement, field);
  assert.equal(dialogTabs, 0);
  assert.equal(key({ shiftKey: true }), false);
  assert.equal(dialogTabs, 1);
  dispose();
  assert.equal(key(), false);
  assert.equal(gameClock.speed, 1);
});

test("reporting, text editing, composition and modifier chords keep native keys", t => {
  const { changes, key, doc, reporter } = fixture(t);
  for (const flag of ["altKey", "ctrlKey", "metaKey", "shiftKey", "isComposing"]) {
    assert.equal(key({ [flag]: true }), false);
  }
  assert.equal(key({ key: " " }), false);
  doc.activeElement = { closest: selector => selector.includes("textarea") };
  assert.equal(key(), false);
  doc.activeElement = { closest: () => false };
  doc.body.dataset.gameplayHotkeysSuppressed = "true";
  assert.equal(key(), false);
  doc.body.dataset.gameplayHotkeysSuppressed = "false";
  reporter();
  assert.equal(key(), false);
  assert.deepEqual(changes, []);
});

test("speed badge shows the shared clock value and stays out of the focus order", t => {
  const { key } = fixture(t);
  for (const speed of [1, 1.5, 2]) {
    const html = renderToStaticMarkup(createElement(SpeedControl, { onChange() {} }));
    assert.match(html, /tabindex="-1"/i);
    assert.match(html, /aria-keyshortcuts="Tab"/);
    assert.match(html, /<kbd>Tab<\/kbd>/);
    assert.ok(html.includes(`>${speed}×</span>`));
    key();
  }
});
