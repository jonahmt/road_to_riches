import type { PresentationState } from "../presentationQueue";
import type { GameState } from "../protocol";

export function arrangeReviewPurchase(state: GameState, presentation: PresentationState) {
  if (presentation.type !== "shop_purchase") return;
  state.current_player_index = presentation.playerId;
  state.players[presentation.playerId].position = Number(presentation.data.square_id);
  if (presentation.requestId === "shop_purchase-district") {
    // Cap the three earlier investments at their three-shop limits. The
    // purchased shop starts at base value so every stop shows room to invest.
    for (const id of [4, 5, 7, 8]) {
      const shop = state.board.squares[id];
      shop.shop_current_value = shop.shop_base_value! * (id === 7 ? 1 : 4);
    }
  }
}

// Independent gallery snapshots, using the square IDs and holdings in showcase.json.
function event(type: string, data: PresentationState["data"], variant?: string): PresentationState {
  return {
    requestId: variant ? `${type}-${variant}` : type,
    type,
    playerId: 0,
    data: { player_id: 0, ...data },
    requiresAcknowledgment: type !== "suit_collected",
    acknowledgmentPending: false,
  };
}

function market(oldPrice: number, cause: string) {
  const delta = 124 - oldPrice;
  return event("stock_price_changed", {
    district_id: 3,
    old_price: oldPrice,
    new_price: 124,
    delta,
    cause_event: cause,
    holdings: [93, 52, 42, 62].map((quantity, player_id) => ({
      player_id, quantity, value_change: quantity * delta,
    })),
  }, delta > 0 ? "rise" : "fall");
}

const arcade = { square_id: 3, level: 4, pair_prize: 80, triple_prize: 400 };

export const reviewEvents: PresentationState[] = [
  event("venture_card_revealed", {
    card_id: 4,
    name: "Lucky Roll",
    description: "Roll the dice and receive 40x that in gold!",
  }),
  event("promotion_completed", {
    previous_level: 4, next_level: 5,
    base_bonus: 300, level_bonus: 400, shop_bonus: 1239, comeback_bonus: 0,
    total_bonus: 1939, ready_cash_after: 2059,
  }),
  event("shop_purchase", {
    buyer_id: 0, square_id: 7, district_id: 3,
    owned_count: 4, district_total: 4, intro_ms: 1650, stop_ms: 2550,
    shops: [
      { square_id: 4, old_price: 840, new_price: 1680, old_max_capital: 0, new_max_capital: 1680 },
      { square_id: 5, old_price: 1960, new_price: 3920, old_max_capital: 0, new_max_capital: 3420 },
      { square_id: 8, old_price: 1137, new_price: 2275, old_max_capital: 0, new_max_capital: 2040 },
      { square_id: 7, old_price: 21, new_price: 105, old_max_capital: 70, new_max_capital: 1260 },
    ],
  }, "district"),
  event("shop_purchase", {
    buyer_id: 0, square_id: 13, district_id: 4,
    owned_count: 1, district_total: 4, intro_ms: 0, stop_ms: 850,
    shops: [{ square_id: 13, old_price: 25, new_price: 25, old_max_capital: 80, new_max_capital: 80 }],
  }, "single"),
  {
    ...event("shop_purchase", {
      player_id: 3, buyer_id: 3, square_id: 14, district_id: 4,
      owned_count: 2, district_total: 4, intro_ms: 1650, stop_ms: 2550,
      shops: [
        { square_id: 11, old_price: 52, new_price: 65, old_max_capital: 150, new_max_capital: 300 },
        { square_id: 14, old_price: 82, new_price: 102, old_max_capital: 210, new_max_capital: 420 },
      ],
    }, "ai"),
    playerId: 3,
    requiresAcknowledgment: false,
  },
  event("rent_payment", {
    payer_id: 0, owner_id: 3, square_id: 11, district_id: 4, rent_amount: 65,
    dividends: [], commissions: [],
  }, "shop"),
  event("rent_payment", {
    payer_id: 0, owner_id: 2, square_id: 25, district_id: 2, rent_amount: 630,
    dividends: [{ player_id: 2, amount: 126 }],
    commissions: [{ player_id: 1, amount: 126, percent: 20 }],
  }, "payouts"),
  market(119, "InvestInShopEvent"),
  market(133, "StockFluctuationEvent"),
  event("stock_trade", { side: "sell", district_id: 3, unit_price: 124, quantity: 10,
    total: 1240, shares_after: 83, cash_after: 1360 }, "sell"),
  event("stock_trade", { side: "buy", district_id: 3, unit_price: 124, quantity: 5,
    total: 620, shares_after: 98, cash_after: 580 }, "buy"),
  event("shop_investment", { square_id: 22, amount: 40, old_value: 90, new_value: 130,
    old_price: 9, new_price: 17, old_max_capital: 45, new_max_capital: 5, intro_ms: 2000, stop_ms: 2000 }),
  event("suit_collected", { suit: "HEART", square_id: 26 }, "heart"),
  event("suit_collected", { suit: "WILD", square_id: 9 }, "wild"),
  event("arcade_intro", arcade),
  event("arcade_result", { ...arcade, reels: ["HEART", "CLUB", "HEART"], amount: arcade.pair_prize }, "pair"),
  event("arcade_result", { ...arcade, reels: ["SPADE", "SPADE", "SPADE"], amount: arcade.triple_prize }, "triple"),
  event("arcade_result", { ...arcade, reels: ["CLUB", "DIAMOND", "HEART"], amount: 0 }, "miss"),
  event("festival_begins", {}),
];
