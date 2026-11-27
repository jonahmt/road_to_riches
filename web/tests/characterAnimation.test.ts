import assert from "node:assert/strict";
import test from "node:test";
import { AnimationClip, AnimationMixer, LoopOnce, LoopRepeat, NumberKeyframeTrack, Object3D } from "three";
import { TILE_TOP } from "../src/board3d/geometry.ts";
import { characterStepHopOffset, diceSpinningAction } from "../src/board3d/characterAnimation.ts";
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

test("native dice throw plays to its clamp pose before the spin loops", () => {
  const actor = new Object3D();
  const mixer = new AnimationMixer(actor);
  const throwClip = new AnimationClip("throw", 0.2, [
    new NumberKeyframeTrack(".position[x]", [0, 0.2], [0, 1]),
  ]);
  const spinClip = new AnimationClip("spin", 0.5, [
    new NumberKeyframeTrack(".rotation[y]", [0, 0.5], [0, Math.PI * 2]),
  ]);
  const throwAction = mixer.clipAction(throwClip)
    .setLoop(LoopOnce, 1);
  throwAction.clampWhenFinished = true;
  const spinAction = mixer.clipAction(spinClip).setLoop(LoopRepeat, Infinity);
  throwAction.reset().play();

  assert.equal(diceSpinningAction(throwAction, spinAction), throwAction);
  mixer.update(0.21);
  assert.equal(throwAction.paused, true);
  assert.equal(diceSpinningAction(throwAction, spinAction), spinAction);
});
