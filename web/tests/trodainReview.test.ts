import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import { fileURLToPath } from "node:url";
import { createElement } from "react";
import { renderToReadableStream, renderToStaticMarkup } from "react-dom/server";
import { build } from "vite";
import type { GameClientState } from "../src/useGameClient.ts";
import { screens } from "../src/trodain/screens.ts";

// Compile in memory so the gallery uses the application's real JSX, JSON and
// asset imports. SSR never runs effects, so simulate the WebGL load completing.
const bundle = await build({
  root: fileURLToPath(new URL("../", import.meta.url)),
  configFile: false,
  logLevel: "error",
  define: { "import.meta.env.DEV": "true" },
  plugins: [{
    name: "review-fixtures",
    enforce: "pre",
    transform(code, id) {
      if (id.endsWith("/src/App.tsx")) return code + `
        export { reviewPrompts } from "./trodain/reviewPrompts";
        export { Promotion } from "./trodain/CourtEvent";
        export { remainingShopCapital };
        export { arrangeReviewPurchase, reviewEvents } from "./trodain/reviewEvents";`;
      if (id.endsWith("/src/trodain/Court.tsx")) {
        return code.replace(/(\[ready,\s*setReady\]\s*=\s*useState\()false\)/, "$1true)");
      }
    },
  }],
  build: {
    ssr: "./src/App.tsx",
    write: false,
    rolldownOptions: { output: { codeSplitting: false, paths: id => import.meta.resolve(id) } },
  },
});
assert.ok("output" in bundle && bundle.output[0].type === "chunk");
type Gallery = typeof import("../src/App.tsx") & typeof import("../src/trodain/reviewPrompts.ts") &
  typeof import("../src/trodain/CourtEvent.tsx") &
  typeof import("../src/trodain/reviewEvents.ts");
const { default: App, currentShopRent, remainingShopCapital, Promotion, LegacyPresentation, reviewPrompts, reviewEvents, arrangeReviewPurchase }: Gallery = await import(
  "data:text/javascript;base64," + Buffer.from(bundle.output[0].code + "\n//# sourceURL=review.mjs").toString("base64")
);
const showcase = JSON.parse(readFileSync(new URL("../src/trodain/showcase.json", import.meta.url), "utf8"));

async function review(overrides: Partial<GameClientState>) {
  const client: Partial<GameClientState> = {
    status: "connected", playerId: 0, gameState: { ...showcase, current_player_index: 0 }, ...overrides,
  };
  const errors: unknown[] = [];
  const stream = await renderToReadableStream(createElement(App, {
    review: { client, next: () => assert.fail("Rendering advanced the review") },
  }), { onError: error => { errors.push(error); } });
  // Both the court and the arcade are lazy modules. Catch errors inside their
  // Suspense boundaries rather than accepting the loading screen as a pass.
  await stream.allReady;
  if (errors.length) throw errors[0];
  const html = (await new Response(stream).text()).replaceAll("<!-- -->", "").replace(/<script.*?<\/script>/gs, "");
  assert.ok(html.includes('class="th-hud" data-view="match"'), "Expected the live Trodain HUD");
  assert.ok(!/NaN|undefined|Infinity|Join Local Match|Play match|Open Tools/.test(html));
  return html;
}

test("review prompts cover every supported server decision", () => {
  assert.deepEqual(reviewPrompts.map(prompt => prompt.type).sort(), Object.keys(screens).sort());
});

for (const prompt of reviewPrompts) {
  test("App review • " + prompt.type, async () => {
    const html = await review({ pendingRequest: prompt });
    if (screens[prompt.type] === "hud") {
      assert.ok(html.includes(`data-prompt="${prompt.type}"`));
      assert.ok(!html.includes('class="game-side"'));
    } else {
      assert.ok(html.includes('class="game-side"'));
      assert.ok(html.includes("panel action-panel"));
      if (prompt.type === "LIQUIDATION") {
        assert.match(html,/Choose an asset to sell.*175G.*Sell stocks.*Sell a shop/);
        assert.match(html,/class="th-buyer".*Stocks.*Ready cash.*Net worth/);
      } else assert.ok(html.includes('class="court-seal"'));
    }
    if (["CHOOSE_SHOP_BUY", "CHOOSE_SHOP_SELL", "CHOOSE_SHOP_AUCTION", "CHOOSE_ANY_SQUARE"].includes(prompt.type)) {
      assert.ok(html.includes('data-square-picker="active"'));
      assert.ok(html.includes("WASD move") && html.includes("Space choose") && html.includes("Esc menu"));
      assert.ok(!html.includes("double-click"));
    }
    if (prompt.type === "ACCEPT_OFFER" || prompt.type === "COUNTER_PRICE") {
      assert.ok(!html.includes('class="keycap"'));
      assert.ok(html.includes("You receive 30"));
      assert.ok(!/\bP0\b|Player 0/.test(html.slice(html.indexOf("panel action-panel")).split("</aside>")[0]));
    }
    if (prompt.type === "VACANT_PLOT_TYPE" || prompt.type === "RENOVATE") {
      assert.ok(html.includes("Tax Office"));
      assert.ok(!html.includes("Vp "));
      if (prompt.type === "VACANT_PLOT_TYPE") assert.ok(html.includes("Checkpoint"));
    }
    const section = html.slice(html.indexOf(screens[prompt.type] === "hud" ? 'class="th-slot"' : "panel action-panel"));
    if (prompt.type === "BUY_STOCK") {
      assert.match(section, /th-stock-ask.*Buy stocks\?.*data-menu-first[^>]*>Yes<.*data-menu-back[^>]*>No</);
      assert.doesNotMatch(section, /court-exchange|cx-confirm/);
    }
    if (prompt.type === "CHOOSE_PATH") {
      assert.ok(section.includes("Move with WASD"));
      assert.ok(section.includes("Undo step"));
    } else {
      assert.ok(/<button\b(?![^>]*disabled=)[^>]*>/.test(section), "Expected an enabled action");
    }
    assert.ok(!/No investment available|No open venture cards|Watching the Board/.test(section));
  });
}

test("submitted financial prompts stay closed between settlement receipts", async () => {
  for (const pendingRequest of reviewPrompts.filter(p =>
    ["BUY_STOCK", "SELL_STOCK", "LIQUIDATION", "INVEST"].includes(p.type))) {
    const html = await review({pendingRequest, responsePending:true});
    assert.doesNotMatch(html, /class="court-exchange"|th-stock-ask|Choose an asset to sell|Would you like to invest/);
  }
});

const eventDetails: Record<string, string[]> = {
  venture_card_revealed: ["Lucky Roll"],
  promotion_completed: ["Level 4 to Level 5", "Promotion", "View salary"],
  "shop_purchase-district": ["fourth", "District D", 'aria-label="Continue"'],
  "shop_purchase-single": ["first", "District E"],
  "shop_purchase-ai": ["second", "District E", "Player 3 bought their"],
  "rent_payment-shop": ["Square #11"],
  "rent_payment-payouts": ["Square #25", "Commissions", "Stock dividends"],
  "stock_price_changed-rise": ["District D stock price rises!"],
  "stock_price_changed-fall": ["District D stock price falls!"],
  "stock_trade-sell": ["You sold 10 shares in District D for 1,240G."],
  "stock_trade-buy": ["You bought 5 shares in District D for 620G."],
  shop_investment: ["Shop value rises by 40G to 130G!"],
  "suit_collected-heart": [],
  "suit_collected-wild": [],
  arcade_intro: ["Suit Reels", "Spin the reels"],
  "arcade_result-pair": ["heart, club, heart", "+80"],
  "arcade_result-triple": ["spade, spade, spade", "+400"],
  "arcade_result-miss": ["club, diamond, heart", "No prize this time"],
  festival_begins: ["Game Event", "Festival Begins"],
};

test("the gallery retains all event variants with distinct request IDs", () => {
  assert.deepEqual(reviewEvents.map(event => event.requestId).sort(), Object.keys(eventDetails).sort());
});

for (const presentation of reviewEvents) {
  test("App review • " + presentation.requestId, async () => {
    const gameState = structuredClone(showcase);
    gameState.current_player_index = 0;
    arrangeReviewPurchase(gameState, presentation);
    const html = await review({ gameState, presentations: [presentation] });
    if (presentation.type === "suit_collected") {
      assert.ok(!html.includes('class="suit-collection-effect'));
      assert.ok(!html.includes('role="dialog"'));
      return;
    } else if (presentation.type === "shop_purchase") {
      assert.ok(html.includes('class="court-growth"'));
      assert.ok(!html.includes('role="dialog"'));
      const { buyer_id, square_id, district_id, shops } = presentation.data;
      const before = structuredClone(gameState);
      assert.equal(gameState.current_player_index, buyer_id);
      assert.equal(gameState.players[Number(buyer_id)].position, square_id);
      if (buyer_id !== 0) {
        assert.equal(presentation.requiresAcknowledgment, false);
        assert.ok(!html.includes('aria-label="Continue"'));
      }
      // Player 1 has no other shops in D or E before these transactions.
      before.board.squares[Number(square_id)].property_owner = 1;
      assert.ok(Array.isArray(shops));
      assert.equal(shops.at(-1).square_id, square_id);
      for (const stop of shops) {
        const shop = gameState.board.squares[stop.square_id];
        assert.equal(shop.property_owner, buyer_id);
        assert.equal(shop.property_district, district_id);
        assert.equal(stop.new_price, currentShopRent(gameState, shop));
        assert.equal(stop.old_price, currentShopRent(before, before.board.squares[stop.square_id]));
        assert.equal(stop.new_max_capital, remainingShopCapital(gameState, shop));
        assert.equal(stop.old_max_capital, remainingShopCapital(before, before.board.squares[stop.square_id]));
        if (shops.length > 1) assert.ok(stop.new_max_capital > stop.old_max_capital);
      }
    } else {
      assert.equal(html.match(/role="dialog"/g)?.length, 1);
    }
    if (presentation.type === "promotion_completed") {
      assert.ok(!html.includes("Total promotion salary"));
      const salary = renderToStaticMarkup(createElement(Promotion, {
        data: presentation.data, mine: true, id: presentation.playerId, salary: true,
      }));
      assert.match(salary, /Your salary.*Total promotion salary.*\+1,939.*Ready cash.*2,059/);
      assert.ok(!salary.includes("Level 4 to Level 5"));
    }
    for (const detail of eventDetails[presentation.requestId]) assert.ok(html.includes(detail), detail);
  });
}

test("the original board retains its dedicated events and a single fallback for unknown types", () => {
  const known = new Set(["venture_card_revealed", "promotion_completed", "rent_payment", "stock_price_changed"]);
  for (const presentation of reviewEvents) {
    const html = renderToStaticMarkup(createElement(LegacyPresentation, {
      presentation, state: showcase, assignedPlayerId: 0, onContinue: () => {},
    }));
    if (presentation.type === "suit_collected") {
      assert.ok(html.includes('class="suit-collection-effect'));
      assert.ok(html.includes(presentation.data.suit === "WILD" ? "collected Wild Suit" : "collected Heart"));
      assert.ok(!html.includes('role="dialog"'));
    } else {
      assert.equal(html.match(/role="dialog"/g)?.length, 1, presentation.type);
      assert.equal(html.includes("Game Event"), !known.has(presentation.type), presentation.type);
    }
  }
});
