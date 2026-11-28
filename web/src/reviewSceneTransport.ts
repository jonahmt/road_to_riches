import trodain from "../../boards/conversion_tests/trodain/trodain.json";
import type { GameState, SquareInfo } from "./protocol";
import type { ReviewStage } from "./designReviewContract";

const toSquare = (square: (typeof trodain.squares)[number]): SquareInfo => ({
  id: square.id, position: square.position as [number, number], type: square.type,
  waypoints: square.waypoints, statuses: [], property_owner: null,
  property_district: "district" in square ? Number(square.district) : null,
  shop_base_value: "base_value" in square ? Number(square.base_value) : null,
  shop_base_rent: "base_rent" in square ? Number(square.base_rent) : null,
  shop_current_value: "base_value" in square ? Number(square.base_value) : null,
  suit: "suit" in square ? String(square.suit) : null, checkpoint_toll: 0,
  vacant_plot_options: [], backstreet_destination: null, doorway_destination: null,
  switch_next_state: null, custom_vars: {},
});

export function reviewFixtureState(settled = false, stage: ReviewStage = "purchase"): GameState {
  const squares = trodain.squares.map(toSquare);
  const shop = squares.find(square => square.id === 5)!;
  const owner = stage === "rent" ? 1 : settled ? 0 : null;
  shop.property_owner = owner;
  const positions = [stage === "turn-menu" ? 0 : 5, 12, 19, 23];
  return {
    current_player_index: 0,
    board: { max_dice_roll: trodain.max_dice_roll, target_networth: trodain.target_networth,
      max_bankruptcies: trodain.max_bankruptcies, num_districts: trodain.num_districts,
      starting_cash: trodain.starting_cash, promotion_info: { base_salary: trodain.promotion.base_salary,
        salary_increment: trodain.promotion.salary_increment,
        shop_value_multiplier: trodain.promotion.shop_value_multiplier,
        comeback_multiplier: trodain.promotion.comeback_multiplier }, squares },
    stock: { stocks: [12,5,8,13,11].map((value_component, district_id) => ({district_id,value_component,fluctuation_component:0})) },
    players: [0,1,2,3].map(player_id => ({ player_id, position: positions[player_id], from_square: player_id === 0 && stage !== "turn-menu" ? 4 : null,
      ready_cash: player_id === 0 && settled ? 630 : 1200, level: 1, suits: {},
      owned_properties: player_id === owner ? [shop.id] : [], owned_stock: {}, statuses: [], bankrupt: false })),
  };
}

export function installReviewSceneTransport() {
  if (window.location.pathname !== "/review-scene") return;
  const NativeWebSocket = window.WebSocket;
  const stage = new URLSearchParams(window.location.search).get("stage") ?? new URLSearchParams(window.location.search).get("phase") ?? "purchase";
  class ReviewSocket extends EventTarget {
    static readonly CONNECTING=0; static readonly OPEN=1; static readonly CLOSING=2; static readonly CLOSED=3;
    readonly CONNECTING=0; readonly OPEN=1; readonly CLOSING=2; readonly CLOSED=3;
    readyState=ReviewSocket.CONNECTING; binaryType: BinaryType="blob"; bufferedAmount=0; extensions=""; protocol="";
    onopen: ((event: Event)=>unknown)|null=null; onmessage: ((event: MessageEvent)=>unknown)|null=null;
    onerror: ((event: Event)=>unknown)|null=null; onclose: ((event: CloseEvent)=>unknown)|null=null;
    constructor(public readonly url: string|URL, _protocols?: string|string[]) { super();
      if (!String(url).startsWith("ws://review-scene.invalid")) return new NativeWebSocket(url, _protocols) as unknown as ReviewSocket;
      queueMicrotask(() => {
      this.readyState=ReviewSocket.OPEN; const event=new Event("open"); this.dispatchEvent(event); this.onopen?.(event);
      this.emit({msg:"assign_player",player_id:0,game_id:"shop-review"});
      this.emit({msg:"playback_settings",speed:1,local:true,controlled_players:[0],can_claim_all:false,game_id:"shop-review"});
      const settled = stage === "settled";
      const initialStage = stage === "turn-menu" || stage === "rent" ? stage : "purchase";
      this.emit({msg:"state_sync",state:reviewFixtureState(settled, initialStage),game_id:"shop-review"});
      if (stage === "turn-menu") this.emit({msg:"input_request",request_id:"shop-review-turn",type:"PRE_ROLL",player_id:0,data:{},game_id:"shop-review"});
      else if (stage === "rent") this.emitRent();
      else if (!settled) this.emit({msg:"input_request",request_id:"shop-review-buy",type:"BUY_SHOP",player_id:0,data:{square_id:5,cost:570},game_id:"shop-review"});
      else this.emitSettlement();
    }); }
    private emit(message: unknown) { const event=new MessageEvent("message",{data:JSON.stringify(message)}); this.dispatchEvent(event); this.onmessage?.(event); }
    private emitSettlement() { const before=reviewFixtureState(false), after=reviewFixtureState(true); this.emit({msg:"presentation_beat",request_id:"shop-review-settled",type:"state_changed",player_id:0,data:{player_id:0},before,after,revision:1,generation:1,driver_player_id:0,requires_confirmation:false,game_id:"shop-review"}); }
    private emitRent() { const before=reviewFixtureState(false, "rent"), after=reviewFixtureState(false, "rent"); before.players[0].ready_cash=1200; before.players[1].ready_cash=1200; after.players[0].ready_cash=1088; after.players[1].ready_cash=1312; this.emit({msg:"presentation_beat",request_id:"shop-review-rent",type:"rent_payment",player_id:0,data:{payer_id:0,owner_id:1,square_id:5,district_id:3,rent_amount:112,dividends:[]},before,after,revision:1,generation:1,driver_player_id:0,requires_confirmation:true,game_id:"shop-review"}); }
    send(data: string|ArrayBufferLike|Blob|ArrayBufferView) { if (typeof data!=="string") return; const message=JSON.parse(data) as {msg?:string;value?:unknown}; if (message.msg==="input_response") { if (message.value===true) this.emitSettlement(); } }
    close(code=1000, reason="") { this.readyState=ReviewSocket.CLOSED; const event=new CloseEvent("close",{code,reason,wasClean:true}); this.dispatchEvent(event); this.onclose?.(event); }
  }
  Object.defineProperty(window,"WebSocket",{configurable:true,value:ReviewSocket});
}
