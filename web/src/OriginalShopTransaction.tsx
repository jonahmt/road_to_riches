import { useId } from "react";
import { originalShopStorefrontArt } from "./assets/gameAssetPack";
import { OriginalGoldToken, OriginalOwnershipMark, type OriginalGameVariant } from "./OriginalGameOverlays";
import { formatGold, squareName } from "./format";
import type { GameState, SquareInfo } from "./protocol";
import { districtLabel } from "./stockOverlay";
import "./originalShopTransaction.css";

export type OriginalShopVariant = OriginalGameVariant;
export type OriginalShopArt = "storefront" | "mark";

interface OriginalShopTransactionProps {
  variant?: OriginalShopVariant;
  art?: OriginalShopArt;
  state: GameState;
  square: SquareInfo;
  actorId: number;
  price: number;
  responsePending: boolean;
  onDecision: (buy: boolean) => void;
  visitingFee?: number;
  capital?: number;
  settled?: {
    ownerName?: string;
    cashBefore: number;
    cashAfter: number;
  };
}

function Gold({ value }: { value: number }) {
  return <span className="deed-gold">
    {formatGold(value)}<OriginalGoldToken />
  </span>;
}

export function OriginalShopArtwork({ art }: { art: OriginalShopArt }) {
  const storefront = art === "storefront" ? originalShopStorefrontArt() : undefined;
  return <div className="deed-storefront" aria-hidden="true">
    {storefront ? <img src={storefront} alt="" /> : <div className="deed-shop-mark">
      <span className="deed-shop-mark-awning" />
      <span className="deed-shop-mark-building" />
    </div>}
  </div>;
}

export function OriginalShopTransaction({
  state, square, actorId, price, responsePending, onDecision, visitingFee, capital, settled,
  variant = "merchant", art = "storefront",
}: OriginalShopTransactionProps) {
  const titleId = useId();
  const storefront = art === "storefront" ? originalShopStorefrontArt() : undefined;
  const district = square.property_district;
  const buyer = state.players.find((player) => player.player_id === actorId);
  const cashBefore = settled?.cashBefore ?? buyer?.ready_cash;
  const cashAfter = settled?.cashAfter ?? (cashBefore === undefined ? undefined : cashBefore - price);
  const fee = visitingFee ?? square.shop_base_rent;
  const owner = settled?.ownerName ?? `Player ${actorId + 1}`;

  return <section
    className={`original-game-ui original-shop-deed${settled ? " is-settled" : ""}`}
    data-variant={variant}
    data-shop-art={storefront ? "storefront" : "mark"}
    role={settled ? "status" : "dialog"}
    aria-modal={settled ? undefined : true}
    aria-labelledby={titleId}
    aria-busy={responsePending}
  >
    <h2 className="original-game-pane deed-question" id={titleId}>{settled ? "Shop acquired" : "Buy this shop?"}</h2>
    {settled ? <div className="original-game-pane deed-owner">
      <OriginalOwnershipMark />
      <dl><dt>New owner</dt><dd>{owner}</dd></dl>
    </div> : <div className="original-game-pane deed-actions">
      <button type="button" className="original-choice-row" disabled={responsePending} onClick={() => onDecision(true)}>Buy shop</button>
      <button type="button" className="original-choice-row" disabled={responsePending} onClick={() => onDecision(false)}>Pass</button>
    </div>}
    <section className="original-game-pane deed-property" aria-label="Shop details">
      <header className="deed-property-heading">
        {district !== null && <span>{districtLabel(district)}</span>}
        <h3>{squareName(square)}</h3>
      </header>
      <OriginalShopArtwork art={art} />
      <dl className="deed-facts">
        <div className="deed-price">
          <dt>{settled ? "Price paid" : "Purchase price"}</dt>
          <dd><Gold value={price} /></dd>
        </div>
        {fee !== null && <div>
          <dt>{visitingFee === undefined ? "Base visiting fee" : "Visiting fee"}</dt>
          <dd><Gold value={fee} /></dd>
        </div>}
        {capital !== undefined && <div>
          <dt>Max. capital</dt>
          <dd><Gold value={capital} /></dd>
        </div>}
      </dl>
    </section>
    {(cashBefore !== undefined && cashAfter !== undefined) && <dl className="original-game-pane deed-cash" aria-label="Buyer cash">
      <div><dt>{settled ? "Previous cash" : "Ready cash"}</dt><dd><Gold value={cashBefore} /></dd></div>
      <div><dt>{settled ? "Ready cash" : "Cash after purchase"}</dt><dd><Gold value={cashAfter} /></dd></div>
    </dl>}
  </section>;
}
