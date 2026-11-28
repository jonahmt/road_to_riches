import { useId } from "react";
import { OriginalGoldToken, type OriginalGameVariant } from "./OriginalGameOverlays";
import { formatGold, squareName } from "./format";
import { fortuneStreetShopRank } from "./fortuneStreetBoard";
import type { SquareInfo } from "./protocol";
import { districtLabel } from "./stockOverlay";
import "./originalShopTransaction.css";

export type OriginalShopVariant = OriginalGameVariant;
export type OriginalShopArt = "storefront" | "mark";

interface OriginalShopTransactionProps {
  variant?: OriginalShopVariant;
  art?: OriginalShopArt;
  square: SquareInfo;
  price: number;
  responsePending: boolean;
  onDecision: (buy: boolean) => void;
  visitingFee?: number;
  capital?: number;
  shopName?: string;
}

function Gold({ value }: { value: number }) {
  return <span className="deed-gold">
    {formatGold(value)}<OriginalGoldToken />
  </span>;
}

export function OriginalShopArtwork({ art, variant = "merchant" }: { art: OriginalShopArt; variant?: OriginalShopVariant }) {
  return <div className="deed-storefront" aria-hidden="true">
    {art === "storefront" ? <img className="deed-storefront-image"
      src={`/review-captures/${variant}-storefront.webp`} alt="" /> : <div className="deed-shop-mark">
      <span className="deed-shop-mark-awning" />
      <span className="deed-shop-mark-building" />
    </div>}
  </div>;
}

export function OriginalShopTransaction({
  square, price, responsePending, onDecision, visitingFee, capital, shopName,
  variant = "merchant", art = "storefront",
}: OriginalShopTransactionProps) {
  const titleId = useId();
  const district = square.property_district;
  const fee = visitingFee ?? square.shop_base_rent;
  const rank = fortuneStreetShopRank(square.shop_base_rent ?? 0);

  return <section
    className="original-game-ui original-shop-deed"
    data-variant={variant}
    data-shop-art={art}
    role="dialog"
    aria-modal="true"
    aria-labelledby={titleId}
    aria-busy={responsePending}
  >
    <h2 className="original-game-pane deed-question" id={titleId}>Buy this shop?</h2>
    <div className="original-game-pane deed-actions">
      <button type="button" className="original-choice-row" aria-label="Yes, buy this shop"
        disabled={responsePending} onClick={() => onDecision(true)}>Yes</button>
      <button type="button" className="original-choice-row" aria-label="No, decline purchase"
        disabled={responsePending} onClick={() => onDecision(false)}>No</button>
    </div>
    <section className="original-game-pane deed-property" aria-label="Shop details">
      <header className="deed-property-heading">
        {district !== null && <span>{districtLabel(district)}</span>}
      </header>
      <div className="deed-model-column">
        <div className="deed-shop-rank" aria-label={`Rank ${rank}`}>{"★".repeat(rank)}</div>
        <OriginalShopArtwork art={art} variant={variant} />
      </div>
      <dl className="deed-facts">
        <h3>{shopName ?? squareName(square)}</h3>
        <div className="deed-price">
          <dt>Shop value</dt>
          <dd><Gold value={square.shop_current_value ?? price} /></dd>
        </div>
        {fee !== null && <div>
          <dt>Shop prices</dt>
          <dd><Gold value={fee} /></dd>
        </div>}
        {capital !== undefined && <div>
          <dt>Max. capital</dt>
          <dd><Gold value={capital} /></dd>
        </div>}
      </dl>
    </section>
  </section>;
}
