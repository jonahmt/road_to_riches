import { useEffectEvent, useLayoutEffect, useRef, useState, type CSSProperties } from "react";
import { DISTRICT_COLORS } from "../boardColors";
import { formatGold as gold, stockValue } from "../format";
import { stockPrice, type GameState, type SquareInfo, type InputRequest } from "../protocol";
import { closedShopTurns, rankOf } from "../shopStatusPresentation";
import { clampStockQuantity, defaultStockQuantity, districtLabel, maxBuyQuantity, projectedStockPrice, type StockOverlayMode } from "../stockOverlay";
import { LocatorMap, team } from "./Locator";
import { Portrait as Knight } from "./Portrait";
import "./exchange.css";

type ShopRule = (state: GameState, square: SquareInfo) => number;
interface ExchangeProps {
  state: GameState;
  request: InputRequest;
  busy?: boolean;
  onSubmit: (value: unknown) => void;
  onBack?: () => void;
  rent?: ShopRule;
  baseRent?: ShopRule;
  capital?: ShopRule;
  playerId?: number | null;
  playback?: { district: number; quantity?: number; focus?: "confirm" | "skip" | "max" };
}

interface Holding { quantity: number; price?: number; price_per_share?: number }
interface Options { stock?: Record<string, Holding>; cash_deficit?: number }

export function exchangeMarket(state: GameState, request: InputRequest) {
  const { data, type } = request;
  const mode: StockOverlayMode = type === "BUY_STOCK" ? "buy" : type === "SELL_STOCK" ? "sell" : "liquidate";
  const player = state.players.find(p => p.player_id === request.player_id);
  const cash = Number(data.cash ?? player?.ready_cash ?? 0);
  const options = data.options as Options | undefined;
  const deficit = options?.cash_deficit ?? Math.max(0, -cash);
  const available = (mode === "liquidate" ? options?.stock : data.holdings) as Record<string, Holding> | undefined;
  const prices = new Map(((data.stocks ?? []) as { district_id: number; price: number }[])
    .map(s => [s.district_id, s.price]));
  const rows = state.stock.stocks.map(stock => {
    const id = stock.district_id;
    const holding = available?.[id];
    const price = prices.get(id) ?? holding?.price ?? holding?.price_per_share ?? stockPrice(stock);
    // Only permit districts explicitly offered by the server.
    const maximum = mode === "buy" ? (prices.has(id) ? maxBuyQuantity(cash, price) : 0)
      : Math.max(0, holding?.quantity ?? 0);
    return { id, price, maximum, initial: defaultStockQuantity(mode, maximum, price, deficit) };
  }).sort((a, b) => a.id - b.id);
  return { mode, player, cash, deficit, rows };
}

export function exchangeOrder(mode: StockOverlayMode, district: number, quantity: number) {
  return mode === "liquidate" ? ["stock", district, quantity] : [district, quantity];
}

// Seven silhouettes mirror the board levels without needing another 3D view.
function ShopMark({ owner, rank }: { owner: number | null; rank: number }) {
  const paint = owner == null ? "#c9cfd2" : team[owner];
  const glass = "#344965";
  const wall = "#fff0cf";
  const top = rank === 2 ? 43 : rank === 3 ? 35 : 29;
  return <svg className="cx-shop" viewBox="0 0 86 80" preserveAspectRatio="xMidYMax meet"
    aria-hidden="true" stroke="#152337" strokeWidth="2.3" strokeLinejoin="round" strokeLinecap="round">
    <path d="M3 71 65 66 83 71 33 78Z" fill="#111a32" opacity=".7"/>
    {rank === 1 ? <>
      <path d="M21 65V38M63 65V38" strokeWidth="7"/>
      <path d="M21 65V38M63 65V38" stroke="#e8b475" strokeWidth="3.5"/>
      <path fill={paint} d="M14 43 27 28H58L71 43V50H14Z"/>
      <path d="M19 42 29 31H56M19 46H65" stroke="#fff2ce"/>
      <path fill={wall} d="M17 58H68L65 73H19Z"/>
      <path fill={paint} d="M14 55H71V61H14Z"/>
      <path stroke={paint} strokeWidth="4" d="M25 67H60"/>
    </> : rank <= 5 ? <>
      <path fill={wall} d={`M17 ${top}H65V73H17Z`}/>
      <path fill="#b7a589" d={`M65 ${top}L74 ${top+4}V69L65 73Z`}/>
      <path fill={paint} d={`M11 ${top+2}L22 ${top-9}H61L76 ${top+2}Z`}/>
      {rank === 2 && <path fill={paint} d="M11 44H65L70 53H9Z"/>}
      {rank === 3 && <path fill={wall} d="M20 38 41 18 62 38Z"/>}
      {rank === 4 && <path fill={paint} d="M9 31V16L18 9 27 16V31ZM55 31V16L64 9 73 16V31Z"/>}
      {rank === 5 && <>
        <path d="M41 13V4" strokeWidth="3"/>
        <path fill={paint} d="M21 23Q24 7 41 7T61 23Z"/>
        <path d="M30 18Q32 11 41 11" stroke="#fff2ce"/>
      </>}
      {rank >= 3 && <path fill={glass} d="M23 42h7v7h-7ZM38 42h7v7h-7ZM53 42h7v7h-7Z"/>}
      {rank >= 4 && <path fill={paint} d="M12 32H69V39H12Z"/>}
      <path fill={glass} d="M22 67V59a5 5 0 0 1 10 0v8ZM36 73V60a5 5 0 0 1 10 0v13ZM51 67V59a5 5 0 0 1 10 0v8Z"/>
      <path d="M14 53H68" stroke={paint} strokeWidth="3"/>
    </> : <>
      <path fill={wall} d="M20 73V36H66V73Z"/>
      {rank === 7 && <>
        <path fill={paint} d="M28 56V19H33V11H38V4H48V11H53V19H58V56Z"/>
        <path d="M36 24V47M43 17V47M50 24V47" stroke="#fff2ce" strokeWidth="3"/>
      </>}
      {[5, 55].map(x => <g key={x} transform={`translate(${x} ${rank === 6 ? 16 : 29})`}>
        <path fill={wall} d="M2 55V4H24V55Z" transform={rank === 6 ? undefined : "scale(1 .8)"}/>
        <path fill={paint} d="M0 8V0H26V8Z"/>
        {Array.from({length:rank === 6 ? 4 : 3}, (_, i) =>
          <path key={i} fill={glass} d={`M7 ${13+i*9}h12v4H7Z`} strokeWidth="1"/>)}
      </g>)}
      <path fill={wall} d="M26 73V52H60V73Z"/>
      <path fill={paint} d="M22 50H64V57H22Z"/>
      <path fill={glass} d="M36 73V65Q43 57 50 65V73Z"/>
      <path d="M43 64V73" stroke="#d8c795"/>
    </>}
  </svg>;
}

interface ExchangeKeys {
  editing: boolean;
  quantity: number;
  max: number;
  busy?: boolean;
  previous: string;
  choose: (step: number) => void;
  adjust: (quantity: number) => void;
  activate: () => void;
  back: () => void;
}

// Accept held direction keys only in the phase where the key went down.
// On a transition, held Space must not send the newly opened order.
export function exchangeKey(e: KeyboardEvent, keys: ExchangeKeys) {
  const key = e.key.toLowerCase();
  if (e.altKey || e.ctrlKey || e.metaKey || e.isComposing || e.defaultPrevented ||
    !["w", "a", "s", "d", " ", "enter", "escape"].includes(key)) return;
  e.preventDefault();
  e.stopImmediatePropagation();
  if (keys.busy || (e.repeat && keys.previous !== key)) return;
  if (key === "escape") {
    if (!e.repeat) keys.back();
  } else if (key === " " || key === "enter") {
    if (!e.repeat) keys.activate();
  } else {
    const step = key === "w" || key === "a" ? -1 : 1;
    if (keys.editing) keys.adjust(clampStockQuantity(
      key === "w" ? keys.max : key === "s" ? 1 : keys.quantity + step, keys.max));
    else keys.choose(step);
    return key;
  }
}

interface QuantityProps {
  mode: StockOverlayMode;
  id: number;
  max: number;
  price: number;
  pendingFluctuation?: number;
  cash: number;
  deficit: number;
  amount: string;
  focusMax?: boolean;
  busy?: boolean;
  setAmount: (value: string) => void;
}

const money = (amount: number) => gold(amount) + "G";

export function ExchangeQuantity({mode, id, max, price, pendingFluctuation = 0, cash, deficit, amount, busy, setAmount, focusMax}: QuantityProps) {
  const quantity = Number(amount);
  const valid = Number.isInteger(quantity) && quantity > 0 && quantity <= max;
  // Orders settle at the quoted price. The projection is for the end of the turn.
  const projected = valid ? projectedStockPrice(price, pendingFluctuation, mode, quantity) : price;
  const total = quantity * price;
  const buying = mode === "buy", forced = mode === "liquidate";
  const after = cash + total * (buying ? -1 : 1);
  const adjust = (n: number) => setAmount(String(clampStockQuantity(n, max)));
  const remaining = Math.max(0, deficit - (valid ? total : 0));
  return <section className="cx-order" aria-label={districtLabel(id)}>
    <div className="cx-entry">
      <div className="cx-step">
        <input type="number" aria-label="Shares" disabled={busy} min="1" max={max} step="1" value={amount}
          onFocus={event => event.currentTarget.select()} onChange={e => setAmount(e.target.value)} aria-invalid={!valid}/>
        <span aria-hidden="true" data-long={quantity > 999}>{valid ? String(quantity).padStart(3, "0") : "—"}</span>
        <button type="button" aria-label="Increase shares" disabled={busy || quantity >= max} onClick={() => adjust(quantity + 1)}>▲</button>
        <button type="button" aria-label="Decrease shares" disabled={busy || quantity <= 1} onClick={() => adjust(quantity - 1)}>▼</button>
      </div>
      <button type="button" onClick={() => adjust(max)} disabled={busy} data-court-focus={focusMax || undefined}>Max {max}</button>
    </div>
    <dl aria-live="polite">
      <dt>{buying ? "Purchase amount" : "Sale amount"}</dt>
      <dd className="cx-values">{valid ? <><span>{money(price)} × {quantity}</span> = <span>{money(total)}</span></> : "—"}</dd>
      <dt>Ready cash</dt><dd className="cx-values">{valid ? <><span>{money(cash)}</span> → <span>{money(after)}</span></> : "—"}</dd>
      <dt>Stock price <small>(projected)</small></dt>
      <dd className="cx-values"><span>{money(price)}</span> → <strong className={projected > price ? "cx-rise" : projected < price ? "cx-fall" : undefined}>
        {valid ? money(projected) : "—"}
      </strong></dd>
      {forced && remaining > 0 && <><dt>Still needed</dt><dd>{money(remaining)}</dd></>}
    </dl>
  </section>;
}

export function Exchange(props: ExchangeProps) {
  return <Market key={JSON.stringify(props.request)} {...props}/>;
}

function Market({ state, request, busy, onSubmit, onBack, rent, baseRent, capital, playback, playerId = request.player_id }: ExchangeProps) {
  const { mode, rows, player, cash, deficit } = exchangeMarket(state, request);
  const ownerName = (id: number) => id === playerId ? "You" : "Player " + id;
  const options = rows.filter(r => r.maximum > 0);
  const [cursor, select] = useState(options[0]?.id);
  const [entry, setAmount] = useState<string | null>(null);
  const selected = playback?.district ?? cursor;
  const amount = playback ? playback.quantity === undefined ? null : String(playback.quantity) : entry;
  const observing = !!playback;
  // A trader can survey all districts, even those where they hold no shares.
  const row = rows.find(r => r.id === selected) ?? options[0] ?? rows[0];
  const selectedRow = row?.maximum ? row : undefined;
  const id = row?.id ?? 0;
  const max = row?.maximum ?? 0, price = row?.price ?? 0;
  const editing = amount !== null && !!selectedRow;
  const quantity = Number(amount);
  const valid = editing && Number.isInteger(quantity) && quantity > 0 && quantity <= max;
  const buying = mode === "buy", forced = mode === "liquidate";
  const title = !options.length ? (buying ? "No affordable shares" : "No holdings to sell")
    : editing ? <><span>Up to {max} {max === 1 ? "share" : "shares"}.</span>
      <span>{buying ? "Buy" : "Sell"} how many?</span></>
    : buying ? "Invest in which district?" : "Sell in which district?";
  const shops = state.board.squares.filter(s => s.type === "SHOP" && s.property_district === id);
  const dialog = useRef<HTMLElement>(null);
  const sent = useRef(false);
  const open = (offer: typeof row) => {
    if (!offer?.maximum || busy) return;
    select(offer.id);
    setAmount(String(offer.initial));
  };
  const previous = useRef("");
  const back = () => {
    if (busy || sent.current) return;
    if (editing) setAmount(null);
    else if (forced || (buying && onBack)) onBack?.();
    else { sent.current = true; onSubmit(null); }
  };
  const commit = () => {
    if (busy || sent.current) return;
    if (!editing) {
      if (selectedRow) open(selectedRow);
      else if (!options.length) back();
      return;
    }
    if (!valid) return;
    sent.current = true;
    onSubmit(exchangeOrder(mode, id, quantity));
  };
  useLayoutEffect(() => { if (!busy) sent.current = false; }, [busy, request]);
  useLayoutEffect(() => {
    previous.current = "";
    if (!busy && !observing) dialog.current?.focus({ preventScroll: true });
  }, [editing, busy, observing]);
  const keydown = useEffectEvent((e: KeyboardEvent) => {
    if (document.body.dataset.gameplayHotkeysSuppressed === "true" ||
        document.querySelector(".ce-overlay, .court-growth, .ta-overlay, .tr-results[open]")) return;
    if (e.altKey || e.ctrlKey || e.metaKey || e.isComposing || e.defaultPrevented) return;
    const key = e.key.toLowerCase();
    if (key === "tab" && dialog.current) {
      const list = Array.from(dialog.current.querySelectorAll<HTMLElement>("button:enabled, input:enabled"));
      if (!list.length) return;
      e.preventDefault();
      const at = list.indexOf(document.activeElement as HTMLElement);
      const next = at < 0 ? (e.shiftKey ? list.length - 1 : 0) : (at + (e.shiftKey ? -1 : 1) + list.length) % list.length;
      list[next].focus();
      return;
    }
    const direction = exchangeKey(e, {
      editing, quantity, max, busy, previous: previous.current, back,
      activate: () => {
        if (e.target instanceof HTMLButtonElement && dialog.current?.contains(e.target)) e.target.click();
        else commit();
      },
      choose: step => {
        if (!row || !options.length) return;
        select(rows[(rows.indexOf(row) + step + rows.length) % rows.length].id);
      },
      adjust: n => setAmount(String(n))
    });
    if (direction) {
      previous.current = direction;
      dialog.current?.focus({ preventScroll: true });
    }
  });
  useLayoutEffect(() => {
    if (observing) return;
    window.addEventListener("keydown", keydown, true);
    return () => window.removeEventListener("keydown", keydown, true);
  }, [observing]);

  return <section className="court-exchange" role="dialog" aria-modal="true" aria-labelledby="cx-title"
    onClick={e => {
      // A pointer click on Max or a stepper should not change the Space action.
      if (e.detail && e.target instanceof Element && e.target.closest("button")) dialog.current?.focus({preventScroll: true});
    }}
    ref={dialog} tabIndex={-1} aria-busy={!!busy} data-phase={editing ? "quantity" : "district"} inert={observing}
    style={{ "--district": DISTRICT_COLORS[id], "--trader": team[request.player_id] } as CSSProperties}>
    <div className="cx-layout">
      <h2 id="cx-title" aria-description={forced ? "Raise " + gold(deficit) + " in cash" : undefined}>{title}</h2>
      <div className="cx-purse">
        <Knight index={request.player_id}/>
        <dl><dt>Stocks</dt><dd>{money(player ? stockValue(state, player) : 0)}</dd>
          <dt>Ready cash</dt><dd data-deficit={cash < 0 || undefined}>{money(cash)}</dd></dl>
      </div>
      {editing ? <ExchangeQuantity mode={mode} id={id} max={max} price={price} cash={cash} deficit={deficit}
          pendingFluctuation={state.stock.stocks.find(s => s.district_id === id)?.pending_fluctuation}
          amount={amount} busy={busy} setAmount={setAmount} focusMax={playback?.focus === "max"}/> : <figure className="cx-locator">
        <LocatorMap state={state} district={id}/>
        {!selectedRow && <figcaption>{buying ? "Insufficient cash" : "No shares here"}</figcaption>}
      </figure>}
      <div className="cx-table" role="group" aria-label="District shares">
        <div className="cx-row cx-head"><span aria-hidden="true"/><span title="Stock price">
          <svg className="cx-bond" aria-label="Stock price" role="img" viewBox="0 0 42 28">
            <path d="M1 1H41V27H1Z" fill="#f6e7bd" stroke="#0c182a" strokeWidth="1.5"/>
            <path d="M4 4H38V24H4Z M6 6H36V22H6Z" stroke="#478469" strokeWidth="1.6" fill="none"/>
            <circle cx="21" cy="14" r="8" fill="#ffd575" stroke="#8e5b2e"/>
            <path d="M21 8 23 12 27 12.4 24 15.5 25 20 21 17.6 17 20 18 15.5 15 12.4 19 12Z" fill="#754722"/>
          </svg>
        </span>
          {state.players.map(p => <span key={p.player_id} title={ownerName(p.player_id)}
            style={{ "--banner": team[p.player_id] } as CSSProperties}><Knight index={p.player_id}/></span>)}
        </div>
        {rows.map(r => <button type="button" key={r.id} className="cx-row"
          aria-label={districtLabel(r.id) + ", " + gold(r.price) + " per share. " +
            state.players.map(p => ownerName(p.player_id) + ": " + (p.owned_stock[r.id] ?? 0)).join(", ")}
          style={{ "--stripe": DISTRICT_COLORS[r.id] } as CSSProperties}
          data-max={r.maximum} aria-pressed={r.id === id}
          disabled={busy || !r.maximum} onClick={() => open(r)}>
          <span>{districtLabel(r.id)}</span><b>{gold(r.price)}</b>
          {state.players.map(p => <span key={p.player_id}>{p.owned_stock[r.id] || "–"}</span>)}
        </button>)}
      </div>
      <div className="cx-shops" aria-label={districtLabel(id) + " shops"}>
        <div className="cx-labels"><span>Shop value</span><span>Shop price</span><span>Max. capital</span></div>
        {shops.map(s => {
          const shopPrice = rent?.(state, s) ?? s.shop_base_rent ?? 0;
          const rank = rankOf(baseRent?.(state, s) ?? shopPrice);
          const owner = s.property_owner == null ? "Unowned" : ownerName(s.property_owner);
          const values = [
            money(s.shop_current_value ?? s.shop_base_value ?? 0),
            closedShopTurns(s.statuses) != null ? "Closed" : money(shopPrice),
            s.property_owner == null || !capital ? "–" : money(capital(state, s)),
          ];
          return <div className="cx-estate" key={s.id} style={{borderColor:s.property_owner == null ? undefined : team[s.property_owner]}} title={`Shop #${s.id} · Level ${rank} · ${owner}`}>
            <ShopMark owner={s.property_owner} rank={rank}/>
            {values.map((value,index)=><span key={index} data-wide={value.length >= 7 || undefined}>{value}</span>)}
          </div>;
        })}
      </div>
      <div className="cx-controls">
        <small>{observing ? ownerName(request.player_id) : editing ? "A / D  Adjust   ·   W  Max   ·   S  Min" : "W / S  District"}</small>
        {(editing || !forced || onBack) && <button type="button" disabled={busy} onClick={back} data-court-focus={playback?.focus === "skip" || undefined}>
          {!observing && <kbd>Esc</kbd>}{editing || forced || (buying && onBack) ? "Back" : "Skip"}</button>}
        {selectedRow && <button type="button" className="cx-confirm" disabled={busy || (editing && !valid)} onClick={commit}
          data-court-focus={playback?.focus === "confirm" || undefined}>
          {!observing && <kbd>Space</kbd>}{editing ? buying ? "Buy" : "Sell" : "Choose"}</button>}
      </div>
    </div>
  </section>;
}
