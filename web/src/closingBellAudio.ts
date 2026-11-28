// Original desk-bell strike synthesized from damped, inharmonic brass resonances.
import closingBellUrl from "./assets/closing-bell.wav?url";

const rungRequests = new Set<string>();

export async function ringClosingBell(requestId: string): Promise<void> {
  if (typeof Audio === "undefined" || rungRequests.has(requestId)) return;
  rungRequests.add(requestId);
  try {
    const bell = new Audio(closingBellUrl);
    bell.volume = 0.28;
    await bell.play();
  } catch {
    // Audio may be blocked until the browser receives a user gesture.
  }
}
