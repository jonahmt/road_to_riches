import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import type { GameState } from "../src/protocol.ts";
import { changedActor, createTileHover } from "../src/trodain/tileHover.ts";

const state: GameState = JSON.parse(readFileSync(new URL("../src/trodain/showcase.json", import.meta.url), "utf8"));
const pose = [4, 13, 2.5, 21, 58 * Math.PI / 180, 35] as const;

function fixture() {
  const view = new EventTarget();
  const canvas = Object.assign(new EventTarget(), {
    style: { cursor: "grab" }, ownerDocument: { defaultView: view },
  }) as unknown as HTMLCanvasElement;
  const controls = new AbortController();
  const hover = createTileHover(canvas, controls.signal);
  hover.observeCamera(...pose);
  hover.set(0); // The bank is a valid hit.
  assert.equal(hover.id, 0);
  assert.equal(canvas.style.cursor, "pointer");
  return { canvas, view, controls, hover };
}

test("a stationary pointer loses its old tile during a pan, camera tilt or zoom", () => {
  const { canvas, hover } = fixture();
  for (const axis of [0, 1, 2, 3, 4, 5] as const) {
    const moved: [number, number, number, number, number, number] = [...pose];
    moved[axis] += [4, 1, -4, 3, .1, -3][axis];
    hover.set(7);
    hover.observeCamera(...pose);
    assert.equal(hover.id, 7);
    hover.observeCamera(...moved);
    assert.equal(hover.id, null);
    assert.equal(canvas.style.cursor, "grab");
    hover.observeCamera(...pose);
    assert.equal(hover.id, null, "restoring a previous view must not revive an old hit");
  }
});

test("small easing steps accumulate from the last pointer hit", () => {
  const { hover } = fixture();
  const [x, y, z, span, angle, fov] = pose;
  for (let frame = 1; frame <= 4; frame++) {
    hover.observeCamera(x + frame * .003, y, z, span, angle, fov);
    assert.equal(hover.id, 0);
  }
  for (let frame = 5; frame <= 12; frame++) {
    hover.observeCamera(x + frame * .003, y, z, span, angle, fov);
  }
  assert.equal(hover.id, null);
  hover.set(17);
  hover.observeCamera(x + .036, y, z, span, angle, fov);
  assert.equal(hover.id, 17, "fresh pointer input works at the new camera position");
});

test("leaving, cancelling, and switching windows release the hovered tile", () => {
  const { canvas, view, controls, hover } = fixture();
  for (const type of ["pointerleave", "pointercancel", "blur"]) {
    hover.set(8);
    (type === "blur" ? view : canvas).dispatchEvent(new Event(type));
    assert.equal(hover.id, null, type);
    assert.equal(canvas.style.cursor, "grab");
  }
  controls.abort();
  hover.set(8);
  view.dispatchEvent(new Event("blur"));
  assert.equal(hover.id, 8, "a disposed court must have no window listeners");
});

test("changes of turn and travel invalidate hover even when camera positions coincide", () => {
  const current = state.current_player_index;
  const next = (current + 1) % state.players.length;
  const payment = structuredClone(state);
  payment.players[current].ready_cash += 100;
  assert.equal(changedActor(state, payment), false);
  const moved = structuredClone(state);
  moved.players[current].position = (moved.players[current].position + 1) % state.board.squares.length;
  assert.equal(changedActor(state, moved), true);
  const turn = structuredClone(state);
  turn.current_player_index = next;
  turn.players[next].position = state.players[current].position;
  assert.equal(changedActor(state, turn), true);
  const reassigned = structuredClone(state);
  [reassigned.players[current], reassigned.players[next]] = [turn.players[next], turn.players[current]];
  assert.equal(changedActor(state, reassigned), true);
});
