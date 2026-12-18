import { stockPrice, type InputRequest } from "../protocol";
import showcase from "./showcase.json";

const { players, board, venture_grid } = showcase;
const player = players[0];
// Leave enough ready cash for every purchase in these independent examples.
// The original showcase has only 120G and normally relies on selling stock.
export const reviewCash = 1200;
const cash = reviewCash;
const unowned = board.squares[10];
const buyout = board.squares[21];
const squares = board.squares.map(({ id: square_id, type, position }) => ({ square_id, type, position }));
const current = board.squares[player.position];
const move = {
  can_undo: true,
  current_position: current.position,
  undo_position: board.squares[player.from_square!].position,
};
const shops = player.owned_properties.map(square_id => ({
  square_id, value: board.squares[square_id].shop_current_value!,
}));
const stocks = showcase.stock.stocks.map(stock => ({
  district_id: stock.district_id, price: stockPrice(stock),
}));
const holdings = Object.entries(player.owned_stock).map(([id, quantity]) => ({
  id, quantity, price: stocks[Number(id)].price,
}));
const trade = {
  type: "trade", proposer_id: 2, target_id: 0, offer_shops: [21], request_shops: [22, 27], gold_offer: 30,
};

// Each screen is independent. The extra board types use the empty and owned shop
// locations as stand-ins because Trodain has no vacant plots or cannons.
const fixtures = {
  PRE_ROLL: { cash, level: player.level, has_stock: true, has_shops: true },
  CHOOSE_PATH: {
    ...move, remaining: 3,
    choices: current.waypoints.find(w => w.from_id === player.from_square)!.to_ids.map(id => squares[id]),
  },
  CONFIRM_STOP: { ...move, square_id: current.id, square_type: current.type },
  BUY_SHOP: { square_id: unowned.id, district: unowned.property_district, cost: unowned.shop_base_value, cash },
  FORCED_BUYOUT: { square_id: buyout.id, cost: 5 * buyout.shop_current_value! },
  INVEST: {
    cash, spendable_cash: cash + holdings.reduce((sum, h) => sum + h.quantity * h.price, 0),
    investable: [
      { square_id: 22, current_value: 90, max_capital: 45, district: 1 },
      { square_id: 27, current_value: 120, max_capital: 60, district: 2 },
      { square_id: 8, current_value: 2327, max_capital: 1073, district: 3 },
      { square_id: 13, current_value: 160, max_capital: 80, district: 4 },
      { square_id: 7, current_value: 1202, max_capital: 198, district: 3 },
    ],
  },
  BUY_STOCK: { stocks, cash },
  SELL_STOCK: { holdings: Object.fromEntries(holdings.map(({ id, quantity, price }) => [id, { quantity, price }])), cash },
  CHOOSE_VENTURE_CELL: { cells: venture_grid.cells },
  CHOOSE_SHOP_BUY: { cash },
  CHOOSE_SHOP_SELL: { shops },
  TRADE: { shops, cash },
  ACCEPT_OFFER: { offer: trade },
  COUNTER_PRICE: { offer: trade, original_price: trade.gold_offer },
  CHOOSE_SHOP_AUCTION: { shops },
  // Player zero is the first bidder when another player auctions a property.
  AUCTION_BID: { square_id: 16, min_bid: 1, cash },
  LIQUIDATION: {
    cash: -175,
    options: {
      cash_deficit: 175,
      shops: shops.map(({ square_id, value }) => ({
        square_id, sell_value: Math.floor(value * .75), district: board.squares[square_id].property_district,
      })),
      stock: Object.fromEntries(holdings.map(({ id, quantity, price }) => [
        id, { quantity, price_per_share: price, total_value: price * quantity },
      ])),
    },
  },
  CANNON_TARGET: { targets: players.slice(1).map(({ player_id, position }) => ({ player_id, position })) },
  VACANT_PLOT_TYPE: { square_id: 10, options: ["VP_CHECKPOINT", "VP_TAX_OFFICE"] },
  RENOVATE: { square_id: 13, options: ["VP_TAX_OFFICE"] },
  SCRIPT_DECISION: { prompt: "Choose a district.", options: Object.fromEntries(
    stocks.map(({ district_id }) => ["District " + String.fromCharCode(65 + district_id), district_id]),
  ) },
  CHOOSE_ANY_SQUARE: { prompt: "Choose a square to warp to.", squares },
} satisfies Record<InputRequest["type"], InputRequest["data"]>;

export const reviewPrompts: InputRequest[] = (Object.keys(fixtures) as InputRequest["type"][]).map(type => ({
  type, player_id: player.player_id, data: fixtures[type],
}));
