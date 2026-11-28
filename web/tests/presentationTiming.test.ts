import assert from "node:assert/strict";
import test from "node:test";
import { presentedState, purchasedShop, beatTiming, NATIVE_TRODAIN_STEP_MS, PACING } from "../src/presentationTiming.ts";
import { completePresentation, enqueuePresentation, resolvePresentation, type PresentationState } from "../src/presentationQueue.ts";
import type { GameState } from "../src/protocol.ts";

const before = {
  current_player_index: 0,
  players: [0, 1, 2].map((player_id) => ({ player_id, ready_cash: 1000, position: 0, suits: {}, owned_properties: [], owned_stock: {} })),
  board: { squares: [] }, stock: { stocks: [] },
} as unknown as GameState;
const after = { ...before, players: before.players.map((p, i) => ({ ...p, ready_cash: [918, 1094, 1003][i] })) };
const beat: PresentationState = { requestId: "rent", type: "rent_payment", playerId: 0,
  coordinated: true, requiresAcknowledgment: true, acknowledgmentPending: false, before, after,
  data: { rent_cash: { 0: 911, 1: 1089, 2: 1000 }, dividends: [{ player_id: 0, amount: 7 }] } };

test("rent shows original balances, then actual rent, then dividend endpoints", () => {
  const cash = (time: number) => presentedState(beat, time)!.players.map((p) => p.ready_cash);
  assert.deepEqual(cash(0), [1000, 1000, 1000]);
  assert.deepEqual(cash(1450), [911, 1089, 1000]);
  assert.deepEqual(cash(2350), [918, 1094, 1003]);
  assert.deepEqual(before.players.map((p) => p.ready_cash), [1000, 1000, 1000]);
});

test("native shop purchases expose ownership immediately while cash counts down to the server result", () => {
  const shop = { id: 12, property_owner: null };
  const purchaseBefore = {
    ...before,
    board: { ...before.board, squares: [shop] },
    players: before.players.map((player) => ({ ...player, owned_properties: [] })),
  } as GameState;
  const purchaseAfter = {
    ...purchaseBefore,
    board: { ...purchaseBefore.board, squares: [{ ...shop, property_owner: 0 }] },
    players: purchaseBefore.players.map((player) => player.player_id === 0
      ? { ...player, ready_cash: 700, owned_properties: [12] }
      : player),
  } as GameState;
  const purchase = {
    ...beat,
    requestId: "purchase",
    type: "state_changed",
    before: purchaseBefore,
    after: purchaseAfter,
    data: {},
  };
  const reveal = beatTiming(purchase, true).reveal;

  assert.equal(purchasedShop(purchase)?.id, 12);
  assert.equal(presentedState(purchase, 0, true)!.board.squares[0].property_owner, 0);
  assert.equal(presentedState(purchase, 0, true)!.players[0].ready_cash, 1000);
  assert.equal(presentedState(purchase, reveal / 2, true)!.players[0].ready_cash, 850);
  assert.equal(presentedState(purchase, reveal, true)!.players[0].ready_cash, 700);
  assert.equal(presentedState(purchase, 0, false)!.board.squares[0].property_owner, null);
});

test("network resolution cannot remove a still-rendering result", () => {
  const resolved = resolvePresentation([beat], "rent");
  assert.equal(resolved.length, 1);
  assert.equal(resolved[0].serverResolved, true);
  assert.deepEqual(completePresentation(resolved, "rent"), []);
  assert.deepEqual(resolvePresentation(completePresentation([beat], "rent"), "rent"), []);
});

test("coordinated card cannot discard the suit preceding it", () => {
  const suit = { ...beat, requestId: "suit", type: "suit_collected", requiresAcknowledgment: false };
  const card = { ...beat, requestId: "card", type: "venture_card_revealed" };
  assert.deepEqual(enqueuePresentation([suit], card).map((p) => p.requestId), ["suit", "card"]);
  assert.deepEqual(resolvePresentation([suit, card], "stale"), [suit, card]);
});

test("ordinary steps have no extra reading hold; arrival has a distinct settle", () => {
  const step = beatTiming({ ...beat, type: "piece_moved", data: { remaining: 2 } });
  const arrival = beatTiming({ ...beat, type: "piece_moved", data: { remaining: 0 } });
  assert.equal(step.auto, 0);
  assert.equal(step.exit, 0);
  assert(arrival.reveal > step.reveal);
  assert.deepEqual(step.motion, ["piece", "camera"]);
});

test("Castle Trodain steps reveal after eight source frames and preserve the final settle", () => {
  const movement = { ...beat, type: "piece_moved", data: { remaining: 2 } };
  const lastMovement = { ...beat, type: "piece_moved", data: { remaining: 0 } };
  assert.equal(beatTiming(movement, true).reveal, NATIVE_TRODAIN_STEP_MS);
  assert.equal(beatTiming(lastMovement, true).reveal, NATIVE_TRODAIN_STEP_MS + PACING.arrival);
  assert.equal(beatTiming(movement, false).reveal, PACING.step);
  assert.deepEqual(beatTiming(movement, true).motion, ["piece"]);
  assert.deepEqual(beatTiming(lastMovement, true).motion, ["piece", "camera"]);
  assert.deepEqual(beatTiming(movement, false).motion, ["piece", "camera"]);
});


test("older suit beats release immediately with no animation or extra hold", () => {
  const pickup = { ...beat, type: "suit_collected", requiresAcknowledgment: false };
  assert.equal(presentedState(pickup, 0), after);
  assert.deepEqual(beatTiming(pickup), { reveal: 0, human: 0, auto: 0, exit: 0, motion: [] });
});

test("Castle Trodain releases a movement roll on the source-frame cadence", () => {
  const move = { ...beat, type: "dice_rolled", data: { purpose: "movement" } };
  assert.equal(beatTiming(move, true).reveal, 52 * 1000 / 60);
  assert.deepEqual(beatTiming(move, true).motion, ["dice"]);
  assert.equal(beatTiming({ ...move, data: { purpose: "event" } }, true).reveal, beatTiming(move).reveal);
});
