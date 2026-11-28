import { useEffect, useState } from "react";
import { characterForPlayer } from "./board3d/fortuneStreetCharacterRoster";
import { FinanceCanvas, nativeFrameStyle } from "./FortuneStreetFinanceFrame";
import { formatGold, readableType } from "./format";
import { negotiationOfferFacts, normalizePositiveOfferPrice } from "./shopNegotiation";
import type { GameState, InputRequest } from "./protocol";
import "./nativeOfferDecision.css";
import { NativeBitmapText } from "./NativeBitmapText";
import { FortuneStreetShopPanel } from "./FortuneStreetShopPanel";
import { FortuneStreetPurchaseAssets } from "./FortuneStreetPurchaseAssets";

const maxCapitalMultiplier: Record<string, number> = {
  "1:1": 2, "1:2": 1.5, "2:2": 3, "1:3": 1.5, "2:3": 2.25, "3:3": 6,
  "1:4": 1.5, "2:4": 2, "3:4": 4, "4:4": 10, "1:5": 1.5, "2:5": 2,
  "3:5": 4, "4:5": 10, "5:5": 12, "1:6": 1.5, "2:6": 2, "3:6": 4,
  "4:6": 10, "5:6": 12, "6:6": 14, "1:7": 1.5, "2:7": 2, "3:7": 4,
  "4:7": 10, "5:7": 12, "6:7": 14, "7:7": 16, "1:8": 1.5, "2:8": 2,
  "3:8": 4, "4:8": 10, "5:8": 12, "6:8": 14, "7:8": 16, "8:8": 19,
};

function shopCapital(state: GameState, square: NonNullable<GameState["board"]["squares"][number]>): number {
  if (square.property_owner === null || square.shop_base_value === null || square.shop_current_value === null || square.property_district === null) return 0;
  const district = state.board.squares.filter((item) => item.type === "SHOP" && item.property_district === square.property_district);
  const owned = district.filter((item) => item.property_owner === square.property_owner).length;
  return Math.max(0, Math.floor((maxCapitalMultiplier[`${owned}:${district.length}`] ?? 1) * square.shop_base_value - square.shop_current_value));
}

const fallbackNames = ["Guest B", "Diddy Kong", "Birdo", "Donkey Kong"];

function playerName(playerId: number | null): string {
  if (playerId === null) return "Player";
  return characterForPlayer(playerId)?.displayName ?? fallbackNames[playerId] ?? `Player ${playerId + 1}`;
}

function OfferTerms({ request, state }: { request: InputRequest; state: GameState | null }) {
  const facts = negotiationOfferFacts(request.data.offer);
  if (!facts) return <p>Review the offer.</p>;

  if (facts.type === "trade") {
    const gold = facts.goldOffer ?? 0;
    const goldTerms = gold > 0
      ? `${playerName(facts.proposerId)} gives ${formatGold(gold)}`
      : gold < 0 ? `${playerName(facts.targetId)} gives ${formatGold(-gold)}` : "No gold";
    return <div className="native-offer-terms">
      <h2>{playerName(facts.proposerId)} proposes an exchange</h2>
      <p><span>Offered shops</span><b>{facts.offerShopIds.map((id) => `#${id}`).join(", ") || "—"}</b></p>
      <p><span>Requested shops</span><b>{facts.requestShopIds.map((id) => `#${id}`).join(", ") || "—"}</b></p>
      <p><span>Ready cash</span><b>{goldTerms}</b></p>
    </div>;
  }

  const square = state?.board.squares.find((item) => item.id === facts.squareId);
  const heading = facts.type === "sell"
    ? `${playerName(facts.sellerId)} offers to sell`
    : `${playerName(facts.buyerId)} offers to buy`;
  return <div className="native-offer-terms">
    <h2>{heading}</h2>
    <p><span>Shop</span><b>{readableType(square?.type ?? "SHOP")} #{facts.squareId}</b></p>
    <p><span>Shop value</span><b>{formatGold(square?.shop_current_value)}</b></p>
    <p><span>{facts.type === "sell" ? "Asking price" : "Purchase amount"}</span><b>{formatGold(facts.price ?? 0)}</b></p>
  </div>;
}

interface OfferDecisionProps {
  request: InputRequest;
  state: GameState | null;
  responsePending: boolean;
  onSubmit: (value: unknown) => void;
}

function NativeShopOffer({ request, state, responsePending, onSubmit }: OfferDecisionProps) {
  const facts = negotiationOfferFacts(request.data.offer)!;
  const square = state!.board.squares.find((item) => item.id === facts.squareId);
  const value = square?.shop_current_value ?? 0;
  const price = facts.price ?? 0;
  const buyer = facts.buyerId ?? 0;
  const seller = facts.sellerId ?? 0;
  return <div className="native-offer-overlay native-shop-offer" role="dialog" aria-modal="true" aria-label="Shop offer" aria-busy={responsePending}>
    <h2 className="native-offer-question"><NativeBitmapText text={facts.type === "sell" ? "Buy the shop at this price?" : "Sell the shop for this price?"} size={17}/></h2>
    <section className="native-offer-price"><span>Purchase price</span><strong>{formatGold(price)}G</strong></section>
    <div className="native-offer-shop-card">{square && <FortuneStreetShopPanel square={square} price={square.shop_base_rent ?? 0} capital={shopCapital(state!, square)}/>}<b>×{value > 0 ? (price / value).toFixed(1) : "0.0"}</b></div>
    <div className="native-offer-participants"><FortuneStreetPurchaseAssets state={state!} playerId={buyer} showToggle={false}/><FortuneStreetPurchaseAssets state={state!} playerId={seller} showToggle={false}/></div>
    <div className="native-offer-original-actions">
      <button type="button" aria-label="Accept" disabled={responsePending} onClick={() => onSubmit("accept")}>Yes</button>
      <button type="button" disabled={responsePending} onClick={() => onSubmit("counter")}>Adjust terms</button>
      <button type="button" aria-label="Reject" disabled={responsePending} onClick={() => onSubmit("reject")}>No</button>
    </div>
  </div>;
}

export function NativeOfferResponse({ request, state, responsePending, onSubmit }: OfferDecisionProps) {
  const facts = negotiationOfferFacts(request.data.offer);
  if (state && facts && facts.type !== "trade") return <NativeShopOffer request={request} state={state} responsePending={responsePending} onSubmit={onSubmit}/>;
  return <FinanceCanvas className="native-offer-overlay" layout="ui_game_036.brlyt" label="Exchange offer">
    <section className="native-offer-window native-finance-frame" style={nativeFrameStyle(13)} aria-busy={responsePending}>
      <OfferTerms request={request} state={state} />
      <div className="native-offer-actions">
        <button type="button" disabled={responsePending} onClick={() => onSubmit("accept")}>Accept</button>
        <button type="button" disabled={responsePending} onClick={() => onSubmit("counter")}>Adjust terms</button>
        <button type="button" disabled={responsePending} onClick={() => onSubmit("reject")}>Reject</button>
      </div>
    </section>
  </FinanceCanvas>;
}

export function NativeCounterOffer({ request, state, responsePending, onSubmit }: OfferDecisionProps) {
  const facts = negotiationOfferFacts(request.data.offer);
  const original = Number(request.data.original_price ?? 0);
  const [amount, setAmount] = useState(String(original));
  const isTrade = facts?.type === "trade";
  const raw = Number(amount);
  const value = isTrade ? Math.floor(raw) : normalizePositiveOfferPrice(raw);
  const valid = amount.trim() !== "" && Number.isFinite(raw) && (isTrade || value > 0);

  useEffect(() => setAmount(String(original)), [request, original]);

  return <FinanceCanvas className="native-offer-overlay" layout="ui_game_037.brlyt" label="Adjust exchange terms">
    <form className="native-offer-window native-finance-frame" style={nativeFrameStyle(13)} aria-busy={responsePending}
      onSubmit={(event) => { event.preventDefault(); if (valid && !responsePending) onSubmit(value); }}>
      <OfferTerms request={request} state={state} />
      <label>
        {isTrade ? "Ready cash adjustment" : facts?.type === "sell" ? "Asking price" : "Purchase amount"}
        <input type="number" min={isTrade ? undefined : 1} step="1" value={amount} disabled={responsePending}
          onChange={(event) => setAmount(event.target.value)} autoFocus />
        {isTrade && facts && <small>
          Positive means {playerName(facts.proposerId)} gives gold; negative means {playerName(facts.targetId)} gives gold.
        </small>}
      </label>
      <div className="native-offer-actions">
        <button type="button" disabled={responsePending} onClick={() => onSubmit(null)}>Cancel</button>
        <button type="submit" disabled={responsePending || !valid}>Send {formatGold(value)}</button>
      </div>
    </form>
  </FinanceCanvas>;
}
