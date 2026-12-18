import type { GameState, SquareInfo } from "../protocol";

export interface PurchaseVisit {
  id: string;
  purchased: number;
  step: number;
  revealMs: number;
  pulseMs: number;
  stops: readonly { square_id: number; old_price: number; new_price: number }[];
}

// The server already applied discounts to the quoted prices. Architecture
// uses the ordinary rent without discounts. Reconstruct the previous district
// count by isolating the purchase in a local copy of the board.
export function visitPrices(state: GameState, visit: PurchaseVisit, revealed: number,
  rent: (state: GameState, square: SquareInfo) => number) {
  const squares = state.board.squares.map(sq => sq.id === visit.purchased
    ? { ...sq, property_owner: -1 } : sq);
  const before = { ...state, board: { ...state.board, squares } };
  const prices = new Map<number, { rankRent: number; price: number }>();
  visit.stops.forEach((stop, index) => {
    const id = stop.square_id;
    const old = index > revealed;
    const board = old ? before : state;
    const square = board.board.squares[id];
    if (!square || square.type !== "SHOP") return;
    prices.set(id, { rankRent: rent(board, square), price: old ? stop.old_price : stop.new_price });
  });
  return prices;
}

// State arrives immediately before its presentation on a separate socket
// message. Coalesce that pair without delaying unrelated investments or moves.
export function transferredDistrict(prev: GameState, next: GameState) {
  const changes = next.board.squares.filter(sq => sq.type === "SHOP" &&
    sq.property_owner !== null && prev.board.squares[sq.id]?.property_owner !== sq.property_owner);
  return changes.length === 1 ? changes[0].property_district : null;
}

export function visitProgress(elapsed: number, duration: number) {
  const t = duration <= 0 ? 1 : Math.max(0, Math.min(1, elapsed / duration));
  return t * t * (3 - 2 * t);
}

// A skyscraper one row nearer the lens can cover its northern neighbour's till.
export function obscuresRent(target: {x:number; z:number}, other: {x:number; z:number}, model: string) {
  return target.x===other.x && target.z+4===other.z && /^s[5-7]$/.test(model);
}
