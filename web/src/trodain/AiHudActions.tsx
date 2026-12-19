import { useEffect, useEffectEvent, useState } from "react";
import type { GameState, InputRequest } from "../protocol";
import { gameClock } from "./gameClock";
import { availableActions, Decision, defaultBoardChoice, PreRoll, shopActions } from "./TrodainHud";
import "./aiHudActions.css";

interface Props {
  state: GameState;
  request: InputRequest;
  response: unknown;
  onDone: () => void;
  onWindup?: () => void;
}

interface Frame {
  ms: number;
  action?: string;
  choice?: boolean;
  cell?: [number, number];
  confirmed?: boolean;
  windup?: boolean;
}

// Show the accepted answer, never re-run the AI or send a second input.
export function hudFrames({ state, request, response }: Pick<Props, "state" | "request" | "response">): Frame[] {
  const frames: Frame[] = [];
  if (request.type === "CHOOSE_PATH") {
    // Court projects the chosen arrow on the board.
    const fork = Array.isArray(request.data.choices) && request.data.choices.length > 1;
    return [{ ms: fork ? 550 : 330 }];
  }
  if (request.type === "PRE_ROLL") {
    const canChoose = availableActions(state, request);
    const rolling = response === "roll" || String(response).startsWith("roll_");
    frames.push({ action: "roll", ms: rolling ? 650 : 340 });
    if (!rolling) {
      frames.push({ action: "overview", ms: 170 });
      if (canChoose("sell_stock")) frames.push({ action: "sell_stock", ms: 170 });
      if (response !== "sell_stock") {
        frames.push({ action: "shops", ms: 340 });
        for (const [action] of shopActions) {
          if (canChoose(action)) frames.push({ action, ms: 210 });
          if (action === response) break;
        }
      }
      frames[frames.length - 1].ms = 500;
    }
    frames.push({ ...frames[frames.length - 1], confirmed: true, ms: 180 });
    if (rolling) frames.push({ windup: true, ms: 700 });
    return frames;
  }
  if (request.type === "CHOOSE_VENTURE_CELL") {
    // Follow the same first free cell and orthogonal moves as the live selector.
    const cells = (request.data.cells ?? []) as (number | null)[][];
    let row = cells.findIndex(line => line.includes(null));
    let col = cells[row]?.indexOf(null) ?? -1;
    frames.push({ cell: [row, col], ms: 400 });
    if (row < 0 || !Array.isArray(response)) return frames;
    const [y, x] = response;
    if (!Number.isInteger(y) || !Number.isInteger(x) || cells[y]?.[x] !== null) return frames;
    while (row !== y || col !== x) {
      if (col !== x) col += Math.sign(x - col);
      else row += Math.sign(y - row);
      frames.push({ cell: [row, col], ms: 110 });
    }
    frames[frames.length - 1].ms = 550;
    frames.push({ cell: [y, x], confirmed: true, ms: 220 });
    return frames;
  }
  const choice = response === true;
  const initial = defaultBoardChoice(request.type);
  if (initial !== choice) frames.push({ choice: initial, ms: 400 });
  frames.push({ choice, ms: request.type === "CONFIRM_STOP" ? 510 : 800 });
  frames.push({ choice, confirmed: true, ms: 180 });
  return frames;
}

const noop = () => {};

export function AiHudActions(props: Props) {
  const { state, request } = props;
  // Keyed by presentation ID. Unrelated state syncs must not restart the cursor.
  const [frames] = useState(() => hudFrames(props));
  const [step, setStep] = useState(0);
  const frame = frames[step];
  const advance = useEffectEvent(() => {
    const next = frames[step + 1];
    if (!next) return props.onDone();
    if (next.windup) props.onWindup?.();
    setStep(step + 1);
  });
  useEffect(() => {
    const timer = gameClock.setTimeout(advance, frame.ms);
    return () => gameClock.clearTimeout(timer);
  }, [frame]);
  if (frame.windup || request.type === "CHOOSE_PATH") return null;
  if (request.type === "PRE_ROLL") {
    return <PreRoll state={state} request={request} onSubmit={noop} overview={false} onOverview={noop}
      previewAction={frame.action} confirmed={frame.confirmed}/>;
  }
  return <div inert className={frame.cell ? "th-panel th-choice" : "th-board-ask"}
    data-ai-confirmed={frame.confirmed}>
    <Decision state={state} request={request} onSubmit={noop} previewChoice={frame.choice} previewCell={frame.cell}/>
  </div>;
}
