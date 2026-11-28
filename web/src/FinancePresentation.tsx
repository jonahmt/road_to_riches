import { type CSSProperties, useEffect } from "react";
import { characterForPlayer } from "./board3d/fortuneStreetCharacterRoster";
import { PlayerPortrait } from "./board3d/PlayerPortrait";
import { formatGold } from "./format";
import { squareName } from "./format";
import { TRODAIN_PLAYER_COLORS } from "./fortuneStreetBoard";
import { nativePlayerPortrait } from "./nativeGameUiAssets";
import { NativeBitmapText } from "./NativeBitmapText";
import { rentPaymentFacts } from "./paymentPresentation";
import type { GameState } from "./protocol";
import { stockPriceChangeFacts } from "./stockPricePresentation";
import { districtLabel } from "./stockOverlay";
import type { PresentationState } from "./useGameClient";
import "./financePresentation.css";
import { OriginalRentReceipt } from "./OriginalGameOverlays";
import { packMeta, uiAsset } from "./assets/gameAssetPack";
import { useShopDesignSelection } from "./shopDesignSelection";

import { FinanceCanvas, FinanceArrow, FinanceConfirm, nativeFrameStyle } from "./FortuneStreetFinanceFrame";

function identity(playerId: number) {
  const character = characterForPlayer(playerId);
  return {
    name: character?.displayName ?? `Player ${playerId + 1}`,
    portrait: nativePlayerPortrait(character?.portraitKey),
    color: TRODAIN_PLAYER_COLORS[playerId % TRODAIN_PLAYER_COLORS.length] ?? "#a7b7cb",
  };
}

function FinancePortrait({ playerId }: { playerId: number }) {
  const seat = identity(playerId);
  return <span className="finance-portrait" style={{ "--finance-seat": seat.color } as CSSProperties}>
    {seat.portrait ? <img src={seat.portrait} alt="" /> : <PlayerPortrait color={seat.color} playerId={playerId} />}
  </span>;
}

function usePresentationKeys(canContinue: boolean, onContinue: () => void, isHotkeySuppressed: () => boolean) {
  useEffect(() => {
    const handle = (event: KeyboardEvent) => {
      if (isHotkeySuppressed()) return;
      if (!["Escape", "Enter", " ", "ArrowUp", "ArrowDown", "ArrowLeft", "ArrowRight", "w", "a", "s", "d", "W", "A", "S", "D"].includes(event.key)) return;
      event.preventDefault();
      event.stopPropagation();
      if (canContinue && !event.repeat && (event.key === "Enter" || event.key === " ")) onContinue();
    };
    window.addEventListener("keydown", handle, true);
    return () => window.removeEventListener("keydown", handle, true);
  }, [canContinue, isHotkeySuppressed, onContinue]);
}

type ResultProps = {
  presentation: PresentationState;
  state: GameState | null;
  assignedPlayerId: number | null;
  onContinue: () => void;
  isHotkeySuppressed?: () => boolean;
};
const hotkeysAvailable = () => false;

function useResultControls({ presentation, assignedPlayerId, onContinue, isHotkeySuppressed = hotkeysAvailable }: ResultProps) {
  const owner = !presentation.requiresAcknowledgment || presentation.playerId === assignedPlayerId;
  const ready = owner && !presentation.acknowledgmentPending && presentation.canContinue !== false;
  usePresentationKeys(ready, onContinue, isHotkeySuppressed);
  return { owner, ready, onClick: onContinue };
}

function GoldAmount({ amount, size }: { amount: number; size: number }) {
  return <span className="native-gold-amount"><NativeBitmapText text={String(amount)} numeric preserveInk size={size}/>
    <NativeBitmapText text="G" size={size * .75}/></span>;
}

export function RentPaymentOverlay(props: ResultProps) {
  const { presentation, state } = props;
  const payment = rentPaymentFacts(presentation.data, presentation.playerId);
  const controls = useResultControls(props);
  const shopDesign = useShopDesignSelection();
  if (packMeta.id === "project") {
    const shop = state?.board.squares.find(square => square.id === payment.squareId);
    return <OriginalRentReceipt variant={shopDesign.variant} payer={identity(payment.payerId).name}
      owner={identity(payment.ownerId).name} shopName={shop ? squareName(shop) : undefined}
      amount={payment.rentAmount} controls={controls}/>;
  }
  return <FinanceCanvas className="finance-payment-overlay" layout="ui_game_016.brlyt" label="Shop payment">
    <section className="finance-receipt native-finance-frame" style={nativeFrameStyle(13)}>
      <div className="finance-payer"><NativeBitmapText text={identity(payment.payerId).name} size={16}/></div>
      <FinanceArrow className="finance-transfer-arrow"/>
      <div className="finance-payee"><NativeBitmapText text={identity(payment.ownerId).name} size={16}/></div>
      <div className="finance-payment-amount"><GoldAmount amount={payment.rentAmount} size={24}/></div>
      <FinanceConfirm {...controls}/>
    </section>
  </FinanceCanvas>;
}

const stockArrowMask = uiAsset("finance.stock.changeMask");

function StockPriceArrows({ falling }: { falling: boolean }) {
  const direction = falling ? "fall" : "rise";
  const layout = falling ? "ui_game_023c.brlyt" : "ui_game_023b.brlyt";
  return <svg className="finance-stock-effect-layer" viewBox="0 0 640 480"
    preserveAspectRatio="xMidYMid meet" data-source-layout={layout} aria-hidden="true">
    <foreignObject width="640" height="480">
      <div className={`finance-stock-effect is-${direction}`}
        style={stockArrowMask ? { "--stock-arrow-mask": `url("${stockArrowMask}")` } as CSSProperties : undefined}>
        {stockArrowMask ? <><i /><i /></> : <span />}
      </div>
    </foreignObject>
  </svg>;
}

export function StockPriceChangeOverlay(props: ResultProps) {
  const { presentation, state } = props;
  const controls = useResultControls(props);
  const change = stockPriceChangeFacts(presentation.data, presentation.playerId);
  const impacts = new Map(change.holdings.map((holding) => [holding.playerId, holding]));
  const ids = state?.players.map((player) => player.player_id) ?? [...impacts.keys()];
  const name = districtLabel(change.districtId);
  const bonus = change.bonusShares ?? 0;
  return <>
    {change.delta !== 0 && <StockPriceArrows key={presentation.requestId} falling={change.delta < 0} />}
    <FinanceCanvas className="finance-stock-overlay" layout="ui_game_023_scene.brlyt"
      label={bonus ? "Closing Bell bonus" : "Stock price change"}>
      <section className={`finance-stock-window native-finance-frame${bonus ? " has-bell-bonus" : ""}`} style={nativeFrameStyle(13)}>
        <div className="finance-stock-heading">
          {change.delta !== 0 && <NativeBitmapText text={`${name}'s stock prices ${change.delta < 0 ? "fall..." : "rise!"}`} size={16}/>}
          {bonus > 0 && change.delta === 0 && <NativeBitmapText text={`${name} share price`} size={16}/>}
        </div>
        <div className="finance-stock-prices"><GoldAmount amount={change.oldPrice} size={21}/>
          {change.delta !== 0 && <><FinanceArrow className="finance-stock-arrow"/><GoldAmount amount={change.newPrice} size={21}/></>}</div>
        {bonus > 0 && <div className="finance-stock-bonus"><NativeBitmapText
          text={`Closing Bell: +${bonus} ${name} ${bonus === 1 ? "share" : "shares"}!`} size={14}/></div>}
        <FinanceConfirm {...controls}/>
      </section>
      {(!presentation.coordinated || (presentation.elapsed ?? 0) >= 1000) && <section className="finance-holdings" data-source-layout="ui_game_023a.brlyt" aria-label="Stock holdings">
        <div className="finance-holding-labels"><NativeBitmapText text="Stocks owned" size={11}/><NativeBitmapText text="Profit" size={11}/></div>
        {ids.map(id => {
          const holding = impacts.get(id);
          const valueChange = holding?.valueChange ?? 0;
          const tone = valueChange > 0 ? "is-positive" : valueChange < 0 ? "is-negative" : "";
          return <div className="finance-holding" key={id} style={{"--seat-color":identity(id).color} as CSSProperties}
            aria-label={`${identity(id).name}: ${holding?.quantity ?? 0} stocks, ${valueChange} gold`}>
            <FinancePortrait playerId={id}/><NativeBitmapText text={formatGold(holding?.quantity ?? 0)} size={15}/>
            <NativeBitmapText className={`finance-holding-impact ${tone}`} text={formatGold(valueChange) + "G"} size={15}/>
          </div>;
        })}
      </section>}
    </FinanceCanvas>
  </>;
}
