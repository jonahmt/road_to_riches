import assert from "node:assert/strict";
import test from "node:test";
import { Vector3 } from "three";
import { bindReleaseKey, hoverPose, throwPose } from "../src/trodain/dieMotion.ts";

test("the charge rises and accelerates, then continues without an automatic release", () => {
  assert.ok(hoverPose(0).lift < hoverPose(.3).lift);
  assert.ok(hoverPose(0).speed < hoverPose(.3).speed);
  assert.ok(hoverPose(.3).speed < hoverPose(.9).speed);
  assert.equal(hoverPose(1).speed, hoverPose(1000).speed);
  for (const seconds of [0, .04, .28, .91, 99]) {
    const held = hoverPose(seconds);
    const first = throwPose(held, 0, 6, 8);
    assert.equal(first.lateral, held.lateral);
    assert.equal(first.lift, held.lift);
    assert.ok(first.orientation.angleTo(held.orientation) < 1e-6);
  }
});

test("successive impacts lose height and never pass through the landing plane", () => {
  const held = hoverPose(1);
  const height = (t: number) => throwPose(held, t, 2, 3).lift;
  for (const t of [.42, .73, .9, 1]) assert.equal(height(t), 0);
  const peaks = [height(0), height(.575), height(.815), height(.95)];
  assert.ok(peaks.every((h, i) => h > 0 && (!i || h < peaks[i - 1])));
  for (let i = 0; i <= 100; i++) assert.ok(height(i / 100) >= 0);
  assert.notEqual(throwPose(held, .42, 2, 3).lateral, throwPose(held, .42, 2, 4).lateral);
});

test("all six server results face the viewer regardless of charge and flight direction", () => {
  // CSS face normals in order, before applying the cube's own transform.
  const normals = [[0,0,1], [0,-1,0], [1,0,0], [-1,0,0], [0,1,0], [0,0,-1]];
  for (const [i, normal] of normals.entries()) {
    for (const serial of [1, 2, 5, 100]) {
      const rest = throwPose(hoverPose(serial / 9), 1, i+1, serial);
      assert.ok(new Vector3(...normal).applyQuaternion(rest.orientation).z > .999999);
      assert.equal(rest.lateral, 0);
      assert.equal(rest.lift, 0);
    }
  }
});

test("a held Space never releases the die and the listener retires with its prompt", () => {
  const dataset = { gameplayHotkeysSuppressed: "false" };
  const target = Object.assign(new EventTarget(), { document: { body: { dataset } } });
  let releases = 0;
  const dispose = bindReleaseKey(() => releases++, target as unknown as Window);
  const key = (name: string, props = {}) => {
    const event = Object.assign(new Event("keydown", { cancelable: true }), { key: name, ...props });
    target.dispatchEvent(event);
    return event.defaultPrevented;
  };
  assert.equal(key(" ", { repeat: true }), true);
  assert.equal(key("w"), false);
  assert.equal(key(" ", { metaKey: true }), false);
  assert.equal(key(" ", { isComposing: true }), false);
  dataset.gameplayHotkeysSuppressed = "true";
  assert.equal(key(" "), false);
  assert.equal(releases, 0);
  dataset.gameplayHotkeysSuppressed = "false";
  assert.equal(key(" "), true);
  assert.equal(releases, 1);
  dispose();
  assert.equal(key(" "), false);
  assert.equal(releases, 1);
});
