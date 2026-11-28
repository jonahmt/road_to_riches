import trodain from "../../boards/conversion_tests/trodain/trodain.json" with { type: "json" };
import type { BoardState } from "./protocol";

export const TRODAIN_PLAYER_PALETTES = [2, 1, 8, 3];
export const TRODAIN_PLAYER_COLORS = ["#1685ff", "#ef303b", "#ed79af", "#ffd52b"];

export function isCastleTrodain(board: BoardState) {
  if (board.squares.length !== trodain.squares.length) return false;
  const squares = new Map(board.squares.map(square => [square.id, square]));
  return trodain.squares.every(ref => {
    const square = squares.get(ref.id);
    if (!square || square.position[0] !== ref.position[0] || square.position[1] !== ref.position[1]) return false;
    if (square.type === ref.type) return (square.suit ?? null) === (ref.suit ?? null);
    // A replaced square can keep the reference board's art and presentation geometry.
    return square.custom_vars?.presentation_base_type === ref.type;
  });
}

/** The US game's six rent thresholds select seven building and inspector ranks. */
export function fortuneStreetShopRank(rent: number) {
  return 1 + [50, 100, 300, 1000, 3000, 5000].filter(limit => rent >= limit).length;
}
