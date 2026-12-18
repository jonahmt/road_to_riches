import { type CSSProperties, useEffect, useState } from "react";
import {
  DICE_ROLL_DURATION_MS,
  EVENT_DICE_FADE_DURATION_MS,
  EVENT_DICE_HOLD_DURATION_MS,
  dieFinalTransform,
  displayedDiceValue,
  type DiceState,
} from "../dicePresentation";
import { frameMs, STEP_MS, WINDUP_MS } from "./camera";
import "./die.css";

const DOCK_MS = frameMs(34);

const FACES = [
  ["rotateY(0deg)", [4]],
  ["rotateX(90deg)", [0, 8]],
  ["rotateY(90deg)", [0, 4, 8]],
  ["rotateY(-90deg)", [0, 2, 6, 8]],
  ["rotateX(-90deg)", [0, 2, 4, 6, 8]],
  ["rotateY(180deg)", [0, 2, 3, 5, 6, 8]],
] as const;

interface DieProps {
  dice: DiceState | null;
  showSettled: boolean;
  winding?: boolean;
}

export function TrodainDie({ dice, showSettled, winding }: DieProps) {
  // Keep the previous roll mounted during windup so it cannot restart on cancellation.
  return <>
    {winding && <Cube phase="windup" label="Rolling" />}
    {dice && <Roll key={dice.animationId} dice={dice} showSettled={showSettled} winding={winding} />}
  </>;
}

function Roll({ dice, showSettled, winding }: DieProps & { dice: DiceState }) {
  const event = dice.purpose === "event";
  const [phase, setPhase] = useState<"rolling" | "leaving" | "done">(
    dice.animationId ? "rolling" : "done",
  );
  useEffect(() => {
    if (!dice.animationId) return;
    if (!event) {
      // The countdown can update once docked, even if an AI has already moved.
      const timer = window.setTimeout(() => setPhase("done"), DOCK_MS);
      return () => window.clearTimeout(timer);
    }
    // Leave the rolled face available to inspect in the development gallery.
    if (import.meta.env.DEV && window.location.pathname.endsWith("/trodain-review.html")) return;
    const leave = DICE_ROLL_DURATION_MS + EVENT_DICE_HOLD_DURATION_MS;
    const leaveTimer = window.setTimeout(() => setPhase("leaving"), leave);
    const endTimer = window.setTimeout(() => setPhase("done"), leave + EVENT_DICE_FADE_DURATION_MS);
    return () => {
      window.clearTimeout(leaveTimer);
      window.clearTimeout(endTimer);
    };
  }, [dice.animationId, event]);

  if (winding) return null;
  if (phase === "done") {
    if (event || !showSettled || dice.remaining <= 0) return null;
    const steps = displayedDiceValue(dice, true);
    return <Cube phase="counter" value={steps} label={`${steps} ${steps === 1 ? "step" : "steps"} left`} />;
  }
  return <Cube
    phase={event ? `event td-${phase}` : "movement"}
    value={dice.value}
    label={`Rolled ${dice.value}${event ? " for event" : ""}`}
  />;
}

function Cube({ phase, label, value }: { phase: string; label: string; value?: number }) {
  const numbered = value !== undefined && (value < 1 || value > 6);
  return (
    <div
      className={`td-die td-${phase}`}
      style={{
        "--td-result": dieFinalTransform(value ?? 1),
        "--td-roll": `${phase === "movement" ? frameMs(17) : DICE_ROLL_DURATION_MS}ms`,
        "--td-windup": `${WINDUP_MS}ms`,
        "--td-dock-time": `${DOCK_MS}ms`,
        "--td-step": `${STEP_MS}ms`,
        "--td-exit": `${EVENT_DICE_FADE_DURATION_MS}ms`,
      } as CSSProperties}
      role="img"
      aria-live="polite"
      aria-label={label}
    >
      <div className="td-die-stage" aria-hidden="true">
        <div className="td-cube">
          {FACES.map(([orientation, pips], index) => (
            <div
              key={orientation}
              className={`td-face${index + 1 === (numbered ? 1 : value) ? " td-result" : ""}`}
              style={{ transform: `${orientation} translateZ(calc(var(--td-side) / 2))` }}
            >
              {numbered && index === 0
                ? <strong>{value}</strong>
                : pips.map((pip) => (
                  <i key={pip} style={{ gridArea: `${1 + Math.floor(pip / 3)} / ${1 + pip % 3}` }} />
                ))}
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
