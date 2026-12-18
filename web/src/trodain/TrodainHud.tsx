import { memo, type CSSProperties, type ReactNode, useEffect, useEffectEvent, useRef, useState } from "react";

import { DISTRICT_BORDER_COLORS, SUIT_COLORS } from "../boardColors";
import { getPathKeyActions, getWasdResponseMap } from "../controls";
import { formatGold, netWorth, readableType } from "../format";
import { commissionStatusIndicators } from "../playerStatusPresentation";
import type { GameState, InputRequest, SquareInfo } from "../protocol";
import { Exchange } from "./Exchange";
import { districtLabel } from "../stockOverlay";
import { STANDARD_SUITS } from "../suitCollectionPresentation";

import { Locator, team, suitMarks } from "./Locator";

import "./hud.css";

export interface TrodainHudProps {
  state: GameState;
  playerId: number | null;
  request: InputRequest | null;
  onSubmit: (value: unknown) => void;
  busy?: boolean;
  casting?: boolean;
  status?: string;
  turn?: number;
  overview: boolean;
  onOverview: () => void;
  onReset: () => void;
  sound?: boolean;
  onSound?: () => void;
  onZoom?: (factor: number) => void;
  onStart?: () => void;
  children?: ReactNode;
  colors?: readonly string[];
  rent?: (state:GameState, square:SquareInfo)=>number;
  capital?: (state:GameState, square:SquareInfo)=>number;
  onBack?: () => void;
}

const icons = {
  overview: "M3 5l6-2 6 2 6-2v16l-6 2-6-2-6 2z M9 3v16m6-14v16",
  reset: "M4 10a8 8 0 1 1 2 8 M4 4v6h6",
  plus: "M5 12h14M12 5v14",
  minus: "M5 12h14",
  sound: "M3 9v6h4l5 4V5L7 9z M16 9q3 3 0 6M19 6q6 6 0 12",
  mute: "M3 9v6h4l5 4V5L7 9z M16 10l5 5m0-5-5 5",
  shops: "M3 9l3-5h12l3 5M3 9q2 5 6 0 3 5 6 0 4 5 6 0M5 11v9h14v-9M9 20v-6h6v6",
  sell_stock: "M4 4v15h16M7 13l4-4 3 2 6-7m-5 0h5v5",
  buy_shop: "M3 9l3-5h12l3 5v2H3ZM5 11v8h7m-3-8v8M17 13v8m-4-4h8",
  sell_shop: "M3 9l3-5h12l3 5v2H3ZM5 11v8h7m-3-8v8m4-2h8",
  trade: "M3 8h17l-5-5M21 16H4l5 5",
  auction: "M9 3l8 8-4 4-8-8ZM8 2l2 2M4 6l2 2m6 6 2 2m2-6 2 2m-5-1 8 8-2 2-8-8M3 20h9",
  goal: "M7 3h10v6a5 5 0 1 1-10 0z M7 5H3q0 7 5 7m9-7h4q0 7-5 7m-4 2v5m-4 2h8",
};

function Icon({ name }: { name: keyof typeof icons }) {
  return <svg aria-hidden="true" viewBox="0 0 24 24" width="20" height="20"
    stroke="currentColor" strokeWidth="1.9" strokeLinecap="round" strokeLinejoin="round" fill="none">
    <path d={icons[name]} />
  </svg>;
}

function Die() {
  return <svg aria-hidden="true" className="th-die" viewBox="0 0 64 64" fill="#15263d" stroke="#15263d" strokeWidth="2.7" strokeLinejoin="round">
    <path fill="#fffbea" d="M5 17L27 4l30 7 2 31-25 17L7 48Z"/>
    <path fill="#dcc3a1" d="M34 58l-1-31L57 11l2 31Z"/>
    <path fill="#f6e6c2" d="M5 17l28 10 1 31L7 48Z"/>
    <g stroke="none">
      <ellipse cx="31" cy="15" rx="5.3" ry="3.3"/>
      {[0, 1].map(i => <g key={i}>
        <ellipse cx={13+13*i} cy={28+5*i} rx="3" ry="3.5"/>
        <ellipse cx={14+13*i} cy={42+5*i} rx="3" ry="3.5"/>
      </g>)}
      {[0, 1, 2].map(i => <ellipse key={i} cx={40+6*i} cy={31+3*i} rx="2.6" ry="3.7"/>)}
    </g>
  </svg>;
}

function Keep() {
  return <svg className="th-keep" viewBox="0 0 58 62" aria-hidden="true" fill="#ffedc2" stroke="#17273f" strokeWidth="1.7" strokeLinejoin="round">
    <path d="M27 19V2q8-4 20 2l-6 3 4 4q-9-4-18-2" fill="#c85138"/>
    <path d="M14 48V27L28 14l14 13v22Z" />
    <path d="M29 21L42 29v18L30 46Z" fill="#bea880" stroke="none"/>
    <path d="M5 33h14v16l-7 3-6-3zM37 33h15l-1 16-7 3-6-3Z"/>
    <path d="M3 34l8-20 10 19zM35 33l9-19 11 20zM14 27L27 10l16 17z" fill="#315b99"/>
    <path d="M11 19L7 31m20-17-9 11m26-6-5 12" fill="none" stroke="#85a4bf"/>
    <path d="M9 38h3v6H9zm34 0h3v6h-3zM26 30h4v6h-4zm-2 19v-5q4-8 8 0v5Z" fill="#142139"/>
    <path d="M4 51l24 8 25-8" stroke="#77472d" fill="none" />
  </svg>;
}

// Uneven ink contours around a folded parchment keep the controls legible over the map.
function Scroll() {
  return <svg className="th-scroll" aria-hidden="true" viewBox="0 0 300 80" preserveAspectRatio="none"
    fill="#ad7139" stroke="#1c2535" strokeWidth="2" strokeLinejoin="round">
    <path d="M231 24l67-9-15 28 12 29-39 4-21-9z"/>
    <path d="M245 48l12 28 17-12-5-20Z" fill="#72452e"/>
    <path d="M2 6Q61 0 132 6T274 3L271 39l3 25c-79 9-166-3-271 6l2-19Z" fill="url(#th-vellum)"/>
    <path d="M10 11Q73 6 135 11T267 9l-2 25 2 25Q197 64 132 61T10 64Z" fill="none" stroke="#824e2b" strokeWidth="1.1"/>
    <path d="M17 15l-3 8 13-8M15 49v10l15-3m229-10-9 9h10zm-1-32-13 2 14 4Z" stroke="none"/>
    <path d="M11 39l15 19m-9-21 15 18m210 1 19-20m-11 19 11-12M278 48l6 10m-6-3 5 8" fill="none" opacity=".48" strokeWidth=".8"/>
  </svg>;
}

function ShieldBacking() {
  return <svg className="th-plaque" aria-hidden="true" viewBox="0 0 200 105" preserveAspectRatio="none" strokeLinejoin="round">
    <path d="M10 3L180 2Q181 13 197 16L195 87Q182 90 180 101L9 102 2 50Z"
      fill="url(#th-midnight)" stroke="#101627" strokeWidth="4"/>
    <path d="M10 3L72 3 36 16 65 13 41 22 49 23 26 50 49 70 33 65 58 89 38 81 67 101H10L4 54Z"
      fill="var(--banner)" opacity=".92"/>
    <path d="M12 6L177 5Q182 16 193 18L192 85Q180 89 177 98L13 99 6 56Z"
      stroke="var(--rule)" strokeWidth="1.6" fill="none"/>
    <path d="M16 10l34-1m76 0 50-1 1 5m10 10-1 18m3 21-1 19-5 2m-11 12-29-1"
      stroke="var(--rule)" strokeWidth=".7" fill="none"/>
    <path d="M10 3L180 2Q181 13 197 16L195 87Q182 90 180 101L9 102 2 50Z" fill="url(#th-wash)" opacity=".43"/>
  </svg>;
}

export function Knight({ index }: { index: number }) {
  const crest = [
    "M28 26C19 5 42-5 64 14L49 12 58 20 41 17 47 22Q36 18 36 26Z",
    "M27 28Q14 2 43 1L38 7 55 5 50 11 62 11Q40 14 37 26Z",
    "M29 27L11 8 26 12 31 1 39 12 54 7 39 29Z",
    "M26 26Q23 4 63 5L53 11 62 14 50 17 54 22Q42 17 35 27Z",
  ][index % 4];
  return <svg className="th-knight" aria-hidden="true" viewBox="0 0 66 78" stroke="#111d30" fill="var(--banner)" strokeWidth="2.2" strokeLinejoin="round">
    <path d="M2 25L32 15 64 25 59 56Q51 69 33 76 12 67 7 56Z" fill="#f6cd7e"/>
    <path d="M6 28L33 19 60 28 55 55Q49 65 33 72 17 64 11 55Z"/>
    <path d="M33 19v53Q49 65 55 55L59 29Z" fill="#0d213b" opacity=".24" stroke="none"/>
    <path d="M15 60L22 52h24l5 8-17 9Z" fill="var(--banner)"/>
    <path d={crest}/>
    <path d="M32 24q-3-12 14-14" fill="none" stroke="#fff7d3" opacity=".6"/>
    <path d="M11 48L13 33Q17 21 34 21 54 21 57 35L56 51 38 60 17 55Z" fill="#8195ac"/>
    <path d="M14 35Q22 22 40 24L51 31 43 35Z" stroke="none" fill="#becbdd"/>
    <path d="M18 31L27 26l16 1M34 22l1 13M41 33l-1-10" strokeWidth=".8" fill="none" />
    <path d="M11 37Q33 42 57 37L56 51Q40 65 13 53Z" fill="#111b2e"/>
    <path d="M11 34Q35 39 57 34M18 32L34 33" stroke="#f2f2d9" fill="none" strokeWidth="1.8" />
    <path d="M34 35l7 1-1 5h-6Z" fill="#fabc41" strokeWidth="1"/>
    <g className="th-eyes" stroke="none" fill="#ffefc2">
      <ellipse cx="30" cy="47" rx="2.3" ry="4.7"/>
      <ellipse cx="46" cy="47" rx="2.2" ry="4.7"/>
    </g>
    <circle cx="12" cy="43" r="4.4" fill="#f4bf54"/>
    <circle cx="34" cy="63" r="2.3" fill="#f4bf54" strokeWidth="1"/>
    <path d="M11 36l-4-4 1 10m10 13 6 4-1 2m23-31 2 3 2-1m2 0-2-4" strokeWidth=".9" fill="none"/>
  </svg>;
}

function Paint() {
  return <svg width="0" height="0" style={{ position: "absolute" }} aria-hidden="true">
    <defs>
      <linearGradient id="th-vellum" x2=".16" y2="1">
        <stop stopColor="#ecc480"/><stop offset=".32" stopColor="#ffefd0"/>
        <stop offset=".8" stopColor="#f2d79e"/><stop offset="1" stopColor="#deb170"/>
      </linearGradient>
      <linearGradient id="th-midnight" x1="0" y1="0" x2="1" y2=".66">
        <stop stopColor="#45617b"/><stop offset=".4" stopColor="#253852"/>
        <stop offset="1" stopColor="#111d32"/>
      </linearGradient>
      <pattern id="th-wash" width="80" height="31" patternUnits="userSpaceOnUse">
        <path d="M-4 19L58 2 16 17 61 7 15 22 22 18 0 25Z" fill="#ecddbe" opacity=".1"/>
        <path d="M31 31L67 19l-2 3 56-16-74 24 11-6Z" fill="#101831" opacity=".4"/>
      </pattern>
    </defs>
  </svg>;
}

function Balances({ cash, worth }: { cash: number; worth: number }) {
  const current = useRef({ cash, worth });
  const last = useRef(cash);
  const [shown, display] = useState(current.current);
  const [change, setChange] = useState({ amount: 0, id: 0 });

  useEffect(() => {
    const amount = cash - last.current;
    last.current = cash;
    if (amount !== 0) setChange(prev => ({ amount, id: prev.id + 1 }));
    const start = current.current;
    if (start.cash === cash && start.worth === worth) return;
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
      current.current = { cash, worth };
      display(current.current);
      return;
    }
    // Interrupt a count at the visible value when another payment arrives.
    const began = performance.now();
    let frame = 0;
    function tick(now: number) {
      const t = Math.min(1, Math.max(0, (now - began) / 540));
      const remaining = (1 - t) ** 3;
      const next = {
        cash: Math.round(cash + (start.cash - cash) * remaining),
        worth: Math.round(worth + (start.worth - worth) * remaining),
      };
      if (current.current.cash !== next.cash || current.current.worth !== next.worth) {
        current.current = next;
        display(next);
      }
      if (t < 1) frame = requestAnimationFrame(tick);
    }
    frame = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(frame);
  }, [cash, worth]);

  useEffect(() => {
    if (!change.amount) return;
    const timer = window.setTimeout(() => setChange({ amount: 0, id: change.id }), 1850);
    return () => window.clearTimeout(timer);
  }, [change]);

  return <>
    {change.amount !== 0 && <span key={change.id} role="status"
      className={`th-delta ${change.amount > 0 ? "th-gain" : "th-loss"}`}>
      {change.amount > 0 ? "+" : "−"}{formatGold(Math.abs(change.amount))}
    </span>}
    <div className="th-value"><span>Cash</span><b key={cash}>{formatGold(shown.cash)}</b></div>
    <div className="th-value"><span>Worth</span><b key={worth}>{formatGold(shown.worth)}</b></div>
  </>;
}

const PlayerRoster = memo(Roster);

function Roster({ state, playerId, colors = team }: Pick<TrodainHudProps, "state" | "playerId" | "colors">) {
  return <section aria-label="Players" className="th-roster">
    {state.players.map((p, i) => {
      const active = i === state.current_player_index;
      const name = playerId === p.player_id ? "You" : "Player " + p.player_id;
      const worth = netWorth(state, p);
      return <article key={p.player_id} aria-label={`${name}${active ? ", current turn" : ""}`}
        style={{ "--banner": colors[p.player_id % colors.length] } as CSSProperties}
        aria-current={active || undefined} className={`th-player ${active ? "th-active" : ""} ${p.bankrupt ? "th-out" : ""}`}>
        <ShieldBacking/>
        <Knight index={i} />
        <div className="th-player-data">
          <div className="th-name"><strong>{name}</strong>
            {commissionStatusIndicators(p.statuses).map((effect, j) =>
              <span key={j} title={`${effect.percent}% commission · ${effect.remainingTurns} turns`}>★</span>)}
            <small>{p.bankrupt ? "Out" : "Lv. " + p.level}</small>
          </div>
          <Balances cash={p.ready_cash} worth={worth}/>
          <div className="th-suits" data-hud-player-id={p.player_id} data-hud-suits>
            {STANDARD_SUITS.map(suit => {
              const owned = p.suits[suit] > 0;
              const label = readableType(suit) + (owned ? " collected" : " missing");
              return <svg key={suit} data-hud-player-id={p.player_id} data-hud-suit={suit}
                className={owned ? "th-owned" : ""} viewBox="-1 -1 22 22"
                fill={owned ? SUIT_COLORS[suit] : "currentColor"} role="img" aria-label={label}>
                <title>{label}</title><path d={suitMarks[suit]}/>
              </svg>;
            })}
            {p.suits.WILD > 0 && <span className="th-wild" title={`Wild suits × ${p.suits.WILD}`}>
              ★{p.suits.WILD > 1 && p.suits.WILD}
            </span>}
          </div>
        </div>
      </article>;
    })}
  </section>;
}

function Tool({ label, name, onClick, pressed }: {
  label: string; name: keyof typeof icons; onClick: () => void; pressed?: boolean;
}) {
  return <button type="button" title={label} aria-label={label} aria-pressed={pressed} onClick={onClick}>
    <Icon name={name} />
  </button>;
}

function Tools({ onZoom, overview, onOverview, onReset, onSound, sound }: TrodainHudProps) {
  return <div className="th-tools">
    <div className="th-tool-row">
      <Tool name="overview" label={overview ? "Return to courtyard" : "Board overview"} onClick={onOverview} pressed={overview}/>
      <Tool name="reset" label="Reset camera" onClick={onReset}/>
      {onSound && <Tool name={sound ? "sound" : "mute"} label={sound ? "Mute" : "Enable sound"} onClick={onSound} pressed={sound} />}
    </div>
    {onZoom && <div className="th-tool-column">
      <Tool name="plus" label="Zoom in" onClick={() => onZoom(1.2)} />
      <Tool name="minus" label="Zoom out" onClick={() => onZoom(1/1.2)} />
    </div>}
  </div>;
}

const shopActions = [
  ["buy_shop", "Buy a shop"], ["sell_shop", "Sell a shop"],
  ["trade", "Trade shops"], ["auction", "Auction a shop"],
] as const;

function ActionCrest({ action }: { action: keyof typeof icons }) {
  return <svg aria-hidden="true" viewBox="0 0 34 38" className="th-action-crest"
    stroke="#182539" strokeWidth="1.6" strokeLinejoin="round">
    <path fill="#edbf6b" d="M1 5L17 1l16 4-2 18Q30 30 17 37 5 31 3 23Z"/>
    <path fill="#284c74" d="M4 7L17 4l13 3-2 15Q26 29 17 33 8 28 6 22Z"/>
    <path fill="#101b31" opacity=".35" d="M17 4l13 3-2 15Q26 29 17 33Z"/>
    <path transform="translate(5 5)" fill="none" stroke="#fff1c4"
      strokeWidth="2.1" strokeLinecap="round" d={icons[action]}/>
  </svg>;
}

type DecisionProps = TrodainHudProps & { request: InputRequest };

export function bindHudKeys(request: InputRequest, onSubmit: TrodainHudProps["onSubmit"], target = window) {
  const map = getWasdResponseMap(request);
  if (request.type === "CONFIRM_STOP") {
    map.enter = map[" "] = true;
    if (request.data.can_undo) map.escape = false;
  }
  if (request.type === "PRE_ROLL") map.enter = map[" "] = "roll";
  let pending = "";
  let timer = 0;
  function handle(event: KeyboardEvent) {
    if (event.altKey || event.ctrlKey || event.metaKey || event.repeat || event.defaultPrevented) return;
    const key = event.key.toLowerCase();
    if (typeof HTMLElement !== "undefined" && event.target instanceof HTMLElement && (
      event.target.closest("input,select,textarea,[contenteditable=true]") ||
      (["enter", " "].includes(key) && event.target.closest("button"))
    )) return;
    const diagonal = key.length === 1 && Object.keys(map).some(action => action.length === 2 && action.includes(key));
    if (!Object.hasOwn(map, key) && !diagonal) return;
    event.preventDefault();
    target.clearTimeout(timer);
    if (pending) {
      const chord = [pending + key, key + pending].find(action => action in map);
      pending = "";
      if (chord) return onSubmit(map[chord]);
    }
    if (diagonal) {
      pending = key;
      timer = target.setTimeout(() => {
        pending = "";
        if (key in map) onSubmit(map[key]);
      }, 180);
    } else if (key in map) onSubmit(map[key]);
  }
  target.addEventListener("keydown", handle);
  return () => { target.removeEventListener("keydown", handle); target.clearTimeout(timer); };
}

function useShortcuts({ request, onSubmit, busy, children, onStart, casting }: TrodainHudProps) {
  // Keep the first key of a diagonal across incidental HUD re-renders.
  const submit = useEffectEvent(onSubmit);
  useEffect(() => {
    if (busy || casting || children || !request || onStart || request.type !== "CHOOSE_PATH") return;
    return bindHudKeys(request, submit);
  }, [busy, request, children, onStart, casting]);
}

function PreRoll({ onStart, onSubmit, busy, state, request, overview, onOverview }: TrodainHudProps) {
  const [menu, setMenu] = useState(false);
  if (onStart) return <div className="th-roll-wrap">
    <button type="button" className="th-play" disabled={busy} onClick={onStart}>
      <Die/><span>Play match</span>
    </button>
  </div>;
  const hasOtherShops = state.players.some(p => p.player_id !== request?.player_id && !p.bankrupt && p.owned_properties.length > 0);
  const canChoose = (action: string) => {
    if (action === "buy_shop") return hasOtherShops;
    if (action === "sell_stock") return request?.data.has_stock !== false;
    if (action === "trade") return hasOtherShops || request?.data.has_shops !== false;
    return request?.data.has_shops !== false;
  };
  return <div className="th-panel th-menu" role="group" aria-label="Turn actions"
    onKeyDown={event => {
      if (menu && event.key === "Escape") setMenu(false);
      if (menu && event.key.toLowerCase() === "w") event.preventDefault();
    }}>
    <button type="button" className="th-roll" disabled={busy} onClick={() => onSubmit("roll")}>
      <Die/>Roll dice
    </button>
    <button type="button" disabled={busy} aria-pressed={overview} onClick={onOverview}>
      <ActionCrest action="overview"/>{overview ? "Return to play" : "View board"}
    </button>
    <button type="button" disabled={busy || !canChoose("sell_stock")} onClick={() => onSubmit("sell_stock")}>
      <ActionCrest action="sell_stock"/>Sell stocks
    </button>
    <button type="button" className="th-manage" aria-expanded={menu}
      onClick={() => setMenu(!menu)} disabled={busy}>
      <ActionCrest action="shops"/>Manage shops
    </button>
    <div className="th-shop-actions" role="group" aria-label="Shop actions" hidden={!menu}>
      {shopActions.map(([action, title]) => <button key={action} type="button"
        disabled={busy || !canChoose(action)} onClick={() => onSubmit(action)}>
        <ActionCrest action={action}/>{title}
      </button>)}
    </div>
  </div>;
}

function Investment({ request, state, onSubmit, busy }: DecisionProps) {
  const { data } = request;
  const cash = Number(data.cash);
  const offers = ((data.investable ?? []) as {square_id:number; max_capital:number}[]).map(s => ({
    id: s.square_id, square: state.board.squares[s.square_id],
    max: Math.max(0, Math.min(s.max_capital, Number(data.spendable_cash ?? cash))),
  }));
  const [selected, setSelected] = useState(offers.find(o => o.max > 0)?.id);
  const [quantity, setQuantity] = useState("1");
  const offer = offers.find(o => o.id === selected);
  const amount = Number(quantity);
  const valid = offer && amount > 0 && Number.isInteger(amount) && amount <= offer.max;
  const submit = () => { if (!busy && valid) onSubmit([offer.id, amount]); };
  const value = offer?.square?.shop_current_value;
  return <>
    <h2>Invest in a shop</h2>
    <div className="th-offers">
      {offers.map(o => <button type="button" key={o.id} disabled={busy || o.max <= 0} aria-pressed={o.id === selected}
        onClick={() => { setSelected(o.id); setQuantity("1"); }}>
        <i style={{ background: DISTRICT_BORDER_COLORS[o.square?.property_district ?? 0] }} />
        Shop #{o.id}<b>Max {formatGold(o.max)}</b>
      </button>)}
    </div>
    {!offer && <p role="status">No investment available</p>}
    {offer && <>
      {value != null && <p>Shop value　{formatGold(value)} → {formatGold(value + (valid ? amount : 0))}</p>}
      <div className="th-quantity">
        <label>Amount
          <input type="number" min={1} max={offer.max} step={1} value={quantity} aria-invalid={!valid}
            onKeyDown={event => {
              if (event.key === "Enter" && !event.repeat) { event.preventDefault(); submit(); }
            }} onChange={event => setQuantity(event.target.value)} disabled={busy} />
        </label>
        <button type="button" onClick={() => setQuantity(String(offer.max))} disabled={busy}>Max {formatGold(offer.max)}</button>
      </div>
      <p role="status">{!valid ? "Enter a whole number from 1 to " + formatGold(offer.max) :
        amount > cash ? "Sell stock to cover " + formatGold(amount - cash) :
        "Cash　" + formatGold(cash) + " → " + formatGold(cash - amount)}</p>
      <button type="button" className="th-gold" disabled={busy || !valid} onClick={submit}>
        Invest{valid && " " + formatGold(amount)}
      </button>
    </>}
    <button type="button" data-menu-back disabled={busy} onClick={() => onSubmit(null)}>Skip</button>
  </>;
}

const arrows: Record<string, string> = { arrowup: "w", arrowdown: "s", arrowleft: "a", arrowright: "d" };
function Venture({ request, onSubmit, colors = team, busy }: DecisionProps) {
  const grid = useRef<HTMLDivElement>(null);
  const cells = (request.data.cells ?? []) as (number | null)[][];
  const row = cells.findIndex(line => line.includes(null));
  const [[r,c], choose] = useState([row, cells[row]?.indexOf(null) ?? -1]);
  const valid = cells[r]?.[c] === null;
  const mark = (y: number, x: number) => String.fromCharCode(65+y) + (x+1);
  let reward = 0;
  if (valid) {
    for (const [dy, dx] of [[0,1],[1,0],[1,1],[1,-1]]) {
      let count = 1;
      for (const step of [-1, 1]) {
        for (let k = step; cells[r+dy*k]?.[c+dx*k] === request.player_id; k += step) count++;
      }
      for (const [threshold, bonus] of [[4,40],[5,50],[6,60],[7,70],[8,200]]) {
        if (count >= threshold) reward += bonus;
      }
    }
  }
  useEffect(() => {
    function move(event: KeyboardEvent) {
      if (busy || row < 0 || event.defaultPrevented || event.isComposing || event.altKey || event.metaKey || event.ctrlKey) return;
      if (document.body.dataset.gameplayHotkeysSuppressed === "true") return;
      const target = event.target instanceof HTMLElement ? event.target : null;
      if (target?.closest("input,select,textarea,[contenteditable=true]")) return;
      const key = event.key.toLowerCase();
      const dir = arrows[key] ?? key;
      if (dir === " " || dir === "enter") {
        // A tab-focused camera or sound button still owns its activation keys.
        if (target?.closest(".th-tools,.th-map")) return;
        event.preventDefault();
        if (!event.repeat && valid) onSubmit([r,c]);
      } else if (["w","a","s","d"].includes(dir)) {
        event.preventDefault();
        if (event.repeat) return;
        const y = Math.max(0, Math.min(cells.length-1, r + Number(dir === "s") - Number(dir === "w")));
        const x = Math.max(0, Math.min(cells[y].length-1, c + Number(dir === "d") - Number(dir === "a")));
        choose([y,x]);
        // Moving from the toolbar returns focus even when the card is taken.
        const card = grid.current?.children[y * cells[0].length + x] as HTMLButtonElement | undefined;
        (card?.disabled ? grid.current : card)?.focus({ preventScroll: true });
      }
    }
    window.addEventListener("keydown", move);
    return () => window.removeEventListener("keydown", move);
  }, [busy, cells, row, r, c, valid, onSubmit]);
  if (row < 0) return <p role="status">No open venture cards</p>;
  return <>
    <div className="th-venture" ref={grid} tabIndex={-1} role="group" aria-label="Venture cards"
      style={{ gridTemplateColumns: `repeat(${cells[0]?.length ?? 1}, 1fr)` }}>
      {cells.map((line, y) => line.map((id, x) =>
        <button type="button" key={mark(y,x)} aria-label={mark(y,x) + (id === null ? "" : " claimed")}
          style={id === null ? undefined : { backgroundColor: colors[id % colors.length] }}
          aria-pressed={y === r && x === c} disabled={busy || id !== null}
          onFocus={() => choose([y,x])}
          onClick={() => choose([y,x])} onDoubleClick={() => onSubmit([y,x])}>{id === null ? "?" : id}</button>
      ))}
    </div>
    <button type="button" className="th-gold" onClick={() => onSubmit([r,c])} disabled={busy || !valid}>
      {valid ? "Claim " + mark(r,c) : mark(r,c) + " already claimed"}{reward > 0 && " · +" + formatGold(reward)}
    </button>
  </>;
}

function Decision(props: DecisionProps) {
  const { state, request, busy, onSubmit } = props;
  const { data, type } = request;
  const square = state.board.squares[Number(data.square_id)];
  const district = square?.property_district;
  if (type === "CHOOSE_VENTURE_CELL") return <Venture {...props} />;
  if (type === "INVEST") return <Investment {...props} />;
  if (type === "CHOOSE_PATH") return <output className="th-route-description">
    Move with WASD. {Number(data.remaining)} {data.remaining === 1 ? "step" : "steps"} left.
    {getPathKeyActions(request).map(({ key, value, squareId, squareType }) =>
      <span key={key}> {key.toUpperCase().split("").join("+")} {value === "undo" ? "Undo step" : readableType(squareType ?? "Square") + " #" + squareId}</span>
    )}
  </output>;
  if (type === "CONFIRM_STOP") return <>
    <h2>{readableType(square?.type ?? "Square")} #{Number(data.square_id)}</h2>
    <button type="button" className="th-gold" onClick={() => onSubmit(true)} disabled={busy}>Stop here</button>
    {data.can_undo === true && <button type="button" data-menu-back onClick={() => onSubmit(false)} disabled={busy}>Undo step</button>}
  </>;
  if (type === "BUY_SHOP" || type === "FORCED_BUYOUT") return <>
    <h2>{type === "BUY_SHOP" ? "Buy this shop?" : "Buy out this shop?"}</h2>
    <p>Shop #{Number(data.square_id)}{district != null && " · " + districtLabel(district)}</p>
    <button type="button" className="th-gold" disabled={busy} onClick={() => onSubmit(true)}>Buy for {formatGold(Number(data.cost))}</button>
    <button type="button" data-menu-back disabled={busy} onClick={() => onSubmit(false)}>Pass</button>
  </>;
  return <h2>{readableType(type)}</h2>;
}

export function TrodainHud(props: TrodainHudProps) {
  const { request, state, turn, onStart, status, children, busy, casting = false } = props;
  useShortcuts(props);
  const trading = request && ["BUY_STOCK","SELL_STOCK","LIQUIDATION"].includes(request.type);
  const mapFits = !request || ["PRE_ROLL", "CHOOSE_PATH", "CONFIRM_STOP", "BUY_SHOP", "FORCED_BUYOUT"].includes(request.type);
  return <div className="th-hud" data-view={onStart ? "preview" : "match"} data-casting={casting} data-overview={props.overview}
    data-request={request?.type}>
    <Paint/>
    <header className="th-title">
      <Scroll/>
      <Keep/>
      <div>
        <h1>Castle Trodain</h1>
        <div className="th-meta"><Icon name="goal"/><span>Target {formatGold(state.board.target_networth)}</span>
          {turn != null && <><i/>Turn {turn}</>}</div>
      </div>
    </header>
    <PlayerRoster key={onStart ? "preview" : "match"} state={state} playerId={props.playerId} colors={props.colors}/>
    <Tools {...props}/>
    {!onStart && mapFits && <Locator {...props}/>}
    {status && <output className="th-status" key={status}>{status}</output>}
    {!casting && request?.type === "CHOOSE_VENTURE_CELL" &&
      <h2 className="th-venture-title">Pick a venture card</h2>}
    <div className="th-slot" data-prompt={request?.type} aria-busy={busy}>
      {!casting && (trading && request ? <Exchange {...props} request={request} /> : children || (onStart || request?.type === "PRE_ROLL" ? <PreRoll {...props} /> : request &&
        <div className={request.type==="CHOOSE_PATH"?"th-route-info":"th-panel th-choice"} key={request.type + JSON.stringify(request.data)}>
          <Decision {...props} request={request} />
        </div>))}
    </div>
  </div>;
}
