import { type SquareInfo, type SquareStatus } from "./protocol.ts";

const CLOSED_STATUS = "closed";

// Both the 3D board and the exchange show the same rent-based shop level.
export const rankOf = (rent: number) => 1 + [50, 100, 300, 1000, 3000, 5000].filter(n => rent >= n).length;

export function closedShopTurns(statuses: readonly SquareStatus[]): number | null {
  let remainingTurns: number | null = null;
  for (const status of statuses) {
    if (status.type !== CLOSED_STATUS) {
      continue;
    }
    const duration = Number.isFinite(status.remaining_turns)
      ? Math.max(0, Math.trunc(status.remaining_turns))
      : 0;
    remainingTurns = Math.max(remainingTurns ?? 0, duration);
  }
  return remainingTurns;
}

export function adjustedRent(sq:SquareInfo, rent:number) {
  let multiplier=1;
  for(const {type,modifier} of sq.statuses) {
    if(type==="discount")multiplier-=modifier/100;
    if(type==="price_hike")multiplier+=modifier/100;
  }
  return Math.trunc(rent*multiplier);
}
