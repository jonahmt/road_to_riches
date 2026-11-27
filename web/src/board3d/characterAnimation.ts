import type { AnimationAction } from "three";

/** Board-space hop used while an actor traverses one adjacent tile. */
export function characterStepHopOffset(progress: number, reduced: boolean): number {
  if (reduced || !Number.isFinite(progress)) return 0;
  const t = Math.max(0, Math.min(1, progress));
  if (t === 0 || t === 1) return 0;
  return Math.sin(Math.PI * t) * 0.7;
}

/** Play the authored throw clip through its clamp pose, then loop the spin clip. */
export function diceSpinningAction(
  throwAction: AnimationAction | undefined,
  spinAction: AnimationAction | undefined,
): AnimationAction | undefined {
  return throwAction && (!throwAction.paused || throwAction.isRunning())
    ? throwAction
    : spinAction;
}
