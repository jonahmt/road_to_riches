import type { GameState } from "../protocol";

export function changedActor(previous: GameState, next: GameState) {
  const a = previous.players[previous.current_player_index];
  const b = next.players[next.current_player_index];
  return previous.current_player_index !== next.current_player_index ||
    a?.player_id !== b?.player_id || a?.position !== b?.position;
}

// A pointer hit is valid for the camera that produced it. A stationary mouse
// produces no pointerleave event when the camera slides to a different shop.
export function createTileHover(canvas: HTMLCanvasElement, signal: AbortSignal) {
  let id: number | null = null;
  let x0 = 0, y0 = 0, z0 = 0, span0 = 0, angle0 = 0, fov0 = 0;
  function set(tile: number | null) {
    id = tile;
    canvas.style.cursor = id === null ? "grab" : "pointer";
  }
  const clear = () => set(null);
  canvas.addEventListener("pointerleave", clear, { signal });
  canvas.addEventListener("pointercancel", clear, { signal });
  canvas.ownerDocument.defaultView?.addEventListener("blur", clear, { signal });

  function observeCamera(x: number, y: number, z: number, span: number, angle: number, fov: number) {
    // Keep the original pose while hovering. This catches cumulative drift
    // at high refresh rates while ignoring the final subpixel camera easing.
    if (id !== null) {
      if (Math.abs(x-x0) <= .02 && Math.abs(y-y0) <= .02 && Math.abs(z-z0) <= .02 &&
          Math.abs(span-span0) <= .02 && Math.abs(angle-angle0) <= .001 && Math.abs(fov-fov0) <= .03) return;
      clear();
    }
    x0 = x; y0 = y; z0 = z; span0 = span; angle0 = angle; fov0 = fov;
  }
  return { get id() { return id; }, set, clear, observeCamera };
}
