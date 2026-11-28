import { useEffect, useState } from "react";
import { characterForPlayer } from "./board3d/fortuneStreetCharacterRoster";
import { FinanceCanvas, nativeFrameStyle } from "./FortuneStreetFinanceFrame";
import { formatGold, readableType } from "./format";
import { negotiationOfferFacts, normalizePositiveOfferPrice } from "./shopNegotiation";
import type { GameState, InputRequest } from "./protocol";
import "./nativeOfferDecision.css";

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

export function NativeOfferResponse({ request, state, responsePending, onSubmit }: OfferDecisionProps) {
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
