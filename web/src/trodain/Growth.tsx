import { useEffect, useEffectEvent } from "react";
import { formatGold } from "../format";
import type { PresentationState } from "../presentationQueue";
import { districtLabel } from "../stockOverlay";
import { suitMarks } from "./Locator";
import "./growth.css";

type Stop = { square_id: number; old_price: number; new_price: number };

export function purchaseStops(presentation: PresentationState | null | undefined): Stop[] {
  if (presentation?.type !== "shop_purchase") return [];
  const { shops } = presentation.data;
  if (!Array.isArray(shops)) return [];
  return shops.filter((shop): shop is Stop =>
    Number.isSafeInteger(shop?.square_id) && shop.square_id >= 0 &&
    Number.isSafeInteger(shop.old_price) && Number.isSafeInteger(shop.new_price));
}

interface GrowthProps {
  presentation: PresentationState;
  index: number;
  onAdvance: () => void;
  playerId: number | null;
}

export function Growth({ presentation, index, onAdvance, playerId }: GrowthProps) {
  const { requestId, acknowledgmentPending, requiresAcknowledgment, data } = presentation;
  const stops = purchaseStops(presentation);
  const current = stops[index];
  const canAdvance = !acknowledgmentPending && (!requiresAcknowledgment || playerId === presentation.playerId);
  const automatic = canAdvance && stops.length === 1 && index === 0;
  const advance = useEffectEvent(onAdvance);
  useEffect(() => {
    if (!automatic) return;
    const timer = window.setTimeout(() => advance(), 850);
    return () => window.clearTimeout(timer);
  }, [requestId, automatic]);

  if (!current) return null;
  const buyer = data.buyer_id === playerId ? "You" : `Player ${data.buyer_id}`;
  const district = districtLabel(Number(data.district_id));
  const multiple = stops.length > 1;
  const last = index === stops.length - 1;
  const changed = current.old_price !== current.new_price;
  const action = last ? "Continue" : "Next shop";
  return <section className="court-growth" aria-label="Shop purchase" aria-busy={acknowledgmentPending}>
    <svg className="growth-seal" viewBox="0 0 44 44" aria-hidden="true">
      <path d="M12 26 8 43l10-6 4 5 5-5 9 6-4-17Z" fill="#aa4937" stroke="#753d2e"/>
      <circle cx="22" cy="20" r="19" fill="#ffd577" stroke="#825022" strokeWidth="1.5"/>
      <circle cx="22" cy="20" r="16" fill="#182a43" stroke="#995d2c"/>
      <circle cx="22" cy="20" r="13.5" fill="none" stroke="#dcb36d" strokeDasharray="1.2 2.3"/>
      <path d={suitMarks.SPADE} transform="translate(12 10)" fill="#ffe2a0" stroke="#fff0bd"/>
    </svg>
    <div className="growth-note" role="status" aria-atomic="true">
      <div className="growth-place">{district} · Shop #{current.square_id} · {index + 1} of {stops.length}</div>
      <div className="growth-rent" key={current.square_id}>
        Rent {changed && <><span>{formatGold(current.old_price)}</span> → </>}
        <strong>{formatGold(current.new_price)}</strong>
      </div>
      <div>{buyer} bought Shop #{String(data.square_id)}{multiple ? ", raising rents here." : "."}</div>
    </div>
    {multiple && <button type="button" data-menu-first="" disabled={!canAdvance}
      aria-keyshortcuts="Space Enter" aria-label={action} onClick={onAdvance}>
      {action} <kbd aria-hidden="true">Space</kbd>
    </button>}
  </section>;
}
