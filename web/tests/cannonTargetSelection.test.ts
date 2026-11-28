import assert from "node:assert/strict";
import test from "node:test";
import { cannonTargetOptions } from "../src/cannonTargetSelection.ts";

test("cannon targets preserve distinct player ids sharing one square", () => {
  const options = cannonTargetOptions([
    { player_id: 1, position: 12 },
    { player_id: 3, position: 12 },
  ]);
  assert.deepEqual(options.map(option => option.playerId), [1, 3]);
  assert.deepEqual(options.map(option => option.label), ["Player 2 · Square #12", "Player 4 · Square #12"]);
});
