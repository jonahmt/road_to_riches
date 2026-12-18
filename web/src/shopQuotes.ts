import type { GameState, SquareInfo } from "./protocol.ts";

const RENT_MULTIPLIERS: Record<string, number> = {
  "1:1": 1,
  "1:2": 1,
  "2:2": 2,
  "1:3": 1,
  "2:3": 1.5,
  "3:3": 3.75,
  "1:4": 1,
  "2:4": 1.25,
  "3:4": 2.5,
  "4:4": 5,
  "1:5": 1,
  "2:5": 1.25,
  "3:5": 2,
  "4:5": 3.25,
  "5:5": 6,
  "1:6": 1,
  "2:6": 1.25,
  "3:6": 2,
  "4:6": 2.75,
  "5:6": 4.25,
  "6:6": 6.75,
  "1:7": 1,
  "2:7": 1.25,
  "3:7": 1.75,
  "4:7": 2.75,
  "5:7": 3.75,
  "6:7": 5.25,
  "7:7": 7.5,
  "1:8": 1,
  "2:8": 1.25,
  "3:8": 1.75,
  "4:8": 2.5,
  "5:8": 3.5,
  "6:8": 4.5,
  "7:8": 6,
  "8:8": 8,
};
const MAX_CAP_MULTIPLIERS: Record<string, number> = {
  "1:1": 2,
  "1:2": 1.5,
  "2:2": 3,
  "1:3": 1.5,
  "2:3": 2.25,
  "3:3": 6,
  "1:4": 1.5,
  "2:4": 2,
  "3:4": 4,
  "4:4": 10,
  "1:5": 1.5,
  "2:5": 2,
  "3:5": 4,
  "4:5": 10,
  "5:5": 12,
  "1:6": 1.5,
  "2:6": 2,
  "3:6": 4,
  "4:6": 10,
  "5:6": 12,
  "6:6": 14,
  "1:7": 1.5,
  "2:7": 2,
  "3:7": 4,
  "4:7": 10,
  "5:7": 12,
  "6:7": 14,
  "7:7": 16,
  "1:8": 1.5,
  "2:8": 2,
  "3:8": 4,
  "4:8": 10,
  "5:8": 12,
  "6:8": 14,
  "7:8": 16,
  "8:8": 19,
};

function rentMultiplier(numOwned: number, numTotal: number): number {
  if (numOwned <= 0) {
    return 0;
  }
  return RENT_MULTIPLIERS[`${numOwned}:${numTotal}`] ?? 1;
}

function countDistrictShops(state: GameState, districtId: number): number {
  return state.board.squares.filter(
    (square) => square.type === "SHOP" && square.property_district === districtId,
  ).length;
}

function countOwnedDistrictShops(state: GameState, districtId: number, ownerId: number): number {
  return state.board.squares.filter(
    (square) =>
      square.type === "SHOP" &&
      square.property_district === districtId &&
      square.property_owner === ownerId,
  ).length;
}

export function currentShopRent(state: GameState, square: SquareInfo): number {
  if (square.property_owner === null) {
    return square.shop_base_rent ?? 0;
  }
  if (
    square.shop_base_rent === null ||
    square.shop_base_value === null ||
    square.shop_current_value === null ||
    square.property_district === null
  ) {
    return 0;
  }

  const numTotal = countDistrictShops(state, square.property_district);
  const numOwned = countOwnedDistrictShops(state, square.property_district, square.property_owner);
  const multiplier = rentMultiplier(numOwned, numTotal);
  return Math.floor(
    (multiplier * square.shop_base_rent * (2 * square.shop_current_value - square.shop_base_value)) /
      square.shop_base_value,
  );
}

export function remainingShopCapital(state: GameState, square: SquareInfo): number {
  if (
    square.property_owner === null ||
    square.shop_base_value === null ||
    square.shop_current_value === null ||
    square.property_district === null
  ) {
    return 0;
  }
  const numTotal = countDistrictShops(state, square.property_district);
  const numOwned = countOwnedDistrictShops(
    state,
    square.property_district,
    square.property_owner,
  );
  const multiplier = MAX_CAP_MULTIPLIERS[`${numOwned}:${numTotal}`] ?? 1;
  return Math.max(0, Math.floor(multiplier * square.shop_base_value - square.shop_current_value));
}
