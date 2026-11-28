import { districtShopExpansion, districtShopStage } from "./districtShopExpansion.ts";
import type { GameState } from "./protocol";

export interface PresentationState {
  requestId: string;
  type: string;
  playerId: number;
  data: Record<string, unknown>;
  acknowledgmentPending: boolean;
  requiresAcknowledgment: boolean;
  coordinated?: boolean;
  snapshot?: boolean;
  before?: GameState;
  after?: GameState;
  revision?: number;
  generation?: number;
  driverPlayerId?: number | null;
  serverResolved?: boolean;
  localComplete?: boolean;
  canContinue?: boolean;
  elapsed?: number;
  phase?: "enter" | "readable" | "exit" | "complete";
}

export function enqueuePresentation(
  queue: PresentationState[],
  presentation: PresentationState,
): PresentationState[] {
  if (queue.some((item) => item.requestId === presentation.requestId)) return queue;
  // Fast AI movement can collect several suits before their effects finish.
  // Those transient effects must not hide a server-paced card or payout, which
  // could otherwise resolve before ever reaching the front of this queue.
  const pending = queue.filter((item) => !(item.serverResolved && item.localComplete && continuesShopExpansion(item)));
  const remaining = presentation.requiresAcknowledgment && !presentation.coordinated
    ? pending.filter((item) => item.requiresAcknowledgment || item.type !== "suit_collected")
    : pending;
  return [...remaining, presentation];
}

export function markPresentationAcknowledging(
  queue: PresentationState[],
  requestId: string,
): PresentationState[] {
  return queue.map((item) =>
    item.requestId === requestId ? { ...item, acknowledgmentPending: true } : item,
  );
}

function continuesShopExpansion(item: PresentationState) {
  const stage = districtShopStage(item);
  if (!item.coordinated) return false;
  // Retain the last visual endpoints between consecutive WebSocket packets.
  return stage ? stage.type !== "return" : districtShopExpansion(item) !== null;
}

export function resolvePresentation(
  queue: PresentationState[],
  requestId: string,
): PresentationState[] {
  return queue.flatMap((item, index) => item.requestId !== requestId ? [item]
    : item.coordinated && (!item.localComplete || (continuesShopExpansion(item) && index === queue.length - 1))
      ? [{ ...item, serverResolved: true }] : []);
}

export function completePresentation(queue: PresentationState[], requestId: string): PresentationState[] {
  return queue.flatMap((item, index) => item.requestId !== requestId ? [item]
    : item.serverResolved && !(continuesShopExpansion(item) && index === queue.length - 1)
      ? [] : [{ ...item, localComplete: true }]);
}

export function dismissNonblockingPresentation(
  queue: PresentationState[],
  requestId: string,
): PresentationState[] {
  return queue.filter(
    (item) => item.requestId !== requestId || item.requiresAcknowledgment,
  );
}
