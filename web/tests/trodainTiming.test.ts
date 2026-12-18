import assert from "node:assert/strict";
import test from "node:test";
import { blend, frameDelta, shopSlide } from "../src/trodain/camera.ts";

test("each display tick contributes to equal-time camera and shop movement", () => {
  for (const rate of [60,75,90,120,144,165,240]) {
    let last=0, camera=1, shop=1;
    for(let i=1;i<=rate;i++){
      const now=i*1000/rate;
      const dt=frameDelta(now,last);
      assert.ok(dt>0);
      camera*=1-blend(.85,dt);
      shop*=1-shopSlide(dt);
      last=now;
    }
    assert.ok(Math.abs(camera-.85**30)<1e-10);
    assert.ok(Math.abs(shop-.82**60)<1e-10);
  }
  assert.equal(frameDelta(14,17),0);
  assert.equal(frameDelta(12000,14),60);
});
