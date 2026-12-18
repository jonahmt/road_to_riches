import { gameClock } from "./gameClock";
import { useEffect, useEffectEvent, useState } from "react";
import { formatGold } from "../format";
import type { PresentationState } from "../presentationQueue";
import { districtLabel } from "../stockOverlay";
import { suitMarks, team } from "./Locator";
import "./growth.css";

type Stop = {
  square_id: number;
  old_price: number;
  new_price: number;
  old_max_capital?: number;
  new_max_capital?: number;
};

function purchaseStops(presentation: PresentationState | null | undefined): Stop[] {
  if (presentation?.type !== "shop_purchase") return [];
  const { shops } = presentation.data;
  if (!Array.isArray(shops)) return [];
  const stops = shops.filter((shop): shop is Stop =>
    Number.isSafeInteger(shop?.square_id) && shop.square_id >= 0 &&
    Number.isSafeInteger(shop.old_price) && Number.isSafeInteger(shop.new_price));
  // A match started on an earlier server still lists the purchased shop first.
  if (stops.length > 1 && stops[0].square_id === presentation.data.square_id) {
    stops.push(stops.shift()!);
  }
  return stops;
}

export function purchaseTour(presentation: PresentationState | null | undefined, index: number) {
  const stops = purchaseStops(presentation);
  const multiple = stops.length > 1;
  const intro = multiple && index === 0;
  const step = multiple ? index - 1 : index;
  const stop: Stop | undefined = stops[step];
  return {
    stops, stop, intro, step, multiple, active: intro || !!stop,
    last: !!stop && step === stops.length - 1,
    revealMs: multiple && !intro ? 500 : 0,
    pulseMs: multiple && !intro ? 850 : 0,
  };
}

interface GrowthProps {
  presentation: PresentationState;
  index: number;
  onAdvance: () => void;
  playerId: number | null;
}

const ordinals = ["", "first", "second", "third", "fourth", "fifth", "sixth", "seventh", "eighth"];

function Change({ label, before, after }: { label: string; before: number; after: number }) {
  if (before === 0 && after > 0) return <div>{label} is now <strong>{formatGold(after)}G</strong>.</div>;
  return <div>{label} {after > before
    ? <>rises by <b>{formatGold(after - before)}G</b> to </>
    : "stays at "}
    <strong>{formatGold(after)}G</strong>{after > before ? "!" : "."}
  </div>;
}

export function Growth({ presentation, index, onAdvance, playerId }: GrowthProps) {
  const { requestId, acknowledgmentPending, requiresAcknowledgment, data } = presentation;
  const { stops, stop, multiple, last, intro, active, revealMs, pulseMs } = purchaseTour(presentation, index);
  const mine = data.buyer_id === playerId;
  const owner = !requiresAcknowledgment || playerId === presentation.playerId;
  const interactive = mine && owner && multiple;
  const duration = intro ? Number(data.intro_ms) || 1650 : Number(data.stop_ms) || (multiple ? 2550 : 850);
  const stepKey = requestId + "/" + index;
  const [revealed, reveal] = useState("");
  const [finished, finish] = useState("");
  // Visitors follow the AI's tour locally. The AI releases the live barrier.
  // A gallery example has no barrier, so its timer can also dismiss the final stop.
  const automatic = active && !acknowledgmentPending && !interactive && (!last || owner);
  const advance = useEffectEvent(onAdvance);
  useEffect(() => {
    if (!active) return;
    const show = revealMs ? gameClock.setTimeout(() => reveal(stepKey), revealMs) : undefined;
    const ready = pulseMs ? gameClock.setTimeout(() => finish(stepKey), revealMs + pulseMs) : undefined;
    const next = automatic ? gameClock.setTimeout(() => advance(), duration) : undefined;
    return () => {
      gameClock.clearTimeout(show);
      gameClock.clearTimeout(ready);
      gameClock.clearTimeout(next);
    };
  }, [stepKey, active, automatic, revealMs, pulseMs, duration]);

  if (!active) return null;
  if (revealMs && revealed !== stepKey) return <section className="court-growth" hidden/>;
  const district = districtLabel(Number(data.district_id));
  const ordinal = ordinals[Number(data.owned_count) || stops.length];
  const prompt = interactive && (!pulseMs || finished === stepKey);
  return <section className="court-growth" aria-label="Shop purchase" aria-busy={acknowledgmentPending}
    data-stage={intro ? "intro" : multiple ? "shop" : "single"} data-interactive={interactive}>
    <svg className="growth-seal" viewBox="0 0 44 44" aria-hidden="true">
      <circle cx="22" cy="22" r="20" fill="#ffd577" stroke="#825022" strokeWidth="1.5"/>
      <circle cx="22" cy="22" r="17" fill="#182a43" stroke={team[Number(data.buyer_id)]} strokeWidth="3"/>
      <path d={suitMarks.SPADE} transform="translate(11 11) scale(1.1)" fill="#ffe2a0" stroke="#fff0bd"/>
    </svg>
    <div className="growth-note" key={stepKey} role="status" aria-atomic="true">
      {intro || !multiple
        ? <>{mine ? "You bought your" : `Player ${data.buyer_id} bought their`} <strong className="growth-count">{ordinal}</strong> shop in {district}!</>
        : stop && <>
          <Change label="Rent" before={stop.old_price} after={stop.new_price}/>
          {typeof stop.old_max_capital === "number" && typeof stop.new_max_capital === "number" &&
            <Change label="Max capital" before={stop.old_max_capital} after={stop.new_max_capital}/>}
        </>}
    </div>
    {prompt && <button type="button" data-menu-first="" disabled={acknowledgmentPending}
      aria-keyshortcuts="Space Enter" aria-label="Continue" title="Continue (Space)" onClick={onAdvance}>
      <svg aria-hidden="true" viewBox="0 0 20 20"><path d="M5 6h10l-5 8Z" fill="currentColor"/></svg>
    </button>}
  </section>;
}
