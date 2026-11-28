import { CommerceStage } from "./CommerceStage";
import type { FormEvent, ReactNode } from "react";
import { characterForPlayer } from "./board3d/fortuneStreetCharacterRoster";
import { nativeFrameStyle } from "./FortuneStreetFinanceFrame";
import { nativePlayerPortrait } from "./nativeGameUiAssets";
import { NativeBitmapText } from "./NativeBitmapText";
import type { NegotiationPlayerChoice } from "./shopNegotiation";
import "./nativeRemoteShopOffer.css";

function Portrait({ playerId }: { playerId: number }) {
  const portrait = nativePlayerPortrait(characterForPlayer(playerId)?.portraitKey);
  return <span className="native-remote-portrait">{portrait ? <img src={portrait} alt="" /> : `P${playerId + 1}`}</span>;
}

export function NativeRemotePartner({ targets, pending, playerName, gold, details, onChoose, onBack, onCancel }: {
  targets: NegotiationPlayerChoice[];
  pending: boolean;
  playerName: (id: number) => string;
  gold: (value: number) => string;
  details: (id: number) => ReactNode;
  onChoose: (id: number) => void;
  onBack: () => void;
  onCancel: () => void;
}) {
  return <CommerceStage className="native-remote-overlay" layout="ui_game_031_scene.brlyt" label="Choose a buyer">
    <section className="native-remote-window sell-shop-widget native-finance-frame" style={nativeFrameStyle(13)} role="region" aria-label="Choose a buyer">
      <h2><NativeBitmapText text="Sell this shop to whom?" size={17} /></h2>
      <div className="native-remote-seats">
        {targets.map((player) => <button key={player.playerId} type="button" disabled={pending}
          aria-label={`Sell to ${playerName(player.playerId)}`} onClick={() => onChoose(player.playerId)}>
          <Portrait playerId={player.playerId} />
          <strong>{playerName(player.playerId)}</strong>
          <span>{gold(player.readyCash)} ready cash</span>
          <small>{details(player.playerId)}</small>
        </button>)}
      </div>
      {targets.length === 0 && <p>No other non-bankrupt player is available.</p>}
      <div className="native-remote-actions">
        <button type="button" disabled={pending} onClick={onBack}>Change Property</button>
        <button type="button" disabled={pending} onClick={onCancel}>Cancel</button>
      </div>
    </section>
  </CommerceStage>;
}

export function NativeRemoteAmount({ mode, pending, amount, summary, onAmount, onMatch, onBack, onCancel, onSubmit }: {
  mode: "buy" | "sell";
  pending: boolean;
  amount: string;
  summary: ReactNode;
  onAmount: (value: string) => void;
  onMatch: () => void;
  onBack: () => void;
  onCancel: () => void;
  onSubmit: (event: FormEvent<HTMLFormElement>) => void;
}) {
  const number = Number(amount);
  const normalized = Number.isFinite(number) && number > 0 ? Math.floor(number) : 0;
  const label = mode === "sell" ? "Sale price" : "Purchase price";
  return <CommerceStage className="native-remote-overlay" layout="ui_game_010.brlyt" label={label}>
    <form className={`native-remote-window native-remote-amount ${mode === "sell" ? "sell-shop-widget" : "shop-negotiation-widget"} is-amount native-finance-frame`} style={nativeFrameStyle(13)}
      aria-busy={pending} onSubmit={onSubmit}>
      <h2><NativeBitmapText text={mode === "sell" ? "Sell this shop for how much?" : "Buy this shop for how much?"} size={17} /></h2>
      <div className="native-remote-summary investment-summary">{summary}</div>
      <label><NativeBitmapText text={label} size={12} />
        <span className="native-remote-stepper">
          <button type="button" aria-label={`Decrease ${label.toLowerCase()}`} disabled={pending || normalized <= 1}
            onClick={() => onAmount(String(Math.max(1, normalized - 1)))}>−</button>
          <span className="native-remote-gold-input">
            <input role="spinbutton" aria-label={mode === "sell" ? "Asking price" : "Offer price"} type="number" min="1" step="1"
              value={amount} disabled={pending} onChange={(event) => onAmount(event.target.value)} autoFocus />
            <b>G</b>
          </span>
          <button type="button" aria-label={`Increase ${label.toLowerCase()}`} disabled={pending}
            onClick={() => onAmount(String(Math.max(1, normalized + 1)))}>+</button>
        </span>
      </label>
      <div className="native-remote-actions">
        <button type="button" disabled={pending} onClick={onMatch}>Match value</button>
        <button type="submit" disabled={pending || normalized <= 0}>{pending ? "Sending..." : "Confirm"}</button>
        <button type="button" disabled={pending} onClick={onBack}>Back</button>
        <button type="button" disabled={pending} onClick={onCancel}>Cancel</button>
      </div>
    </form>
  </CommerceStage>;
}
