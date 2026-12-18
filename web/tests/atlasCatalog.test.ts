import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import { models, plateHash, readPlate, selectedWorld, worlds } from "../src/atlas/catalog.ts";

test("each 3D plate has a unique deep link and its own thumbnail, including both shrines", () => {
  const hashes = new Set<string>();
  for (const mini of [false, true]) {
    const items = mini ? models : worlds.map(([slug]) => slug);
    items.forEach((slug, index) => {
      const hash = plateHash(slug, mini);
      assert.ok(!hashes.has(hash), hash);
      hashes.add(hash);
      const plate = readPlate(hash);
      assert.equal(plate.mini, mini, hash);
      assert.equal(mini ? plate.piece : plate.current, index, hash);
      const icon = new URL("../public/atlas/plates/" + slug + (mini ? ".png" : ".jpg"), import.meta.url);
      assert.equal(readFileSync(icon).readUInt16BE(), mini ? 0x8950 : 0xffd8, hash);
    });
  }
  assert.equal(readPlate("#shrine").mini, false);
  assert.equal(readPlate("#piece/shrine").mini, true);
  assert.equal(readPlate("#cannon").mini, true);
});

test("only registered landscapes can replace the courtyard", () => {
  for (const world of worlds) assert.equal(selectedWorld("?realm=" + world[0]), world);
  for (const search of ["", "?realm=cannon", "?realm=../starfall", "?realm=constructor", "?realm=__proto__"]) {
    assert.equal(selectedWorld(search), undefined);
  }
});
