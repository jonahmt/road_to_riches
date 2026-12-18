import assert from "node:assert/strict";
import test from "node:test";

import {
  clampStockQuantity,
  defaultStockQuantity,
  districtLabel,
  maxBuyQuantity,
  projectedStockPrice,
} from "../src/stockOverlay.ts";

test("buy quantity respects cash and the per-opportunity cap", () => {
  assert.equal(maxBuyQuantity(1_345, 4), 99);
  assert.equal(maxBuyQuantity(30, 13), 2);
  assert.equal(maxBuyQuantity(30, 0), 0);
});

test("a purchase opens at the largest affordable quantity, including the 99-share cap", () => {
  for (const [cash, price, shares] of [[1345, 4, 99], [30, 13, 2], [13, 13, 1], [12, 13, 0]]) {
    assert.equal(defaultStockQuantity("buy", maxBuyQuantity(cash, price), price), shares);
  }
});

test("liquidation defaults to the minimum shares needed to cover the deficit", () => {
  assert.equal(defaultStockQuantity("liquidate", 20, 10, 21), 3);
  assert.equal(defaultStockQuantity("liquidate", 2, 10, 50), 2);
  assert.equal(defaultStockQuantity("sell", 20, 10, 21), 1);
});

test("stock quantities remain integral and inside the legal range", () => {
  assert.equal(clampStockQuantity(0, 12), 1);
  assert.equal(clampStockQuantity(7.9, 12), 7);
  assert.equal(clampStockQuantity(20, 12), 12);
  assert.equal(clampStockQuantity(5, 0), 0);
});

test("district labels use compact letter names", () => {
  assert.equal(districtLabel(0), "District A");
  assert.equal(districtLabel(4), "District E");
  assert.equal(districtLabel(26), "District 27");
});

test("stock price projection includes prior and proposed turn fluctuations", () => {
  assert.equal(projectedStockPrice(16, 2, "buy", 10), 20);
  assert.equal(projectedStockPrice(16, 2, "sell", 10), 16);
  assert.equal(projectedStockPrice(16, -2, "liquidate", 9), 14);
  assert.equal(projectedStockPrice(1, -5, "sell", 10), -5);
});
