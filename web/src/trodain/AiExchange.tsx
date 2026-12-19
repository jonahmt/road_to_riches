import { useEffect, useEffectEvent, useLayoutEffect, useState, type ComponentProps } from "react";
import type { GameState, InputRequest } from "../protocol";
import { currentShopRent, remainingShopCapital } from "../shopQuotes";
import { adjustedRent } from "../shopStatusPresentation";
import { Exchange, exchangeMarket } from "./Exchange";
import { Investment, investmentOffers, type useInvestment } from "./Investment";
import { StockOffer } from "./TrodainHud";
import { gameClock } from "./gameClock";

export interface AiFinanceFrame {
  trading: boolean;
  investment?: ReturnType<typeof useInvestment>;
}

interface Props {
  state: GameState;
  request: InputRequest;
  response: unknown;
  playerId?: number | null;
  draw?: ComponentProps<typeof Investment>["draw"];
  onFrame?: (frame: AiFinanceFrame) => void;
  onDone: () => void;
}

type FinanceStep = { ms: number } & (
  | { kind: "offer"; accept: boolean }
  | { kind: "market"; cursor: NonNullable<ComponentProps<typeof Exchange>["playback"]> }
  | { kind: "invest"; flow: NonNullable<AiFinanceFrame["investment"]>;
      cursor: NonNullable<ComponentProps<typeof Investment>["playback"]> }
);

const noop = () => {};

// Start at the same default as the player. Never count up from one when
// the exchange already opens at the exact maximum the AI ordered.
function amounts(initial: number, target: number, max: number) {
  const steps = Math.min(Math.abs(target - initial), 8);
  const frames: { amount: number; ms: number; focus?: "confirm" | "max" }[] = [];
  for (let i = 0; i < steps; i++) {
    frames.push({ amount: Math.round(initial + (target - initial) * i / steps), ms: i ? 95 : 380 });
  }
  frames.push({ amount: target, ms: 880, focus: target === max ? "max" : undefined });
  frames.push({ amount: target, ms: 480, focus: "confirm" });
  return frames;
}

// The server's accepted response is the destination. Intermediate selections
// only drive the view and never submit another order or change the balance.
export function financeSteps(state: GameState, request: InputRequest, response: unknown): FinanceStep[] {
  const steps: FinanceStep[] = [];
  const order = Array.isArray(response) ? response : [];
  const [id, quantity] = request.type === "LIQUIDATION" ? order.slice(1) : order;
  const valid = (max: number) => Number.isInteger(quantity) && quantity > 0 && quantity <= max;
  if (request.type === "INVEST") {
    const { landed, cash, offers, squares, first } = investmentOffers(state, request);
    const start = offers.findIndex(o => o.square.id === first);
    const end = offers.findIndex(o => o.square.id === id && valid(o.max));
    const eligible = new Set(squares.map(s => s.id));
    const flow = (phase: "ask" | "select" | "amount", index: number) => ({
      phase, cash, squares, eligible, change: noop, offer: offers[index],
      square: phase === "ask" ? landed : offers[index].square,
    });
    const ask = flow("ask", start);
    if (start >= 0) steps.push({ kind: "invest", flow: ask, cursor: {accept: true}, ms: end < 0 ? 420 : 850 });
    if (end < 0) {
      steps.push({ kind: "invest", flow: ask, cursor: {accept: false}, ms: 650 });
      return steps;
    }
    // Traverse the shop picker's Previous / Next cycle, including wraparound.
    const count = offers.length;
    const direction = (end - start + count) % count <= count / 2 ? 1 : -1;
    for (let i = start; i !== end; i = (i + direction + count) % count) {
      steps.push({ kind: "invest", flow: flow("select", i), cursor: {accept: true}, ms: i === start ? 510 : 290 });
    }
    steps.push({ kind: "invest", flow: flow("select", end), cursor: {accept: true, focus: "confirm"}, ms: 790 });
    const max = offers[end].max;
    const selected = flow("amount", end);
    for (const {amount, focus, ms} of amounts(max, quantity, max)) {
      steps.push({ kind: "invest", flow: selected, cursor: {accept: true, amount, focus}, ms });
    }
    return steps;
  }

  const {rows, mode} = exchangeMarket(state, request);
  const start = Math.max(0, rows.findIndex(row => row.maximum > 0));
  const end = rows.findIndex(row => row.id === id && valid(row.maximum));
  if (mode === "buy") {
    steps.push({ kind: "offer", accept: true, ms: end < 0 ? 420 : 850 });
    if (end < 0) {
      steps.push({ kind: "offer", accept: false, ms: 650 });
      return steps;
    }
  }
  if (end < 0) {
    steps.push({ kind: "market", cursor: {district: rows[start]?.id ?? 0, focus: "skip"}, ms: 920 });
    return steps;
  }
  for (let i = start; i < end; i++) {
    steps.push({ kind: "market", cursor: {district: rows[i].id}, ms: i === start ? 540 : 235 });
  }
  steps.push({ kind: "market", cursor: {district: id, focus: "confirm"}, ms: start === end ? 910 : 650 });
  for (const {amount, focus, ms} of amounts(rows[end].initial, quantity, rows[end].maximum)) {
    steps.push({ kind: "market", cursor: {district: id, quantity: amount, focus}, ms });
  }
  return steps;
}

// Mounted once per presentation ID. Each frame gets its full time after
// React commits it, even when the board has been running in a background tab.
export function AiExchange({state, request, response, onDone, onFrame, draw, playerId = 0}: Props) {
  const [steps] = useState(() => financeSteps(state, request, response));
  const [index, setIndex] = useState(0);
  const step = steps[index];
  const trading = step.kind === "market";
  const investment = step.kind === "invest" ? step.flow : undefined;
  const sync = useEffectEvent(() => onFrame?.({trading, investment}));
  useLayoutEffect(() => { sync(); }, [trading, investment]);
  const finish = useEffectEvent(onDone);
  useEffect(() => {
    const timer = gameClock.setTimeout(() => {
      if (index + 1 < steps.length) setIndex(index + 1);
      else finish();
    }, step.ms);
    return () => gameClock.clearTimeout(timer);
  }, [index, step, steps]);

  return <FinanceView state={state} request={request} playerId={playerId} draw={draw} step={step}/>;
}

export function FinanceView({state, request, playerId, draw, step}:
  Pick<Props, "state" | "request" | "playerId" | "draw"> & {step: FinanceStep}) {
  if (step.kind === "offer") return <StockOffer playbackChoice={step.accept} onSubmit={noop}/>;
  if (step.kind === "invest") return <Investment state={state} request={request} draw={draw}
    investment={step.flow} playback={step.cursor} onSubmit={noop}/>;
  return <Exchange state={state} request={request} playerId={playerId} onSubmit={noop}
    playback={step.cursor} onBack={request.type === "SELL_STOCK" ? undefined : noop}
    rent={(s,sq) => adjustedRent(sq, currentShopRent(s,sq))}
    baseRent={currentShopRent} capital={remainingShopCapital}/>;
}
