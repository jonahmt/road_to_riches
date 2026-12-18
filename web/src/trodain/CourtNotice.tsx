import { gameClock } from "./gameClock";
import { useEffect, useRef, useState } from "react";
import { districtLabel } from "../stockOverlay";
import type { PlayerState } from "../protocol";
import type { GameClientState } from "../useGameClient";
import "./notice.css";

interface Notice { title: string; text: string; debtorId?: number; transaction?: boolean }
const stockTrade = /^Player (\d+) (bought|sold) (\d+) stock in district (\d+)/;
const investment = /^Player (\d+) invested (\d+)G in square (\d+)/;

// Only translate known outcomes. Status logs, diagnostics and the events with
// dedicated presentations never appear as raw console text in the courtyard.
function describe(line: string, actor: number): Notice | null {
  let m = line.match(/^Player (\d+) gains (\d+)% commission for (\d+) turns\./);
  if (m) return { title: "Boon", text: `Player ${m[1]} earns ${m[2]}% commission for ${m[3]} turns` };
  if (/^Landed on square \d+ \(TAKE_A_BREAK\)/.test(line))
    return { title: "Take a Break", text: `Player ${actor}’s shops close for one round` };
  m = line.match(/^Player (\d+)'s commission status expired/);
  if (m) return { title: "Boon ended", text: `Player ${m[1]} no longer earns commission` };
  m = line.match(/^Player (\d+) bought shop at square (\d+)/);
  if (m) return { title: "Shop purchased", text: `Player ${m[1]} bought shop #${m[2]}` };
  m = line.match(investment);
  if (m) return { title: "Investment", text: `Player ${m[1]} invested ${m[2]}G in shop #${m[3]}` };
  m = line.match(stockTrade);
  if (m) return { title: districtLabel(Number(m[4])), text: `Player ${m[1]} ${m[2]} ${m[3]} ${m[3] === "1" ? "share" : "shares"}` };
  m = line.match(/^Player (\d+) forced buyout of square (\d+)/);
  if (m) return { title: "Buyout", text: `Player ${m[1]} took over shop #${m[2]}` };
  m = line.match(/^Player (\d+) sold shop (\d+) to the bank/);
  if (m) return { title: "Shop sold", text: `Player ${m[1]} sold shop #${m[2]} to the bank` };
  m = line.match(/^Player (\d+) (?:wins auction|won the liquidation auction) for square (\d+) at (\d+)G/);
  if (m) return { title: "Auction won", text: `Player ${m[1]} bought shop #${m[2]} for ${m[3]}G` };
  m = line.match(/^No bids for square (\d+)\. Player (\d+) receives base value/);
  if (m) return { title: "No bids", text: `Player ${m[2]} receives base value for shop #${m[1]}` };
  m = line.match(/^No bids in liquidation auction for square (\d+)/);
  if (m) return { title: "No bids", text: `Shop #${m[1]} stays unowned` };
  m = line.match(/^(?:Deal|Counter) accepted! Square (\d+) sold for (\d+)G/);
  if (m) return { title: "Deal accepted", text: `Shop #${m[1]} sold for ${m[2]}G`, transaction: true };
  if (/^(?:Trade|Counter-trade) accepted!/.test(line))
    return { title: "Trade accepted", text: "Ownership transferred", transaction: true };
  m = line.match(/^(Offer|Trade|Deal) rejected\./);
  if (m) return { title: m[1] + " declined", text: "No shops changed hands", transaction: true };
  m = line.match(/^Player (\d+) has negative cash!/);
  if (m) return { title: "Cash shortfall", text: `Player ${m[1]} must sell assets`, debtorId: Number(m[1]) };
  m = line.match(/^Player (\d+) completed a line! Bonus: (\d+)G/);
  if (m) return { title: "Venture bonus", text: `Player ${m[1]} earned ${m[2]}G for completing a line` };
  m = line.match(/^Rolled (\d+) — received (\d+)G!/);
  if (m) return { title: "Lucky Roll", text: `Player ${actor} rolled ${m[1]} and earned ${m[2]}G` };
  m = line.match(/^Player (\d+) warped to square (\d+)/);
  if (m) return { title: "Warp", text: `Player ${m[1]} moved to square #${m[2]}` };
  return null;
}

function matchesReceipt(line: string, data: Record<string, unknown>) {
  const trade = line.match(stockTrade);
  if (trade) return Number(trade[1]) === data.player_id && Number(trade[3]) === data.quantity &&
    Number(trade[4]) === data.district_id && (trade[2] === "sold" ? "sell" : "buy") === data.side;
  const invest = line.match(investment);
  if (invest) return Number(invest[1]) === data.player_id && Number(invest[2]) === data.amount &&
    Number(invest[3]) === data.square_id;
  const sale = line.match(/^Player (\d+) (?:bought shop at|forced buyout of) square (\d+)!/);
  return sale && Number(sale[1]) === data.buyer_id && Number(sale[2]) === data.square_id;
}

// The server can retract a move. The client also trims the oldest messages
// once the log fills, so array length alone cannot identify a new event.
export function noticeBatch(previous: string[], logs: string[], actor: number, presented?: Record<string, unknown>) {
  let overlap = Math.min(previous.length, logs.length);
  while (overlap && (logs[0] !== previous[previous.length - overlap] ||
    !logs.slice(0, overlap).every((s, i) => previous[previous.length - overlap + i] === s))) overlap--;
  // An undo and the next move may arrive in one React update.
  let prefix = 0;
  while (prefix < logs.length && prefix < previous.length && previous[prefix] === logs[prefix]) prefix++;
  const retracted = prefix > overlap || (!logs.length && !!previous.length);
  overlap = Math.max(prefix, overlap);
  const notices: Notice[] = [];
  if (overlap < logs.length) {
    let who = actor;
    for (let i = 0; i < logs.length; i++) {
      const start = logs[i].match(/^--- Player (\d+)'s turn ---/);
      if (start) who = Number(start[1]);
      if (i < overlap) continue;
      const reopened: string[] = [];
      for (const line of logs[i].split("\n")) {
        if (presented && matchesReceipt(line, presented)) {
          presented = undefined;
          continue;
        }
        const id = line.match(/^Square (\d+)'s closed status expired/);
        if (id) reopened.push("#" + id[1]);
        const item = describe(line, who);
        if (item) notices.push(item);
      }
      if (reopened.length) notices.push({
        title: "Open again", text: reopened.length === 1 ? "Shop " + reopened[0] : reopened.length + " shops reopened",
      });
    }
  }
  return { notices, retracted };
}

// Liquidation and its receipts can outlast a hidden notice. Recheck the
// debtor, not the player whose turn happens to be active when the HUD returns.
export function noticeExpired(notice: Notice, players: Pick<PlayerState, "player_id" | "ready_cash" | "bankrupt">[]) {
  if (notice.debtorId === undefined) return false;
  const debtor = players.find(player => player.player_id === notice.debtorId);
  return !!debtor && (debtor.bankrupt || debtor.ready_cash >= 0);
}

export function CourtNotice({ client }: { client: GameClientState }) {
  const { logs, gameId, gameState, presentations, pendingRequest, gameOverWinner } = client;
  const previous = useRef({ logs, gameId });
  // Logs follow all related presentations, including the district quote
  // after an investment. Hold the receipt across resolutions until then.
  const presented = useRef<Record<string, unknown> | undefined>(undefined);
  const active = presentations[0];
  const sequence = useRef(0);
  const [queue, setQueue] = useState<(Notice & { id: number })[]>([]);
  const current = queue[0];
  const expired = current && noticeExpired(current, gameState?.players ?? []);
  const actor = gameState?.players[gameState.current_player_index]?.player_id;
  const hidden = presentations.length > 0 || gameOverWinner !== undefined || actor == null ||
    !!pendingRequest && !["PRE_ROLL", "CHOOSE_PATH", "CONFIRM_STOP", "BUY_SHOP", "FORCED_BUYOUT"].includes(pendingRequest.type);
  useEffect(() => {
    const before = previous.current;
    previous.current = { logs, gameId };
    if (before.gameId !== gameId || actor == null || gameOverWinner !== undefined) {
      presented.current = undefined;
      setQueue([]);
      return;
    }
    // The log for the last receipt can arrive together with the next offer.
    const completed = presented.current;
    if (active?.type === "shop_purchase" || active?.type === "stock_trade" || active?.type === "shop_investment")
      presented.current = active.data;
    else if (before.logs !== logs) presented.current = undefined;
    if (before.logs === logs) return;
    const { notices, retracted } = noticeBatch(before.logs, logs, actor, completed);
    if (!retracted && !notices.length) return;
    const batch = notices.map(item => ({ ...item, id: ++sequence.current }));
    setQueue(q => [...(retracted ? [] : q), ...batch].slice(-3));
  }, [logs, actor, gameId, gameOverWinner, active]);

  useEffect(() => {
    if (!current) return;
    const dismiss = () => setQueue(q => q.filter(item => item.id !== current.id));
    if (expired) return dismiss();
    if (hidden) return;
    const timer = gameClock.setTimeout(dismiss, 2400);
    return () => gameClock.clearTimeout(timer);
  }, [current, expired, hidden]);

  if (!current || hidden || expired) return null;
  return <output className="court-notice" key={current.id} aria-live="polite"
    data-transaction={pendingRequest ? undefined : current.transaction}>
    <strong>{current.title}</strong>{current.text}
  </output>;
}
