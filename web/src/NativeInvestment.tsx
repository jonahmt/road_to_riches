import { useEffect, useRef, useState, type CSSProperties } from "react";
import { shopNames, shopRankArt, uiAsset } from "./assets/gameAssetPack";
import { formatGold } from "./format";
import { FinanceArrow } from "./FortuneStreetFinanceFrame";
import { fortuneStreetShopRank } from "./fortuneStreetBoard";
import { NativeBitmapText } from "./NativeBitmapText";
import type { SquareInfo } from "./protocol";
import "./nativeInvestment.css";

const names = shopNames();

interface InvestmentValue {
  label: string;
  before: number;
  after: number;
}

export function NativeInvestment({
  square, amount, setAmount, maximum, normalizedAmount, currentRent, values, bonusShares, pending, onChangeShop, onCancel, onSubmit,
}: {
  square: SquareInfo;
  amount: string;
  setAmount: (amount: string) => void;
  maximum: number;
  normalizedAmount: number;
  currentRent: number;
  values: InvestmentValue[];
  bonusShares: number | null;
  pending: boolean;
  onChangeShop: () => void;
  onCancel: () => void;
  onSubmit: () => void;
}) {
  const places = Math.max(3, String(maximum).length);
  const [cursor, setCursor] = useState(places - 2);
  const activeDigit = Math.min(cursor, places - 1);
  const digits = String(normalizedAmount).padStart(places, "0");
  const input = useRef<HTMLInputElement>(null);
  const rank = fortuneStreetShopRank(currentRent);
  const model = shopRankArt(rank);
  const banner = uiAsset("shop.rank.frame");
  const ownerHue = [210, 358, 322, 52][square.property_owner ?? 0];

  function stepDigit(direction: number) {
    const stepped = (Number(digits[activeDigit]) + direction + 10) % 10;
    const proposed = Number(digits.slice(0, activeDigit) + stepped + digits.slice(activeDigit + 1));
    setAmount(String(Math.min(proposed, maximum)));
  }

  useEffect(() => {
    function chooseAmount(event: KeyboardEvent) {
      if (pending || event.defaultPrevented || event.isComposing || event.altKey || event.ctrlKey || event.metaKey ||
          document.body.dataset.gameplayHotkeysSuppressed === "true") return;
      const key = event.key.toLowerCase();
      const target = event.target;
      if (key === "escape") {
        event.preventDefault();
        event.stopImmediatePropagation();
        onChangeShop();
        return;
      }
      if (target instanceof HTMLElement && target !== input.current &&
          target !== document.body && target !== document.documentElement) return;
      if (["a", "arrowleft", "d", "arrowright"].includes(key)) {
        const move = key === "a" || key === "arrowleft" ? -1 : 1;
        setCursor((current) => (current + places + move) % places);
      } else if (["w", "arrowup", "s", "arrowdown"].includes(key)) {
        stepDigit(key === "w" || key === "arrowup" ? 1 : -1);
      } else if (key === "enter" || key === " ") {
        if (normalizedAmount > 0 && !event.repeat) onSubmit();
      } else {
        return;
      }
      event.preventDefault();
      event.stopImmediatePropagation();
    }
    window.addEventListener("keydown", chooseAmount, true);
    return () => window.removeEventListener("keydown", chooseAmount, true);
  }, [activeDigit, digits, maximum, normalizedAmount, onChangeShop, onSubmit, pending, places]);

  return <section className="native-investment-screen" aria-label="Invest how much?" aria-modal="true" role="dialog"
    aria-busy={pending}>
    <div className="native-investment-heading wii-message-strip">
      <NativeBitmapText text="Invest how much?" referenceHeight={21} />
    </div>
    <form onSubmit={(event) => { event.preventDefault(); if (!pending && normalizedAmount > 0) onSubmit(); }}>
      <div className="native-investment-wheel" style={{ "--digit-index": activeDigit } as CSSProperties}>
        <button type="button" className="native-investment-wheel-up" aria-label="Increase selected digit"
          disabled={pending} onClick={() => stepDigit(1)} />
        <div className="native-investment-digits">
          {Array.from(digits, (digit, index) => <span className={index === activeDigit ? "is-current" : ""} key={index} aria-hidden="true">
            <NativeBitmapText text={digit} referenceHeight={37} />
          </span>)}
          <input ref={input} aria-label="Investment amount" inputMode="numeric" value={amount} disabled={pending} autoFocus
            onFocus={(event) => event.currentTarget.select()}
            onClick={(event) => {
              const bounds = event.currentTarget.getBoundingClientRect();
              setCursor(Math.min(places - 1, Math.max(0, Math.floor((event.clientX - bounds.left) * places / bounds.width))));
              event.currentTarget.select();
            }}
            onChange={(event) => setAmount(event.currentTarget.value.replace(/\D/g, "").slice(0, places))} />
        </div>
        <button type="button" className="native-investment-wheel-down" aria-label="Decrease selected digit"
          disabled={pending} onClick={() => stepDigit(-1)} />
      </div>
      <div className="native-investment-shop">
        <div className="native-investment-shop-bar" aria-hidden="true" />
        <div className="native-investment-shop-body">
          <div className="native-investment-shop-model">
            <div className="original-shop-rank" style={banner ? { backgroundImage: `url("${banner}")` } : undefined}
              aria-label={`Rank ${rank}`}>{"★".repeat(rank)}</div>
            {model && <img src={model} alt="" style={{ "--invest-owner-hue": `${ownerHue}deg` } as CSSProperties}/>}
          </div>
          <div className="native-investment-shop-info">
            <div className="native-investment-shop-name">{names?.[String(square.shop_base_value)] ?? `Shop #${square.id}`}</div>
            <dl className="native-investment-values">
              {values.map(({ label, before, after }) => <div key={label} className="native-investment-value">
                <dt>{label}</dt>
                <dd>
                  <span>{formatGold(before)}<small>G</small></span>
                  <FinanceArrow className="native-investment-transition" />
                  <span className={after > before ? "is-increase" : after < before ? "is-decrease" : undefined}>
                    {formatGold(after)}<small>G</small>
                  </span>
                </dd>
              </div>)}
              {bonusShares !== null && <div className="native-investment-bonus"><dt>Closing Bell bonus</dt>
                <dd aria-live="polite">+{bonusShares} {bonusShares === 1 ? "share" : "shares"}</dd></div>}
            </dl>
          </div>
        </div>
      </div>
      <div className="native-investment-actions">
        <button type="button" disabled={pending} onClick={() => setAmount(String(maximum))}>Max {formatGold(maximum)}</button>
        <button type="button" disabled={pending} onClick={onChangeShop}>Change Shop</button>
        <button type="button" disabled={pending} onClick={onCancel}>Cancel</button>
        <button type="submit" disabled={pending || normalizedAmount <= 0}>Invest {formatGold(normalizedAmount)}</button>
      </div>
    </form>
  </section>;
}
