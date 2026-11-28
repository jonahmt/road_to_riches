import assert from "node:assert/strict";
import test from "node:test";
import { AnimationClip, AnimationMixer, LoopOnce, NumberKeyframeTrack, Object3D } from "three";
import { TILE_TOP } from "../src/board3d/geometry.ts";
import { characterStepHopOffset, chooseCharacterAction } from "../src/board3d/characterAnimation.ts";
import { NATIVE_TRODAIN_STEP_MS } from "../src/presentationTiming.ts";

test("native tile traversal lifts 0.7 board units and returns to tile height", () => {
  assert.equal(NATIVE_TRODAIN_STEP_MS, 8 * 1000 / 60);
  const sampleRootY = (elapsedMs: number, reduced = false) => TILE_TOP
    + characterStepHopOffset(elapsedMs / NATIVE_TRODAIN_STEP_MS, reduced);
  assert.deepEqual([0, NATIVE_TRODAIN_STEP_MS / 2, NATIVE_TRODAIN_STEP_MS]
    .map((elapsedMs) => sampleRootY(elapsedMs)), [0.4, 1.1, 0.4]);
  assert.equal(sampleRootY(NATIVE_TRODAIN_STEP_MS / 2, true), TILE_TOP);
  assert.equal(sampleRootY(NATIVE_TRODAIN_STEP_MS * 2), TILE_TOP);
});

test("the windup holds its final pose across render frames until the release is selected", () => {
  const actor = new Object3D();
  const mixer = new AnimationMixer(actor);
  const action = (name: string, start: number, end: number) => {
    const clip = new AnimationClip(name, 0.25, [new NumberKeyframeTrack(".position[y]", [0, 0.25], [start, end])]);
    const result = mixer.clipAction(clip).setLoop(LoopOnce, 1);
    result.clampWhenFinished = true;
    return result;
  };
  const lift = action("lift", 0, 1);
  const release = action("release", 1, 0);
  const tick = (selected: typeof lift, seconds: number) => {
    chooseCharacterAction(-1, false, null, null, [], selected, [lift, release]);
    mixer.update(seconds);
    return actor.position.y;
  };
  assert.equal(tick(lift, 0.125), 0.5);
  for (let frame = 0; frame < 60; frame++) assert.equal(tick(lift, 0.125), 1);
  assert.equal(tick(release, 0), 1);
  assert.equal(tick(release, 0.125), 0.5);
  assert.equal(tick(release, 0.125), 0);
  assert.equal(tick(lift, 0.125), 0.5);
});
