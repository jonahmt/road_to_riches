import type { CSSProperties } from "react";
import type { GameState, PlayerState } from "../protocol";
import type { NegotiationPlayerChoice, TradePlayerChoice } from "../shopNegotiation";
import { formatGold as gold, netWorth, stockValue } from "../format";
import { currentShopRent, remainingShopCapital } from "../shopQuotes";
import { adjustedRent, closedShopTurns, rankOf } from "../shopStatusPresentation";
import { districtLabel } from "../stockOverlay";
import { team } from "./Locator";
import { Portrait } from "./Portrait";

const banner = (id:number) => ({ "--banner":team[id % team.length] } as CSSProperties);
const amount = (n:number) => (n>0 ? "+" : "") + gold(n);
const player = (id:number, local:number|null) => id===local ? "You" : "Player " + id;
// A six-digit balance and its grouping separator can exceed the narrow
// portrait columns. Keep the full amount, including any sign.
const compact = (n:number) => Math.abs(n)>=100_000 || undefined;

function House() {
  return <svg className="cc-house" viewBox="0 0 48 44" aria-hidden="true" stroke="#111d32" strokeWidth="2" strokeLinejoin="round">
    <path fill="#ffecba" d="M7 15H41V41H7Z"/>
    <path fill="var(--banner)" d="M4 18L11 4H37L44 18V23Q40 28 34 23Q29 28 24 23Q18 28 14 23Q9 28 4 23Z"/>
    <path fill="#324966" d="M12 29H23V36H12ZM29 29H36V41H29Z"/>
    <path fill="#fff4cf" stroke="none" d="M16 6H21L19 18H12ZM27 6H32L36 18H29Z"/>
  </svg>;
}

function Funds({state,ids,local}:{state:GameState;ids:number[];local:number|null}) {
  return <div className="cc-funds">{ids.map(id=>{
    const who=state.players.find(p=>p.player_id===id);
    if (!who) return null;
    return <section key={id} style={banner(id)}>
      <b><Portrait index={id}/>{player(id,local)}</b>
      <dl>{balances(state,who).map(([label,value])=>
        <div key={label}><dt>{label}</dt><dd data-compact={compact(value)}>{gold(value)}</dd></div>)}</dl>
    </section>;
  })}</div>;
}

function balances(state:GameState,who:PlayerState): [string,number][] {
  return [["Stocks",stockValue(state,who)],["Ready cash",who.ready_cash],["Net worth",netWorth(state,who)]];
}

interface PartnerProps {
  state: GameState;
  choices: (NegotiationPlayerChoice | TradePlayerChoice)[];
  pending: boolean;
  onChoose: (id:number) => void;
}

export function PartnerOptions({state,choices,pending,onChoose}:PartnerProps) {
  if (!choices.length) return null;
  return <div className="trade-player-options cc-partners">
    {choices.map(choice=>{
      const who=state.players.find(p=>p.player_id===choice.playerId);
      if (!who) return null;
      const count="properties" in choice ? choice.properties.length : null;
      const rows=balances(state,who);
      const name="Player "+choice.playerId;
      const holdings=count===null ? "" : count+(count===1 ? " property" : " properties");
      return <button key={choice.playerId} type="button" className="secondary"
        style={banner(choice.playerId)} disabled={pending} onClick={()=>onChoose(choice.playerId)}
        aria-label={[name,...rows.map(([label,n])=>label+" "+gold(n)),holdings].filter(Boolean).join(", ")}>
        <strong>{name}</strong>
        <Portrait index={choice.playerId}/>
        {rows.map(([label,n])=><span key={label} data-compact={compact(n)}>{gold(n)}</span>)}
        {holdings && <small>{holdings}</small>}
      </button>;
    })}
    <div aria-hidden="true"><span>Stocks</span><span>Cash</span><span>Total</span></div>
  </div>;
}

interface ExchangeProps {
  state: GameState;
  local: number|null;
  proposer: number;
  target: number;
  offered: number[];
  requested: number[];
  goldOffer: number;
}

// Offer signs are from the proposer’s side on the wire. Each column is
// calculated from its own player's perspective. No ownership is changed here.
export function ExchangeTerms({state,local,proposer,target,offered,requested,goldOffer}:ExchangeProps) {
  const value = (id:number)=>state.board.squares.find(s=>s.id===id)?.shop_current_value ?? 0;
  const total = (ids:number[]) => ids.reduce((n,id)=>n+value(id),0);
  return <>
    <div className="cc-pair">
      {[proposer,target].map((id,index)=>{
        const own=index?requested:offered, other=index?offered:requested;
        const funds=index?goldOffer:-goldOffer;
        const balance=total(other)-total(own)+funds;
        return <article key={id} style={banner(id)}>
          <header><b>{player(id,local)}</b>{own.map(square=>
            <span key={square}><House/>#{square} · {gold(value(square))}</span>)}</header>
          <dl>
            <div><dt>Offered property</dt><dd>{gold(total(own))}</dd></div>
            <div><dt>Requested property</dt><dd>{gold(total(other))}</dd></div>
            <div><dt>Supplementary funds</dt><dd data-compact={compact(funds)}>{amount(funds)}</dd></div>
            <div><dt>Balance</dt><dd data-compact={compact(balance)}>{amount(balance)}</dd></div>
          </dl>
        </article>;
      })}
    </div>
    <Funds state={state} local={local} ids={[proposer,target]}/>
  </>;
}

interface ShopProps {
  state: GameState;
  local: number|null;
  squareId: number;
  price: number;
  parties?: number[];
}

export function ShopTerms({state,local,squareId,price,parties}:ShopProps) {
  const square=state.board.squares.find(s=>s.id===squareId);
  if (!square) return null;
  const rent=currentShopRent(state,square);
  const value=square.shop_current_value ?? 0;
  // A liquidation lot has already reverted to the bank. The current seller
  // is still excluded from bidding by the server.
  const seller=square.property_owner ?? state.players[state.current_player_index]?.player_id;
  const bidders=state.players.filter(p=>!p.bankrupt && p.player_id!==seller);
  return <>
    <article className="cc-shop" style={banner(square.property_owner??0)}>
      <header>{parties?"Purchase price":"Starting price"}<b data-compact={compact(price)}>{gold(price)}<small>G</small></b></header>
      <h3>{square.property_district!=null?districtLabel(square.property_district):"Property"} · #{squareId}</h3>
      <div>
        <span><small>{"★".repeat(rankOf(rent))}</small><House/></span>
        <dl>
          <dt>Shop value</dt><dd>{gold(value)}G</dd>
          <dt>Shop price</dt><dd>{closedShopTurns(square.statuses)!==null?"Closed":gold(adjustedRent(square,rent))+"G"}</dd>
          <dt>Max. capital</dt><dd>{gold(remainingShopCapital(state,square))}G</dd>
        </dl>
      </div>
      {!!parties && value>0 && <output>× {(price/value).toFixed(1)}</output>}
    </article>
    {parties ? <Funds state={state} local={local} ids={parties}/> :
      <div className="cc-bidders">
        <div><span>Stocks</span><span>Ready cash</span><span>Net worth</span></div>
        {bidders.map(p=><section key={p.player_id} style={banner(p.player_id)}>
          <b><Portrait index={p.player_id}/>{player(p.player_id,local)}</b>
          {balances(state,p).map(([name,value])=><span aria-label={name+" "+value} key={name}>{gold(value)}</span>)}
        </section>)}
      </div>}
  </>;
}

export function TargetFace({id}:{id:number}) {
  return <span className="cc-face" style={banner(id)}><Portrait index={id}/></span>;
}
