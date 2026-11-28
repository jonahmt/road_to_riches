import { useEffect, useRef } from "react";
import { NATIVE_DIE_TUMBLE_MS } from "./board3d/fortuneStreetDieMotion";
import { DISTRICT_SHOP_EXPANDED, districtShopExpansion, districtShopStage } from "./districtShopExpansion";
import { gameAudioAvailable, playGameSound, prepareGameAudio, type GameSound } from "./gameAudio";
import { PACING, purchasedShop } from "./presentationTiming";
import type { PresentationState } from "./presentationQueue";
import type { InputRequest } from "./protocol";

function financeSound(beat: PresentationState): GameSound | undefined {
  if (purchasedShop(beat)) return "shop-buy";
  const before = beat.before?.players.find(player => player.player_id === beat.playerId);
  const after = beat.after?.players.find(player => player.player_id === beat.playerId);
  const oldSquares = beat.before?.board.squares;
  const newSquares = beat.after?.board.squares;
  if (!before || !after || !oldSquares || !newSquares) return;

  if (after.ready_cash > before.ready_cash && after.owned_properties.length === before.owned_properties.length - 1) {
    const sold = before.owned_properties.find(id => !after.owned_properties.includes(id));
    if (newSquares.some(square => square.id === sold && square.property_owner === null)) return "shop-sell";
  }
  if (after.ready_cash < before.ready_cash && newSquares.some(square => {
    const old = oldSquares.find(previous => previous.id === square.id);
    return old?.property_owner === beat.playerId && square.property_owner === beat.playerId
      && old.shop_current_value != null && square.shop_current_value != null
      && square.shop_current_value - old.shop_current_value === before.ready_cash - after.ready_cash;
  })) return "shop-invest";
}

function presentationSounds(beat: PresentationState, nativeBoard: boolean): ReadonlyArray<readonly [GameSound, number]> {
  switch (beat.type) {
    case "dice_rolled":
      return [["dice-throw", 0], ["dice-roll", nativeBoard && beat.data.purpose === "movement" ? NATIVE_DIE_TUMBLE_MS : PACING.dieTumble]];
    case "piece_moved": {
      const from = beat.before?.players.find(player => player.player_id === beat.playerId)?.position;
      const to = beat.data.square_id;
      const departure = beat.before?.board.squares.find(square => square.id === from);
      return typeof to === "number" && departure?.waypoints.some(waypoint => waypoint.to_ids.includes(to))
        ? [["piece-step", 0]] : [];
    }
    case "rent_payment": return [["rent-pay", beat.coordinated ? PACING.rentTransfer : 0]];
    case "venture_card_revealed": return [["venture-reveal", 0]];
    case DISTRICT_SHOP_EXPANDED: {
      if (beat.phase !== "readable") return [];
      const stage = districtShopStage(beat);
      const shop = stage?.type === "shop" ? districtShopExpansion(beat)?.shops[stage.index] : undefined;
      return shop && shop.newRent > shop.oldRent ? [["shop-price-up", 0]] : [];
    }
    case "stock_price_changed": {
      const delta = Number(beat.data.delta ?? 0);
      return delta ? [[delta > 0 ? "stock-price-up" : "stock-price-down", 0]] : [];
    }
    case "state_changed": {
      const role = financeSound(beat);
      return role ? [[role, 0]] : [];
    }
    default: return [];
  }
}

export function useGameSounds(beat: PresentationState | null, request: InputRequest | null, nativeBoard: boolean, active: boolean) {
  const played = useRef(new Map<string, Set<GameSound>>());
  const lastRequest = useRef<InputRequest | null>(null);
  useEffect(prepareGameAudio, []);

  const live = Boolean(active && beat && !beat.snapshot);
  const elapsed = beat?.elapsed ?? 0;
  useEffect(() => {
    if (!gameAudioAvailable || !beat || !live || beat.phase === "complete") return;
    let cues = played.current.get(beat.requestId);
    if (!cues) {
      cues = new Set<GameSound>();
      played.current.set(beat.requestId, cues);
      if (played.current.size > 256) {
        const first = played.current.keys().next().value;
        if (first) played.current.delete(first);
      }
    }
    for (const [role, delay] of presentationSounds(beat, nativeBoard)) {
      if (elapsed >= delay && !cues.has(role)) {
        cues.add(role);
        playGameSound(role);
      }
    }
  }, [beat, live, elapsed, nativeBoard]);

  const spin = live && beat?.type === "dice_spinning" && !beat.acknowledgmentPending ? beat.requestId : null;
  useEffect(() => {
    if (spin) return playGameSound("dice-shake");
  }, [spin]);

  useEffect(() => {
    if (!active || !request || request === lastRequest.current) return;
    lastRequest.current = request;
    if (!request.snapshot && request.type === "CHOOSE_VENTURE_CELL") playGameSound("venture-window");
  }, [active, request]);
}
