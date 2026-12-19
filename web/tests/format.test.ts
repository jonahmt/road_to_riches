import assert from "node:assert/strict";
import test from "node:test";

import { formatGold } from "../src/format.ts";

test("formatGold renders monetary values without a G suffix", () => {
  assert.equal(formatGold(1_234), "1,234");
  assert.equal(formatGold(-42), "-42");
  assert.equal(formatGold(19.6), "20");
});

test("zero gold never shows a minus sign, including the last frame of a debt payment", () => {
  for (const value of [0, -0, -0.01, -0.5]) {
    assert.equal(formatGold(value), "0");
  }
  assert.equal(formatGold(-0.51), "-1");
});

test("formatGold preserves the missing-value placeholder", () => {
  assert.equal(formatGold(null), "-");
  assert.equal(formatGold(undefined), "-");
});
