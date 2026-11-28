import { useEffect, useState } from "react";
import type { BuyShopChoice, TradePlayerChoice } from "./shopNegotiation";
import { isCompleteShopExchange, normalizePositiveOfferPrice } from "./shopNegotiation";
import type { GameState, InputRequest } from "./protocol";
import { FinanceCanvas, nativeFrameStyle } from "./FortuneStreetFinanceFrame";
import { formatGold, readableType } from "./format";
import { fortuneStreetShopRank } from "./fortuneStreetBoard";
import { characterForPlayer } from "./board3d/fortuneStreetCharacterRoster";
import { nativePlayerPortrait } from "./nativeGameUiAssets";
import "./nativeTradeExchange.css";
import { shopRankArt } from "./assets/gameAssetPack";

export type NativeTradePhase = "target" | "offer" | "request" | "terms";
const seatNames = ["Guest B", "Diddy Kong", "Birdo", "Donkey Kong"];
const seatName = (id: number) => seatNames[id] ?? `Player ${id + 1}`;
const seatPortrait = (id: number) => nativePlayerPortrait(characterForPlayer(id)?.portraitKey);

function nativeShop(shop: BuyShopChoice) { return shopRankArt(fortuneStreetShopRank(shop.currentValue)); }
function shopName(shop: BuyShopChoice, state: GameState) { const square=state.board.squares.find(item=>item.id===shop.squareId); return `${readableType(square?.type ?? shop.squareType)} #${shop.squareId}`; }
function ShopSlot({ shop, state, selected, disabled, onClick }: { shop: BuyShopChoice; state: GameState; selected: boolean; disabled: boolean; onClick: () => void }) {
  const art=nativeShop(shop);
  return <button type="button" className={`native-trade-shop ${selected ? "is-selected" : ""}`} disabled={disabled} onClick={onClick}>
    <span className="native-trade-shop-icon" aria-hidden="true">{art ? <img src={art} alt="" /> : null}</span>
    <strong>{shopName(shop,state)}</strong><small>{formatGold(shop.currentValue)}</small>
  </button>;
}

function ChosenSide({ title, shops, gold, state }: { title: string; shops: BuyShopChoice[]; gold: number; state: GameState }) {
  const total = shops.reduce((sum, shop) => sum + shop.currentValue, 0) + gold;
  return <section className="native-trade-side native-finance-frame" style={nativeFrameStyle(13)}>
    <h3>{title}</h3>
    <div className="native-trade-side-shops">{[0, 1].map((index) => shops[index]
      ? <div key={shops[index].squareId}><span>{nativeShop(shops[index]) ? <img src={nativeShop(shops[index])} alt="" /> : null}</span><b>{shopName(shops[index],state)}</b><small>{formatGold(shops[index].currentValue)}</small></div>
      : <div key={index} className="is-empty">—</div>)}</div>
    <p><span>Ready cash</span><strong>{formatGold(gold)}</strong></p>
    <p className="native-trade-total"><span>Total</span><strong>{formatGold(total)}</strong></p>
  </section>;
}

export function NativeTradeExchange({ request, state, phase, players, proposerProperties, targetPlayer, selectedSquareId, offeredSquareIds, requestedSquareIds, responsePending, onChooseTarget, onToggleSquare, onPhaseChange, onSubmit }: {
  request: InputRequest; state: GameState; phase: NativeTradePhase; players: TradePlayerChoice[]; proposerProperties: BuyShopChoice[];
  targetPlayer: TradePlayerChoice | null; selectedSquareId: number | null; offeredSquareIds: number[]; requestedSquareIds: number[];
  responsePending: boolean; onChooseTarget: (id: number) => void; onToggleSquare: (id: number) => void;
  onPhaseChange: (phase: NativeTradePhase) => void; onSubmit: (value: unknown) => void;
}) {
  const [goldMode, setGoldMode] = useState<"none" | "offer" | "request">("none");
  const [goldAmount, setGoldAmount] = useState("0");
  useEffect(() => { if (phase === "target") { setGoldMode("none"); setGoldAmount("0"); } }, [phase]);
  const phaseNumber = phase === "target" ? 1 : phase === "offer" ? 2 : phase === "request" ? 3 : 3;
  const offered = proposerProperties.filter((shop) => offeredSquareIds.includes(shop.squareId));
  const requested = (targetPlayer?.properties ?? []).filter((shop) => requestedSquareIds.includes(shop.squareId));
  const phaseShops = phase === "offer" ? proposerProperties : targetPlayer?.properties ?? [];
  const selected = phase === "offer" ? offeredSquareIds : requestedSquareIds;
  const normalizedGold = normalizePositiveOfferPrice(Number(goldAmount));
  const goldOffer = goldMode === "offer" ? normalizedGold : goldMode === "request" ? -normalizedGold : 0;

  return <FinanceCanvas className="native-trade-overlay" layout={phase === "terms" ? "ui_game_036.brlyt" : "ui_game_037.brlyt"} label="Shop exchange">
    <nav className="native-trade-phases" aria-label={`Exchange phase ${phaseNumber} of 3`}>
      {[1, 2, 3].map((step) => <span key={step} className={step === phaseNumber ? "is-current" : step < phaseNumber ? "is-complete" : ""}>{step}</span>)}
    </nav>

    {phase === "target" && <section className="native-trade-player-window native-finance-frame" style={nativeFrameStyle(13)}>
      <h2>Exchange shops with whom?</h2>
      <div>{players.map((player) => <button key={player.playerId} disabled={responsePending} onClick={() => onChooseTarget(player.playerId)}>
        <span className="native-trade-player-portrait">{seatPortrait(player.playerId) ? <img src={seatPortrait(player.playerId)} alt="" /> : null}</span>
        <strong>{seatName(player.playerId)}</strong><span>{player.properties.length} shops</span><small>{formatGold(player.readyCash)}</small>
      </button>)}</div>
      <button className="native-trade-cancel" disabled={responsePending} onClick={() => onSubmit(null)}>Cancel</button>
    </section>}

    {(phase === "offer" || phase === "request") && <section className="native-trade-pick-window native-finance-frame" style={nativeFrameStyle(13)}>
      <h2>{phase === "offer" ? "Choose which of your shops to exchange." : "Choose which of the other party's shops to exchange for."}</h2>
      <div className="native-trade-shop-grid">{phaseShops.map((shop) => <ShopSlot key={shop.squareId} shop={shop} state={state}
        selected={selected.includes(shop.squareId)} disabled={responsePending || (!selected.includes(shop.squareId) && selected.length >= 2)} onClick={() => onToggleSquare(shop.squareId)} />)}</div>
      <div className="native-trade-actions"><button disabled={responsePending} onClick={() => onPhaseChange(phase === "offer" ? "target" : "offer")}>Back</button>
        <button disabled={responsePending || selected.length < 1 || selected.length > 2} onClick={() => onPhaseChange(phase === "offer" ? "request" : "terms")}>OK</button></div>
    </section>}

    {phase === "terms" && <form className="native-trade-terms" onSubmit={(event) => { event.preventDefault(); if (!targetPlayer || !isCompleteShopExchange(offeredSquareIds, requestedSquareIds) || (goldMode !== "none" && !normalizedGold)) return; onSubmit({target_player_id:targetPlayer.playerId,offer_shops:offeredSquareIds,request_shops:requestedSquareIds,gold_offer:goldOffer}); }}>
      <div className="native-trade-condition"><ChosenSide title={`${seatName(request.player_id)} gives`} shops={offered} gold={goldOffer > 0 ? goldOffer : 0} state={state} />
        <span className="native-trade-swap">⇄</span><ChosenSide title={`${seatName(targetPlayer?.playerId ?? 0)} gives`} shops={requested} gold={goldOffer < 0 ? -goldOffer : 0} state={state} /></div>
      <fieldset disabled={responsePending}><legend>Supplementary funds</legend>{(["none","offer","request"] as const).map((mode) => <button key={mode} type="button" className={goldMode === mode ? "is-selected" : ""} onClick={() => {setGoldMode(mode);if(mode!=="none"&&!normalizedGold)setGoldAmount("1");}}>{mode === "none" ? "No gold" : mode === "offer" ? "Pay gold" : "Request gold"}</button>)}
        {goldMode !== "none" && <input aria-label="Gold amount" type="number" min="1" step="1" value={goldAmount} onChange={(e) => setGoldAmount(e.target.value)} />}</fieldset>
      <div className="native-trade-actions"><button type="button" disabled={responsePending} onClick={() => onPhaseChange("request")}>Back</button><button type="button" disabled={responsePending} onClick={() => onSubmit(null)}>Cancel</button><button type="submit" aria-label="Propose exchange" disabled={responsePending || (goldMode !== "none" && !normalizedGold)}>Negotiate with these terms</button></div>
    </form>}
  </FinanceCanvas>;
}
