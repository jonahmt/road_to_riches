import { districtLabel } from "./stockOverlay.ts";
import type { PresentationState } from "./presentationQueue.ts";

export const DISTRICT_SHOP_EXPANDED = "district_shop_expanded";
export const DISTRICT_SHOP_CAMERA_MS = 400;

export interface DistrictShopPrice {
  squareId: number;
  oldRent: number;
  newRent: number;
  newMaxCapital: number;
  oldOwnedCount?: number;
}

export interface DistrictShopExpansion {
  districtId: number;
  districtName: string;
  ownedCount: number;
  totalShops: number;
  acquiredSquareId: number;
  shops: DistrictShopPrice[];
}

export type DistrictShopStage =
  | { type: "intro" | "monopoly" | "overview" | "return" }
  | { type: "shop"; index: number };

export function districtShopExpansion(beat: PresentationState | null | undefined): DistrictShopExpansion | null {
  const data = beat?.type === DISTRICT_SHOP_EXPANDED ? beat.data : beat?.data.district_shop_expansion;
  if (!data || typeof data !== "object") return null;
  const { district_id, district_name, owned_count, total_shops, acquired_square_id, shops } = data as Record<string, unknown>;
  if (typeof district_id !== "number" || typeof acquired_square_id !== "number" || typeof owned_count !== "number" ||
      typeof total_shops !== "number" || !Array.isArray(shops)) return null;

  const prices = shops.flatMap((shop: unknown) => {
    if (!shop || typeof shop !== "object") return [];
    const { square_id, old_rent, new_rent, new_max_capital, old_owned_count } = shop as Record<string, unknown>;
    if (typeof square_id !== "number" || typeof old_rent !== "number" || typeof new_rent !== "number" ||
        typeof new_max_capital !== "number") return [];
    return [{ squareId: square_id, oldRent: old_rent, newRent: new_rent, newMaxCapital: new_max_capital,
      oldOwnedCount: typeof old_owned_count === "number" ? old_owned_count : undefined }];
  });
  if (prices.length !== shops.length || !prices.length) return null;
  return { districtId: district_id, districtName: typeof district_name === "string" ? district_name : districtLabel(district_id),
    ownedCount: owned_count, totalShops: total_shops, acquiredSquareId: acquired_square_id, shops: prices };
}

export function districtShopStage(beat: PresentationState | null | undefined): DistrictShopStage | null {
  if (beat?.type !== DISTRICT_SHOP_EXPANDED) return null;
  const { stage, shop_index } = beat.data;
  if (stage === "intro" || stage === "monopoly" || stage === "overview" || stage === "return") return { type: stage };
  if (stage === "shop" && typeof shop_index === "number" && Number.isInteger(shop_index) && shop_index >= 0) {
    return { type: "shop", index: shop_index };
  }
  return null;
}

export function districtShopCameraTarget(beat: PresentationState | null | undefined) {
  const stage = districtShopStage(beat);
  return stage?.type === "shop" ? districtShopExpansion(beat)?.shops[stage.index]?.squareId ?? null : null;
}

export function districtShopAwaitingReprice(beat: PresentationState | null | undefined) {
  const expansion = districtShopExpansion(beat);
  const stage = districtShopStage(beat);
  if (!expansion || stage?.type === "return") return [];
  const shown = stage?.type === "shop" ? stage.index + (beat?.phase === "enter" ? 0 : 1) : 0;
  return expansion.shops.slice(shown).map(shop => ({
    ...shop, oldOwnedCount: shop.oldOwnedCount ?? (shop.squareId === expansion.acquiredSquareId ? 1 : expansion.ownedCount - 1),
  }));
}
