import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";

import type { GameState } from "../src/protocol.ts";
import { investmentPreview } from "../src/trodain/investmentPreview.ts";

function districtA() {
  const state: GameState = JSON.parse(
    readFileSync(new URL("../src/trodain/showcase.json", import.meta.url), "utf8"),
  );
  // Reset District A to its four starting values (1220G total).
  for (const square of state.board.squares) {
    if (square.property_district !== 0) continue;
    square.shop_current_value = square.shop_base_value;
    square.property_owner = square.id === 2 ? 0 : null;
  }
  const stock = state.stock.stocks[0];
  stock.value_component = 12;
  stock.fluctuation_component = 1;
  stock.pending_fluctuation = -2;
  return { state, shop: state.board.squares[2], stock };
}

test("investment rounds half to even before adding the settled fluctuation", () => {
  const { state, shop } = districtA();
  // The engine rounds 4% of the district average, then adds the existing +1G.
  assert.equal(investmentPreview(state, shop, 30).nextPrice, 13); // 12.50 → 12
  assert.equal(investmentPreview(state, shop, 31).nextPrice, 14); // 12.51 → 13
  assert.equal(investmentPreview(state, shop, 130).nextPrice, 15); // 13.50 → 14
});

test("the shop quote matches the investment receipt before pending trades settle", () => {
  const { state, shop, stock } = districtA();
  const quote = investmentPreview(state, shop, 130);
  assert.deepEqual(quote, {
    value: 470, nextValue: 600, rent: 89, nextRent: 138,
    capital: 235, nextCapital: 105, price: 13, nextPrice: 15,
  });
  assert.equal(shop.shop_current_value, 470);
  assert.equal(stock.pending_fluctuation, -2);
  stock.pending_fluctuation = 1;
  assert.deepEqual(investmentPreview(state, shop, 130), quote);
});
