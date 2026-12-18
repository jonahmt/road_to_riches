import assert from "node:assert/strict";
import { test, type TestContext } from "node:test";
import { gameClock, type GameSpeed } from "../src/trodain/gameClock.ts";

function setup(t: TestContext) {
  t.mock.timers.enable({ apis: ["Date", "setTimeout"], now: 1000 });
  t.mock.method(performance, "now", () => Date.now());
  t.after(() => gameClock.setSpeed(1));
  return (ms: number) => t.mock.timers.tick(ms);
}

test("game time stays continuous while frame timestamps and speed subscribers follow each change", t => {
  const tick = setup(t);
  const { now, setSpeed, subscribe } = gameClock;
  assert.equal(gameClock.speed, 1);
  const start = now();
  const changes: [GameSpeed, number][] = [];
  const unsubscribe = subscribe(() => changes.push([gameClock.speed, now() - start]));
  tick(100);
  setSpeed(1.5);
  assert.equal(now(performance.now() + 0.5) - start, 100.75);
  tick(200);
  setSpeed(1.5);
  setSpeed(2);
  tick(50);
  setSpeed(1);
  unsubscribe();
  setSpeed(2);
  tick(20);
  assert.equal(now() - start, 540);
  assert.deepEqual(changes, [[1.5, 100], [2, 400], [1, 500]]);
});

test("existing waits keep their individual game deadlines across multiple accelerations", t => {
  const tick = setup(t);
  const events: string[] = [];
  gameClock.setTimeout(() => events.push("first"), 1000);
  tick(100);
  gameClock.setSpeed(1.5);
  gameClock.setTimeout(() => events.push("second"), 600);
  tick(300);
  gameClock.setSpeed(2);
  tick(74);
  assert.deepEqual(events, []);
  tick(1);
  assert.deepEqual(events, ["second"]);
  tick(149);
  assert.deepEqual(events, ["second"]);
  tick(1);
  assert.deepEqual(events, ["second", "first"]);
  tick(2000);
  assert.equal(events.length, 2);
});

test("slowing down cancels the earlier alarm and never replays a completed callback", t => {
  const tick = setup(t);
  let count = 0;
  gameClock.setSpeed(2);
  gameClock.setTimeout(() => {
    count++;
    gameClock.setSpeed(1.5);
  }, 1000);
  tick(250);
  gameClock.setSpeed(1);
  tick(499);
  assert.equal(count, 0);
  tick(1);
  assert.equal(count, 1);
  tick(1000);
  assert.equal(count, 1);
});

test("stable numeric timer IDs cancel after rescheduling and zero waits remain asynchronous", t => {
  const tick = setup(t);
  const { setTimeout, clearTimeout } = gameClock;
  const id = setTimeout(() => assert.fail("cancelled timer fired"), 200);
  assert.equal(typeof id, "number");
  tick(20);
  gameClock.setSpeed(2);
  clearTimeout(undefined);
  clearTimeout(id);
  clearTimeout(id);
  let count = 0;
  const immediate = setTimeout(() => count++, 0);
  assert.equal(count, 0);
  tick(1);
  assert.equal(count, 1);
  clearTimeout(immediate);
  gameClock.setSpeed(1.5);
  tick(1000);
  assert.equal(count, 1);
});
