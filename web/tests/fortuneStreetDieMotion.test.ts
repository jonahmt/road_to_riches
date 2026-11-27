import assert from "node:assert/strict";
import test from "node:test";
import { nativeDieCenter, nativeMovementDiePhase, NATIVE_DIE_DOCK_MS } from "../src/board3d/fortuneStreetDieMotion.ts";

test("the thrown die rebounds, pauses on the rolled face and docks at the counter", () => {
  const at = (frame: number) => nativeDieCenter(frame * 1000 / 60).map((k, i) => Math.round(k * [780,448][i]));
  assert.deepEqual(at(0), [381,166]);
  assert.deepEqual(at(7), [386,413]);
  assert.deepEqual(at(17), [390,300]);
  assert.deepEqual(at(28), at(17));
  assert.deepEqual(at(34), [108,63]);
  assert.deepEqual(nativeDieCenter(3000), nativeDieCenter(NATIVE_DIE_DOCK_MS));
});

test("the final movement face becomes the live remaining-moves counter when docked", () => {
  assert.equal(nativeMovementDiePhase(0), "rolling");
  assert.equal(nativeMovementDiePhase(350), "event-hold");
  assert.equal(nativeMovementDiePhase(520), "settling");
  assert.equal(nativeMovementDiePhase(NATIVE_DIE_DOCK_MS), "settled");
  assert.equal(nativeMovementDiePhase(3000), "settled");
});
