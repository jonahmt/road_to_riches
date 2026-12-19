import { type ComponentProps, type ReactElement, useEffect, useEffectEvent, useLayoutEffect, useRef, useState } from "react";
import {
  BuyShopOfferWidget, CourtControls, LiquidationChoiceWidget, LiquidationShopWidget, PromptPanel,
  SellShopOfferWidget, SquareChoiceWidget, TradeExchangeWidget,
} from "../App";
import { hasLiquidatableStock, liquidationShopChoices } from "../liquidationSelection";
import type { GameState, InputRequest } from "../protocol";
import { scriptDecisionOptions } from "../scriptDecision";
import {
  buyShopChoices, isFinalOffer, negotiationPlayerChoices, propertyChoicesForPlayer,
  sellShopChoices, tradePlayerChoices,
} from "../shopNegotiation";
import { squareIdsFromOptions } from "../squareSelection";
import { AiExchange } from "./AiExchange";
import { gameClock } from "./gameClock";
import { initialSquare, nextSquare } from "./squareKeys";

export interface AiSelection {
  eligibleSquareIds: Set<number>;
  selectedSquareId: number;
  chosenSquareIds?: Set<number>;
  onConfirmSquare: (id: number) => void;
}

interface Props {
  state: GameState;
  request: InputRequest;
  response: unknown;
  onDone: () => void;
  onSelection?: (selection: AiSelection | null) => void;
  onFrame?: ComponentProps<typeof AiExchange>["onFrame"];
}

interface Step {
  content: ReactElement;
  duration: number;
  focus?: string;
  selection?: AiSelection;
  partner?: number;
  amount?: number;
}

const noop = () => {};
const controls = { responsePending: false, onSubmit: noop, onConfirmSquare: noop, onChangeSquare: noop };

// Move the board cursor through the same eligible squares as WASD. A jump
// across a row is one key stroke, regardless of the number of ineligible lots.
function pathTo(state: GameState, eligible: Set<number>, from: number | undefined, to: number | null) {
  const squares = state.board.squares.filter(s => eligible.has(s.id));
  const start = initialSquare(squares, state.board.squares.find(s => s.id === from));
  if (start === null) return [];
  if (to === null || !eligible.has(to)) return [start];
  const paths = [[start]];
  const seen = new Set([start]);
  for (const path of paths) {
    const here = path[path.length - 1];
    if (here === to) return path;
    for (const key of ["w", "a", "s", "d"] as const) {
      const next = nextSquare(squares, here, key);
      if (!seen.has(next)) {
        seen.add(next);
        paths.push([...path, next]);
      }
    }
  }
  return [start, to];
}

// Build views from the accepted response, never by firing synthetic inputs
// or evaluating AI strategy in the client. Only the current step is mounted.
export function actionSteps(state: GameState, request: InputRequest, response: unknown): Step[] {
  const { type, player_id: actor, data } = request;
  const steps: Step[] = [];
  const parts = Array.isArray(response) ? response : [];
  const prompt = <PromptPanel {...controls} connected state={state} request={request}/>;
  const origin = state.players.find(p => p.player_id === actor)?.position;

  function choose(content: ReactElement, list: string, index: number) {
    for (let i = 0; i <= index; i++) {
      steps.push({ content, focus: list + " > button:nth-of-type(" + (i + 1) + ")",
        duration: i === index ? (i === 0 ? 1020 : 680) : i === 0 ? 400 : 155 });
    }
  }

  function enter(content: ReactElement, start: number, end: number, partner?: number) {
    const inputs = Math.min(5, Math.abs(end - start));
    for (let i = 0; i <= inputs; i++) {
      const amount = inputs ? Math.round(start + (end - start) * i / inputs) : end;
      steps.push({ content, partner, amount, focus: "input", duration: i === 0 ? 400 : 100 });
    }
    steps.push({ content, partner, amount: end, focus: "button[type=submit]", duration: 740 });
  }

  function pick(ids: number[], target: number | null, widget: (id: number | null) => ReactElement,
                chosen?: number[], from = origin) {
    const eligibleSquareIds = new Set(ids);
    const path = pathTo(state, eligibleSquareIds, from, target);
    path.forEach((id, i) => {
      const last = i === path.length - 1;
      steps.push({
        content: widget(id),
        selection: { eligibleSquareIds, selectedSquareId: id, chosenSquareIds: new Set(chosen), onConfirmSquare: noop },
        duration: last ? 870 : i === 0 ? 420 : 190,
        focus: last ? target === null ? ".investment-cancel" : ".investment-selected-shop button" : undefined,
      });
    });
    if (!path.length) steps.push({ content: widget(null), focus: ".investment-cancel", duration: 920 });
  }

  switch (type) {
    case "SCRIPT_DECISION":
      choose(prompt, ".script-decision-options", scriptDecisionOptions(data.options)
        .findIndex(option => JSON.stringify(option.value) === JSON.stringify(response)));
      break;
    case "CANNON_TARGET":
      choose(prompt, ".action-list", (data.targets as {player_id:number}[]).findIndex(t => t.player_id === response));
      break;
    case "VACANT_PLOT_TYPE":
    case "RENOVATE": {
      const options = data.options as string[];
      choose(prompt, ".action-list", response === null ? options.length : options.indexOf(String(response)));
      break;
    }
    case "ACCEPT_OFFER":
      choose(prompt, ".offer-response-actions", (isFinalOffer(request) ? ["accept","reject"] : ["accept","counter","reject"]).indexOf(String(response)));
      break;
    case "COUNTER_PRICE":
      enter(prompt, Number(data.original_price), Number(response));
      break;
    case "AUCTION_BID":
      if (response == null) {
        if (Number(data.cash) >= Number(data.min_bid)) steps.push({ content: prompt, focus: "input", duration: 420 });
        steps.push({ content: prompt, focus: "[data-menu-back]", duration: 820 });
      } else enter(prompt, Number(data.min_bid), Number(response));
      break;
    case "CHOOSE_ANY_SQUARE":
    case "CHOOSE_SHOP_AUCTION": {
      const auction = type === "CHOOSE_SHOP_AUCTION";
      const ids = squareIdsFromOptions(auction ? data.shops : data.squares);
      pick(ids, response == null ? null : Number(response), id =>
        <SquareChoiceWidget {...controls} request={request} selectedSquareId={id}
          eligibleSquareIds={new Set(ids)} onCancel={auction ? noop : null}/>);
      break;
    }
    case "LIQUIDATION": {
      const shops = liquidationShopChoices(data.options);
      const stock = hasLiquidatableStock(data.options);
      const menu = <LiquidationChoiceWidget request={request} hasStock={stock} hasShops={!!shops.length} onChoose={noop}/>;
      if (parts[0] === "stock") choose(menu, ".liquidation-asset-options", 0);
      else {
        if (stock) steps.push({ content: menu, focus: "button:first-child", duration: 420 });
        steps.push({ content: menu, focus: "button:last-child", duration: 750 });
        pick(shops.map(s => s.squareId), Number(parts[1]), id => <LiquidationShopWidget {...controls}
          request={request} choices={shops} selectedSquareId={id} onConfirm={noop} onBack={noop}/>);
      }
      break;
    }
    case "CHOOSE_SHOP_BUY":
    case "CHOOSE_SHOP_SELL": {
      const buy = type === "CHOOSE_SHOP_BUY";
      const choices = buy ? buyShopChoices(state, actor) : sellShopChoices(state, actor, data.shops);
      const targets = negotiationPlayerChoices(state, actor);
      const [partner, property, amount] = parts;
      function offer(id: number | null, confirmedSquareId: number | null = null) {
        const props = { ...controls, request, choices, selectedSquareId: id, confirmedSquareId };
        return buy ? <BuyShopOfferWidget {...props}/> : <SellShopOfferWidget {...props} targets={targets}/>;
      }
      pick(choices.map(s => s.squareId), property ?? null, offer);
      const lot = choices.find(s => s.squareId === property);
      if (lot) {
        const content = offer(property, property);
        if (!buy) choose(content, ".cc-partners", targets.findIndex(t => t.playerId === partner));
        enter(content, lot.currentValue, amount, partner);
      }
      break;
    }
    case "TRADE": {
      const players = tradePlayerChoices(state, actor);
      const proposal = response as null | {target_player_id:number; offer_shops:number[]; request_shops:number[]; gold_offer:number};
      const target = players.find(p => p.playerId === proposal?.target_player_id);
      const proposerProperties = propertyChoicesForPlayer(state, actor);
      const offered: number[] = [], requested: number[] = [];
      function trade(phase: "target" | "offer" | "request" | "terms", id: number | null = null) {
        return <TradeExchangeWidget {...controls} request={request} phase={phase} players={players}
          proposerProperties={proposerProperties} targetPlayer={target ?? null} selectedSquareId={id}
          offeredSquareIds={[...offered]} requestedSquareIds={[...requested]}
          onChooseTarget={noop} onToggleSquare={noop} onPhaseChange={noop}/>;
      }
      if (!proposal || !target) {
        steps.push({ content: trade("target"), focus: ".investment-cancel", duration: 980 });
        break;
      }
      choose(trade("target"), ".cc-partners", players.indexOf(target));
      for (const side of ["offer","request"] as const) {
        const ids = (side === "offer" ? proposerProperties : target.properties).map(p => p.squareId);
        const chosen = side === "offer" ? offered : requested;
        for (const lot of side === "offer" ? proposal.offer_shops : proposal.request_shops) {
          pick(ids, lot, id => trade(side, id), chosen, chosen.at(-1));
          chosen.push(lot);
        }
        const id = chosen.at(-1);
        if (id !== undefined) steps.push({ content: trade(side,id), focus: "[data-menu-first]", duration: 520,
          selection: { eligibleSquareIds: new Set(ids), selectedSquareId: id, chosenSquareIds: new Set(chosen), onConfirmSquare: noop } });
      }
      if (proposal.gold_offer) enter(trade("terms"), Math.sign(proposal.gold_offer), proposal.gold_offer);
      else steps.push({ content: trade("terms"), focus: "button[type=submit]", duration: 1120 });
      break;
    }
  }
  return steps.length ? steps : [{ content: prompt, duration: 950 }];
}

export function AiActions({ state, request, response, onDone, onSelection, onFrame }: Props) {
  const [steps] = useState(() => actionSteps(state, request, response));
  const [index, setIndex] = useState(0);
  const panel = useRef<HTMLElement>(null);
  const step = steps[index];
  const finish = useEffectEvent(onDone);
  const select = useEffectEvent((selection: AiSelection | null) => onSelection?.(selection));
  const stock = request.type === "LIQUIDATION" && Array.isArray(response) && response[0] === "stock";

  useEffect(() => {
    if (!step) return;
    const timer = gameClock.setTimeout(() => {
      if (index + 1 < steps.length || stock) setIndex(index + 1);
      else finish();
    }, step.duration);
    return () => gameClock.clearTimeout(timer);
  }, [index, step, steps, stock]);

  useLayoutEffect(() => {
    if (!step?.selection) return;
    select(step.selection);
    return () => select(null);
  }, [step?.selection]);

  useLayoutEffect(() => {
    const item = step?.focus ? panel.current?.querySelector<HTMLElement>(step.focus) : null;
    item?.setAttribute("data-court-focus", "");
    item?.scrollIntoView({ block: "nearest", inline: "nearest" });
    return () => item?.removeAttribute("data-court-focus");
  }, [step]);

  if (!step) return <div className="th-hud" data-view="match" data-request="LIQUIDATION" inert>
    <div className="th-slot" data-prompt="LIQUIDATION">
      <AiExchange state={state} request={request} response={response} onDone={onDone} onFrame={onFrame}/>
    </div>
  </div>;
  return <CourtControls.Provider value={{ state, playerId: 0, requestType: request.type,
    picker: !!step.selection, playback: { amount: step.amount, partner: step.partner } }}>
    <aside ref={panel} className="game-side" data-playback={request.type} inert>{step.content}</aside>
  </CourtControls.Provider>;
}
