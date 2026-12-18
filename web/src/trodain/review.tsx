// Vite development entry. Keep the inspector outside the game's keyboard
// scope and modal stack. Only the inner document creates a WebGL renderer.
import { useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import type { GameClientState } from "../useGameClient";
import type { GameState } from "../protocol";
import { readableType } from "../format";
import { reviewCash, reviewPrompts } from "./reviewPrompts";
import { arrangeReviewPurchase, reviewEvents } from "./reviewEvents";
import showcase from "./showcase.json";

const examples = new Map<string, Partial<GameClientState>>();
for (const pendingRequest of reviewPrompts) {
  examples.set(pendingRequest.type, {
    pendingRequest,
    dice: ["CHOOSE_PATH","BUY_STOCK"].includes(pendingRequest.type)
      ? { value: 5, remaining: 3, purpose: "movement", animationId: 0 } : null,
  });
}
for (const event of reviewEvents) examples.set(event.requestId, { presentations: [event] });
examples.set("event_die", { dice: { value: 5, remaining: 0, purpose: "event", animationId: 1 } });
examples.set("victory", { gameOverWinner: 0 });
examples.set("defeat", { gameOverWinner: 1 });
examples.set("no_winner", { gameOverWinner: null });
examples.set("waiting", { status: "connecting", gameState: null, playerId: null });
examples.set("connection_error", { status: "disconnected", gameState: null, playerId: null, error: "Connection lost. Rejoin the match to continue." });
examples.set("first_roll", {
  pendingRequest: {
    type: "PRE_ROLL", player_id: 0,
    data: { cash: showcase.board.starting_cash, level: 1, has_stock: false, has_shops: false },
  },
});
examples.set("movement_die", { dice: { value: 5, remaining: 5, purpose: "movement", animationId: 2 } });
examples.set("courtyard_preview", { status:"disconnected", gameState:null, playerId:null });
examples.set("board_overview", { ...examples.get("PRE_ROLL") });
examples.set("liquidation_property", { ...examples.get("LIQUIDATION") });
examples.set("notice", { logs:["Trade accepted!"] });
examples.set("boon_notice", { logs:["Player 0 gains 20% commission for 1 turns."] });
examples.set("stop_at_shop", {pendingRequest:{type:"CONFIRM_STOP",player_id:0,
  data:{square_id:22,square_type:"SHOP",can_undo:true}}});
examples.set("stop_at_bank", {pendingRequest:{type:"CONFIRM_STOP",player_id:0,
  data:{square_id:0,square_type:"BANK",can_undo:false}}});
examples.set("cpu_turn", {});
examples.set("cpu_move", {dice:{value:4,remaining:2,purpose:"movement",animationId:0}});
for (const type of ["buy","sell"]) {
  const offer = type === "buy"
    ? {type, buyer_id:1, seller_id:0, square_id:22, price:270}
    : {type, buyer_id:0, seller_id:1, square_id:16, price:700};
  examples.set("respond_"+type, {pendingRequest:{type:"ACCEPT_OFFER",player_id:0,data:{offer}}});
  examples.set("counter_"+type, {pendingRequest:{type:"COUNTER_PRICE",player_id:0,data:{offer,original_price:offer.price}}});
}
// Same choices as the main cases, with the response-only branch or a
// cash constraint. Keep these independent of the live transport.
const invest = examples.get("INVEST")!.pendingRequest!;
examples.set("investment_credit", { pendingRequest:{...invest, data:{...invest.data, cash:20}} });
examples.set("investment_empty", { pendingRequest:{...invest, data:{...invest.data, cash:0, spendable_cash:0}} });
examples.set("stock_unaffordable", { pendingRequest:{type:"BUY_STOCK",player_id:0,data:{...examples.get("BUY_STOCK")!.pendingRequest!.data,cash:1}} });
for (const offer of [
  {type:"buy",buyer_id:0,seller_id:1,square_id:16,price:680},
  {type:"sell",buyer_id:1,seller_id:0,square_id:22,price:280},
  {type:"trade",proposer_id:0,target_id:2,offer_shops:[22,27],request_shops:[21],gold_offer:-30},
]) examples.set("final_"+offer.type,{pendingRequest:{type:"ACCEPT_OFFER",player_id:0,data:{offer}}});
const ids = [...examples.keys()];

function clientFor(id: string) {
  const gameState = structuredClone(showcase) as unknown as GameState;
  gameState.current_player_index = id.startsWith("cpu_") ? 1 : 0;
  const player = gameState.players[0];
  const snapshot = examples.get(id)!;
  const square = snapshot.pendingRequest?.data.square_id ?? snapshot.presentations?.[0]?.data.square_id;
  if (snapshot.presentations?.[0]?.type === "shop_purchase") {
    arrangeReviewPurchase(gameState, snapshot.presentations[0]);
  } else if (typeof square === "number") player.position = square;
  if (snapshot.pendingRequest) player.ready_cash = reviewCash;
  if (snapshot.pendingRequest?.type === "BUY_STOCK") player.position = 0;
  if (snapshot.pendingRequest?.type === "INVEST") player.position = 22;
  if (id==="investment_credit" || id==="investment_empty" || id==="stock_unaffordable")
    player.ready_cash = Number(snapshot.pendingRequest!.data.cash);
  if (id==="investment_empty") player.owned_stock = {};
  if (id === "CHOOSE_VENTURE_CELL" || id === "venture_card_revealed") player.position = 9;
  const event = snapshot.presentations?.[0];
  if (event?.type === "stock_trade") {
    player.ready_cash = Number(event.data.cash_after);
    player.owned_stock[String(event.data.district_id)] = Number(event.data.shares_after);
  }
  if (event?.type === "shop_investment") {
    gameState.board.squares[Number(event.data.square_id)].shop_current_value = Number(event.data.new_value);
    player.ready_cash -= Number(event.data.amount);
  }
  if (event?.type === "promotion_completed") {
    player.position = 0;
    player.level = Number(event.data.next_level);
    player.ready_cash = Number(event.data.ready_cash_after);
  }
  if (event?.type === "suit_collected") player.suits[String(event.data.suit)] = 1;
  if (snapshot.pendingRequest?.type === "LIQUIDATION") player.ready_cash = -175;
  if (id === "defeat") player.bankrupt = true;
  if (id === "first_roll" || id === "movement_die") {
    const {board, players, stock} = gameState;
    const bank = board.squares.find(square => square.type === "BANK")!;
    for (const p of players) {
      p.position = bank.id;
      p.from_square = null;
      p.ready_cash = board.starting_cash;
      p.level = 1;
      p.suits = {};
      p.owned_properties = [];
      p.owned_stock = {};
      p.statuses = [];
      p.bankrupt = false;
    }
    for (const sq of board.squares) {
      sq.statuses = [];
      sq.property_owner = null;
      sq.shop_current_value = sq.shop_base_value;
    }
    for (const share of stock.stocks) {
      const shops = board.squares.filter(sq => sq.property_district === share.district_id);
      share.value_component = Math.round(.04 * shops.reduce((sum, sq) => sum + sq.shop_base_value!, 0) / shops.length);
      share.fluctuation_component = 0;
      share.pending_fluctuation = 0;
    }
  }
  return { status: "connected" as const, playerId: 0, gameState, ...snapshot };
}

function Gallery() {
  const [index, select] = useState(() => Math.max(0, ids.indexOf(new URLSearchParams(location.search).get("screen") ?? "")));
  const screen = ids[index];
  const move = (by: number) => select(i => (i + by + ids.length) % ids.length);
  useEffect(() => {
    history.replaceState(null, "", "?screen=" + screen);
    function message(event: MessageEvent) {
      if (event.origin === location.origin && event.source === document.querySelector("iframe")?.contentWindow &&
          event.data === "advance-example") move(1);
    }
    window.addEventListener("message", message);
    return () => window.removeEventListener("message", message);
  }, [screen]);
  return <main style={{display:"grid",gridTemplateRows:"40px 1fr",height:"100dvh"}}>
    <nav aria-label="Screen gallery">
      <style>{`
        nav { display:flex; align-items:center; justify-content:center; gap:6px; border-bottom:1px solid #b99c60; font:14px Georgia,serif }
        nav button, nav select { padding:4px 9px; font:inherit; border:1px solid #b99c60; color:inherit; background:#1a344f; cursor:pointer; border-radius:4px }
        nav select { max-width:55vw }
        nav button:hover, nav select:hover {background:#345673}
        @media(max-width:560px){nav b {display:none}}
      `}</style>
      <b>Screen gallery · Alt+G</b>
      <button aria-label="Previous" onClick={() => move(-1)}>‹</button>
      <select aria-label="Screen" value={index} onChange={e => select(Number(e.target.value))}>
        {ids.map((id,i) => <option key={id} value={i}>{i+1}. {readableType(id.replaceAll("-","_").toUpperCase())}</option>)}
      </select>
      <button aria-label="Next" onClick={() => move(1)}>›</button>
      <span>{index+1} / {ids.length}</span>
    </nav>
    <iframe title="Game preview" style={{width:"100%",height:"100%",border:0}} src={"?preview#" + screen}/>
  </main>;
}

async function mount() {
  if (new URLSearchParams(location.search).has("audit")) {
    const { auditGallery } = await import("./auditGallery");
    return auditGallery(ids);
  }
  const root = createRoot(document.getElementById("root")!);
  const listeners = new AbortController();
  import.meta.hot?.dispose(() => {
    listeners.abort();
    root.unmount();
  });
  if (!new URLSearchParams(location.search).has("preview")) return root.render(<Gallery/>);
  window.addEventListener("keydown", event => {
    if (event.altKey && event.code === "KeyG" && window.parent !== window) {
      event.preventDefault();
      event.stopImmediatePropagation();
      window.parent.document.querySelector("select")?.focus();
    }
  }, {capture: true, signal: listeners.signal});
  await import("../styles.css");
  const { default: App } = await import("../App");
  function paint() {
    const id = location.hash.slice(1);
    if (listeners.signal.aborted || !examples.has(id)) return;
    const next = () => window.parent.postMessage("advance-example", location.origin);
    const client = clientFor(id);
    if (client.logs) {
      // Simulate delivery after mount. Historical messages are suppressed.
      root.render(<App review={{client:{...client,logs:[]},next}}/>);
      requestAnimationFrame(() => requestAnimationFrame(() => {
        if (!listeners.signal.aborted && location.hash === "#"+id)
          root.render(<App review={{client,next}}/>);
      }));
    } else root.render(<App review={{client,next}}/>);
  }
  window.addEventListener("hashchange", paint, {signal: listeners.signal});
  paint();
}
if (import.meta.env.DEV) void mount();
