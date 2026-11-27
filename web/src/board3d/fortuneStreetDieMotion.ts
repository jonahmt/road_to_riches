/** Screen centres from the US Trodain roll, in the 780 by 448 Dolphin frame.
 * Frame zero is the first frame without the throw prompt. The die rebounds
 * in the foreground, holds its face, then travels to the movement counter.
 */
const throwFrames = [
  [0, 381, 166], [4, 382, 171], [6, 384, 264], [7, 386, 413],
  [9, 388, 350], [11, 388, 318], [14, 390, 314],
  [17, 390, 300], [28, 390, 300], [30, 350, 264],
  [32, 234, 173], [34, 108, 63],
] as const;

export const NATIVE_DIE_TUMBLE_MS = 17 * 1000 / 60;
export const NATIVE_DIE_DOCK_MS = 34 * 1000 / 60;

export function nativeMovementDiePhase(elapsedMs: number) {
  if (elapsedMs < NATIVE_DIE_TUMBLE_MS) return "rolling";
  if (elapsedMs < 28 * 1000 / 60) return "event-hold";
  return elapsedMs < NATIVE_DIE_DOCK_MS ? "settling" : "settled";
}

export function nativeDieCenter(elapsedMs: number): [number, number] {
  const frame = Math.max(0, elapsedMs * 60 / 1000);
  for (let i = 1; i < throwFrames.length; i++) {
    const [end, x, y] = throwFrames[i];
    if (frame <= end) {
      const [start, fromX, fromY] = throwFrames[i - 1];
      const t = (frame - start) / (end - start);
      return [(fromX + (x - fromX) * t) / 780, (fromY + (y - fromY) * t) / 448];
    }
  }
  return [108 / 780, 63 / 448];
}
