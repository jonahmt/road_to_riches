import assert from "node:assert/strict";
import test from "node:test";
import { resolveCharacterRosterDescriptor } from "../src/board3d/characterRosterDescriptor.ts";

test("a pack roster resolves arbitrary model and animation names through the normal seat lookup", () => {
  const roster = resolveCharacterRosterDescriptor(JSON.stringify([{ playerId: 0, character: {
    assetId: "hero-body",
    idleClip: "Breathe Slowly", diceThrowClip: "Toss_Custom_42", runClip: "Jog.From.Pack", scale: 0.75,
  } }]), []);
  const character = roster?.find((seat) => seat.playerId === 0)?.character;
  assert.equal(character?.assetId, "hero-body");
  assert.equal(character?.idleClip, "Breathe Slowly");
  assert.equal(character?.diceThrowClip, "Toss_Custom_42");
  assert.equal(character?.runClip, "Jog.From.Pack");
  assert.equal(character?.displayName, "Player 1");
  assert.equal(character?.modelKey, "hero-body");
});

test("a missing pack descriptor uses generic seats without reference identities", () => {
  const generic = [{ playerId: 0, character: { modelKey: "seat-0", displayName: "Player 1" } }];
  assert.deepEqual(resolveCharacterRosterDescriptor(undefined, generic), generic);
});
