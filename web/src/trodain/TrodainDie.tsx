import { gameClock } from "./gameClock";
import { type CSSProperties, type RefObject, useEffect, useEffectEvent, useLayoutEffect, useRef, useState } from "react";
import { Matrix4 } from "three";
import {
  DICE_ROLL_DURATION_MS,
  EVENT_DICE_FADE_DURATION_MS,
  EVENT_DICE_HOLD_DURATION_MS,
  dieFinalTransform,
  displayedDiceValue,
  type DiceState,
} from "../dicePresentation";
import { ROUTE_MS, STEP_MS } from "./camera";
import { bindReleaseKey, hoverPose, throwPose, type DiePose } from "./dieMotion";
import "./die.css";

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
  cpu?: boolean;
  onRelease?: () => void;
  onEventEnd?: () => void;
}

type Launch = RefObject<DiePose | null>;

// A script roll is its own presentation. It must never replace (or replay)
// the movement counter, or answer a pending movement prompt.
export function EventThrow({ value, onThrow, onDone }: {
  value: number; onThrow: () => void; onDone: () => void;
}) {
  const [released, setReleased] = useState(false);
  const play = useEffectEvent(onThrow);
  useEffect(() => {
    const timer = gameClock.setTimeout(() => { setReleased(true); play(); }, 700);
    return () => gameClock.clearTimeout(timer);
  }, []);
  return <TrodainDie winding={!released} showSettled={false} onEventEnd={onDone}
    dice={released ? { value, animationId: 1, purpose: "event", remaining: 0 } : null}/>;
}

export function TrodainDie({ dice, showSettled, winding, cpu, onRelease, onEventEnd }: DieProps) {
  const launch = useRef<DiePose | null>(null);
  const button = useRef<HTMLButtonElement>(null);
  const release = useEffectEvent(() => onRelease?.());
  const ready = winding && !!onRelease;
  useLayoutEffect(() => {
    if (!ready) return;
    button.current?.focus({ preventScroll: true });
    return bindReleaseKey(release);
  }, [ready]);
  // Keep the old counter mounted while charging. Cancelling cannot replay a roll.
  return <>
    {winding && <Cube phase="windup" label="Die ready" launch={launch} />}
    {winding && onRelease && <button ref={button} className="td-release" type="button"
      aria-keyshortcuts="Space Enter" onClick={onRelease}>
      <kbd>Space</kbd> Release
    </button>}
    {dice && <Roll key={dice.animationId} dice={dice} showSettled={showSettled}
      winding={winding} launch={launch} cpu={cpu} onEventEnd={onEventEnd}/>}
  </>;
}

function Roll({ dice, showSettled, winding, launch, cpu, onEventEnd }: DieProps & { dice: DiceState; launch: Launch }) {
  const event = dice.purpose === "event";
  const finish = useEffectEvent(() => onEventEnd?.());
  const [duration] = useState(event ? DICE_ROLL_DURATION_MS : cpu ? STEP_MS * 4.25 : ROUTE_MS);
  const [phase, setPhase] = useState<"rolling" | "leaving" | "done">(dice.animationId ? "rolling" : "done");
  useEffect(() => {
    if (!dice.animationId) return;
    if (!event) {
      const timer = gameClock.setTimeout(() => setPhase("done"), duration);
      return () => gameClock.clearTimeout(timer);
    }
    if (!onEventEnd && import.meta.env.DEV && window.location.pathname.endsWith("/trodain-review.html")) return;
    const leave = duration + EVENT_DICE_HOLD_DURATION_MS;
    const leaveTimer = gameClock.setTimeout(() => setPhase("leaving"), leave);
    const endTimer = gameClock.setTimeout(() => {
      setPhase("done");
      finish();
    }, leave + EVENT_DICE_FADE_DURATION_MS);
    return () => {
      gameClock.clearTimeout(leaveTimer);
      gameClock.clearTimeout(endTimer);
    };
  }, [dice.animationId, event, duration]);

  if (winding) return null;
  if (phase === "done") {
    if (event || !showSettled || dice.remaining <= 0) return null;
    const steps = displayedDiceValue(dice, true);
    return <Cube phase="counter" value={steps} label={`${steps} ${steps === 1 ? "step" : "steps"} left`} />;
  }
  return <Cube
    phase={event ? `event td-${phase}` : "movement"}
    value={dice.value} launch={launch} duration={duration} serial={dice.animationId}
    label={`Rolled ${dice.value}${event ? " for event" : ""}`}
  />;
}

interface CubeProps {
  phase: string;
  label: string;
  value?: number;
  launch?: Launch;
  duration?: number;
  serial?: number;
}

function Cube({ phase, label, value, launch, duration = 0, serial = 0 }: CubeProps) {
  const numbered = value !== undefined && (value < 1 || value > 6);
  const stage = useRef<HTMLDivElement>(null);
  const cube = useRef<HTMLDivElement>(null);
  const charging = phase === "windup";
  const moving = phase === "movement";
  const flight = moving ? duration * .59 : duration;
  useLayoutEffect(() => {
    if (!launch) return;
    const root = stage.current!, die = cube.current!;
    const motion = window.matchMedia("(prefers-reduced-motion: reduce)");
    const release = launch.current ?? hoverPose(.7);
    const matrix = new Matrix4();
    let frame = 0;
    const start = gameClock.now();
    function reset() {
      cancelAnimationFrame(frame);
      root.style.removeProperty("transform");
      die.style.removeProperty("transform");
    }
    function draw(wallTime?: number) {
      if (motion.matches) return reset();
      const elapsed = Math.max(0, gameClock.now(wallTime) - start);
      const pose = charging ? hoverPose(elapsed / 1000) : throwPose(release, elapsed / flight, value!, serial);
      if (charging) launch!.current = pose;
      const m = matrix.makeRotationFromQuaternion(pose.orientation).elements;
      // A tilted cube touches down on an edge or corner. Account for that
      // extra height instead of letting its lower half sink into the floor.
      const edge = .5 * (Math.abs(m[1]) + Math.abs(m[5]) + Math.abs(m[9]) - 1);
      root.style.transform = `translate(${pose.lateral}vmin,calc((var(--td-rise) - var(--td-floor)) * ${pose.lift} - ${edge * 100}%))`;
      die.style.transform = "matrix3d(" + m.join(",") + ")";
      if (charging || elapsed < flight) frame = requestAnimationFrame(draw);
    }
    function preferenceChanged() {
      reset();
      draw();
    }
    motion.addEventListener("change", preferenceChanged);
    draw();
    return () => {
      motion.removeEventListener("change", preferenceChanged);
      reset();
    };
  }, [launch, charging, flight, serial, value]);
  return (
    <div
      className={`td-die td-${phase}`}
      style={{
        "--td-result": dieFinalTransform(value ?? 1),
        "--td-roll": `${flight}ms`,
        "--td-dock-time": `${duration * .19}ms`,
        "--td-dock-delay": `${duration * .81}ms`,
        "--td-step": `${STEP_MS}ms`,
        "--td-exit": `${EVENT_DICE_FADE_DURATION_MS}ms`,
      } as CSSProperties}
      role="img"
      aria-live="polite"
      aria-label={label}
    >
      <div className="td-die-stage" ref={stage} aria-hidden="true">
        <div className="td-cube" ref={cube}>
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
