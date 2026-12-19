import { useLayoutEffect } from "react";
import "./menuKeys.css";

const roots = ".court-growth, .court-loader, .tr-results[open], .action-panel, .th-slot";
const controls = 'button, input[type="number"]';
const excluded = [
  '[data-square-picker="active"]', ".th-route-info", ".th-venture",
  ".ce-overlay", ".court-exchange", ".stock-overlay", ".ta-overlay", ".venture-card-reveal",
  ".payment-overlay", ".promotion-overlay", ".stock-price-change-overlay",
].join(", ");
const unavailable = '[hidden], [inert], [aria-disabled="true"], [aria-busy="true"]';
type Direction = "a" | "d" | "w" | "s";
type Box = Pick<DOMRect, "x" | "y" | "width" | "height">;

// Prefer an option in the same column/row. Wide options can connect two
// columns, so score the gap between their edges as well as their centers.
export function menuNeighbor(boxes: Box[], current: number, key: Direction) {
  const vertical = key === "w" || key === "s";
  const sign = key === "a" || key === "w" ? -1 : 1;
  const project = (box: Box) => {
    const x = box.x + box.width / 2, y = box.y + box.height / 2;
    return vertical ? [y, x, box.width, box.height] : [x, y, box.height, box.width];
  };
  const [start, side, width, depth] = project(boxes[current]);
  let best = current, score = Infinity;
  boxes.forEach((box, i) => {
    const [axis, cross, extent, length] = project(box);
    const distance = sign * (axis - start);
    if (distance < (length + depth) / 2 - 3) return;
    const offset = Math.abs(cross - side);
    const gap = Math.max(0, offset - (width + extent) / 2);
    const cost = distance + offset * .25 + gap * 2;
    if (cost < score) { best = i; score = cost; }
  });
  // Allow up/down on a horizontal row, including a number field with a
  // neighbouring Max button (left/right on the field adjust its value).
  if (vertical && best === current && boxes[current + sign]) return current + sign;
  return best;
}

export function menuControls(doc: Document) {
  const priority = doc.querySelector(".tr-results[open], .trodain .court-growth, .court-loader");
  if (!priority && doc.querySelector(excluded)) return [];
  const root = priority ?? doc.querySelector(".game-side .action-panel") ?? doc.querySelector(".th-slot");
  if (!root || root.closest(unavailable)) return [];
  return Array.from(root.querySelectorAll<HTMLElement>(controls)).filter(el =>
    !el.matches(":disabled") && !el.closest(unavailable) && el.getClientRects().length > 0 &&
    getComputedStyle(el).visibility === "visible");
}

export function adjustNumber(input: HTMLInputElement, sign: number) {
  const value = input.value;
  // Native stepping respects min/max and leaves React's value tracker alone.
  if (sign > 0) input.stepUp();
  else input.stepDown();
  if (value !== input.value) input.dispatchEvent(new Event("input", { bubbles: true }));
}

function nextControl(items: HTMLElement[], current: HTMLElement, key: Direction) {
  const i = items.indexOf(current);
  const vertical = key === "w" || key === "s";
  const adjacent = items[i + (key === "w" ? -1 : 1)];
  // Rows in a separately scrolling shop list can lie geometrically behind
  // the amount controls. Walk that list in order, including its boundaries.
  if (vertical && adjacent && (current.closest(".th-offers") || adjacent.closest(".th-offers") ||
    current.closest(".th-quantity") && adjacent.closest(".th-quantity"))) return adjacent;
  return items[menuNeighbor(items.map(el => el.getBoundingClientRect()), i, key)];
}

export function bindMenuKeys(target: Window) {
  const doc = target.document;
  let marked: HTMLElement | null = null;
  let repeatKey = "";
  function mark(item: HTMLElement | null) {
    if (marked === item) return;
    if (!item || !marked?.isConnected) repeatKey = "";
    marked?.removeAttribute("data-court-focus");
    marked = item;
    marked?.setAttribute("data-court-focus", "");
  }
  function focus(item: HTMLElement) {
    mark(item);
    item.focus({ preventScroll: true });
    item.scrollIntoView({ block: "nearest", inline: "nearest" });
  }
  function sync() {
    const items = menuControls(doc);
    if (!items.length) return mark(null);
    const active = items.find(item => item === doc.activeElement);
    const preferred = (!marked || !items.includes(marked)) && items.find(item => item.hasAttribute("data-menu-first"));
    if (preferred) return focus(preferred);
    if (active?.matches('.th-manage[aria-expanded="true"]') && marked === active) {
      const action = items.find(item => item.closest(".th-shop-actions"));
      if (action) return focus(action);
    }
    if (active) return mark(active);
    if (marked && items.includes(marked)) return;
    focus(items[0]);
  }
  function onFocus(event: FocusEvent) {
    if (event.target === marked) return;
    if (event.target instanceof HTMLElement && event.target.closest(roots) &&
        event.target.matches(controls) && menuControls(doc).includes(event.target)) mark(event.target);
  }
  function onKey(event: KeyboardEvent) {
    if (doc.body.dataset.gameplayHotkeysSuppressed === "true") return;
    if (event.defaultPrevented || event.isComposing || event.altKey || event.metaKey || event.ctrlKey) return;
    const key = event.key.toLowerCase();
    if (key === "tab" && doc.querySelector(".trodain .court-growth")) {
      event.preventDefault();
      event.stopImmediatePropagation();
      const next = menuControls(doc)[0];
      if (next) focus(next);
      return;
    }
    if (!["w", "a", "s", "d", " ", "enter", "escape"].includes(key)) return;
    const items = menuControls(doc);
    if (!items.length) return;
    const active = items.find(el => el === doc.activeElement);
    if (!active && !items[0].closest(".court-growth, .tr-results")) {
      if (doc.activeElement?.matches('textarea, input, [contenteditable="true"]')) return;
      if (doc.activeElement?.matches("button") && (key === " " || key === "enter")) return;
    }
    const current = active ?? (marked && items.includes(marked) ? marked : items[0]);
    const back = items.find(el => el.hasAttribute("data-menu-back")) ??
      items.find(el => el.matches(".th-manage[aria-expanded=true]"));
    if (key === "escape" && !back) return;
    event.preventDefault();
    event.stopImmediatePropagation();
    if (event.repeat && key !== repeatKey) return;
    repeatKey = key;
    if (key === "escape") {
      if (!event.repeat && back) { focus(back); back.click(); }
    } else if (key === " " || key === "enter") {
      if (event.repeat) return;
      if (current.matches("input")) {
        items.find(el => el.matches('button[type="submit"], .th-gold'))?.click();
      } else {
        current.click();
        if (current.matches(".th-offers button")) items.find(el => el.matches("input"))?.focus();
      }
    } else if (current.matches("input") && (key === "a" || key === "d")) {
      adjustNumber(current as HTMLInputElement, key === "d" ? 1 : -1);
    } else {
      focus(nextControl(items, current, key as Direction));
    }
  }
  // React can replace a prompt without changing the outer App state. Only
  // inspect menu changes, never camera transforms or animated cash counters.
  const observer = new MutationObserver(changes => {
    if (changes.some(change => {
      if (change.type === "attributes") return true;
      if (change.target instanceof Element && change.target.closest(roots)) return true;
      const selectors = roots + ", " + excluded;
      return [...change.addedNodes, ...change.removedNodes].some(node =>
        node instanceof Element && (node.matches(selectors) || node.querySelector(selectors)));
    })) sync();
  });
  observer.observe(doc.body, { subtree: true, childList: true, attributes: true,
    attributeFilter: ["data-square-picker", "data-prompt", "open", "aria-busy", "hidden", "disabled", "inert"] });
  target.addEventListener("focusin", onFocus, { capture: true });
  target.addEventListener("keydown", onKey, { capture: true });
  sync();
  return () => {
    observer.disconnect();
    target.removeEventListener("keydown", onKey, { capture: true });
    target.removeEventListener("focusin", onFocus, { capture: true });
    mark(null);
  };
}

export function useMenuKeys(enabled: boolean) {
  useLayoutEffect(() => {
    if (enabled) return bindMenuKeys(window);
  }, [enabled]);
}
