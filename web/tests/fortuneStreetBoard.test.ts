import assert from "node:assert/strict";
import test from "node:test";
import trodain from "../../boards/conversion_tests/trodain/trodain.json" with { type: "json" };
import { isCastleTrodain } from "../src/fortuneStreetBoard.ts";
import type { BoardState } from "../src/protocol.ts";

test("Trodain presentation accepts declared replacements while requiring the original layout", () => {
  const board = structuredClone(trodain) as unknown as BoardState;
  assert.equal(isCastleTrodain(board), true);

  const square = board.squares.find((candidate) => candidate.id === 23)!;
  const baseType = square.type;
  square.type = "CLOSING_BELL";
  assert.equal(isCastleTrodain(board), false);

  square.custom_vars = { ...square.custom_vars, presentation_base_type: baseType };
  assert.equal(isCastleTrodain(board), true);

  square.position[0] += 4;
  assert.equal(isCastleTrodain(board), false);
});

test("Trodain presentation still validates unmodified suit tiles", () => {
  const board = structuredClone(trodain) as unknown as BoardState;
  const square = board.squares.find((candidate) => candidate.suit === "HEART")!;
  square.suit = "DIAMOND";
  assert.equal(isCastleTrodain(board), false);
});
