import { stockPrice, type GameState, type SquareInfo } from "../protocol.ts";
import { currentShopRent, remainingShopCapital } from "../shopQuotes.ts";
import { adjustedRent, closedShopTurns } from "../shopStatusPresentation.ts";

// Python's round on the district average breaks exact halves toward even.
function roundedValue(average: number) {
  const value = average * 0.04;
  const floor = Math.floor(value);
  return value - floor === 0.5 && floor % 2 === 0 ? floor : Math.round(value);
}

export function investmentPreview(state: GameState, square: SquareInfo, amount: number) {
  const district = square.property_district;
  const value = square.shop_current_value ?? 0;
  const capital = remainingShopCapital(state, square);
  const spend = Number.isInteger(amount) && amount >= 0 && amount <= capital ? amount : 0;
  const nextValue = value + spend;
  const quote = (shop: SquareInfo) => closedShopTurns(shop.statuses) === null
    ? adjustedRent(shop, currentShopRent(state, shop)) : 0;
  const stock = state.stock.stocks.find(s => s.district_id === district);
  const price = stock ? stockPrice(stock) : 0;
  const shops = state.board.squares.filter(s => s.property_district === district && s.shop_current_value != null);
  const total = shops.reduce((sum, s) => sum + (s.shop_current_value ?? 0), 0);
  // A separate end-of-turn fluctuation may still be pending after the investment.
  const nextPrice = stock && shops.length && spend
    ? roundedValue((total + spend) / shops.length) + stock.fluctuation_component : price;
  return {
    value, nextValue, rent: quote(square), nextRent: quote({ ...square, shop_current_value: nextValue }),
    capital, nextCapital: capital - spend, price, nextPrice,
  };
}
