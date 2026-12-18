import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { after, before, test } from "node:test";
import { fileURLToPath } from "node:url";
import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { createServer, type ViteDevServer } from "vite";

import { rentPaymentCashDeltas, rentPaymentFacts } from "../src/paymentPresentation.ts";
import type { PresentationState } from "../src/presentationQueue.ts";
import type { GameState } from "../src/protocol.ts";

const state: GameState = JSON.parse(readFileSync(new URL("../src/trodain/showcase.json", import.meta.url), "utf8"));
let vite: ViteDevServer;
let screens: Awaited<ReturnType<ViteDevServer["ssrLoadModule"]>>;
before(async () => {
  // Use the app's JSX/CSS transforms in memory, without binding a network port.
  vite = await createServer({
    root: fileURLToPath(new URL("../", import.meta.url)),
    appType: "custom",
    server: { middlewareMode: true, ws: false, watch: null },
  });
  screens = await vite.ssrLoadModule("/src/App.tsx");
});
after(() => vite.close());

const rent = {
  payer_id: 0, owner_id: 1, square_id: 3, district_id: 1, rent_amount: 200,
  commissions: [{ player_id: 2, amount: 40, percent: 20 }],
  dividends: [{ player_id: 2, amount: 15 }, { player_id: 3, amount: 25 }],
};
const rising = {
  district_id: 1, old_price: 17, new_price: 19, delta: 2,
  holdings: [{ player_id: 2, quantity: 40, value_change: 80 }],
};

const cases = [
  ["venture_card_revealed", "VentureCardReveal", {
    card_id: 12, name: "A royal visit", description: "Collect 50 from the bank.",
  }, ["A royal visit", "Collect 50 from the bank."]],
  ["promotion_completed", "PromotionCeremony", {
    previous_level: 2, next_level: 3, base_bonus: 100, level_bonus: 20, shop_bonus: 80,
    comeback_bonus: 5, total_bonus: 205, ready_cash_after: 830,
  }, ["Level 2 to Level 3", "+205", "+80", "830"]],
  ["rent_payment", "RentPaymentOverlay", rent,
    ["Square #3", "200", "Commissions", "Player 2 · 20%", "+40", "Stock dividends", "+15", "+25"]],
  ["stock_price_changed", "StockPriceChangeOverlay", rising,
    ["District B stock price rises!", "17 to 19", "+80"]],
  ["future_event", "GenericPresentation", {}, ["Game Event", "Future Event"]],
] as const;

for (const [type, name, data, details] of cases) {
  test(type + " presents its facts and gates acknowledgment on the active player", () => {
    function render(assignedPlayerId: number, overrides: Partial<PresentationState> = {}) {
      const presentation: PresentationState = {
        type, data, playerId: 0, requestId: type, requiresAcknowledgment: true,
        acknowledgmentPending: false, ...overrides,
      };
      return renderToStaticMarkup(createElement(screens[name], {
        presentation, state, assignedPlayerId, onContinue() {},
      }));
    }
    const owner = render(0);
    assert.match(owner, /role="dialog" aria-modal="true"/);
    assert.match(owner, /<button [^>]*autoFocus/i);
    assert.doesNotMatch(owner, /disabled=/);
    for (const text of details) assert.ok(owner.includes(text), text);
    const spectator = render(1);
    assert.match(spectator, /disabled=/);
    assert.match(spectator, /Waiting for Player 0/);
    const pending = render(0, { acknowledgmentPending: true });
    assert.match(pending, /disabled=/);
    assert.match(pending, /Continuing/);
    assert.doesNotMatch(render(1, { requiresAcknowledgment: false }), /disabled=/);
  });
}

test("commission and dividend payouts combine without reducing the shop owner's rent", () => {
  const payment = rentPaymentFacts({
    ...rent, commissions: [...rent.commissions, { player_id: 3, amount: 0, percent: 1 }, null],
  }, 0);
  assert.deepEqual(payment.commissions, [{ playerId: 2, amount: 40, percent: 20 }]);
  assert.deepEqual(rentPaymentCashDeltas(payment), [
    { playerId: 0, amount: -200 }, { playerId: 1, amount: 200 },
    { playerId: 2, amount: 55 }, { playerId: 3, amount: 25 },
  ]);
});

test("a falling market shows losses and zeroes for players without stock", () => {
  const markup = renderToStaticMarkup(createElement(screens.StockPriceChangeOverlay, {
    presentation: { playerId: 0, data: {
      district_id: 0, old_price: 20, new_price: 14, delta: -6,
      holdings: [{ player_id: 0, quantity: 10, value_change: -60 }],
    } }, state, assignedPlayerId: 0, onContinue() {},
  }));
  assert.match(markup, /District A stock price falls!/);
  assert.match(markup, /<em>-60<\/em>/);
  assert.equal(markup.match(/<em>0<\/em>/g)?.length, 3);
});

test("suit_collected announces each regular and wild suit without blocking input", () => {
  for (const suit of ["Spade", "Heart", "Diamond", "Club", "Wild"]) {
    const markup = renderToStaticMarkup(createElement(screens.SuitCollectionEffect, {
      presentation: {
        type: "suit_collected", playerId: 2, requiresAcknowledgment: false,
        data: { suit: suit.toUpperCase(), square_id: 8 },
      }, onComplete() {},
    }));
    assert.match(markup, /role="status"/);
    assert.ok(markup.includes("Player 2 collected " + (suit === "Wild" ? "Wild Suit" : suit)));
    assert.match(markup, /<svg/);
    assert.doesNotMatch(markup, /<button/);
  }
});

test("results distinguish the winning player from net worth rank, ties and bankruptcy", async () => {
  const { Results } = await vite.ssrLoadModule("/src/trodain/Results.tsx");
  const players = state.players.map((player, index) => ({
    ...player, ready_cash: [140, 155, 155, -42][index],
    owned_properties: [], owned_stock: {}, bankrupt: index === 3,
  }));
  const render = (winner: number | null) => renderToStaticMarkup(createElement(Results, {
    state: { ...state, players }, winner, onBack() {},
  }));
  const local = render(0);
  assert.match(local, /You win!/);
  assert.match(local, /class="tr-champion" aria-label="You, rank 3"/);
  assert.equal(local.match(/rank 1"/g)?.length, 2);
  assert.equal(local.match(/class="th-knight"/g)?.length, 4);
  assert.match(local, /Net worth<\/th><td>155<\/td><td>155<\/td><td>140<\/td><td>-42<\/td>/);
  assert.match(local, /Player 3<small>Out<\/small>/);
  assert.match(local, /Back to courtyard/);
  assert.match(render(1), /Player 1 wins!/);
  assert.match(render(null), /Match complete/);
  assert.doesNotMatch(render(null), /class="tr-champion"/);
});
