import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import { fileURLToPath } from "node:url";
import { Children, createElement, isValidElement, type ReactElement, type ReactNode } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { build } from "vite";
import { getWasdResponseMap } from "../src/controls.ts";
import { liquidationShopChoices } from "../src/liquidationSelection.ts";
import type { GameState, InputRequest } from "../src/protocol.ts";
import {
  buyShopChoices, negotiationPlayerChoices, propertyChoicesForPlayer, sellShopChoices, tradePlayerChoices,
} from "../src/shopNegotiation.ts";

// Compile the actual widgets in memory. Resolve React to the same instance as the renderer.
const bundle = await build({
  root: fileURLToPath(new URL("../", import.meta.url)),
  configFile: false,
  logLevel: "error",
  build: {
    ssr: "./src/App.tsx",
    write: false,
    rolldownOptions: { output: { codeSplitting: false, paths: id => import.meta.resolve(id) } },
  },
});
assert.ok("output" in bundle && bundle.output[0].type === "chunk");
const widgets: typeof import("../src/App.tsx") = await import(
  "data:text/javascript;base64," + Buffer.from(bundle.output[0].code + "\n//# sourceURL=commerce.mjs").toString("base64")
);

const state: GameState = JSON.parse(readFileSync(new URL("../src/trodain/showcase.json", import.meta.url), "utf8"));
const shops = [{ square_id: 13, value: 160 }, { square_id: 22, value: 90 }];
const request = (type: InputRequest["type"], data: InputRequest["data"], player_id = 0): InputRequest =>
  ({ type, data, player_id });
const noop = () => {};
const selection = {
  selectedSquareId: null, confirmedSquareId: null, responsePending: false,
  onConfirmSquare: noop, onChangeSquare: noop, onSubmit: noop,
};

function prompt(request: InputRequest, responsePending = false) {
  return renderToStaticMarkup(createElement(widgets.PromptPanel, {
    request, state, connected: true, responsePending, onSubmit: noop,
  }));
}

// Replay one local state change per React render so the later steps use the actual
// buyer, price and gold controls without mocking hooks or running a DOM server.
type Control = ReactElement<{
  children?: ReactNode;
  disabled?: boolean;
  onClick?: () => void;
  onChange?: (event: { target: { value: string } }) => void;
  onSubmit?: (event: { preventDefault: () => void }) => void;
}>;
function find(node: ReactNode, tag: string, label?: string): Control | undefined {
  if (!isValidElement<Control["props"]>(node)) return;
  if (node.type === tag && (!label || renderToStaticMarkup(node).includes(label))) return node;
  for (const child of Children.toArray(node.props.children)) {
    const match = find(child, tag, label);
    if (match) return match;
  }
}

function replay(render: () => ReactElement, ...actions: (string | number)[]) {
  let tree: ReactElement;
  function Step() {
    tree = render();
    const action = actions.shift();
    if (action !== undefined) {
      if (typeof action === "number") {
        const input = find(tree, "input");
        assert.ok(input?.props.onChange && !input.props.disabled);
        input.props.onChange({ target: { value: String(action) } });
      } else {
        const button = find(tree, "button", action);
        assert.ok(button?.props.onClick && !button.props.disabled, action);
        button.props.onClick();
      }
    }
    return tree;
  }
  const html = renderToStaticMarkup(createElement(Step));
  assert.equal(actions.length, 0);
  return {
    html,
    submit() {
      const form = find(tree, "form");
      assert.ok(form?.props.onSubmit);
      form.props.onSubmit({ preventDefault: noop });
    },
  };
}

test("buying a property shows only eligible shops, the seller and the submitted price", () => {
  const props = {
    ...selection, request: request("CHOOSE_SHOP_BUY", { cash: 120 }), choices: buyShopChoices(state, 0),
  };
  const buy = (overrides: Partial<Parameters<typeof widgets.BuyShopOfferWidget>[0]> = {}) =>
    renderToStaticMarkup(createElement(widgets.BuyShopOfferWidget, { ...props, ...overrides }));
  assert.match(buy(), /Choose a Property/);
  assert.match(buy({ choices: [] }), /No opponent-owned/);
  assert.match(buy({ selectedSquareId: 16 }), /Owned by Player 1.*Shop #16.*Make an Offer/);
  assert.doesNotMatch(buy({ selectedSquareId: 13 }), /Make an Offer/);
  const replies: unknown[] = [];
  const offer = replay(() => widgets.BuyShopOfferWidget({
    ...props, confirmedSquareId: 16, onSubmit: value => replies.push(value),
  }), 110);
  assert.match(offer.html, /Make Your Offer.*Cash if accepted.*<dd>10<\/dd>.*Offer 110.*Change Property/);
  offer.submit();
  assert.deepEqual(replies, [[1, 16, 110]]);
});

test("selling a property steps through shop, buyer and asking price with cash preview", () => {
  const props = {
    ...selection, request: request("CHOOSE_SHOP_SELL", { shops }),
    choices: sellShopChoices(state, 0, shops), targets: negotiationPlayerChoices(state, 0),
  };
  const sell = (overrides = {}) =>
    renderToStaticMarkup(createElement(widgets.SellShopOfferWidget, { ...props, ...overrides }));
  assert.match(sell({ choices: [] }), /no properties available/);
  assert.match(sell({ selectedSquareId: 13 }), /1 of 3.*Shop #13.*Sell This Property/);
  assert.match(sell({ confirmedSquareId: 13 }), /2 of 3.*Choose a Buyer.*Player 1.*263 ready cash/);
  assert.match(sell({ confirmedSquareId: 13, targets: [] }), /No other non-bankrupt player/);
  const replies: unknown[] = [];
  const sale = () => widgets.SellShopOfferWidget({
    ...props, confirmedSquareId: 13, onSubmit: value => replies.push(value),
  });
  const price = replay(sale, "Player 1", 145);
  assert.match(price.html, /3 of 3.*Set Asking Price.*Buyer cash if accepted.*<dd>118<\/dd>.*Ask 145.*Change Buyer/);
  price.submit();
  assert.deepEqual(replies, [[1, 13, 145]]);
  assert.match(replay(sale, "Player 1", "Change Buyer").html, /Choose a Buyer/);
});

test("trade partner, offered shops, requested shops and terms enforce both selection limits", () => {
  const players = tradePlayerChoices(state, 0);
  const props = {
    ...selection, request: request("TRADE", { shops, cash: 120 }), players,
    proposerProperties: propertyChoicesForPlayer(state, 0), targetPlayer: players[0],
    offeredSquareIds: [13, 22], requestedSquareIds: [16],
    onChooseTarget: noop, onToggleSquare: noop, onPhaseChange: noop,
  };
  const trade = (phase: "target" | "offer" | "request" | "terms", overrides = {}) =>
    renderToStaticMarkup(createElement(widgets.TradeExchangeWidget, { ...props, phase, ...overrides }));
  assert.match(trade("target"), /1 of 4.*Choose a Player.*Player 1/);
  assert.match(trade("target", { players: [] }), /No other player/);
  assert.match(trade("offer", { offeredSquareIds: [] }), /2 of 4.*disabled="">Continue with 0/);
  assert.match(trade("offer", { selectedSquareId: 27 }), /2 of 2.*disabled="">Include Property.*Continue with 2/);
  assert.match(trade("request", { selectedSquareId: 16 }), /3 of 4.*Player 1.*Remove Property.*Continue with 1/);
  assert.match(trade("terms", { requestedSquareIds: [] }), /disabled="">Send Exchange/);
  assert.match(trade("terms", { responsePending: true }), /aria-busy="true".*Sending/);
  for (const [actions, gold] of [[[], 0], [["You Add Gold", 30], 30], [["You Request Gold", 15], -15]] as const) {
    const replies: unknown[] = [];
    const terms = replay(() => widgets.TradeExchangeWidget({
      ...props, phase: "terms", onSubmit: value => replies.push(value),
    }), ...actions);
    assert.match(terms.html, /4 of 4.*#13 \(160\), #22 \(90\).*#16 \(300\).*Send Exchange/);
    assert.ok(terms.html.includes(`<dd>${120 - gold}</dd>`));
    assert.ok(terms.html.includes(`<dd>${263 + gold}</dd>`));
    terms.submit();
    assert.deepEqual(replies, [{ target_player_id: 1, offer_shops: [13, 22], request_shops: [16], gold_offer: gold }]);
  }
});

test("review and counter show real shop values, both players and signed trade gold", () => {
  for (const type of ["buy", "sell"]) {
    const offer = { type, buyer_id: 1, seller_id: 0, square_id: 13, price: 147 };
    const recipient = type === "buy" ? 0 : 1;
    const review = prompt(request("ACCEPT_OFFER", { offer }, recipient));
    assert.match(review, /P1 buys from P0.*Shop #13.*160.*147.*Accept.*Counter.*Reject/);
    const counter = prompt(request("COUNTER_PRICE", { offer, original_price: 147 }, recipient));
    assert.match(counter, /Counter price.*min="1".*value="147".*Send 147/);
  }
  const offer = { type: "trade", proposer_id: 0, target_id: 1, offer_shops: [13], request_shops: [16], gold_offer: -17 };
  const review = prompt(request("ACCEPT_OFFER", { offer }, 1));
  assert.match(review, /#13 \(160\).*#16 \(300\).*P1 gives P0 17.*Accept.*Counter.*Reject/);
  const counter = prompt(request("COUNTER_PRICE", { offer, original_price: -17 }, 1));
  assert.match(counter, /Counter gold adjustment.*value="-17".*Send -17/);
  assert.doesNotMatch(counter, /min="1"/);
});

test("only the recipient can counter, including when using keyboard shortcuts", () => {
  for (const offer of [
    { type: "buy", buyer_id: 0, seller_id: 1, square_id: 16, price: 99 },
    { type: "sell", seller_id: 0, buyer_id: 1, square_id: 13, price: 125 },
    { type: "trade", proposer_id: 0, target_id: 1, offer_shops: [13], request_shops: [16], gold_offer: 0 },
  ]) {
    const initial = request("ACCEPT_OFFER", { offer }, 1);
    assert.equal(getWasdResponseMap(initial).s, "counter");
    assert.match(prompt(initial), />Counter<\/button>/);
    const final = request("ACCEPT_OFFER", { offer }, 0);
    assert.deepEqual(getWasdResponseMap(final), { d: "accept", a: "reject" });
    assert.doesNotMatch(prompt(final), />Counter<\/button>/);
    assert.match(prompt(final), /Accept or reject the counteroffer.*Accept.*Reject/);
  }
});

test("auction selection, minimum bid, affordability, invalid amounts, skip and pending state", () => {
  const choose = (selectedSquareId: number | null) => renderToStaticMarkup(createElement(widgets.SquareChoiceWidget, {
    ...selection, request: request("CHOOSE_SHOP_AUCTION", { shops }), selectedSquareId,
    eligibleSquareIds: new Set([13, 22]), onCancel: noop,
  }));
  assert.match(choose(null), /Choose a Shop.*Cancel/);
  assert.doesNotMatch(choose(16), /Choose This Shop/);
  assert.match(choose(13), /Shop #13.*Choose This Shop/);
  const auction = request("AUCTION_BID", { square_id: 16, min_bid: 41, cash: 120 });
  assert.match(prompt(auction), /Shop #16.*Minimum bid 41.*Cash 120.*min="41" max="120".*Bid 41.*Skip/);
  assert.match(prompt(auction, true), /disabled="">Bid 41.*disabled="">Skip/);
  const unaffordable = prompt(request("AUCTION_BID", { ...auction.data, cash: 40 }));
  assert.match(unaffordable, /Not enough cash.*Skip/);
  assert.doesNotMatch(unaffordable, /type="submit"/);
  const replies: unknown[] = [];
  for (const amount of [40, 41, 53.5, 120, 121]) {
    replay(() => widgets.AuctionBidWidget({
      minimum: 41, cash: 120, responsePending: false, onSubmit: value => replies.push(value),
    }), amount).submit();
  }
  assert.deepEqual(replies, [41, 120]);
});

test("liquidation covers the asset chooser, bank sale, stock sale and return paths", () => {
  const options = {
    cash_deficit: 15, shops: [{ square_id: 13, sell_value: 120 }],
    stock: { 0: { price_per_share: 15, quantity: 4 } },
  };
  const debt = request("LIQUIDATION", { options, cash: -15 });
  const choose = (hasStock: boolean, hasShops: boolean) => renderToStaticMarkup(createElement(
    widgets.LiquidationChoiceWidget, { request: debt, hasStock, hasShops, onChoose: noop },
  ));
  assert.match(choose(true, true), /Ready cash is -15.*Sell Stock.*Sell a Shop/);
  assert.match(choose(false, true), /disabled="">.*No stock available/);
  assert.match(choose(true, false), /disabled="">.*No shops available/);
  const bank = (selectedSquareId: number | null) => renderToStaticMarkup(createElement(widgets.LiquidationShopWidget, {
    request: debt, choices: liquidationShopChoices(options), selectedSquareId,
    responsePending: false, onConfirm: noop, onBack: noop,
  }));
  assert.match(bank(null), /Choose on the Board.*Back to Asset Choice/);
  assert.match(bank(13), /Square #13.*Sell for 120.*Back to Asset Choice.*Ready cash: -15/);
  const stock = renderToStaticMarkup(createElement(widgets.StockOverlay, {
    state, request: debt, responsePending: false, onSubmit: noop, onBack: noop,
  }));
  assert.match(stock, /Raise Cash.*15 still needed.*District A.*Sale proceeds.*is-covered.*Sell 1 share<.*Back to Asset Choice/);
});
