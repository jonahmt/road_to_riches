import { useEffect, useState } from "react";
import { packMeta } from "./assets/gameAssetPack";

export type ShopUiVariant = "merchant" | "midnight";
export type ShopArtwork = "storefront" | "mark";
export type ShopReviewPhase = "buy" | "settled" | "inspect";
export type ShopDesignSelection = { variant: ShopUiVariant; artwork: ShopArtwork; phase: ShopReviewPhase };

export const DEFAULT_SHOP_DESIGN: ShopDesignSelection = {
  variant: "merchant", artwork: "storefront", phase: "buy",
};

const endpoint = "/api/design-review/v1/selection";
const variant = (value: unknown): ShopUiVariant | undefined => value === "merchant" || value === "midnight" ? value : undefined;
const artwork = (value: unknown): ShopArtwork | undefined => value === "storefront" || value === "illustrated" ? "storefront"
  : value === "mark" || value === "emblem" ? "mark" : undefined;
const phase = (value: unknown): ShopReviewPhase | undefined => value === "buy" || value === "settled" || value === "inspect" ? value : undefined;

function querySelection(): Partial<ShopDesignSelection> {
  if (window.location.pathname !== "/review-scene") return {};
  const query = new URLSearchParams(window.location.search);
  const result: Partial<ShopDesignSelection> = {};
  const selectedVariant=variant(query.get("variant")), selectedArtwork=artwork(query.get("artwork")), selectedPhase=phase(query.get("phase"));
  if (selectedVariant) result.variant=selectedVariant;
  if (selectedArtwork) result.artwork=selectedArtwork;
  if (selectedPhase) result.phase=selectedPhase;
  return result;
}

export function useShopDesignSelection() {
  const [selection, setSelection] = useState<ShopDesignSelection>(() => ({ ...DEFAULT_SHOP_DESIGN, ...querySelection() }));
  useEffect(() => {
    if (packMeta.id !== "project" && window.location.pathname !== "/review-scene") return;
    const query = querySelection();
    const controller = new AbortController();
    const loadSaved = () => fetch(endpoint, { signal: controller.signal, headers: { Accept: "application/json" } }).then(response => {
      if (!response.ok) throw new Error(String(response.status));
      return response.json() as Promise<{ selectedVariant?: unknown; picks?: { uiStyle?: unknown; artwork?: unknown } }>;
    }).then(saved => setSelection(current => ({
      ...current,
      variant: query.variant ?? variant(saved.picks?.uiStyle ?? saved.selectedVariant) ?? current.variant,
      artwork: query.artwork ?? artwork(saved.picks?.artwork) ?? current.artwork,
      phase: query.phase ?? current.phase,
    }))).catch(() => undefined);
    void loadSaved();
    const receive = (event: MessageEvent) => {
      const data = event.data as { type?: unknown; variant?: unknown; artwork?: unknown; phase?: unknown; stage?: unknown } | null;
      if (window.location.pathname !== "/review-scene" || event.origin !== window.location.origin || event.source !== window.parent || data?.type !== "rtr:shop-review-selection") return;
      const requestedStage = typeof (data.stage ?? data.phase) === "string" ? String(data.stage ?? data.phase) : "";
      if (window.location.pathname === "/review-scene" && ["turn-menu","purchase","buy","settled","rent"].includes(requestedStage)) {
        const normalized = requestedStage === "buy" ? "purchase" : requestedStage;
        const current = new URLSearchParams(window.location.search).get("stage") ?? "purchase";
        if (normalized !== current) {
          const url = new URL(window.location.href); url.searchParams.set("stage", normalized); window.location.replace(url);
          return;
        }
      }
      setSelection(current => ({
        variant: variant(data.variant) ?? current.variant,
        artwork: artwork(data.artwork) ?? current.artwork,
        phase: phase(data.phase) ?? current.phase,
      }));
    };
    const onFocus = () => { void loadSaved(); };
    const channel = typeof BroadcastChannel === "undefined" ? null : new BroadcastChannel("rtr:shop-design-selection");
    if (channel) channel.onmessage = () => { void loadSaved(); };
    window.addEventListener("message", receive);
    window.addEventListener("focus", onFocus);
    return () => { controller.abort(); channel?.close(); window.removeEventListener("message", receive); window.removeEventListener("focus", onFocus); };
  }, []);
  return selection;
}
