import { CommerceStage } from "./CommerceStage";
import { currentShopRent, remainingShopCapital } from "./shopEconomics";
import { useEffect, useId, useState, type CSSProperties, type ReactNode } from "react";
import { NativeBitmapText } from "./NativeBitmapText";

import { characterForPlayer } from "./board3d/fortuneStreetCharacterRoster";
import { formatGold, stockValue } from "./format";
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
  useEffect(() => setValue(String(minimum)), [request.player_id, minimum]);
  const bid = Number(value);
  const valid = value !== "" && Number.isSafeInteger(bid) && bid >= minimum && bid <= cash;
  const square = state?.board.squares.find(item => item.id === Number(request.data.square_id));
  const ids = request.data.bidder_ids;
  const activePlayers = state?.players.filter(player => Array.isArray(ids)
    ? ids.includes(player.player_id) : !player.bankrupt && player.player_id !== square?.property_owner) ?? [];
  const observer = request.data.observing === true;
  const price = square && state ? currentShopRent(state, square) : 0;
  const leader = request.data.highest_bidder;
  const shopValue = square?.shop_current_value ?? square?.shop_base_value ?? 0;
  const rank = fortuneStreetShopRank(price);
  const rankArt = shopRankArt(rank);
  const shopName = shopNames()?.[String(square?.shop_base_value)] ?? `Shop #${square?.id ?? ""}`;
  return <CommerceStage className="native-auction-overlay" layout="video-reference-23m37" label="Shop auction">
    <section className="native-auction-shop">
      <div className="native-auction-opening"><span className="native-auction-start-label"><NativeBitmapText text="Starting" size={15}/><NativeBitmapText text="price" size={15}/></span><strong>{formatGold(Number(request.data.opening_bid ?? minimum))}<i>G</i></strong></div>
      <h2>{districtLabel(square?.property_district ?? -1)}</h2>
      <div className="native-auction-shop-card">
        <div className="native-auction-shop-model">
          <span className="native-auction-rank" aria-label={`Rank ${rank}`}>{"★".repeat(rank)}</span>
          {rankArt && <img src={rankArt} alt=""/>}
        </div>
        <div className="native-auction-shop-values">
          <strong>{shopName}</strong>
          <p><NativeBitmapText text="Shop value" size={13}/><b>{formatGold(shopValue)}G</b></p>
          <p><NativeBitmapText text="Shop prices" size={13}/><b>{formatGold(price)}G</b></p>
          {square && state && <p><NativeBitmapText text="Max. capital" size={13}/><b>{formatGold(remainingShopCapital(state, square))}G</b></p>}
        </div>
      </div>
    </section>
    <h2 className="native-auction-count" aria-label={`Bid ${request.data.bid_number ?? 1} of ${activePlayers.length}`}>{Number(request.data.bid_number ?? activePlayers.findIndex(p => p.player_id === request.player_id) + 1)}</h2>
    <section className="native-auction-bidders" aria-label="Eligible bidders">
      <div className="native-auction-stat-labels" aria-hidden="true"><span>Stocks</span><span>Ready cash</span><span>Total</span></div>
      <AuctionBidderFigures className="native-auction-figure-layer" bidders={activePlayers.map(player => ({
        playerId: player.player_id, active: player.player_id === request.player_id,
      }))}/>
      {activePlayers.map(player => {
        const portrait = nativePlayerPortrait(characterForPlayer(player.player_id)?.portraitKey);
        const color = TRODAIN_PLAYER_COLORS[player.player_id % TRODAIN_PLAYER_COLORS.length];
        const stockWorth = state ? stockValue(state, player) : 0;
        return <div key={player.player_id} className="native-auction-bidder" style={{"--bidder-color":color} as CSSProperties}>
          <span className={`native-auction-bidder-portrait ${auctionBidderFiguresAvailable() ? "has-figure" : ""}`}>{portrait ? <img src={portrait} alt=""/> : `P${player.player_id + 1}`}</span>
          {player.player_id === leader && <span className="native-auction-bubble leading-bid">{formatGold(Number(request.data.highest_bid))}G</span>}
          {player.player_id === request.player_id && !observer && <label className="native-auction-bubble">
            <input aria-label="Bid amount" type="number" min={minimum} max={cash}
              value={value} step="1" onChange={event => setValue(event.target.value)} disabled={pending}/>
          </label>}
          <dl><div><dt>Stocks</dt><dd>{stockWorth}</dd></div>
            <div><dt>Ready cash</dt><dd>{player.ready_cash}</dd></div>
            <div><dt>Total</dt><dd>{player.ready_cash + stockWorth}</dd></div></dl>
        </div>;
      })}
    </section>
    {!observer && <div className="native-auction-actions">
      <button type="button" disabled={pending || !valid} onClick={() => submit(bid)}>Place bid</button>
      <button type="button" disabled={pending} onClick={() => submit(null)} data-ui-back>Pass</button>
      {!valid && <span role="status">{cash < minimum ? "Insufficient ready cash. Pass to continue." : `Enter a whole-number bid from ${minimum}G to ${cash}G.`}</span>}
    </div>}
  </CommerceStage>;
}
