import assert from "node:assert/strict";
import test from "node:test";
// JavaScript is intentional: Vite loads this same selector before TypeScript compilation.
// @ts-expect-error assetPackSelection.js is a build configuration module.
import { selectGameAssetPack } from "../assetPackSelection.js";

test("asset pack selection defaults to reference and accepts isolated packs", () => {
  assert.equal(selectGameAssetPack(undefined), "reference");
  assert.equal(selectGameAssetPack("project"), "project");
  assert.equal(selectGameAssetPack("none"), "none");
});

test("asset pack selection rejects an unknown explicit pack", () => {
  assert.throws(() => selectGameAssetPack("typo"), /Unknown VITE_GAME_ASSET_PACK/);
});
