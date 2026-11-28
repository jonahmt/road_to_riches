import { useId, useState, type CSSProperties, type ReactNode } from "react";
import { NativeBitmapText } from "./NativeBitmapText";
import { FinanceCanvas } from "./FortuneStreetFinanceFrame";
import { characterForPlayer } from "./board3d/fortuneStreetCharacterRoster";
import { formatGold } from "./format";
import { TRODAIN_PLAYER_COLORS } from "./fortuneStreetBoard";
import { fortuneStreetShopRank } from "./fortuneStreetBoard";
import { shopNames, shopRankArt } from "./assets/gameAssetPack";
import { nativePlayerPortrait } from "./nativeGameUiAssets";
import { districtLabel } from "./stockOverlay";
import { AuctionBidderFigures, auctionBidderFiguresAvailable } from "./AuctionBidderFigures";
import type { GameState, InputRequest } from "./protocol";
import "./nativeAuctionBid.css";

export function FinanceChoice({ prompt, actions, children, spatial = false }: {
  prompt: string;
  actions: { label: string; choose: () => void; disabled?: boolean; back?: boolean }[];
  children?: ReactNode;
  spatial?: boolean;
}) {
  const id = useId();
  return <section className="tile-decision native-finance-choice" role={spatial ? "group" : "dialog"}
    aria-modal={spatial ? undefined : true} aria-labelledby={id} data-ui-scope>
    <h2 className="wii-message-strip" id={id}>{prompt.split("\n").map(line =>
      <span key={line} className="native-finance-line"><NativeBitmapText text={line} referenceHeight={20}/></span>)}</h2>
    {children}
    <div className="tile-decision-actions">{actions.map(action =>
      <button type="button" key={action.label} disabled={action.disabled} onClick={action.choose}
        data-ui-back={action.back || undefined}><NativeBitmapText text={action.label} referenceHeight={20}/></button>)}</div>
  </section>;
}

export function NativeAuctionBid({ request, state, pending, submit }: {
  request: InputRequest; state: GameState | null; pending: boolean; submit: (amount: number | null) => void;
}) {
  const minimum = Number(request.data.min_bid), cash = Number(request.data.cash);
  const [value, setValue] = useState(String(minimum));
  const bid = Number(value);
  const valid = value !== "" && Number.isSafeInteger(bid) && bid >= minimum && bid <= cash;
  const square = state?.board.squares.find(item => item.id === Number(request.data.square_id));
  const activePlayers = state?.players.filter(player => !player.bankrupt && player.player_id !== square?.property_owner) ?? [];
  const shopValue = square?.shop_current_value ?? square?.shop_base_value ?? 0;
  const rank = fortuneStreetShopRank(square?.shop_base_rent ?? 0);
  const rankArt = shopRankArt(rank);
  const shopName = shopNames()?.[String(square?.shop_base_value)] ?? `Shop #${square?.id ?? ""}`;
  return <FinanceCanvas className="native-auction-overlay" layout="video-reference-23m37" label="Blind shop auction">
    <section className="native-auction-shop">
      <div className="native-auction-opening"><NativeBitmapText text="Starting price" size={15}/><strong>{formatGold(minimum)}<i>G</i></strong></div>
      <h2>{districtLabel(square?.property_district ?? -1)}</h2>
      <div className="native-auction-shop-card">{rankArt && <img src={rankArt} alt=""/>}<strong>{shopName}</strong></div>
      <p><NativeBitmapText text="Shop value" size={13}/><b>{formatGold(shopValue)}G</b></p>
      <p><NativeBitmapText text="Shop prices" size={13}/><b>{formatGold(square?.shop_base_rent ?? 0)}G</b></p>
    </section>
    <section className="native-auction-bidders" aria-label="Eligible bidders">
      <div className="native-auction-stat-labels" aria-hidden="true"><span>Stocks</span><span>Ready cash</span><span>Total</span></div>
      <AuctionBidderFigures className="native-auction-figure-layer" bidders={activePlayers.map(player => ({
        playerId: player.player_id, active: player.player_id === request.player_id,
      }))}/>
      {activePlayers.map(player => {
        const portrait = nativePlayerPortrait(characterForPlayer(player.player_id)?.portraitKey);
        const color = TRODAIN_PLAYER_COLORS[player.player_id % TRODAIN_PLAYER_COLORS.length];
        const stockWorth = Object.entries(player.owned_stock).reduce((sum, [district, amount]) => {
          const price = state?.stock.stocks.find(item => item.district_id === Number(district));
          return sum + amount * ((price?.value_component ?? 0) + (price?.fluctuation_component ?? 0));
        }, 0);
        return <div key={player.player_id} className="native-auction-bidder" style={{"--bidder-color":color} as CSSProperties}>
          <span className={`native-auction-bidder-portrait ${auctionBidderFiguresAvailable() ? "has-figure" : ""}`}>{portrait ? <img src={portrait} alt=""/> : `P${player.player_id + 1}`}</span>
          {player.player_id === request.player_id && <label className="native-auction-bubble">
            <span className="visually-hidden">Your blind bid</span><input aria-label="Bid amount" type="number" min={minimum} max={cash}
              value={value} step="1" onChange={event => setValue(event.target.value)} disabled={pending}/>
          </label>}
          <dl><div><dt>Stocks</dt><dd>{stockWorth}</dd></div>
            <div><dt>Ready cash</dt><dd>{player.ready_cash}</dd></div>
            <div><dt>Total</dt><dd>{player.ready_cash + stockWorth}</dd></div></dl>
        </div>;
      })}
    </section>
    <div className="native-auction-actions">
      <button type="button" disabled={pending || !valid} onClick={() => submit(bid)}>Place bid</button>
      <button type="button" disabled={pending} onClick={() => submit(null)} data-ui-back>Pass</button>
      {!valid && <span role="status">Enter a whole-number bid from {minimum}G to {cash}G.</span>}
    </div>
  </FinanceCanvas>;
}
