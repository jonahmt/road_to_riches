import { useEffect, useEffectEvent, useLayoutEffect, useRef, useState, type CSSProperties } from "react";
import { formatGold } from "../format";
import { stockPrice, type GameState, type InputRequest, type SquareInfo } from "../protocol";
import { investmentSquareChoices, maximumInvestment } from "../squareSelection";
import { currentShopRent } from "../shopQuotes";
import { rankOf } from "../shopStatusPresentation";
import { districtLabel } from "../stockOverlay";
import { team } from "./Locator";
import { Portrait } from "./Portrait";
import { initialSquare, nextSquare } from "./squareKeys";
import { investmentPreview } from "./investmentPreview";
import "./investment.css";

type Stage = "ask" | "select" | "amount";
interface Step {
  request: InputRequest;
  phase: Stage;
  selected: number;
}

export function investmentOffers(state: GameState, request: InputRequest) {
  const player = state.players.find(p => p.player_id === request.player_id);
  const landed = state.board.squares.find(s => s.id === player?.position);
  const cash = Number(request.data.cash ?? player?.ready_cash ?? 0);
  const available = Number(request.data.spendable_cash ?? cash);
  const offers = investmentSquareChoices(request.data.investable).flatMap(choice => {
    const square = state.board.squares.find(s => s.id === choice.squareId);
    const max = maximumInvestment(choice, available);
    return square?.type === "SHOP" && max > 0 ? [{ square, max, capital: choice.maxCapital }] : [];
  });
  const squares = offers.map(o => o.square);
  const first = initialSquare(squares, landed);
  return { landed, cash, offers, squares, first };
}

// The server owns one request throughout. Only a final amount or a decline
// leaves the client. A replacement request must never inherit an old amount.
export function useInvestment(state: GameState | null, request: InputRequest | null) {
  const [step,setStep] = useState<Step>();
  useEffect(()=>{
    setStep(previous => previous?.request === request ? previous : undefined);
  },[request]);
  if (!state || request?.type !== "INVEST") return;
  const { landed, cash, offers, squares, first } = investmentOffers(state, request);
  const current = step?.request === request ? step : undefined;
  const offer = offers.find(o => o.square.id === current?.selected) ?? offers.find(o => o.square.id === first);
  const phase = offer && current ? current.phase : "ask";
  const change = (next: Stage, id = offer?.square.id) => {
    if (id !== undefined) setStep({request,phase:next,selected:id});
  };
  return {
    phase, cash, offer, squares, change,
    eligible: new Set(squares.map(s => s.id)),
    square: phase === "ask" ? landed : offer?.square,
  };
}

type Flow = NonNullable<ReturnType<typeof useInvestment>>;
type Draw = (canvas: HTMLCanvasElement, square: number) => void;

interface Props {
  request: InputRequest;
  state: GameState;
  busy?: boolean;
  onSubmit: (response: unknown) => void;
  investment?: Flow;
  draw?: Draw;
}

function ShareStrip({state, district}: {state: GameState; district: number}) {
  const stock = state.stock.stocks.find(s => s.district_id === district);
  if (!stock) return null;
  return <section className="iv-shares" aria-label={districtLabel(district) + " holdings"}>
    <div className="iv-certificate" aria-label="Share price">
      <svg viewBox="0 0 44 32" aria-hidden="true">
        <path d="M2 2h40v28H2z" fill="#fff4d2" stroke="#18374d" strokeWidth="2"/>
        <path d="M5 9Q10 9 10 5H34Q34 9 39 9V23Q34 23 34 27H10Q10 23 5 23Z" fill="#bcdddb" stroke="#39747a"/>
        <path d="M11 13H33M13 16H31M16 19H28" stroke="#497979"/>
        <circle r="5" cx="32" cy="23" fill="#edac32" stroke="#945328"/>
      </svg>
      <b>{formatGold(stockPrice(stock))}<small>G</small></b>
    </div>
    {state.players.map(p => <div key={p.player_id} style={{"--banner":team[p.player_id]} as CSSProperties}
      aria-label={"Player " + p.player_id + " owns " + (p.owned_stock[district] || 0) + " shares"}>
      <Portrait index={p.player_id}/><b>{p.owned_stock[district] || "–"}</b>
    </div>)}
  </section>;
}

export function Investment({state, request, busy, onSubmit, investment: controlled, draw}: Props) {
  const fallback = useInvestment(state,controlled ? null : request);
  const investment = controlled ?? fallback!;
  const first = investment.offer;
  if (!first) return <div className="th-panel th-choice">
    <h2>No investment available</h2>
    <button type="button" data-menu-back disabled={busy} onClick={() => onSubmit(null)}>Skip</button>
  </div>;
  if (investment.phase === "ask") return <section className="iv-ask">
    <h2 className="iv-question">Would you like to invest?</h2>
    <div className="th-panel th-choice">
      <button type="button" className="th-gold" disabled={busy} onClick={()=>investment.change("select")}>Yes</button>
      <button type="button" data-menu-back disabled={busy} onClick={()=>onSubmit(null)}>No</button>
    </div>
  </section>;
  const square = first.square;
  const district = square.property_district!;
  return <section className="iv-flow" data-square-picker="active" data-phase={investment.phase}>
    <h2 className="iv-question">{investment.phase === "select" ? "Invest in which shop?" : "Invest how much?"}</h2>
    <ShareStrip state={state} district={district}/>
    {investment.phase === "select"
      ? <PickShop flow={investment} selected={square.id} busy={busy}/>
      : <Amount key={square.id} state={state} square={square} max={first.max} cash={investment.cash}
          busy={busy} draw={draw} back={()=>investment.change("select")} onSubmit={onSubmit}/>}
  </section>;
}

function useInvestmentKeys(busy: boolean | undefined, act: (key: string) => boolean) {
  const handle = useEffectEvent((event: KeyboardEvent) => {
    if (busy || event.defaultPrevented || event.isComposing || event.altKey || event.metaKey || event.ctrlKey ||
        document.body.dataset.gameplayHotkeysSuppressed === "true" ||
        document.querySelector(".court-loader, .court-growth, .tr-results[open]")) return;
    const key = event.key.toLowerCase();
    if ((event.repeat && [" ", "enter", "escape"].includes(key)) || act(key)) {
      event.preventDefault();
      event.stopImmediatePropagation();
    }
  });
  useLayoutEffect(() => {
    window.addEventListener("keydown",handle,true);
    return () => window.removeEventListener("keydown",handle,true);
  },[]);
}

function PickShop({flow,selected,busy}: {flow: Flow; selected:number; busy?:boolean}) {
  const {squares,change} = flow;
  const cycle = (by: number) => {
    const index = squares.findIndex(s => s.id === selected);
    change("select",squares[(index + squares.length + by) % squares.length].id);
  };
  useInvestmentKeys(busy,key => {
    if (key === "escape") change("ask");
    else if (key === " " || key === "enter") change("amount");
    else if (key === "q" || key === "e") cycle(key === "q" ? -1 : 1);
    else if (key === "w" || key === "a" || key === "s" || key === "d") {
      change("select",nextSquare(squares,selected,key));
    } else return false;
    return true;
  });
  return <div className="iv-actions">
    <button type="button" disabled={busy} onClick={()=>change("ask")}><kbd>Esc</kbd> Back</button>
    {squares.length > 1 && <>
      <button type="button" disabled={busy} onClick={()=>cycle(-1)}><kbd>Q</kbd> Previous</button>
      <button type="button" disabled={busy} onClick={()=>cycle(1)}><kbd>E</kbd> Next</button>
    </>}
    <button type="button" disabled={busy} onClick={()=>change("amount")}><kbd>Space</kbd> Choose</button>
  </div>;
}

export function investmentOrder(square: number, amount: number, max: number) {
  return Number.isInteger(amount) && amount >= 1 && amount <= max ? [square, amount] : null;
}

export function adjustDigit(amount: number, place: number, direction: number, max: number) {
  return Math.max(1,Math.min(max,amount + direction * 10 ** place));
}

interface AmountProps {
  square: SquareInfo;
  state: GameState;
  max: number;
  cash: number;
  busy?: boolean;
  draw?: Draw;
  back: () => void;
  onSubmit: (response: unknown) => void;
}

export function Amount({state,square,max,cash,draw,busy,back,onSubmit}: AmountProps) {
  const [amount, setAmount] = useState(max);
  const [place, setPlace] = useState(0);
  const picture = useRef<HTMLCanvasElement>(null);
  const paint = useEffectEvent(()=>{ if(picture.current) draw?.(picture.current,square.id); });
  useEffect(()=>{
    const frame = requestAnimationFrame(()=>paint());
    return ()=>cancelAnimationFrame(frame);
  },[square.id]);
  const digits = String(amount).padStart(Math.max(3,String(max).length),"0");
  const order = investmentOrder(square.id,amount,max);
  const preview = investmentPreview(state,square,order ? amount : 0);
  const rank = rankOf(currentShopRent(state,square));
  const confirm = () => { if (!busy && order) onSubmit(order); };
  const adjust = (dir: number) => setAmount(n=>adjustDigit(n,place,dir,max));
  useInvestmentKeys(busy,key=>{
    if (key === "escape") back();
    else if (key === " " || key === "enter") confirm();
    else if (key === "a" || key === "arrowleft") setPlace(n=>Math.min(n+1,digits.length-1));
    else if (key === "d" || key === "arrowright") setPlace(n=>Math.max(n-1,0));
    else if (key === "w" || key === "arrowup") adjust(1);
    else if (key === "s" || key === "arrowdown") adjust(-1);
    else if (/^[0-9]$/.test(key)) {
      const power = 10 ** place;
      setAmount(n => n + (Number(key) - (Math.floor(n/power)%10))*power);
      setPlace(n=>Math.max(n-1,0));
    } else return false;
    return true;
  });
  const rows = [
    ["Shop value", preview.value, preview.nextValue],
    ["Shop price", preview.rent, preview.nextRent],
    ["Max. capital", preview.capital, preview.nextCapital],
    ["Stock price", preview.price, preview.nextPrice],
  ] as const;
  return <>
    <div className="iv-counter" style={{"--banner":team[square.property_owner ?? 0]} as CSSProperties}
      role="group" aria-label={"Investment amount " + amount + " of " + max + " gold"}>
      {Array.from(digits,(digit,i)=>{
        const position = digits.length-i-1;
        return <button type="button" key={position} onClick={()=>setPlace(position)} disabled={busy}
          aria-label={"Edit " + (10 ** position) + "G digit, " + digit} aria-pressed={place===position}>{digit}</button>;
      })}
      <div className="iv-arrows" style={{right:(place * 100 / digits.length)+"%",width:(100 / digits.length)+"%"}}>
        <button type="button" disabled={busy} aria-label="Increase investment" onClick={()=>adjust(1)}>▲</button>
        <button type="button" disabled={busy} aria-label="Decrease investment" onClick={()=>adjust(-1)}>▼</button>
      </div>
    </div>
    <section className="iv-quote" aria-label="Investment preview">
      <header>{districtLabel(square.property_district!)}<span>Shop #{square.id}</span></header>
      <figure>
        <figcaption aria-label={"Level "+rank}>{"★".repeat(rank)}</figcaption>
        <canvas ref={picture} width="180" height="158" aria-hidden="true"/>
      </figure>
      <dl aria-live="polite">{rows.map(([label,old,next])=>
        <div key={label}>
          <dt>{label}</dt><dd>{formatGold(old)}<small>G</small></dd><i aria-hidden="true">→</i>
          <dd className={next > old ? "iv-up" : next < old ? "iv-down" : ""}>{formatGold(next)}<small>G</small></dd>
        </div>)}</dl>
    </section>
    <div className="iv-actions">
      {(!order || amount > cash) && <output>{!order ? "Enter 1–" + formatGold(max) + "G" :
          "Sell stock to cover " + formatGold(amount - cash) + "G"}</output>}
      <button type="button" disabled={busy} onClick={back}><kbd>Esc</kbd> Back</button>
      <button type="button" disabled={busy} onClick={()=>setAmount(max)}>Max {formatGold(max)}G</button>
      <button type="button" disabled={busy || !order} onClick={confirm}><kbd>Space</kbd> Invest</button>
    </div>
  </>;
}
