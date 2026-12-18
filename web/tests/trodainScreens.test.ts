import { after, before, test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { createServer, type ViteDevServer } from "vite";
import { screens } from "../src/trodain/screens.ts";

let vite: ViteDevServer;
before(async () => {
  vite=await createServer({appType:"custom",server:{middlewareMode:true,ws:false,watch:null}});
});
after(()=>vite.close());

test("every Python decision has a courtyard screen",()=>{
  const protocol=readFileSync(new URL("../../src/road_to_riches/protocol.py",import.meta.url),"utf8");
  const choices=protocol.split("class InputRequestType")[1].split("@dataclass")[0];
  const names=Array.from(choices.matchAll(/^ +([A-Z_]+) = /gm),m=>m[1]);
  assert.deepEqual(Object.keys(screens).sort(),names.sort());
});

test("cannon, construction, renovation and scripted choices render their exact server options",async()=>{
  const {PromptPanel}=await vite.ssrLoadModule("/src/App.tsx");
  const prompt=(type:string,data:object)=>renderToStaticMarkup(createElement(PromptPanel,{
    request:{type,player_id:0,data},connected:true,onSubmit(){},responsePending:false,state:null,
  }));
  const cannon=prompt("CANNON_TARGET",{targets:[{player_id:2,position:11}]});
  assert.match(cannon,/Player 2 · Square #11/);
  assert.doesNotMatch(cannon,/Skip/);
  const options={square_id:7,options:["VP_TAX_OFFICE","VP_CHECKPOINT"]};
  assert.doesNotMatch(prompt("VACANT_PLOT_TYPE",options),/Skip/);
  assert.match(prompt("RENOVATE",options),/Skip/);
  const decision=prompt("SCRIPT_DECISION",{prompt:"Which way?",options:{North:11,South:21}});
  assert.match(decision,/Which way\?/);
  assert.match(decision,/North/);
  assert.match(decision,/South/);
  for(const html of [cannon,decision,prompt("RENOVATE",options),prompt("VACANT_PLOT_TYPE",options)]) {
    assert.match(html,/<button/);
    assert.doesNotMatch(html,/Open Tools|undefined|NaN/);
  }
});

test("warp selection requires a valid destination while auction selection allows cancellation",async()=>{
  const {SquareChoiceWidget}=await vite.ssrLoadModule("/src/App.tsx");
  const view=(type:string,selectedSquareId:number|null)=>renderToStaticMarkup(createElement(SquareChoiceWidget,{
    request:{type,player_id:0,data:{}},selectedSquareId,eligibleSquareIds:new Set([7]),
    responsePending:false,onConfirmSquare(){},onCancel:type==="CHOOSE_SHOP_AUCTION"?()=>{}:null,
  }));
  assert.doesNotMatch(view("CHOOSE_ANY_SQUARE",1),/Choose This|Cancel/);
  assert.match(view("CHOOSE_ANY_SQUARE",7),/Choose This Square/);
  assert.match(view("CHOOSE_SHOP_AUCTION",7),/Choose This Shop/);
  assert.match(view("CHOOSE_SHOP_AUCTION",null),/Cancel/);
});
