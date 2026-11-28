import type { CSSProperties } from "react";
import { formatGold } from "./format";
import "./originalGameOverlays.css";

export type OriginalGameVariant = "merchant" | "midnight";

export function OriginalGoldToken({ variant }: { variant?: OriginalGameVariant }) {
  return <span className={variant ? "original-game-ui original-currency-token" : "original-currency-token"}
    data-variant={variant} aria-label="Gold">G</span>;
}

export function OriginalOwnershipMark({ variant, color }: { variant?: OriginalGameVariant; color?: string }) {
  return <span className={variant ? "original-game-ui original-ownership-mark" : "original-ownership-mark"}
    data-variant={variant} aria-hidden="true"
    style={color ? { "--ownership-edge": color } as CSSProperties : undefined} />;
}

interface TurnAction {
  key: string;
  label: string;
  onSelect: () => void;
  disabled?: boolean;
  expanded?: boolean;
  back?: boolean;
}

export function OriginalTurnActions({ variant, entries }: {
  variant: OriginalGameVariant;
  entries: readonly TurnAction[];
}) {
  return <div className="original-game-ui original-game-pane original-action-menu"
    data-variant={variant} role="group" aria-label="Turn actions">
    {entries.map((entry) => <button type="button" className="original-choice-row" key={entry.key}
      disabled={entry.disabled} data-turn-action={entry.key} data-ui-back={entry.back || undefined}
      aria-expanded={entry.expanded} onClick={entry.onSelect}>{entry.label}</button>)}
  </div>;
}

interface OriginalRentReceiptProps {
  variant: OriginalGameVariant;
  payer: string;
  owner: string;
  shopName?: string;
  amount: number;
  dividends?: readonly { name: string; amount: number; color?: string }[];
  controls?: { owner: boolean; ready: boolean; onClick: () => void };
}

export function OriginalRentReceipt({
  variant, payer, owner, shopName, amount, dividends, controls,
}: OriginalRentReceiptProps) {
  return <div className="original-game-ui original-rent-receipt" data-variant={variant}
    role={controls?.owner ? "dialog" : "status"}
    aria-modal={controls?.owner || undefined} aria-label="Shop payment">
    <div className="original-game-pane original-rent-payment">
      <div className="original-rent-heading">
        <span><OriginalOwnershipMark />{payer}</span>
        <span className="original-transfer-arrow" aria-hidden="true" />
        <span><OriginalOwnershipMark />{owner}</span>
      </div>
      <div className="original-rent-amount">{formatGold(amount)} <OriginalGoldToken /></div>
      <div className="original-rent-caption">{shopName ?? "Shop rent"}</div>
    </div>
    {dividends && dividends.length > 0 && <div className="original-game-pane original-rent-dividends">
      <h2>Stock dividends</h2>
      <ul>
        {dividends.map((dividend) => <li key={dividend.name}>
          <span><OriginalOwnershipMark color={dividend.color} />{dividend.name}</span>
          <b>+{formatGold(dividend.amount)} <OriginalGoldToken /></b>
        </li>)}
      </ul>
    </div>}
    {controls?.owner && <button type="button" className="original-choice-row original-receipt-continue"
      disabled={!controls.ready} onClick={controls.onClick}>Continue</button>}
  </div>;
}
