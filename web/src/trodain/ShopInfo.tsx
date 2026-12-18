import { useEffect, useEffectEvent, useRef } from "react";
import { DISTRICT_COLORS } from "../boardColors";
import { formatGold } from "../format";
import { stockPrice, type GameState, type SquareInfo } from "../protocol";
import { closedShopTurns } from "../shopStatusPresentation";
import { districtLabel } from "../stockOverlay";
import { adjustedRent, ownerColors, rankOf } from "./models";

interface ShopInfoProps {
  state:GameState;
  playerId?:number|null;
  square:SquareInfo;
  rent:number;
  buying:boolean;
  investing?:boolean;
  capital?:number;
  draw:(canvas:HTMLCanvasElement,id:number)=>void;
  dismiss?:()=>void;
}

export function ShopInfo({ state, playerId, square, rent, buying, investing, capital, draw, dismiss }:ShopInfoProps) {
  const picture=useRef<HTMLCanvasElement>(null);
  const district=square.property_district!;
  const stock=state.stock.stocks.find(s=>s.district_id===district);
  const owner=square.property_owner;
  const rank=rankOf(rent);
  const paint=useEffectEvent(()=>{
    if(picture.current)draw(picture.current,square.id);
  });
  useEffect(()=>{
    // Court refreshes its shop meshes in a parent effect during this commit.
    const frame=requestAnimationFrame(()=>paint());
    return ()=>cancelAnimationFrame(frame);
  },[square.id,rank,owner]);
  return <aside className="court-shop" data-investing={investing||undefined} aria-label="Shop information">
    {buying&&stock&&<div className="court-stock-line">
      <span>Share <b>{formatGold(stockPrice(stock))}</b></span>
      {state.players.map(p=><span key={p.player_id} style={{borderColor:ownerColors[p.player_id]}}>
        {playerId===p.player_id?"You":"P"+p.player_id}<b>{p.owned_stock[district]??"–"}</b>
      </span>)}
    </div>}
    <header style={{borderColor:DISTRICT_COLORS[district]}}>
      {districtLabel(district)}
      <span>Shop #{square.id}</span>
      {dismiss&&<button type="button" onClick={dismiss} aria-label="Close shop information">×</button>}
    </header>
    <div className="court-shop-info">
      <figure>
        <figcaption aria-label={"Level "+rank}>{"★".repeat(rank)}</figcaption>
        <canvas key={[square.id,rank,owner].join("/")} width="180" height="158" ref={picture} aria-hidden="true"/>
      </figure>
      <dl>
        <dt>Shop value</dt><dd>{formatGold(square.shop_current_value)}</dd>
        <dt>Shop price</dt><dd>{closedShopTurns(square.statuses)!==null?"Closed":formatGold(adjustedRent(square,rent))}</dd>
        {owner!==null&&capital!=null&&<><dt>Max. capital</dt><dd>{formatGold(capital)}</dd></>}
      </dl>
    </div>
    {owner!==null&&!investing&&<footer style={{borderColor:ownerColors[owner]}}>{playerId===owner?"You":"Player "+owner}</footer>}
  </aside>;
}
