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
        export { actionSteps, AiActions } from "./trodain/AiActions";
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
  typeof import("../src/trodain/CourtEvent.tsx") & typeof import("../src/trodain/AiActions.tsx") &
  typeof import("../src/trodain/reviewEvents.ts");
const { default: App, actionSteps, AiActions, CourtControls, currentShopRent, remainingShopCapital, Promotion, LegacyPresentation, reviewPrompts, reviewEvents, arrangeReviewPurchase }: Gallery = await import(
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
      // The proposer gives a 180G shop and 30G for the recipient's 90G
      // and 120G shops. Both balances must be exactly even.
      assert.match(html, /cc-pair.*Offered property.*>180<.*Requested property.*>210<.*Supplementary funds.*>-30</);
      assert.match(html, /Offered property.*>210<.*Requested property.*>180<.*Supplementary funds.*>\+30</);
      assert.equal(html.match(/Balance<\/dt><dd>0<\/dd>/g)?.length, 2);
      assert.match(html, /cc-funds.*Player 2.*Ready cash.*Net worth.*You.*Ready cash.*Net worth/);
      assert.ok(!/\bP0\b|Player 0/.test(html.slice(html.indexOf("panel action-panel")).split("</aside>")[0]));
    }
    if (prompt.type === "CANNON_TARGET") {
      assert.match(html,/Target who\?/);
      assert.equal(html.match(/class="cc-face"/g)?.length, 3);
    }
    if (prompt.type === "TRADE") {
      const partners = html.split('class="trade-player-options cc-partners"')[1].split("</section>")[0];
      assert.equal(partners.match(/<button[^>]+aria-label="Player /g)?.length, 3);
      // Player 1 holds 52 shares at 124G, one 300G shop, and 263G in cash.
      assert.match(partners, /Player 1, Stocks 6.448, Ready cash 263, Net worth 7.011, 1 property"/);
      assert.match(partners, /<span>6.448<\/span><span>263<\/span><span>7.011<\/span>/);
      assert.match(partners, /<span>Stocks<\/span><span>Cash<\/span><span>Total<\/span>/);
      assert.doesNotMatch(partners, /\b1 properties|Player 0/);
    }
    if (prompt.type === "AUCTION_BID") {
      assert.match(html, /cc-shop.*Starting price.*#16.*Shop value.*300G.*Shop price.*Max\. capital/);
      const bidders = html.split('class="cc-bidders"')[1].split("</section></div>")[0];
      assert.match(bidders, /You.*Player 2.*Player 3/);
      assert.doesNotMatch(bidders, /Player 1/);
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

test("a single-shop offer shows the lot, price ratio and two purses instead of a trade pair", async () => {
  const offer = { type: "buy", buyer_id: 1, seller_id: 0, square_id: 13, price: 240 };
  const html = await review({pendingRequest: {type:"ACCEPT_OFFER", player_id:0, data:{offer}}});
  assert.match(html,/Sell this shop at this price\?.*cc-shop.*Purchase price.*240.*#13.*160G.*× 1\.5/);
  assert.match(html,/cc-funds.*Player 1.*Ready cash.*You.*Ready cash.*Accept.*Counter.*Reject/);
  assert.doesNotMatch(html,/cc-pair|cc-bidders/);
});

test("the final property and trade responses keep two choices with the quoted terms visible", async () => {
  for (const offer of [
    {type:"buy", buyer_id:0, seller_id:1, square_id:16, price:680},
    {type:"sell", buyer_id:1, seller_id:0, square_id:22, price:280},
    {type:"trade", proposer_id:0, target_id:2, offer_shops:[22,27], request_shops:[21], gold_offer:-30},
  ]) {
    const html = await review({pendingRequest:{type:"ACCEPT_OFFER",player_id:0,data:{offer}}});
    assert.match(html, offer.type==="trade" ? /cc-pair.*Balance/ : /cc-shop.*Purchase price/);
    const actions=html.split('class="offer-response-actions"')[1].split("</div>")[0];
    assert.match(actions,/Accept.*Reject/);
    assert.doesNotMatch(actions,/Counter/);
  }
});

test("the no-funds investment notice and its only action have separate windows", async () => {
  const request = reviewPrompts.find(prompt => prompt.type==="INVEST")!;
  const html = await review({pendingRequest:{...request, data:{...request.data,cash:0,spendable_cash:0}}});
  assert.match(html, /iv-question">No investment available<\/h2><div class="th-panel th-choice"><button[^>]*>Skip<\/button><\/div>/);
  assert.doesNotMatch(html, /class="iv-counter"/);
});

test("a bank auction hides the liquidating seller even after the shop becomes unowned", async () => {
  const gameState = structuredClone(showcase);
  gameState.current_player_index = 1;
  gameState.board.squares[16].property_owner = null;
  gameState.players[3].bankrupt = true;
  const html = await review({gameState, pendingRequest: {type:"AUCTION_BID", player_id:0,
    data:{square_id:16, min_bid:15, cash:120}}});
  const bidders = html.split('class="cc-bidders"')[1].split("</section></div>")[0];
  assert.match(bidders, /You.*Player 2/);
  assert.doesNotMatch(bidders, /Player [13]/);
});

test("submitted financial prompts stay closed between settlement receipts", async () => {
  for (const pendingRequest of reviewPrompts.filter(p =>
    ["BUY_STOCK", "SELL_STOCK", "LIQUIDATION", "INVEST"].includes(p.type))) {
    const html = await review({pendingRequest, responsePending:true});
    assert.doesNotMatch(html, /class="court-exchange"|th-stock-ask|Choose an asset to sell|Would you like to invest/);
  }
});

test("crossing the bank clears the step counter until movement resumes", async () => {
  // The wire retains the last step count while the bank asks for an order.
  const dice = { purpose: "movement", animationId: 0, value: 5, remaining: 3 } as const;
  const bank = reviewPrompts.find(p => p.type === "BUY_STOCK")!;
  const path = reviewPrompts.find(p => p.type === "CHOOSE_PATH")!;
  const ask = await review({ dice, pendingRequest: bank });
  assert.match(ask, /Buy stocks\?/);
  assert.doesNotMatch(ask, /td-counter/);
  assert.doesNotMatch(await review({ dice, pendingRequest: bank, responsePending: true }), /td-counter/);
  for (const type of ["promotion_completed", "stock_trade", "stock_price_changed"]) {
    const event = reviewEvents.find(e => e.type === type)!;
    assert.doesNotMatch(await review({ dice, presentations: [event] }), /td-counter/);
  }
  const suit = reviewEvents.find(e => e.type === "suit_collected")!;
  for (const presentations of [[], [suit]]) {
    const resumed = await review({ dice, pendingRequest: path, presentations });
    assert.match(resumed, /td-counter.*aria-label="3 steps left"/);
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

test("AI commerce uses inert human menus and ends on the accepted server choice", () => {
  const responses: Record<string, unknown> = {
    CHOOSE_SHOP_BUY: [2, 21, 271], CHOOSE_SHOP_SELL: [1, 27, 194],
    TRADE: {target_player_id: 2, offer_shops: [22,27], request_shops: [21], gold_offer: -42},
    ACCEPT_OFFER: "reject", COUNTER_PRICE: -13, CHOOSE_SHOP_AUCTION: 22,
    AUCTION_BID: 84, LIQUIDATION: ["shop", 27, 0], SCRIPT_DECISION: 3, CANNON_TARGET: 2,
    VACANT_PLOT_TYPE: "VP_TAX_OFFICE", RENOVATE: null, CHOOSE_ANY_SQUARE: 18,
  };
  const prompts = reviewPrompts.filter(prompt => screens[prompt.type] !== "hud");
  assert.deepEqual(prompts.map(p => p.type).sort(), Object.keys(responses).sort());
  for (const request of prompts) {
    const response = responses[request.type];
    const state = structuredClone(showcase);
    const html = renderToStaticMarkup(createElement(AiActions, {
      state, request, response, onDone: () => assert.fail("rendering should not advance playback"),
    }));
    assert.match(html, /data-playback="[^"]+" inert=""/);
    const steps = actionSteps(state, request, response);
    const views = steps.map(step => {
      const view = renderToStaticMarkup(createElement(CourtControls.Provider, {
        value: { state, playerId: 0, requestType: request.type, picker: !!step.selection,
          playback: { amount: step.amount, partner: step.partner } },
      }, step.content));
      assert.match(view, /class="panel action-panel/);
      assert.doesNotMatch(view, /NaN|undefined|Infinity|autoFocus|WASD move|Open Tools/);
      if (step.selection) assert.ok(step.selection.eligibleSquareIds.has(step.selection.selectedSquareId));
      return view;
    });
    const last = steps.at(-1)!;
    assert.ok(last.focus, request.type);
    if (request.type === "TRADE") {
      assert.ok(views.some(view => view.includes("cc-partners")));
      assert.deepEqual(steps.filter(s => s.focus === "[data-menu-first]").map(s => [...s.selection!.chosenSquareIds!]), [[22,27],[21]]);
      assert.match(views.at(-1)!, /cc-pair.*value="42"/);
    }
    if (request.type === "CHOOSE_SHOP_SELL") assert.match(views.at(-1)!, /cc-shop.*value="194"/);
    if (request.type === "CHOOSE_SHOP_BUY") assert.match(views.at(-1)!, /cc-shop.*value="271"/);
    if (request.type === "AUCTION_BID") {
      assert.match(views.at(-1)!, /Bid 84/);
      assert.equal(actionSteps(state, request, null).at(-1)?.focus, "[data-menu-back]");
    }
    if (request.type === "COUNTER_PRICE") assert.match(views.at(-1)!, /Send -13/);
    if (request.type === "LIQUIDATION") {
      assert.match(views[0], /Sell stocks/);
      assert.equal(last.selection?.selectedSquareId, 27);
      assert.match(views.at(-1)!, /Bank sale value/);
      assert.equal(actionSteps(state, request, ["stock", 2, 4]).length, 1);
    }
    if (request.type === "CHOOSE_ANY_SQUARE") {
      assert.equal(steps[0].selection?.selectedSquareId, state.players[0].position);
      assert.equal(last.selection?.selectedSquareId, 18);
    }
    if (request.type === "ACCEPT_OFFER") assert.equal(last.focus, ".offer-response-actions > button:nth-of-type(3)");
    if (request.type === "SCRIPT_DECISION") assert.equal(last.focus, ".script-decision-options > button:nth-of-type(4)");
    assert.deepEqual(state, showcase);
  }
});
