import type { CSSProperties } from "react";
import { formatGold } from "../format";
import { stockPrice, type GameState } from "../protocol";
import { districtLabel } from "../stockOverlay";
import { team } from "./Locator";
import { Portrait } from "./Portrait";

interface ShareStripProps {
  state: GameState;
  district: number;
  purchase?: { playerId?: number | null };
}

export function ShareStrip({state, district, purchase}: ShareStripProps) {
  const stock = state.stock.stocks.find(s => s.district_id === district);
  if (!stock) return null;
  const price = formatGold(stockPrice(stock));
  return <>
    {purchase && <div className="court-stock-line">
      <span>Share <b>{price}</b></span>
      {state.players.map(p => <span key={p.player_id} style={{borderColor:team[p.player_id]}}>
        {purchase.playerId === p.player_id ? "You" : "P" + p.player_id}<b>{p.owned_stock[district] ?? "–"}</b>
      </span>)}
    </div>}
    <section className="iv-shares" aria-label={districtLabel(district) + " holdings"}>
      <div className="iv-certificate" aria-label="Share price">
        <svg viewBox="0 0 44 32" aria-hidden="true">
          <path d="M2 2h40v28H2z" fill="#fff4d2" stroke="#18374d" strokeWidth="2"/>
          <path d="M5 9Q10 9 10 5H34Q34 9 39 9V23Q34 23 34 27H10Q10 23 5 23Z" fill="#bcdddb" stroke="#39747a"/>
          <path d="M11 13H33M13 16H31M16 19H28" stroke="#497979"/>
          <circle r="5" cx="32" cy="23" fill="#edac32" stroke="#945328"/>
        </svg>
        <b>{price}<small>G</small></b>
      </div>
      {state.players.map(p => <div key={p.player_id} style={{"--banner":team[p.player_id]} as CSSProperties}
        aria-label={"Player " + p.player_id + " owns " + (p.owned_stock[district] || 0) + " shares"}>
        <Portrait index={p.player_id}/><b>{p.owned_stock[district] || "–"}</b>
      </div>)}
    </section>
  </>;
}
