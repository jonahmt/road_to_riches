import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { after, before, test } from "node:test";
import { fileURLToPath } from "node:url";
import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { Group, PerspectiveCamera, Vector3 } from "three";
import { GAME_FOV, OPENING_ANGLE, heightAt, openingFrame } from "../src/trodain/camera.ts";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { createServer, type ViteDevServer } from "vite";
import type { GameState, InputRequest } from "../src/protocol.ts";

const root = fileURLToPath(new URL("../", import.meta.url));
const read = (path: string) => readFileSync(new URL(path, import.meta.url), "utf8");
const showcase: GameState = JSON.parse(read("../src/trodain/showcase.json"));
const source = JSON.parse(read("../../boards/conversion_tests/trodain/trodain.json"));
let vite: ViteDevServer;

before(async () => {
  vite = await createServer({
    root,
    appType: "custom",
    server: { middlewareMode: true, ws: false, watch: null },
  });
});
after(() => vite.close());

test("Trodain showcase preserves the 29 original squares and every legal route", () => {
  const { board, players } = showcase;
  assert.equal(board.squares.length, 29);
  assert.equal(board.squares.length, source.squares.length);
  assert.equal(players.length, source.num_players);
  assert.equal(board.target_networth, source.target_networth);
  assert.equal(board.max_dice_roll, source.max_dice_roll);
  for (const [index, sq] of board.squares.entries()) {
    const original = source.squares[index];
    assert.equal(sq.id, index);
    assert.equal(sq.type, original.type);
    assert.deepEqual(sq.position, original.position);
    assert.deepEqual(sq.waypoints, original.waypoints);
    assert.equal(sq.property_district, original.district ?? null);
    assert.equal(sq.shop_base_value, original.base_value ?? null);
    assert.equal(sq.shop_base_rent, original.base_rent ?? null);
    assert.equal(sq.suit, original.suit ?? null);
  }
  for (const p of players) {
    assert.ok(board.squares[p.position]);
    const owned = board.squares.filter(s => s.property_owner === p.player_id).map(s => s.id);
    assert.deepEqual(new Set(p.owned_properties), new Set(owned));
  }
});

test("all 20 shop faces match the board study prices and levels, including the gray stand", async (t) => {
  const { currentShopRent } = await vite.ssrLoadModule("/src/App.tsx");
  const { rankOf, makeTile, updateTile } = await vite.ssrLoadModule("/src/trodain/models.ts");
  const rows = read("../../artifacts/star_shops/board/prices.csv").trim().split(/\r?\n/).slice(1);
  const labels: string[] = [];
  const context = { fillRect() {}, strokeText() {}, fillText(text: string) { labels.push(text); } };
  Object.defineProperty(globalThis, "document", {
    configurable: true,
    value: { createElement: () => ({ getContext: () => context }) },
  });
  t.after(() => { Reflect.deleteProperty(globalThis, "document"); });

  assert.equal(rows.length, 20);
  const levels = new Set<number>();
  for (const row of rows) {
    const [id, owner, , value, kind, amount, level] = row.split(",");
    const sq = showcase.board.squares[Number(id)];
    assert.equal(sq.type, "SHOP");
    assert.equal(sq.property_owner, owner ? Number(owner) : null);
    assert.equal(sq.shop_current_value, Number(value));
    assert.equal(kind, owner ? "rent" : "purchase");
    const rent = currentShopRent(showcase, sq);
    assert.equal(rankOf(rent), Number(level));
    levels.add(rankOf(rent));
    const tile = makeTile();
    updateTile(tile, new Map(), sq, rent, false);
    assert.equal(labels.pop(), Number(amount).toLocaleString("en-US"), "shop " + id);
    if (sq.property_owner !== null) {
      for (const [type, multiplier] of [["price_hike", 1.25], ["discount", .75]] as const) {
        const statuses = [{ type, modifier: 25, remaining_turns: 1 }];
        updateTile(tile, new Map(), { ...sq, statuses }, rent, false);
        assert.equal(labels.pop(), Math.trunc(rent * multiplier).toLocaleString("en-US"));
      }
    }
    const closed = { type: "closed", remaining_turns: 1, modifier: 0 };
    updateTile(tile, new Map(), { ...sq, statuses: [closed] }, rent, false);
    assert.equal(labels.pop(), "CLOSED");
    updateTile(tile, new Map(), sq, rent, false);
    assert.equal(labels.pop(), Number(amount).toLocaleString("en-US"));
  }
  assert.deepEqual(levels, new Set([1, 2, 3, 4, 5, 6, 7]));
  for (const [index, amount] of [50, 100, 300, 1000, 3000, 5000].entries()) {
    assert.equal(rankOf(amount - 1), index + 1);
    assert.equal(rankOf(amount), index + 2);
  }
});

function readGlb(file: string) {
  const bytes = readFileSync(file);
  assert.equal(bytes.toString("ascii", 0, 4), "glTF", file);
  assert.equal(bytes.readUInt32LE(4), 2);
  assert.equal(bytes.readUInt32LE(8), bytes.length);
  const end = 20 + bytes.readUInt32LE(12);
  assert.equal(bytes.toString("ascii", 16, 20), "JSON");
  const glb = JSON.parse(bytes.toString("utf8", 20, end));
  assert.ok(glb.meshes.length > 0);
  assert.ok(glb.scenes[glb.scene].nodes.length > 0);
  assert.equal(end + 8 + bytes.readUInt32LE(end), bytes.length);
  assert.equal(bytes.toString("ascii", end + 4, end + 8), "BIN\0");
  for (const view of glb.bufferViews) {
    assert.ok((view.byteOffset ?? 0) + view.byteLength <= glb.buffers[0].byteLength);
  }
  return glb;
}

test("runtime model URLs resolve to complete GLBs with shorter towers and 8-second suit turns", async (t) => {
  const { loadModels, characters } = await vite.ssrLoadModule("/src/trodain/models.ts");
  // Capture Vite's actual asset selection without a browser, network or GPU.
  t.mock.method(GLTFLoader.prototype, "loadAsync", async (url: string) => {
    const scene = new Group();
    scene.name = url.startsWith("/@fs/") ? decodeURI(url.slice(4)) : root + "public" + url;
    return { scene };
  });
  const models: Map<string, Group> = await loadModels();
  const suits = ["heart", "diamond", "club", "spade"];
  assert.deepEqual(characters,["dragon","king","princess","knight"]);
  const names = ["bank", ...suits, "castle", "courtyard", ...characters, "arcade"];
  assert.deepEqual(new Set(models.keys()), new Set([...names, "s1", "s2", "s3", "s4", "s5", "s6", "s7"]));
  for (const [key, model] of models) {
    const glb = readGlb(model.name);
    if (/^s\d$/.test(key) || characters.includes(key)) {
      assert.ok(glb.materials.some((m: { name: string }) => m.name === "Owner"));
    }
    if (key === "s6" || key === "s7") {
      assert.ok(model.name.endsWith(key === "s6" ? "level-6-short.glb" : "level-7a-short.glb"));
      const full = readGlb(model.name.replace("-short.glb", ".glb"));
      const height = (asset: typeof glb) => Math.max(...asset.meshes[0].primitives.map(
        (p: { attributes: { POSITION: number } }) => asset.accessors[p.attributes.POSITION].max[1],
      ));
      assert.ok(Math.abs(height(glb) / height(full) - 0.85) < 1e-5);
    }
    if (suits.includes(key)) {
      const clip = glb.animations[0];
      assert.equal(clip.channels.length, 1);
      assert.equal(clip.channels[0].target.path, "rotation");
      const sampler = clip.samplers[clip.channels[0].sampler];
      assert.equal(sampler.interpolation, "LINEAR");
      const time = glb.accessors[sampler.input];
      assert.equal(time.max[0] - time.min[0], 8);
    }
  }
});

async function promptRenderer() {
  const { TrodainHud } = await vite.ssrLoadModule("/src/trodain/TrodainHud.tsx");
  return function render(type: InputRequest["type"], data: InputRequest["data"]) {
    return renderToStaticMarkup(createElement(TrodainHud, {
      state: showcase, playerId: 0, request: { type, player_id: 0, data }, overview: false,
    }));
  };
}

test("the Trodain HUD exposes roll, path, conditional undo and purchase prompts", async () => {
  const render = await promptRenderer();
  assert.match(render("PRE_ROLL", {}), /Roll dice/i);
  const choices = [1, 17].map(id => ({ ...showcase.board.squares[id], square_id: id }));
  const path = render("CHOOSE_PATH", { choices, current_position: [16, 16], remaining: 3 });
  assert.match(path, /Move with WASD/);
  assert.doesNotMatch(path, /<button[^>]*>[^<]*Shop #/);
  assert.match(path, /D Shop #1</);
  assert.match(path, /A Shop #17</);
  assert.match(render("CONFIRM_STOP", { square_id: 4, can_undo: true }), /Undo step/);
  assert.doesNotMatch(render("CONFIRM_STOP", { square_id: 4, can_undo: false }), /Undo step/);
  assert.match(render("BUY_SHOP", { square_id: 10, cost: 210 }), /Buy for [^<]*210/);
});

test("the showcase offers match start before live gameplay controls", async () => {
  const { TrodainHud } = await vite.ssrLoadModule("/src/trodain/TrodainHud.tsx");
  const markup = renderToStaticMarkup(createElement(TrodainHud, {
    state: showcase, playerId: null, request: null, overview: false, onStart() {},
  }));
  assert.match(markup, /Play match/i);
  assert.doesNotMatch(markup, /Roll dice/i);
});

test("native prompts respect stock, investment and Venture limits", async () => {
  const render = await promptRenderer();
  const buy = render("BUY_STOCK", { stocks: [{ district_id: 0, price: 20 }], cash: 310 });
  assert.match(buy, /max="15"/);
  const sell = render("SELL_STOCK", { holdings: { 3: { quantity: 8, price: 25 } }, cash: 310 });
  assert.match(sell, /max="8"/);
  const invest = render("INVEST", {
    investable: [{ square_id: 4, max_capital: 500 }], cash: 300, spendable_cash: 415,
  });
  assert.match(invest, /Would you like to invest/);
  assert.match(invest, /class="th-map"/);
  assert.match(invest, /class="th-buyer"/);
  const venture = render("CHOOSE_VENTURE_CELL", { cells: [[0, 0, 0, null]] });
  assert.match(venture, /aria-label="A1 claimed"[^>]*disabled/);
  assert.match(venture, /Claim A4[^<]*40/);
});

test("the courtyard route uses suspended solid tiles with a flat face and a raised rim", async () => {
  const { makeTile, BOARD_HEIGHT } = await vite.ssrLoadModule("/src/trodain/models.ts");
  const { group, surface } = makeTile();
  const base = group.children[0];
  base.geometry.computeBoundingBox();
  const { min, max } = base.geometry.boundingBox;
  assert.ok(BOARD_HEIGHT + min.y > 3);
  assert.ok(max.y - min.y > .4 && max.y - min.y < .7);
  assert.equal(max.x - min.x, max.z - min.z);
  assert.ok(max.x - min.x < 4);
  assert.ok(max.y > surface.position.y);
  assert.equal(surface.rotation.x, -Math.PI / 2);
  assert.ok(base.castShadow && surface.castShadow);
});

test("the board clears the curtain walls but remains below the palace roofs", async () => {
  const { BOARD_HEIGHT } = await vite.ssrLoadModule("/src/trodain/models.ts");
  const castle = readGlb(root + "public/trodain/castle.glb");
  const peak = Math.max(...castle.meshes.flatMap((m: any) =>
    m.primitives.map((p: any) => castle.accessors[p.attributes.POSITION].max[1])));
  assert.ok(BOARD_HEIGHT > 3 * 4);
  assert.ok(BOARD_HEIGHT < peak - 3);
});

test("camera composition, motion timing and easing are stable across refresh rates", async () => {
  const { SHOTS, blend, heightAt, GAME_FOV, STEP_MS, WINDUP_MS, ROUTE_MS } =
    await vite.ssrLoadModule("/src/trodain/camera.ts");
  assert.equal(GAME_FOV, 35);
  assert.equal(SHOTS.follow.elevation, 58);
  assert.equal(SHOTS.dice.elevation, 36);
  for (const [shot, y] of [[SHOTS.follow, .49], [SHOTS.dice, .75]]) {
    const feet = .5 + shot.lift / heightAt(shot.distance, GAME_FOV);
    assert.ok(Math.abs(feet-y)<.007);
    const remaining = (hz:number) => (1-blend(shot.retention,1000/hz))**hz;
    assert.ok(Math.abs(remaining(30)-remaining(144))<1e-10);
  }
  assert.equal(Math.round(STEP_MS),133);
  assert.equal(Math.round(WINDUP_MS),267);
  assert.equal(Math.round(ROUTE_MS),867);
});

test("opening perspective fits every tile and preserves foreground depth", () => {
  for(const [w,h] of [[1920,1080],[1280,720],[1024,768],[780,580],[781,398],[768,1024],[650,375],[390,844],[320,568]]){
    const frame=openingFrame(w,h);
    const radius=frame.span/heightAt(1,GAME_FOV);
    const camera=new PerspectiveCamera(GAME_FOV,w/h,.5,2400);
    camera.position.set(0,frame.y+radius*Math.sin(OPENING_ANGLE),frame.z+radius*Math.cos(OPENING_ANGLE));
    camera.lookAt(0,frame.y,frame.z);
    camera.updateMatrixWorld();
    for(const sq of showcase.board.squares){
      for(const x of [-2,2])for(const z of [-2,2])for(const y of [-.42,6]){
        const p=new Vector3(sq.position[0]-16+x,y,sq.position[1]-16+z).project(camera);
        assert.ok(Math.abs(p.x)<1 && Math.abs(p.y)<1 && Math.abs(p.z)<1,`${w}×${h} tile ${sq.id} clipped`);
      }
    }
    const front=new Vector3(2,0,16).project(camera);
    const back=new Vector3(2,0,-16).project(camera);
    const compact=w<780||w/h<=1.3;
    assert.ok(front.x>back.x*(compact?1.12:1.2),"near tiles should appear distinctly larger than far tiles");
  }
});

test("rotating miniatures fit the bank forecourt at every occupancy", async ()=>{
  const {bankSlot,characters,bankRow,BANK_MAP_SIZE}=await vite.ssrLoadModule("/src/trodain/models.ts");
  const {Portrait}=await vite.ssrLoadModule("/src/trodain/Portrait.tsx");
  const portraits=new Set<string>();
  for(const [index,name] of characters.entries()){
    const file=root+"public/trodain/"+name+".glb";
    const model=readGlb(file), bytes=readFileSync(file);
    const start=28+bytes.readUInt32LE(12);
    let triangles=0;
    for(const part of model.meshes[0].primitives){
      triangles+=model.accessors[part.indices].count/3;
      const pos=model.accessors[part.attributes.POSITION];
      const view=model.bufferViews[pos.bufferView];
      for(let i=0;i<pos.count;i++){
        const base=start+(view.byteOffset??0)+(pos.byteOffset??0)+i*(view.byteStride??12);
        assert.ok(Math.hypot(bytes.readFloatLE(base),bytes.readFloatLE(base+8))<=.667, name+" idle turn radius");
      }
    }
    assert.ok(triangles>0&&triangles<4000);
    portraits.add(renderToStaticMarkup(createElement(Portrait,{index})));
  }
  assert.equal(portraits.size,4);
  // Top of a 76 px label at row 455 on the 512 px tile.
  const label=(455-38-256)*3.33/512;
  assert.ok(bankRow(BANK_MAP_SIZE)+.667*BANK_MAP_SIZE<label);
  for(let count=1;count<=4;count++){
    let previous=-1.665;
    for(let i=0;i<count;i++){
      const {x,z,size}=bankSlot(i,count);
      const radius=.667*size;
      assert.ok(x-radius>previous && x+radius<1.665);
      assert.ok(z-radius>.33 && z+radius<1.665);
      previous=x+radius;
    }
  }
});
