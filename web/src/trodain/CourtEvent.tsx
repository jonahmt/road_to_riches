import { useEffect, useRef, useState, type CSSProperties, type ReactNode } from "react";
import { formatGold as gold, readableType } from "../format";
import { SUIT_COLORS } from "../boardColors";
import { rentPaymentFacts } from "../paymentPresentation";
import { stockPriceChangeFacts } from "../stockPricePresentation";
import { districtLabel } from "../stockOverlay";
import type { PresentationState } from "../presentationQueue";
import type { GameState } from "../protocol";
import { Knight } from "./TrodainHud";
import { team, suitMarks } from "./Locator";
import { VentureReveal } from "./VentureReveal";
import "./ceremony.css";

interface Props {
  presentation: PresentationState;
  assignedPlayerId: number|null;
  state: GameState;
  onContinue: () => void;
}

const signed=(n:number)=>(n>0?"+":"")+gold(n);
const banner=(id:number)=>({"--banner":team[id%team.length]} as CSSProperties);

function Rank({value,bright=false}:{value:number;bright?:boolean}) {
  return <span className={"ce-rank"+(bright?" ce-new":"")}>
    <small>Level</small><b>{value}</b>
  </span>;
}

function Suits(){
  return <div className="ce-suits" aria-hidden="true">
    {(Object.keys(suitMarks) as (keyof typeof suitMarks)[]).map(suit=>
      <svg key={suit} viewBox="-5 -5 30 30" fill={SUIT_COLORS[suit]}>
        <circle cx="10" cy="10" r="14" stroke="#182741" strokeWidth="1.5" fill="#ffd782"/>
        <circle cx="10" cy="10" r="12" stroke="#a36932" fill="#182741"/>
        <path d={suitMarks[suit]} stroke="#ffe5a9" strokeWidth=".6"/>
      </svg>)}
  </div>;
}

export function Promotion({data,mine,salary,id}:{data:PresentationState["data"];mine:boolean;salary:boolean;id:number}){
  const level=Number(data.previous_level??1);
  const next=Number(data.next_level??level+1);
  const who=mine?"You":"Player "+id;
  const rows=[
    ["Base salary","base_bonus"],["Level bonus","level_bonus"],
    ["Shop bonus","shop_bonus"],["Comeback bonus","comeback_bonus"],
  ];
  return salary ? <>
    <span className="ce-kicker">Level {next} · Royal bank</span>
    <h2 id="ce-title">{mine?"Your salary":who+"’s salary"}</h2>
    <dl className="ce-salary">
      {rows.map(([label,key])=><div key={key}><dt>{label}</dt><dd>{signed(Number(data[key]??0))}</dd></div>)}
      <div className="ce-total"><dt>Total promotion salary</dt><dd>{signed(Number(data.total_bonus))}</dd></div>
    </dl>
    <div className="ce-cash">Ready cash <b>{gold(Number(data.ready_cash_after))}</b></div>
  </> : <>
    <Suits/>
    <span className="ce-kicker">Royal bank</span>
    <h2 id="ce-title">Promotion!</h2>
    <p>{who} returned to the bank with all four suits.</p>
    <div className="ce-rise" aria-label={`Level ${level} to Level ${next}`}>
      <Rank value={level}/><span className="ce-arrow" aria-hidden="true">→</span><Rank value={next} bright/>
    </div>
  </>;
}

function Party({id,me}:{id:number;me:number|null}){
  return <span className="ce-party" style={banner(id)}>
    <Knight index={id}/>{id===me?"You":"Player "+id}
  </span>;
}

export default function CourtEvent({presentation:p,assignedPlayerId:me,state,onContinue}:Props){
  const dialog=useRef<HTMLDivElement>(null);
  const [showSalary,setSalary]=useState(false);
  const {type,data,playerId}=p;
  const promotion=type==="promotion_completed";
  // Only the player at the bank can turn the page before a remote roll resumes.
  const salary=promotion&&(showSalary||playerId!==me);
  const venture=type==="venture_card_revealed";
  const mine=!p.requiresAcknowledgment||playerId===me;
  const enabled=mine&&!p.acknowledgmentPending;
  const advance=()=>{
    if(!enabled)return;
    if(promotion&&!salary)setSalary(true);
    else onContinue();
  };
  useEffect(()=>{
    function focusDialog(){
      const panel=dialog.current;
      if(!panel)return;
      // Waiting players have no enabled button. Keep focus on the dialog itself.
      (panel.querySelector<HTMLButtonElement>("button:enabled")??panel).focus({preventScroll:true});
    }
    if(document.body.dataset.gameplayHotkeysSuppressed!=="true"&&!dialog.current?.contains(document.activeElement))focusDialog();
    function key(event:KeyboardEvent){
      if(event.altKey||event.metaKey||event.ctrlKey||document.body.dataset.gameplayHotkeysSuppressed==="true")return;
      if(event.key==="Tab"&&dialog.current){
        event.preventDefault();event.stopImmediatePropagation();
        focusDialog();
        return;
      }
      if(!/^( |Enter|[wasd]|Escape|Arrow\w+)$/i.test(event.key))return;
      event.preventDefault();event.stopImmediatePropagation();
      if(!event.repeat&&(event.key===" "||event.key==="Enter"))advance();
    }
    window.addEventListener("keydown",key,true);
    return ()=>window.removeEventListener("keydown",key,true);
  });
  let body:ReactNode;
  if(promotion){
    body=<Promotion data={data} mine={playerId===me} id={playerId} salary={salary}/>;
  }else if(type==="rent_payment"){
    const pay=rentPaymentFacts(data,playerId);
    body=<>
      <span className="ce-kicker">Shop payment · Square #{pay.squareId}</span>
      <h2 id="ce-title" className="ce-payment">
        <Party id={pay.payerId} me={me}/><span className="ce-arrow">→</span><Party id={pay.ownerId} me={me}/>
      </h2>
      <strong className="ce-amount">{gold(pay.rentAmount)}<small>G</small></strong>
      {!!pay.commissions?.length&&<div className="ce-payouts"><b>Commissions</b>
        {pay.commissions.map(c=><span key={c.playerId}>{c.playerId===me?"You":"Player "+c.playerId} · {c.percent}% <b>{signed(c.amount)}</b></span>)}</div>}
      {!!pay.dividends.length&&<div className="ce-payouts"><b>Stock dividends</b>
        {pay.dividends.map(d=><span key={d.playerId}>{d.playerId===me?"You":"Player "+d.playerId} <b>{signed(d.amount)}</b></span>)}</div>}
    </>;
  }else if(type==="stock_price_changed"){
    const market=stockPriceChangeFacts(data,playerId);
    const up=market.delta>0;
    body=<>
      <span className="ce-kicker">Stock exchange</span>
      <h2 id="ce-title">{districtLabel(market.districtId)} stock price {up?"rises":"falls"}!</h2>
      <div className="ce-prices" aria-label={market.oldPrice+" to "+market.newPrice}>
        {gold(market.oldPrice)}<small>G</small><span className="ce-arrow">→</span>
        <strong>{gold(market.newPrice)}<small>G</small></strong>
      </div>
      <div className="ce-holdings">
        <div><span/><b>Shares</b><b>{up?"Profit":"Loss"}</b></div>
        {state.players.map(player=>{
          const id=player.player_id,holding=market.holdings.find(row=>row.playerId===id);
          return <div key={id} style={banner(id)} aria-label={id===me?"You":"Player "+id}>
            <span><Knight index={id}/>{id===me?"You":"P"+id}</span>
            <b>{gold(holding?.quantity??0)}</b><strong>{signed(holding?.valueChange??0)}</strong>
          </div>;
        })}
      </div>
    </>;
  }else if(venture)body=<VentureReveal data={data}/>;
  else body=<><span className="ce-kicker">Game Event</span><h2 id="ce-title">{readableType(type)}</h2>
    {typeof data.description==="string"&&<p>{data.description}</p>}</>;
  return <div className={"ce-overlay"+(promotion?" ce-promotion":"")+(venture?" ce-venture":"")}
    role="dialog" aria-modal="true" ref={dialog} tabIndex={-1} aria-labelledby={venture?"venture-card-title":"ce-title"}>
    <section className="ce-dialog" key={salary?"salary":type} style={banner(playerId)}>
      {body}
      <button className="ce-continue" type="button" onClick={advance} disabled={!enabled} autoFocus={enabled}>
        {enabled?<><kbd>Space</kbd> {promotion&&!salary?"View salary":"Continue"}</>:
          p.acknowledgmentPending?"Continuing…":"Waiting for Player "+playerId+"…"}
      </button>
    </section>
  </div>;
}
