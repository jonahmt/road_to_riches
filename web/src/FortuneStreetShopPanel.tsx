import { fortuneStreetShopRank } from "./fortuneStreetBoard";
import type { CSSProperties } from "react";
import type { SquareInfo } from "./protocol";
import "./fortuneStreetShopPanel.css";
import { shopRankArt, shopNames, uiAsset } from "./assets/gameAssetPack";

const names = shopNames();
export const hasFortuneStreetShopPanel = !!names && !!shopRankArt(1);

export function FortuneStreetShopPanel({ square, price, capital }: { square: SquareInfo; price: number; capital: number }) {
  const rank = fortuneStreetShopRank(price);
  const name = names?.[String(square.shop_base_value)] ?? `Shop #${square.id}`;
  const district = String.fromCharCode(65 + (square.property_district ?? 0));
  const ownerHue = [210, 358, 322, 52][square.property_owner ?? -1];
  return <section className={`panel square-panel shop-context original-shop ${square.property_owner === null ? "is-unowned" : "is-owned"}`}
    style={ownerHue === undefined ? undefined : { "--original-shop-owner-hue": `${ownerHue}deg` } as CSSProperties}
    aria-label={`${name}, District ${district}`}>
    <div className="original-shop-district">District {district}</div>
    <div className="original-shop-information">
      <div className="original-shop-model">
        <div className="original-shop-rank" style={uiAsset("shop.rank.frame") ? { backgroundImage: `url("${uiAsset("shop.rank.frame")}")` } : undefined} aria-label={`Rank ${rank}`}>{"★".repeat(rank)}</div>
        {shopRankArt(rank) ? <img src={shopRankArt(rank)} alt="" /> : null}
      </div>
      <div className="original-shop-values"><div>{name}</div><dl>
        <dt>Shop value</dt><dd>{square.shop_current_value}<small>G</small></dd>
        <dt>Shop prices</dt><dd>{price}<small>G</small></dd>
        {square.property_owner !== null && <><dt>Max. capital</dt><dd>{capital}<small>G</small></dd></>}
      </dl></div>
    </div>
  </section>;
}
