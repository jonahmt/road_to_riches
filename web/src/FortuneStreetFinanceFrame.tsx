import type { CSSProperties, ReactNode } from "react";
import { financeWindow, uiAsset } from "./assets/gameAssetPack";
export const financeConfirmArt = uiAsset("finance.confirm");
export const promotionBannerArt = uiAsset("promotion.banner");

export function nativeFrameStyle(frame: number): CSSProperties | undefined {
  const source = financeWindow(frame);
  return source ? { borderImageSource: `url("${source}")` } : undefined;
}

export function FinanceCanvas({ layout, label, className, children, dimBoard }: {
  layout: string; label: string; className: string; children: ReactNode;
  dimBoard?: boolean;
}) {
  const canvas = <svg className={`native-finance-overlay ${className}`} data-source-layout={layout}
    viewBox="0 0 640 480" preserveAspectRatio="xMidYMid meet" role="dialog" aria-modal="true" aria-label={label}>
    <foreignObject width="640" height="480"><div className="native-finance-canvas">{children}</div></foreignObject>
  </svg>;
  return dimBoard
    ? <div className="finance-modal-shell game-modal-scrim">{canvas}</div>
    : canvas;
}

export function FinanceConfirm({ owner, ready, onClick }: { owner: boolean; ready: boolean; onClick: () => void }) {
  const button = financeConfirmArt;
  return <button type="button" className="native-finance-confirm" aria-label={owner ? "Continue" : "Waiting for player"}
    disabled={!ready} onClick={onClick} style={button ? {backgroundImage:`url("${button}")`} : undefined}>{button ? null : "2"}</button>;
}

export function FinanceArrow({ className }: { className: string }) {
  return uiAsset("finance.arrow") ? <img className={className} src={uiAsset("finance.arrow")} alt="to" />
    : <span className={className}>→</span>;
}
