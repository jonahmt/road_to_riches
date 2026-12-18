import assert from "node:assert/strict";
import { test } from "node:test";
import { bindAnimationSpeed } from "../src/trodain/animationSpeed.ts";
import { gameClock } from "../src/trodain/gameClock.ts";

test("CSS playback follows the clock for running animations and newly mounted delays", t => {
  let observing = false;
  let mount: () => void;
  const observers = {
    MutationObserver: class {
      constructor(callback: MutationCallback) {
        mount = () => callback([{ type: "childList", addedNodes: [{ nodeType: 1 }] }] as
          unknown as MutationRecord[], this as unknown as MutationObserver);
      }
      observe() { observing = true; }
      disconnect() { observing = false; }
    },
  };
  Object.assign(globalThis, observers);
  const animations = [{ playbackRate: 1, currentTime: 420 }];
  const root = Object.assign(new EventTarget(), { getAnimations: () => animations });
  const dispose = bindAnimationSpeed(root as unknown as HTMLElement);
  t.after(() => {
    dispose();
    gameClock.setSpeed(1);
    Reflect.deleteProperty(globalThis, "MutationObserver");
  });
  assert.equal(observing, false);
  gameClock.setSpeed(1.5);
  assert.equal(observing, true);
  assert.deepEqual(animations[0], { playbackRate: 1.5, currentTime: 420 });
  animations.push({ playbackRate: 1, currentTime: 0 });
  mount!();
  assert.equal(animations[1].playbackRate, 1.5);
  gameClock.setSpeed(2);
  assert.deepEqual(animations.map(a => a.playbackRate), [2, 2]);
  gameClock.setSpeed(1);
  assert.deepEqual(animations.map(a => a.playbackRate), [1, 1]);
  assert.equal(observing, false);
  dispose();
  gameClock.setSpeed(2);
  assert.equal(observing, false);
});
