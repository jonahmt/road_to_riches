import assert from "node:assert/strict";
import test from "node:test";
import { AnimationClip, AnimationMixer, Object3D, VectorKeyframeTrack } from "three";
import { sceneClipWithLocalScales } from "../src/board3d/fortuneStreetSceneAnimation.ts";

const scale = (joint: string, value: number) =>
  new VectorKeyframeTrack(`${joint}.scale`, [0], [value, value, value]);

test("legacy seagull clips retain local wing sizes and still animate the route", () => {
  const bird = new Object3D();
  const body = new Object3D();
  body.name = "joint1";
  body.scale.setScalar(5);
  const wing = new Object3D();
  wing.name = "joint2";
  const tip = new Object3D();
  tip.name = "joint3";
  bird.add(body);
  body.add(wing);
  wing.add(tip);
  const move = new VectorKeyframeTrack(".position", [0, 1], [0, 0, 0, 10, 0, 0]);
  const clip = new AnimationClip("gim_bg001_kamome01", 1, [scale("joint1", 5), scale("joint2", 5), scale("joint3", 5), move]);
  const adapted = sceneClipWithLocalScales("gim_bg001_kamome01", clip);
  const mixer = new AnimationMixer(bird);
  mixer.clipAction(adapted).play();
  mixer.update(0.5);
  assert.equal(bird.position.x, 5);
  assert.equal(body.scale.x, 5);
  assert.equal(wing.scale.x, 1);
  assert.equal(tip.scale.x, 1);
  assert.equal(clip.tracks.length, 4);
});

test("other assets and corrected seagull clips retain their original tracks", () => {
  const legacy = new AnimationClip("flight", 1, [scale("joint2", 5)]);
  const corrected = new AnimationClip("flight", 1, [scale("joint2", 1)]);
  assert.equal(sceneClipWithLocalScales("other", legacy), legacy);
  assert.equal(sceneClipWithLocalScales("gim_bg001_kamome01", corrected), corrected);
});
