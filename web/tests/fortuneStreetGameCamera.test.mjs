import assert from "node:assert/strict";
import test from "node:test";
import {
  fortuneStreetGameCameraBlend,
  fortuneStreetGameCameraPose,
  fortuneStreetGameCameraProjection,
} from "../src/board3d/fortuneStreetGameCamera.ts";

function near(actual, expected, tolerance = 1e-10) {
  assert.ok(Math.abs(actual - expected) <= tolerance, `${actual} ≉ ${expected}`);
}

function lengthBetween(a, b) {
  return Math.hypot(a[0] - b[0], a[1] - b[1], a[2] - b[2]);
}

test("avatar and dice poses use the source radial distances and elevations", () => {
  const avatar = fortuneStreetGameCameraPose("avatar", [0, 0, 0]);
  const dice = fortuneStreetGameCameraPose("dice", [0, 0, 0]);
  near(lengthBetween(avatar.eye, avatar.target), 82 * 0.4);
  near(lengthBetween(dice.eye, dice.target), 67 * 0.4);

  near(avatar.eye[1] - avatar.target[1], 82 * 0.4 * Math.sin(58 * Math.PI / 180));
  near(avatar.eye[2] - avatar.target[2], 82 * 0.4 * Math.cos(58 * Math.PI / 180));
  near(dice.eye[1] - dice.target[1], 67 * 0.4 * Math.sin(36 * Math.PI / 180));
  near(dice.eye[2] - dice.target[2], 67 * 0.4 * Math.cos(36 * Math.PI / 180));
});

test("board yaw rotates the camera radial and image-up vectors", () => {
  const yaw = fortuneStreetGameCameraPose("avatar", [1, 2, 3], Math.PI / 2);
  const radius = 82 * 0.4;
  near(yaw.eye[0] - yaw.target[0], radius * Math.cos(58 * Math.PI / 180));
  near(yaw.eye[2] - yaw.target[2], 0);
  assert.notEqual(yaw.target[0], 1);
});

test("native and web unit scales produce matching camera projection", () => {
  assert.deepEqual(fortuneStreetGameCameraProjection(), {
    fovDegrees: 35,
    near: 4,
    far: 1400,
  });
  assert.deepEqual(fortuneStreetGameCameraProjection(1), {
    fovDegrees: 35,
    near: 10,
    far: 3500,
  });
});

test("retention produces equal elapsed-time smoothing at 30 and 60 FPS", () => {
  for (const mode of ["avatar", "dice"]) {
    const advance = (fps) => {
      let value = 0;
      for (let frame = 0; frame < fps; frame += 1) {
        const blend = fortuneStreetGameCameraBlend(mode, 1 / fps);
        value += (1 - value) * blend;
      }
      return value;
    };
    near(advance(30), advance(60));
    near(advance(30), 1 - (mode === "avatar" ? 0.85 ** 30 : 0.97 ** 30));
  }
  assert.equal(fortuneStreetGameCameraBlend("dice", 0.01, true), 1);
  assert.equal(fortuneStreetGameCameraBlend("avatar", 0), 0);
});

test("invalid camera scale and yaw are rejected", () => {
  assert.throws(() => fortuneStreetGameCameraPose("avatar", [0, 0, 0], Number.NaN), RangeError);
  assert.throws(() => fortuneStreetGameCameraPose("avatar", [0, 0, 0], 0, 0), RangeError);
});
