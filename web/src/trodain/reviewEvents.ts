import type { PresentationState } from "../presentationQueue";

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
    shops: [
      { square_id: 7, old_price: 339, new_price: 1698 },
      { square_id: 4, old_price: 2280, new_price: 4560 },
      { square_id: 5, old_price: 5320, new_price: 10640 },
      { square_id: 8, old_price: 2061, new_price: 4123 },
    ],
  }, "district"),
  event("shop_purchase", {
    buyer_id: 0, square_id: 13, district_id: 4,
    shops: [{ square_id: 13, old_price: 25, new_price: 25 }],
  }, "single"),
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
  market(127, "SellStockEvent"),
  event("suit_collected", { suit: "HEART", square_id: 26 }, "heart"),
  event("suit_collected", { suit: "WILD", square_id: 9 }, "wild"),
  event("arcade_intro", arcade),
  event("arcade_result", { ...arcade, reels: ["HEART", "CLUB", "HEART"], amount: arcade.pair_prize }, "pair"),
  event("arcade_result", { ...arcade, reels: ["SPADE", "SPADE", "SPADE"], amount: arcade.triple_prize }, "triple"),
  event("arcade_result", { ...arcade, reels: ["CLUB", "DIAMOND", "HEART"], amount: 0 }, "miss"),
  event("festival_begins", {}),
];
