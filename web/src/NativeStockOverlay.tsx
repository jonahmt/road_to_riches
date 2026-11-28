import type { CSSProperties } from "react";
import { FinanceCanvas } from "./FortuneStreetFinanceFrame";
import { FortuneStreetMinimap } from "./FortuneStreetMinimap";
import { NativeBitmapText } from "./NativeBitmapText";
import { nativePlayerPortrait } from "./nativeGameUiAssets";
import { characterForPlayer } from "./board3d/fortuneStreetCharacterRoster";
import type { GameState } from "./protocol";
import "./nativeStockOverlay.css";

export type NativeStockDistrict = {
  id: number;
  label: string;
  color: string;
  price: number;
  maximum: number;
  holdings: number[];
  shopValue: number;
};

export type NativeStockShop = {
  id: number;
  art?: string;
  rank: number;
  value: number;
  rent: number;
  capital: number | null;
  ownerColor: string;
};

export function NativeStockOverlay({
  state, playerId, mode, stage, districts, selectedDistrictId, shops, quantity, maximum,
  price, projectedPrice, cash, cashAfter, deficitAfter, pending,
  onDistrict, onQuantity, onChoose, onSubmit, onBack,
}: {
  state: GameState;
  playerId: number;
  mode: "buy" | "sell" | "liquidate";
  stage: "district" | "quantity";
  districts: NativeStockDistrict[];
  selectedDistrictId: number;
  shops: NativeStockShop[];
  quantity: number;
  maximum: number;
  price: number;
  projectedPrice: number;
  cash: number;
  cashAfter: number;
  deficitAfter: number;
  pending: boolean;
  onDistrict: (districtId: number) => void;
  onQuantity: (quantity: number) => void;
  onChoose: () => void;
  onSubmit: () => void;
  onBack: () => void;
}) {
  const selected = districts.find(district => district.id === selectedDistrictId) ?? districts[0];
  const verb = mode === "buy" ? "buy" : "sell";
  const seatColors = ["#59cfff", "#f16cac", "#ffd561", "#65dd76"];
  const message = stage === "district"
    ? mode === "buy" ? "Invest in which district?" : "Sell stock in which district?"
    : `You can ${verb} up to ${maximum} ${maximum === 1 ? "stock" : "stocks"}. ${mode === "buy" ? "Buy" : "Sell"} how many?`;

  return <FinanceCanvas dimBoard layout="ui_game_018_scene.brlyt" className={`native-stock-overlay native-stock-${mode} native-stock-${stage}`} label={message}>
    <div className="native-stock-message" aria-live="polite"><NativeBitmapText text={message} size={stage === "district" ? 11 : 8}/></div>
    <div className="native-stock-player-summary" style={{"--seat-color":seatColors[playerId]} as CSSProperties}>
      <span>Stocks</span><strong>{state.stock.stocks.reduce((sum, stock) => sum + (state.players[playerId]?.owned_stock[String(stock.district_id)] ?? 0) * (stock.value_component + stock.fluctuation_component), 0)}</strong>
      <span>Ready cash</span><strong>{cash}G</strong>
    </div>

    <section className="native-stock-left" aria-label="Stock selection">
      {stage === "district" ? <>
        <div className="native-stock-map"><FortuneStreetMinimap state={state} viewBox="-2 -2 36 36"/></div>
        <div className="native-stock-current" style={{ "--district-color": selected?.color } as CSSProperties}>
          <NativeBitmapText text={selected?.label ?? "District"} size={11}/>
          <NativeBitmapText text={`${price}G`} numeric size={10}/>
        </div>
      </> : <div className="native-stock-picker" style={{"--seat-color": seatColors[playerId]} as CSSProperties}>
        <NativeBitmapText text={selected?.label ?? "District"} size={15}/>
        <div className="native-stock-stepper">
          <button type="button" aria-label="Decrease stock quantity" disabled={maximum <= 0 || pending}
            onClick={() => onQuantity(Math.max(1, quantity - 1))}>◀</button>
          <input type="number" aria-label="Stock quantity" min={maximum > 0 ? 1 : 0} max={maximum}
            value={quantity} onChange={event => onQuantity(Number(event.target.value))}
            onKeyDown={event => { if (event.key === "Enter") { event.preventDefault(); onSubmit(); } }}/>
          <button type="button" aria-label="Increase stock quantity" disabled={maximum <= 0 || pending}
            onClick={() => onQuantity(Math.min(maximum, quantity + 1))}>▶</button>
        </div>
        <button type="button" className="native-stock-max" disabled={maximum <= 0 || pending} onClick={() => onQuantity(maximum)}>Max {maximum}</button>
        <dl>
          <div><dt>Stock price</dt><dd>{price}G{projectedPrice !== price ? ` → ${projectedPrice}G` : ""}</dd></div>
          <div><dt>{mode === "buy" ? "Purchase amount" : "Sale amount"}</dt><dd>{price}G × {quantity} = {price * quantity}G</dd></div>
          <div><dt>Ready cash</dt><dd>{cash}G → {cashAfter}G</dd></div>
          {mode === "liquidate" && <div><dt>Still needed</dt><dd>{deficitAfter}G</dd></div>}
        </dl>
      </div>}
    </section>

    <section className="native-stock-table" role="table" aria-label="District stock market">
      <div className="native-stock-table-head" role="row">
        <span>District</span><span>Price</span>
        {state.players.map(player => {
          const portrait = nativePlayerPortrait(characterForPlayer(player.player_id)?.portraitKey);
          return <span key={player.player_id} style={{"--seat-color": seatColors[player.player_id]} as CSSProperties}>
            {portrait ? <img src={portrait} alt={`Player ${player.player_id + 1}`}/> : `P${player.player_id + 1}`}
          </span>;
        })}
      </div>
      {districts.map(district => <button type="button" role="row" aria-selected={district.id === selectedDistrictId}
        aria-disabled={district.maximum <= 0} key={district.id}
        className={`native-stock-row${district.id === selectedDistrictId ? " is-selected" : ""}${district.maximum <= 0 ? " is-unavailable" : ""}`}
        style={{"--district-color":district.color} as CSSProperties} onClick={() => onDistrict(district.id)}>
        <span><NativeBitmapText text={district.label} size={8}/></span>
        <span><NativeBitmapText text={String(district.price)} numeric size={8}/></span>
        {district.holdings.map((held, index) => <span key={index}><NativeBitmapText text={held ? String(held) : "−"} numeric size={8}/></span>)}
      </button>)}
    </section>

    <section className="native-stock-shops" aria-label={`${selected?.label ?? "Selected district"} shops`}>
      <div className="native-stock-shop-labels"><span>Shop value</span><span>Shop price</span><span>Max. capital</span></div>
      {shops.map(shop => <article key={shop.id} className="native-stock-shop" style={{"--owner-color":shop.ownerColor} as CSSProperties}>
        {shop.art && <img src={shop.art} alt="" data-shop-rank={shop.rank}/>}
        <span>{shop.value}G</span><span>{shop.rent}G</span><span>{shop.capital === null ? "−" : `${shop.capital}G`}</span>
      </article>)}
    </section>

    <div className="native-stock-actions">
      {stage === "district" ? <button type="button" disabled={!selected || selected.maximum <= 0 || pending} onClick={onChoose} aria-label="Choose district">A</button>
        : <button type="button" disabled={quantity <= 0 || pending} onClick={onSubmit} aria-label={`${mode === "buy" ? "Buy" : "Sell"} ${quantity} stocks`}>A</button>}
      <button type="button" disabled={pending} onClick={onBack} aria-label={stage === "quantity" ? "Back to districts" : mode === "liquidate" ? "Back to asset choice" : "Cancel"}>B</button>
    </div>
  </FinanceCanvas>;
}
