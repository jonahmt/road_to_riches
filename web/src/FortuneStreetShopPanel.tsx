import { fortuneStreetShopRank } from "./fortuneStreetBoard";
import type { CSSProperties } from "react";
import type { SquareInfo } from "./protocol";
import "./fortuneStreetShopPanel.css";

const images = import.meta.glob<string>("../../.runtime/fortune-street-game-art/{shop-*,rank}.png", {
  eager: true, query: "?url", import: "default",
});
const files = new Map(Object.entries(images).map(([path, image]) => [path.split("/").at(-1), image]));
const dictionaries = import.meta.glob<Record<string, string>>("../../.runtime/fortune-street-game-art/shop-names.json", {
  eager: true, import: "default",
});
const names = Object.values(dictionaries).at(0);
export const hasFortuneStreetShopPanel = !!names && files.has("shop-1.png");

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
        <div className="original-shop-rank" style={{ backgroundImage: `url("${files.get("rank.png")}")` }} aria-label={`Rank ${rank}`}>{"★".repeat(rank)}</div>
        <img src={files.get(`shop-${rank}.png`)} alt="" />
      </div>
      <div className="original-shop-values"><div>{name}</div><dl>
        <dt>Shop value</dt><dd>{square.shop_current_value}<small>G</small></dd>
        <dt>Shop prices</dt><dd>{price}<small>G</small></dd>
        {square.property_owner !== null && <><dt>Max. capital</dt><dd>{capital}<small>G</small></dd></>}
      </dl></div>
    </div>
  </section>;
}
