import assert from "node:assert/strict";
import test from "node:test";
import {
  districtShopAwaitingReprice, districtShopCameraTarget, districtShopExpansion,
} from "../src/districtShopExpansion.ts";
import { beatTiming, presentedState } from "../src/presentationTiming.ts";
import {
  completePresentation, enqueuePresentation, resolvePresentation, type PresentationState,
} from "../src/presentationQueue.ts";
import type { GameState } from "../src/protocol.ts";

const data = {
  district_id: 3, acquired_square_id: 7, owned_count: 3, total_shops: 4,
  shops: [
    { square_id: 5, old_rent: 20, new_rent: 42, new_max_capital: 300, old_owned_count: 2 },
    { square_id: 7, old_rent: 5, new_rent: 11, new_max_capital: 120, old_owned_count: 1 },
    { square_id: 8, old_rent: 16, new_rent: 33, new_max_capital: 210, old_owned_count: 2 },
  ],
};
const beat: PresentationState = {
  type: "district_shop_expanded", playerId: 0, requestId: "shop-1", coordinated: true,
  data: { ...data, stage: "shop", shop_index: 1 }, phase: "enter",
  acknowledgmentPending: false, requiresAcknowledgment: true,
};

test("each camera stop preserves the given board order, including an acquired shop in the middle", () => {
  assert.equal(districtShopExpansion(beat)?.districtName, "District D");
  assert.equal(districtShopCameraTarget(beat), 7);
  assert.deepEqual(districtShopAwaitingReprice(beat).map(shop => [shop.squareId, shop.oldRent]), [[7, 5], [8, 16]]);
  assert.deepEqual(districtShopAwaitingReprice({ ...beat, phase: "readable" }).map(shop => shop.squareId), [8]);
  assert.equal(districtShopExpansion(beat)?.shops[1].newMaxCapital, 120);
});

test("the purchase receipt and overview retain all old prices, and the return releases them", () => {
  const receipt = { ...beat, type: "state_changed", data: { district_shop_expansion: data } };
  const overview = { ...beat, data: { ...data, stage: "overview", shop_index: -1 } };
  const returning = { ...beat, data: { ...data, stage: "return", shop_index: -1 } };
  assert.deepEqual(districtShopAwaitingReprice(receipt), districtShopAwaitingReprice(overview));
  assert.equal(districtShopAwaitingReprice(overview).length, 3);
  assert.deepEqual(districtShopAwaitingReprice(returning), []);
  assert.deepEqual(beatTiming(beat).motion, ["district-shop-camera"]);
  assert.deepEqual(beatTiming(overview).motion, ["district-shop-camera"]);
  assert.deepEqual(beatTiming(returning).motion, ["district-shop-camera"]);
  const after = {} as GameState;
  assert.equal(presentedState({ ...beat, before: {} as GameState, after }, 0), after);
});

test("complete stages hold camera and sign context across packets while a late observer finishes", () => {
  const next = { ...beat, requestId: "shop-2", data: { ...data, stage: "shop", shop_index: 2 } };
  const localFirst = resolvePresentation(completePresentation([beat], beat.requestId), beat.requestId);
  const serverFirst = completePresentation(resolvePresentation([beat], beat.requestId), beat.requestId);
  assert.deepEqual(localFirst, serverFirst);
  assert.equal(localFirst[0].localComplete, true);
  assert.equal(localFirst[0].serverResolved, true);
  assert.deepEqual(enqueuePresentation(localFirst, next), [next]);

  const pendingObserver = enqueuePresentation(resolvePresentation([beat], beat.requestId), next);
  assert.deepEqual(pendingObserver.map(item => item.requestId), [beat.requestId, next.requestId]);
  assert.deepEqual(completePresentation(pendingObserver, beat.requestId), [next]);

  const receipt = { ...beat, type: "state_changed", requestId: "receipt", data: { district_shop_expansion: data } };
  const retainedReceipt = resolvePresentation(completePresentation([receipt], receipt.requestId), receipt.requestId);
  assert.equal(districtShopAwaitingReprice(retainedReceipt[0]).length, 3);
  assert.deepEqual(enqueuePresentation(retainedReceipt, beat), [beat]);

  const returning = { ...beat, data: { ...data, stage: "return" }, requiresAcknowledgment: false };
  assert.deepEqual(resolvePresentation(completePresentation([returning], returning.requestId), returning.requestId), []);
});
