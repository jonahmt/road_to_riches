import assert from "node:assert/strict";
import { registerHooks } from "node:module";
import { test } from "node:test";

const hooks = registerHooks({
  load(url, context, next) {
    if (url.endsWith("/menuKeys.css")) return { format: "module", source: "", shortCircuit: true };
    return next(url, context);
  },
});
const { bindMenuKeys, menuNeighbor } = await import("../src/trodain/menuKeys.ts")
  .finally(() => hooks.deregister());

const box = (x: number, y: number, width = 90) => ({ x, y, width, height: 38 });
test("spatial choices keep the current column across unequal rows and wide buttons", () => {
  const boxes = [box(0, 0), box(100, 0), box(0, 46), box(100, 46), box(0, 94, 190)];
  assert.equal(menuNeighbor(boxes, 1, "s"), 3);
  assert.equal(menuNeighbor(boxes, 3, "w"), 1);
  assert.equal(menuNeighbor(boxes, 3, "a"), 2);
  assert.equal(menuNeighbor(boxes, 2, "d"), 3);
  assert.equal(menuNeighbor(boxes, 3, "s"), 4);
  assert.equal(menuNeighbor(boxes, 0, "w"), 0);
  assert.equal(menuNeighbor(boxes, 4, "d"), 4);
  assert.equal(menuNeighbor(boxes.slice(0, 2), 0, "s"), 1);
});

// EventTarget exercises the actual capture handler without a renderer or a server.
function fixture(t: import("node:test").TestContext) {
  const target = new EventTarget();
  let refresh: () => void;
  let excluded = "";
  let modal = "";
  class Item extends EventTarget {
    attrs = new Set<string>();
    tag = "button";
    isConnected = true;
    clicks = 0;
    value = "1";
    disabled = false;
    hidden = false;
    matches(selector: string) {
      return selector === this.tag || selector === ":disabled" && this.disabled ||
        selector.startsWith(".th-manage[") && this.attrs.has("expanded") ||
        selector.includes('[type="submit"]') && this.attrs.has("submit");
    }
    hasAttribute(attr: string) { return this.attrs.has(attr); }
    setAttribute(attr: string) { this.attrs.add(attr); }
    removeAttribute(attr: string) { this.attrs.delete(attr); }
    getClientRects() { return this.hidden ? [] : [this.getBoundingClientRect()]; }
    getBoundingClientRect() { return box(0, items.indexOf(this) * 44); }
    focus() { doc.activeElement = this; }
    click() { this.clicks++; }
    closest(selector: string) {
      return selector === ".th-shop-actions" && this.attrs.has("submenu") ? this : null;
    }
    scrollIntoView() {}
    stepUp() { this.value = String(Math.min(3, Number(this.value) + 1)); }
    stepDown() { this.value = String(Math.max(1, Number(this.value) - 1)); }
  }
  const items = [new Item(), new Item(), new Item()];
  const continueButton = new Item();
  const doc = {
    body: { dataset: {gameplayHotkeysSuppressed: "false"} },
    activeElement: null as Item | null,
    querySelector(selector: string) {
      if (modal && selector.includes(modal)) return { closest: () => null, querySelectorAll: () => [continueButton] };
      if (excluded && selector.includes(excluded)) return {};
      return selector === ".th-slot" ? { closest: () => null, querySelectorAll: () => items } : null;
    },
  };
  const globals = {
    getComputedStyle: () => ({ visibility: "visible" }),
    MutationObserver: class {
      constructor(update: Function) { refresh = () => update([{ type: "attributes" }]); }
      observe() {}
      disconnect() {}
    },
  };
  for (const [name, value] of Object.entries(globals)) {
    const old = Object.getOwnPropertyDescriptor(globalThis, name);
    Object.defineProperty(globalThis, name, { configurable: true, value });
    t.after(() => old ? Object.defineProperty(globalThis, name, old) : Reflect.deleteProperty(globalThis, name));
  }
  const dispose = bindMenuKeys(Object.assign(target, { document: doc }) as unknown as Window);
  t.after(dispose);
  return {
    doc, items, continueButton, dispose, refresh: () => refresh(),
    block(selector: string) { excluded = selector; refresh(); },
    modal(selector: string) { modal = selector; refresh(); },
    key(key: string, repeat = false) {
      const event = Object.assign(new Event("keydown", { cancelable: true }), { key, repeat });
      return !target.dispatchEvent(event);
    },
  };
}

test("the first visible control is marked, Space clicks once and unavailable actions are bypassed", t => {
  const { items, key, doc, refresh, dispose } = fixture(t);
  const [first, next, back] = items;
  assert.equal(doc.activeElement, first);
  doc.body.dataset.gameplayHotkeysSuppressed = "true";
  assert.equal(key(" "), false);
  assert.equal(first.clicks, 0);
  doc.body.dataset.gameplayHotkeysSuppressed = "false";
  assert.ok(first.hasAttribute("data-court-focus"));
  next.disabled = true;
  assert.ok(key("S"));
  assert.equal(doc.activeElement, back);
  key(" ");
  key(" ", true);
  assert.equal(back.clicks, 1);
  back.hidden = true;
  refresh();
  assert.equal(doc.activeElement, first);
  assert.ok(!back.hasAttribute("data-court-focus"));
  back.hidden = false;
  back.attrs.add("data-menu-back");
  key("Escape");
  assert.equal(back.clicks, 2);
  dispose();
  assert.equal(key(" "), false);
  assert.ok(!back.hasAttribute("data-court-focus"));
});

test("Manage shops enters the first enabled action and Escape restores the parent selection", t => {
  const { items: [manage, buy, sell], key, doc, refresh } = fixture(t);
  buy.attrs.add("submenu");
  sell.attrs.add("submenu");
  buy.disabled = true;
  buy.hidden = sell.hidden = true;
  manage.click = () => {
    if (manage.attrs.has("expanded")) manage.attrs.delete("expanded");
    else manage.attrs.add("expanded");
    buy.hidden = sell.hidden = !manage.attrs.has("expanded");
    refresh();
  };
  key(" ");
  assert.equal(doc.activeElement, sell);
  key(" ", true);
  assert.equal(sell.clicks, 0);
  key("Escape");
  assert.equal(doc.activeElement, manage);
  assert.equal(sell.hidden, true);
  assert.equal(manage.hasAttribute("data-court-focus"), true);
});

test("the board picker returns to Continue, not a stale selection underneath the map", t => {
  const { items: [first, next], key, block, doc } = fixture(t);
  next.attrs.add("data-menu-first");
  block("data-square-picker");
  assert.equal(first.hasAttribute("data-court-focus"), false);
  assert.equal(key(" "), false);
  block("");
  assert.equal(doc.activeElement, next);
  key(" ");
  assert.equal(next.clicks, 1);
});

test("a buyout replacing the stop prompt takes Space on Pass until the player moves", t => {
  const { items: [stop, buy, pass], key, doc, refresh } = fixture(t);
  stop.hidden = true;
  pass.attrs.add("data-menu-first");
  refresh();
  assert.equal(doc.activeElement, pass);
  key(" ");
  assert.equal(pass.clicks, 1);
  assert.equal(buy.clicks, 0);
  key("w");
  refresh();
  key(" ");
  assert.equal(buy.clicks, 1);
});

test("number fields step within bounds, dispatch input, and submit only valid offers", t => {
  const { items: [field, max, send], key, doc } = fixture(t);
  field.tag = "input";
  send.attrs.add("submit");
  let changes = 0;
  field.addEventListener("input", () => changes++);
  key("d", true); // a held key from the previous phase
  key("a");
  key("d");
  key("d", true);
  key("d", true);
  key("a");
  assert.equal(changes, 3);
  assert.equal(field.value, "2");
  key(" ");
  assert.equal(send.clicks, 1);
  send.disabled = true;
  key(" ");
  assert.equal(send.clicks, 1);
  assert.equal(max.clicks, 0);
  key("s");
  assert.equal(doc.activeElement, max);
  key("w");
  assert.equal(doc.activeElement, field);
});

test("travel, board picker, Venture, liquidation and dedicated event handlers get their own keys", t => {
  const { block, modal, key, continueButton, items, doc } = fixture(t);
  for (const selector of [".th-route-info", ".th-venture", "data-square-picker", ".stock-overlay", ".ce-overlay", ".court-exchange", ".ta-overlay", ".promotion-overlay"]) {
    block(selector);
    for (const k of ["w", "a", "s", "d", " "]) assert.equal(key(k), false, selector);
  }
  for (const selector of [".court-growth", ".tr-results"]) {
    modal(selector);
    assert.equal(doc.activeElement, continueButton);
    if (selector === ".court-growth") {
      doc.activeElement = items[0];
      assert.ok(key("Tab"));
      assert.equal(doc.activeElement, continueButton);
    }
    assert.ok(key(" "));
  }
  assert.equal(continueButton.clicks, 2);
  assert.equal(items[0].clicks, 0);
  modal("");
  block("");
  assert.equal(doc.activeElement, items[0]);
});
