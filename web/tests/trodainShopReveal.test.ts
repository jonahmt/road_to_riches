import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import type { GameState, SquareInfo } from "../src/protocol.ts";
import { districtFrame, GAME_FOV, heightAt, SHOTS } from "../src/trodain/camera.ts";
import { obscuresRent, transferredDistrict, visitPrices, visitProgress, type PurchaseVisit } from "../src/trodain/shopReveal.ts";

const state:GameState = JSON.parse(readFileSync(new URL("../src/trodain/showcase.json", import.meta.url),"utf8"));
const visit:PurchaseVisit = {
  id: "district", step: 0, purchased: 7, revealMs: 500, pulseMs: 850,
  stops: [
    {square_id:4,old_price:2280,new_price:4560},
    {square_id:5,old_price:5320,new_price:10640},
    {square_id:8,old_price:2061,new_price:4123},
    {square_id:7,old_price:339,new_price:1698},
  ],
};

test("market framing fits every district's tile corners in landscape and portrait", () => {
  assert.equal(districtFrame([]), null);
  const angle=SHOTS.market.elevation*Math.PI/180;
  for(const stock of state.stock.stocks){
    const shops=state.board.squares.filter(s=>s.type==="SHOP"&&s.property_district===stock.district_id);
    const shot=districtFrame(shops)!;
    for(const aspect of [16/9,4/3,1,9/16]){
      const span=shot.span(aspect), distance=span/heightAt(1,GAME_FOV);
      for(const sq of shops)for(const dx of [-2,2])for(const dz of [-2,2]){
        const x=sq.position[0]-16-shot.x+dx, z=sq.position[1]-16-shot.z+dz;
        const projectedHeight=heightAt(distance-z*Math.cos(angle),GAME_FOV);
        const y=z*Math.sin(angle)+Math.max(SHOTS.market.lift,span*.087);
        assert.ok(Math.abs(y/projectedHeight)<.49);
        assert.ok(Math.abs(x/projectedHeight/aspect)<.49);
      }
    }
  }
});

test("each reveal updates just the visited shop, leaving the live state untouched", () => {
  const original=structuredClone(state);
  const count=(board:GameState, sq:SquareInfo) => board.board.squares.filter(s =>
    s.property_district===sq.property_district && s.property_owner===sq.property_owner).length;
  for (let shown=-1; shown<4; shown++) {
    const prices=visitPrices(state, visit, shown, count);
    for (const [i,stop] of visit.stops.entries()) {
      const row=prices.get(stop.square_id)!;
      assert.equal(row.price, i<=shown ? stop.new_price : stop.old_price);
      assert.equal(row.rankRent, i<=shown ? 4 : stop.square_id===7 ? 1 : 3);
    }
    const resynced=visitPrices(structuredClone(state), visit, shown, count);
    assert.deepEqual(resynced,prices);
  }
  assert.deepEqual(state,original);
});

test("only an ownership transfer coalesces a state update with an incoming purchase", () => {
  const before=structuredClone(state);
  const s=before.board.squares[7];
  s.shop_current_value = 100;
  assert.equal(transferredDistrict(before,state),null);
  s.property_owner=null;
  assert.equal(transferredDistrict(before,state),3);
  s.property_owner=1;
  assert.equal(transferredDistrict(before,state),3);
  before.board.squares[4].property_owner=2;
  assert.equal(transferredDistrict(before,state),null);
});

test("a visit reaches the tile center before the flash and lifts the view only for a blocking shop", () => {
  assert.equal(SHOTS.growth.elevation,58);
  assert.equal(SHOTS.growth.distance,SHOTS.follow.distance);
  assert.equal(SHOTS.growth.lift,0);
  assert.equal(visitProgress(0,500),0);
  assert.equal(visitProgress(250,500),.5);
  assert.equal(visitProgress(500,500),1);
  assert.equal(visitProgress(1100,500),1);
  const target={x:16,z:6.5};
  assert.ok(obscuresRent(target,{x:16,z:10.5},"s7"));
  assert.ok(!obscuresRent(target,{x:16,z:10.5},"s1"));
  assert.ok(!obscuresRent(target,{x:12,z:10.5},"s7"));
  assert.ok(!obscuresRent(target,{x:16,z:2.5},"s7"));
});
