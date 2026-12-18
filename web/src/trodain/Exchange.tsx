import { useEffectEvent, useLayoutEffect, useRef, useState, type CSSProperties } from "react";
import { DISTRICT_COLORS } from "../boardColors";
import { formatGold as gold, stockValue } from "../format";
import { stockPrice, type GameState, type SquareInfo, type InputRequest } from "../protocol";
import { closedShopTurns } from "../shopStatusPresentation";
import { clampStockQuantity, defaultStockQuantity, districtLabel, maxBuyQuantity, type StockOverlayMode } from "../stockOverlay";
import { LocatorMap, team } from "./Locator";
import { Knight } from "./TrodainHud";
import "./exchange.css";

type ShopRule = (state: GameState, square: SquareInfo) => number;
interface ExchangeProps {
  state: GameState;
  request: InputRequest;
  busy?: boolean;
  onSubmit: (value: unknown) => void;
  onBack?: () => void;
  rent?: ShopRule;
  capital?: ShopRule;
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

// Ink illustrations stay legible at thumbnail size, with the owner's roof colour.
function ShopMark({ square }: { square: SquareInfo }) {
  const owner = square.property_owner;
  return <svg className="cx-shop" viewBox="0 0 74 55" aria-hidden="true" stroke="#172339" strokeWidth="2" strokeLinejoin="round">
    <path d="m7 45 43-7 21 6-16 8-45-2Z" fill="#18233999"/>
    <path d="M13 21 49 17 61 21V41L51 46 13 43Z" fill="#ffefd1"/>
    <path d="M51 23 61 19V41L51 46Z" fill="#c9ae86"/>
    <path d="M15 24V9H43L50 6 66 20 51 25Z" fill={owner == null ? "#cad2d6" : team[owner]}/>
    <path d="M6 22 28 5 51 25Z" fill={owner == null ? "#f6edce" : team[owner]}/>
    <path d="m11 21 17-13 15 13" stroke="#fff0bd" fill="none"/>
    <path d="M17 29h8v8h-8ZM39 30h8v8h-8ZM28 44V32Q32 27 36 32V44ZM54 29l4-2v8l-4 2Z" fill="#394e62"/>
    <path d="M10 22 51 25V30L10 27Z" fill="#e1b064"/>
    <path d="M28 14v5m-3-2h6" stroke="#1d3046"/>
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
  cash: number;
  deficit: number;
  amount: string;
  busy?: boolean;
  setAmount: (value: string) => void;
}

export function ExchangeQuantity({mode, id, max, price, cash, deficit, amount, busy, setAmount}: QuantityProps) {
  const quantity = Number(amount);
  const valid = Number.isInteger(quantity) && quantity > 0 && quantity <= max;
  const total = quantity * price;
  const buying = mode === "buy", forced = mode === "liquidate";
  const after = cash + total * (buying ? -1 : 1);
  const adjust = (n: number) => setAmount(String(clampStockQuantity(n, max)));
  return <section className="cx-order">
        <h3>{districtLabel(id)}</h3>
        <div className="cx-step">
          <button type="button" aria-label="Decrease shares" disabled={busy || quantity <= 1} onClick={() => adjust(quantity - 1)}>◀</button>
          <input type="number" aria-label="Shares" disabled={busy} min="1" max={max} step="1" value={amount}
            onChange={e => setAmount(e.target.value)} aria-invalid={!valid}/>
          <button type="button" aria-label="Increase shares" disabled={busy || quantity >= max} onClick={() => adjust(quantity + 1)}>▶</button>
        </div>
        <button type="button" disabled={busy} onClick={() => adjust(max)}>Max {max}</button>
        <dl aria-live="polite">
          <dt>Share price</dt><dd>{gold(price)}</dd>
          <dt>{buying ? "Cost" : "Sale"}</dt><dd>{valid ? gold(price) + " × " + quantity + " = " + gold(total) : "—"}</dd>
          <dt>Cash</dt><dd>{valid ? gold(cash) + " → " + gold(after) : "—"}</dd>
          {forced && <><dt>Still needed</dt><dd>{gold(Math.max(0, deficit - (valid ? total : 0)))}</dd></>}
        </dl>
      </section>;
}

export function Exchange(props: ExchangeProps) {
  return <Market key={JSON.stringify(props.request)} {...props}/>;
}

function Market({ state, request, busy, onSubmit, onBack, rent, capital }: ExchangeProps) {
  const { mode, rows, player, cash, deficit } = exchangeMarket(state, request);
  const ownerName = (id: number) => id === request.player_id ? "You" : "Player " + id;
  const options = rows.filter(r => r.maximum > 0);
  const [selected, select] = useState(options[0]?.id);
  const [amount, setAmount] = useState<string | null>(null);
  const selectedRow = options.find(r => r.id === selected) ?? options[0];
  const row = selectedRow ?? rows[0];
  const id = row?.id ?? 0;
  const max = row?.maximum ?? 0, price = row?.price ?? 0;
  const editing = amount !== null && !!selectedRow;
  const quantity = Number(amount);
  const valid = editing && Number.isInteger(quantity) && quantity > 0 && quantity <= max;
  const buying = mode === "buy", forced = mode === "liquidate";
  const title = !selectedRow ? (buying ? "No affordable shares" : "No holdings to sell")
    : editing ? (buying ? "Buy" : "Sell") + " how many shares?"
    : buying ? "Invest in which district?" : forced ? "Raise " + gold(deficit) + " in cash" : "Sell in which district?";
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
    else if (forced) onBack?.();
    else { sent.current = true; onSubmit(null); }
  };
  const commit = () => {
    if (busy || sent.current) return;
    if (!editing) return selectedRow ? open(selectedRow) : back();
    if (!valid) return;
    sent.current = true;
    onSubmit(exchangeOrder(mode, id, quantity));
  };
  useLayoutEffect(() => { if (!busy) sent.current = false; }, [busy, request]);
  useLayoutEffect(() => {
    previous.current = "";
    if (!busy) dialog.current?.focus({ preventScroll: true });
  }, [editing, busy]);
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
        if (!selectedRow) return;
        select(options[(options.indexOf(selectedRow) + step + options.length) % options.length].id);
      },
      adjust: n => setAmount(String(n))
    });
    if (direction) {
      previous.current = direction;
      dialog.current?.focus({ preventScroll: true });
    }
  });
  useLayoutEffect(() => {
    window.addEventListener("keydown", keydown, true);
    return () => window.removeEventListener("keydown", keydown, true);
  }, []);

  return <section className="court-exchange" role="dialog" aria-modal="true" aria-labelledby="cx-title"
    onClick={e => {
      // A pointer click on Max or a stepper should not change the Space action.
      if (e.detail && e.target instanceof Element && e.target.closest("button")) dialog.current?.focus({preventScroll: true});
    }}
    ref={dialog} tabIndex={-1} aria-busy={!!busy} data-phase={editing ? "quantity" : "district"}
    style={{ "--district": DISTRICT_COLORS[id] } as CSSProperties}>
    <div className="cx-layout">
      <h2 id="cx-title">{title}</h2>
      <dl className="cx-purse"><dt>Stock value</dt><dd>{gold(player ? stockValue(state, player) : 0)}</dd>
        <dt>Ready cash</dt><dd>{gold(cash)}</dd></dl>
      {editing ? <ExchangeQuantity mode={mode} id={id} max={max} price={price} cash={cash} deficit={deficit}
          amount={amount} busy={busy} setAmount={setAmount}/> : <figure className="cx-locator">
        <LocatorMap state={state} district={id}/>
        <figcaption>{districtLabel(id)}<strong>{gold(price)}</strong></figcaption>
      </figure>}
      <div className="cx-table" role="group" aria-label="District shares">
        <div className="cx-row cx-head"><span>District</span><span>Price</span>
          {state.players.map(p => <span key={p.player_id} title={ownerName(p.player_id)}
            style={{ "--banner": team[p.player_id] } as CSSProperties}><Knight index={p.player_id}/></span>)}
        </div>
        {rows.map(r => <button type="button" key={r.id} className="cx-row"
          aria-label={districtLabel(r.id) + ", " + gold(r.price) + " per share. " +
            state.players.map(p => ownerName(p.player_id) + ": " + (p.owned_stock[r.id] ?? 0)).join(", ")}
          style={{ "--stripe": DISTRICT_COLORS[r.id] } as CSSProperties}
          data-max={r.maximum} aria-pressed={r.id === selectedRow?.id}
          disabled={busy || !r.maximum} onClick={() => open(r)}>
          <span>{districtLabel(r.id)}</span><b>{gold(r.price)}</b>
          {state.players.map(p => <span key={p.player_id}>{p.owned_stock[r.id] || "–"}</span>)}
        </button>)}
      </div>
      <div className="cx-shops" aria-label={districtLabel(id) + " shops"}>
        <div className="cx-labels"><span>Shop value</span><span>Shop price</span><span>Max. capital</span></div>
        {shops.map(s => <div className="cx-estate" key={s.id} title={"Shop #" + s.id +
          (s.property_owner == null ? " · Unowned" : " · " + ownerName(s.property_owner))}>
          <ShopMark square={s}/>
          <span>{gold(s.shop_current_value ?? s.shop_base_value)}</span>
          <span>{closedShopTurns(s.statuses) != null ? "Closed" : gold(rent?.(state, s) ?? s.shop_base_rent)}</span>
          <span>{s.property_owner == null ? "–" : gold(capital?.(state, s))}</span>
        </div>)}
      </div>
      <div className="cx-controls">
        <small>{editing ? "A / D  Adjust   ·   W  Max   ·   S  Min" : "W / S  District"}</small>
        {(editing || !forced || onBack) && <button type="button" disabled={busy} onClick={back}>
          <kbd>Esc</kbd>{editing || forced ? "Back" : "Skip"}</button>}
        {selectedRow && <button type="button" className="cx-confirm" disabled={busy || (editing && !valid)} onClick={commit}>
          <kbd>Space</kbd>{editing ? buying ? "Buy" : "Sell" : "Choose"}</button>}
      </div>
    </div>
  </section>;
}
