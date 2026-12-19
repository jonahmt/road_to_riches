import { useEffect, useEffectEvent, useId, useRef, useState, type CSSProperties, type ReactNode } from "react";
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
import { gameClock } from "./gameClock";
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
    <header className="ce-bank-title">
      <span className="ce-kicker">Level {next} · Royal bank</span>
      <h2 id="ce-title">{mine?"Your salary":who+"’s salary"}</h2>
    </header>
    <dl className="ce-salary">
      {rows.map(([label,key])=><div key={key}><dt>{label}</dt><dd>{signed(Number(data[key]??0))}</dd></div>)}
      <div className="ce-total"><dt>Total promotion salary</dt><dd>{signed(Number(data.total_bonus))}</dd></div>
    </dl>
    <div className="ce-cash">Ready cash <b>{gold(Number(data.ready_cash_after))}</b></div>
  </> : <>
    <Suits/>
    <p>{who} returned to the bank with all four suits.</p>
    <h2 id="ce-title">Promotion!</h2>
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

// Sweep across the shops during the camera pan. Use a fixed arrangement so a
// state sync cannot reposition notes that are already in flight.
function MarketSweep(){
  const id=useId();
  const notes=[[-205,54,-22],[-100,-7,15],[-18,84,-12],[94,29,21],[196,54,-20]];
  const sparks=[[-246,34],[-189,8],[-152,75],[-128,-25],[-56,16],[3,70],
    [48,-35],[82,56],[137,8],[171,81],[224,9],[252,37]];
  return <svg className="ce-market-sweep" aria-hidden="true" viewBox="-400 -240 800 480">
    <defs>
      <radialGradient id={id+"-light"}>
        <stop stopColor="#fffbd2"/><stop offset=".37" stopColor="#ffcf43" stopOpacity=".8"/>
        <stop offset="1" stopColor="#faaa13" stopOpacity="0"/>
      </radialGradient>
      <g id={id+"-spark"}>
        <circle r="36" fill={"url(#"+id+"-light)"}/>
        <path d="M0-30Q3-3 20 0Q3 3 0 30Q-3 3-20 0Q-3-3 0-30Z" fill="#fffdeb" stroke="#ffdf66"/>
      </g>
      <g id={id+"-bond"} stroke="#16263d" strokeLinejoin="round">
        <path d="M-29-14Q-13-21 3-16T29-16V15Q14 21-2 16T-29 17Z" strokeWidth="2" fill="#ffe7a4"/>
        <path d="M-25-11Q-11-16 2-12T25-11V12Q15 16-2 12T-25 12Z" fill="none" stroke="#a06426"/>
        <path d="M-21-7H4M-19-3H1M-20 3H-8M-20 6H-4" strokeWidth="1.7" strokeLinecap="round"/>
        <path d="M8 5 5 17 12 13 16 18 18 5Z" fill="#bc4329"/>
        <circle cx="13" r="8" fill="#25576a" stroke="#c78f39" strokeWidth="2"/>
        <path d="M8-3 11-1 13-5 15-1 18-3 16 3H10Z" fill="#fff0ab" stroke="none"/>
      </g>
    </defs>
    {notes.map(([x,y,angle],i)=><g key={i} transform={`translate(${x} ${y}) rotate(${angle})`}>
      <use className="ce-share-note" href={"#"+id+"-bond"} style={{animationDelay:35+22*i+"ms"}}/>
    </g>)}
    {sparks.map(([x,y],i)=><g key={i} transform={`translate(${x} ${y}) scale(${i%2 ? .68 : 1})`}>
      <use className="ce-glint" href={"#"+id+"-spark"} style={{animationDelay:16*i+"ms"}}/>
    </g>)}
  </svg>;
}

// Two repeats of the same painted arrow make the vertical motion continuous.
function MarketArrow(){
  const id=useId();
  return <div className="ce-market-trail" aria-hidden="true">
    <svg viewBox="0 0 800 1200" preserveAspectRatio="none">
      <defs>
        <linearGradient id={id+"-wash"} x1="0" y1="0" x2="0" y2="1">
          <stop stopColor="currentColor" stopOpacity=".82"/>
          <stop offset=".48" stopColor="currentColor" stopOpacity=".48"/>
          <stop offset="1" stopColor="currentColor" stopOpacity="0"/>
        </linearGradient>
        <g id={id+"-mark"} strokeLinejoin="round" strokeLinecap="round">
          <path d="M400 14 786 303 668 302 670 600H130L132 302 14 303Z" fill={"url(#"+id+"-wash)"}/>
          <path d="M134 534 132 302 14 303 400 14 786 303 668 302 670 534"
            stroke="currentColor" strokeWidth="14" strokeOpacity=".55" fill="none"/>
          <path d="M85 271 399 35 713 272 400 69Z" fill="#fffbdc" opacity=".38"/>
          <path d="M157 481 153 284 78 285M643 490 647 283 718 287M190 223 397 79 494 151"
            fill="none" stroke="#fff6c8" strokeWidth="4" opacity=".39"/>
          <path d="m171 345 17-17-18 36 43-34-42 55 54-42-54 62v-60Z" fill="currentColor" opacity=".6"/>
        </g>
      </defs>
      <use href={"#"+id+"-mark"}/><use href={"#"+id+"-mark"} y="600"/>
    </svg>
  </div>;
}

function InvestmentReceipt({data,autoAck,onContinue}:{
  data:PresentationState["data"];autoAck:boolean;onContinue:()=>void;
}){
  const [price,setPrice]=useState(false);
  const valueMs=Number(data.intro_ms)||2000;
  const priceMs=Number(data.stop_ms)||2000;
  const finish=useEffectEvent(onContinue);
  useEffect(()=>{
    const change=gameClock.setTimeout(()=>setPrice(true),valueMs);
    // Everyone watches the same two panels. The server releases CPU turns.
    const done=autoAck?gameClock.setTimeout(()=>finish(),valueMs+priceMs):undefined;
    return ()=>{
      gameClock.clearTimeout(change);
      gameClock.clearTimeout(done);
    };
  },[autoAck,valueMs,priceMs]);
  const difference=Number(data.new_price)-Number(data.old_price);
  return <h2 id="ce-title" aria-live="polite" aria-atomic="true">
    {price ? <>
      Shop price {difference>0?`rises by ${gold(difference)}G to`:"stays at"} {gold(Number(data.new_price))}G.
      <br/>Max capital is now {gold(Number(data.new_max_capital))}G.
    </> : <>Shop value rises by {gold(Number(data.amount))}G to {gold(Number(data.new_value))}G!</>}
  </h2>;
}

export default function CourtEvent({presentation:p,assignedPlayerId:me,state,onContinue}:Props){
  const dialog=useRef<HTMLDivElement>(null);
  const [showSalary,setSalary]=useState(false);
  const {type,data,playerId}=p;
  const promotion=type==="promotion_completed";
  // The AI owns its result acknowledgment. Its observer turns the page on
  // game time, while a remote human's unsynchronized receipt stays on salary.
  const autoPageMs=promotion&&playerId!==me?Number(data.intro_ms)||0:0;
  const salary=promotion&&(showSalary||(playerId!==me&&!autoPageMs));
  useEffect(()=>{
    if(!autoPageMs)return;
    const page=gameClock.setTimeout(()=>setSalary(true),autoPageMs);
    return ()=>gameClock.clearTimeout(page);
  },[autoPageMs]);
  const venture=type==="venture_card_revealed";
  const trade=type==="stock_trade";
  const investment=type==="shop_investment";
  const market=type==="stock_price_changed"?stockPriceChangeFacts(data,playerId):null;
  const direction=market ? market.delta>0?"rise":market.delta<0?"fall":"flat" : undefined;
  const mine=!p.requiresAcknowledgment||playerId===me;
  const enabled=mine&&!p.acknowledgmentPending;
  const advance=()=>{
    if(!enabled||investment)return;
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
      <header className="ce-rent-receipt" role="group" aria-label={"Shop payment · Square #"+pay.squareId}>
        <h2 id="ce-title" className="ce-payment">
          <Party id={pay.payerId} me={me}/><span className="ce-arrow">→</span><Party id={pay.ownerId} me={me}/>
        </h2>
        <strong className="ce-amount">{gold(pay.rentAmount)}<small>G</small></strong>
      </header>
      {!!pay.dividends.length&&<div className="ce-dividends" role="group" aria-labelledby="ce-dividend-title">
        <b id="ce-dividend-title">Stock dividends{pay.districtId!==null&&" · "+districtLabel(pay.districtId)}</b>
        {state.players.map(({player_id:id})=>{
          const payout=pay.dividends.find(row=>row.playerId===id);
          const name=id===me?"You":"Player "+id;
          const amount=payout?signed(payout.amount):"—";
          const label=name+(payout?", "+amount+"G":", no dividend");
          return <div key={id} role="img" aria-label={label} title={label} style={banner(id)}>
            <Knight index={id}/>
            <strong data-paid={!!payout}>{amount}{payout&&<small>G</small>}</strong>
          </div>;
        })}
      </div>}
      {!!pay.commissions?.length&&<div className="ce-payouts"><b>Commissions</b>
        {pay.commissions.map(c=><span key={c.playerId}>{c.playerId===me?"You":"Player "+c.playerId} · {c.percent}% <b>{signed(c.amount)}G</b></span>)}</div>}
    </>;
  }else if(investment){
    body=<InvestmentReceipt data={data} autoAck={enabled} onContinue={onContinue}/>;
  }else if(trade){
    // Use execution proceeds here. A later district price change settles separately.
    const trader=playerId===me?"You":"Player "+playerId;
    const quantity=Number(data.quantity), district=districtLabel(Number(data.district_id));
    body=<h2 id="ce-title">
      {trader} {data.side==="sell"?"sold":"bought"} {gold(quantity)} {quantity===1?"share":"shares"} in {district} for {gold(Number(data.total))}G.
    </h2>;
  }else if(market){
    const result=direction==="rise"?"Profit":direction==="fall"?"Loss":"Change";
    body=<>
      <header className="ce-quote">
        <h2 id="ce-title">{districtLabel(market.districtId)} stock price {direction==="rise"?"rises!":direction==="fall"?"falls!":"holds"}</h2>
        <div className="ce-prices" aria-label={market.oldPrice+" to "+market.newPrice}>
          {direction!=="flat"&&<>
            <b>{gold(market.oldPrice)}<small>G</small></b>
            <svg viewBox="0 0 68 46" aria-hidden="true" fill="#ad8650" stroke="#18243c" strokeWidth="3" strokeLinejoin="round">
              <path d="M2 15H37L29 3H42L65 23 42 43H29L37 31H2Z"/>
              <path d="M7 20H45L38 9 55 23" fill="none" stroke="#ffefb7"/>
            </svg>
          </>}
          <strong>{gold(market.newPrice)}<small>G</small></strong>
        </div>
      </header>
      <div className="ce-holdings" role="group" aria-label={"Shares and "+result}>
        {state.players.map(player=>{
          const id=player.player_id,holding=market.holdings.find(row=>row.playerId===id);
          const shares=gold(holding?.quantity??0), change=holding?.valueChange??0;
          const label=(id===me?"You":"Player "+id)+", "+shares+" shares, "+signed(change)+"G";
          return <div key={id} role="img" style={banner(id)} title={label} aria-label={label}>
            <span><Knight index={id}/></span>
            <b>{shares}</b><strong data-gain={Math.sign(change)}>{signed(change)}<small>G</small></strong>
          </div>;
        })}
      </div>
    </>;
  }else if(venture)body=<VentureReveal data={data} grid={state.venture_grid}/>;
  else body=<><span className="ce-kicker">Game Event</span><h2 id="ce-title">{readableType(type)}</h2>
    {typeof data.description==="string"&&<p>{data.description}</p>}</>;
  const panel=promotion?(salary?"ce-promotion ce-payday":"ce-promotion ce-level")
    :venture?"ce-venture":trade?"ce-trade":investment?"ce-investment"
    :market?"ce-market":type==="rent_payment"?"ce-rent":"ce-event";
  return <div className={"ce-overlay "+panel}
    role="dialog" aria-modal="true" data-direction={direction} ref={dialog} tabIndex={-1} aria-labelledby={venture?"venture-card-title":"ce-title"}>
    {market&&direction!=="flat"&&<><MarketSweep/><MarketArrow/></>}
    <section className="ce-dialog" key={salary?"salary":type} style={banner(playerId)}>
      {body}
      {!investment&&<button className="ce-continue" type="button" onClick={advance} disabled={!enabled} autoFocus={enabled}>
        {enabled&&<kbd>Space</kbd>} <span>{enabled?(promotion&&!salary?"View salary":"Continue"):
          p.acknowledgmentPending?"Continuing…":"Waiting for Player "+playerId+"…"}</span>
      </button>}
    </section>
  </div>;
}
