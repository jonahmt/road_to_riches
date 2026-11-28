import type { AnimationAction } from "three";

/** Board-space hop used while an actor traverses one adjacent tile. */
export function characterStepHopOffset(progress: number, reduced: boolean): number {
  if (reduced || !Number.isFinite(progress)) return 0;
  const t = Math.max(0, Math.min(1, progress));
  if (t === 0 || t === 1) return 0;
  return Math.sin(Math.PI * t) * 0.7;
}

export function chooseCharacterAction(
  stride: number,
  reduced: boolean,
  idle: AnimationAction | null,
  run: AnimationAction | null,
  allRuns: AnimationAction[] = [run].filter((action): action is AnimationAction => !!action),
  special?: AnimationAction,
  allSpecial: AnimationAction[] = [],
) {
  if (reduced) {
    idle?.stop();
    allRuns.forEach((action) => action.stop());
    allSpecial.forEach((action) => action.stop());
    return;
  }
  const shouldRun = stride >= 0 && run;
  const next = special ?? (shouldRun ? run : idle ?? run);
  if (next && !next.isRunning() && !(next.clampWhenFinished && next.paused)) {
    next.reset().setEffectiveWeight(1).setEffectiveTimeScale(1).play();
  }
  if (next) next.setEffectiveTimeScale(1);
  if (idle && idle !== next) idle.stop();
  for (const action of allRuns) if (action !== next) action.stop();
  for (const action of allSpecial) if (action !== next) action.stop();
}
