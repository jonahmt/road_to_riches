import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import type { GameState, SquareInfo } from "../src/protocol.ts";
import { bindSquareKeys, initialSquare, nextSquare } from "../src/trodain/squareKeys.ts";

const state: GameState = JSON.parse(readFileSync(new URL("../src/trodain/showcase.json", import.meta.url), "utf8"));
const squares = state.board.squares;
const directions = ["w", "a", "s", "d"] as const;
const forSale = squares.filter(s => s.property_owner === 0);

test("the cursor starts on the closest eligible square and skips missing rows", () => {
  assert.equal(initialSquare([], squares[3]), null);
  assert.equal(initialSquare(squares, squares[3]), 3);
  assert.equal(initialSquare(forSale, squares[3]), 4);
  assert.equal(nextSquare(forSale, 4, "w"), 27);
  assert.equal(nextSquare(forSale, 4, "s"), 5);
  assert.equal(nextSquare(forSale, 5, "a"), 13);
  assert.equal(nextSquare(forSale, 13, "d"), 5);
  assert.equal(nextSquare(forSale, 22, "w"), 22);
  assert.equal(nextSquare([squares[0]], 0, "a"), 0);
});

test("WASD connects every warp, sale, exchange, auction and buyout choice from every start", () => {
  const sets: SquareInfo[][] = [squares];
  for (const player of state.players) {
    sets.push(squares.filter(s => s.property_owner === player.player_id));
    sets.push(squares.filter(s => s.property_owner !== null && s.property_owner !== player.player_id));
  }
  for (const options of sets) {
    const eligible = new Set(options.map(s => s.id));
    for (const start of eligible) {
      const reached = new Set([start]);
      for (const id of reached) {
        for (const direction of directions) reached.add(nextSquare(options, id, direction));
      }
      assert.deepEqual(reached, eligible);
    }
  }
});

test("Space confirms the moved cursor once, Escape returns to the menu, and modal dialogs take priority", () => {
  const body = { dataset: { gameplayHotkeysSuppressed: "false" } };
  let dialog = false;
  const target = Object.assign(new EventTarget(), { document: { body, querySelector: () => dialog } });
  const actions: string[] = [];
  const unbind = bindSquareKeys({
    squares: forSale, selected: 4,
    select: id => actions.push("select " + id),
    confirm: id => actions.push("confirm " + id),
    menu: () => actions.push("menu"),
  }, target as unknown as Window & typeof globalThis);
  function key(value: string, options = {}) {
    return target.dispatchEvent(Object.assign(new Event("keydown", { cancelable: true }), { key: value, ...options }));
  }
  assert.ok(key("a", { metaKey: true }));
  assert.ok(key("s", { ctrlKey: true }));
  assert.ok(key("Tab"));
  assert.ok(!key("S"));
  assert.ok(!key(" "));
  assert.ok(!key(" ", { repeat: true }));
  assert.ok(!key("Escape"));
  dialog = true;
  assert.ok(key(" "));
  dialog = false;
  body.dataset.gameplayHotkeysSuppressed = "true";
  assert.ok(key("d"));
  body.dataset.gameplayHotkeysSuppressed = "false";
  unbind();
  assert.ok(key("w"));
  assert.deepEqual(actions, ["select 5", "confirm 5", "menu"]);
});
