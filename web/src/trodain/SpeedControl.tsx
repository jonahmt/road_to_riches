import { useEffectEvent, useLayoutEffect, useSyncExternalStore } from "react";
import { gameClock, type GameSpeed } from "./gameClock";
import "./speed.css";

type OnChange = (speed: GameSpeed) => void;
const readSpeed = () => gameClock.speed;

function cycle(onChange: OnChange) {
  const speed = readSpeed();
  const next = speed === 1 ? 1.5 : speed === 1.5 ? 2 : 1;
  gameClock.setSpeed(next);
  onChange(next);
}

// Mounted before the dialogs so their focus traps still handle Shift+Tab.
export function bindSpeedKey(target: Window, onChange: OnChange) {
  function handle(event: KeyboardEvent) {
    if (event.key !== "Tab" || event.shiftKey || event.ctrlKey || event.altKey ||
        event.metaKey || event.isComposing || event.defaultPrevented) return;
    const doc = target.document;
    if (doc.body.dataset.gameplayHotkeysSuppressed === "true" || doc.querySelector(".bug-report-overlay")) return;
    // Number fields are game quantity controls. Text editing keeps native Tab.
    if (doc.activeElement?.closest('textarea, select, input:not([type="number"]), [contenteditable]:not([contenteditable="false"]), [role="textbox"]')) return;
    event.preventDefault();
    event.stopImmediatePropagation();
    if (!event.repeat) cycle(onChange);
  }
  target.addEventListener("keydown", handle, { capture: true });
  return () => target.removeEventListener("keydown", handle, { capture: true });
}

export function SpeedControl({ onChange }: { onChange: OnChange }) {
  const speed = useSyncExternalStore(gameClock.subscribe, readSpeed, readSpeed);
  const notify = useEffectEvent(onChange);
  useLayoutEffect(() => bindSpeedKey(window, notify), []);
  return <button type="button" className="court-speed" tabIndex={-1}
    title="Cycle game speed (Tab)" aria-label={`Game speed ${speed}×. Change speed`} aria-keyshortcuts="Tab"
    onMouseDown={event => event.preventDefault()} onClick={() => cycle(onChange)}>
    <kbd>Tab</kbd>
    <svg aria-hidden="true" viewBox="0 0 18 14" fill="currentColor">
      <path d="M1 1 9 7 1 13Z M9 1 17 7 9 13Z"/>
    </svg>
    <span aria-live="polite" aria-atomic="true">{speed}×</span>
  </button>;
}
