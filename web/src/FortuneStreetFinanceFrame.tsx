import type { CSSProperties, ReactNode } from "react";

const textures = import.meta.glob<string>("../../.runtime/fortune-street-game-art/{finance-window-*,ui_levelup01_ja,ui_ya_06,ui_botan_01,ui_botan_02}.png", {
  eager: true, query: "?url", import: "default",
});
export const financeArt = Object.fromEntries(Object.entries(textures).map(([path, url]) => [path.split("/").pop()!, url]));

export function nativeFrameStyle(frame: number): CSSProperties | undefined {
  const source = financeArt[`finance-window-${frame}.png`];
  return source ? { borderImageSource: `url("${source}")` } : undefined;
}

export function FinanceCanvas({ layout, label, className, children }: {
  layout: string; label: string; className: string; children: ReactNode;
}) {
  return <svg className={`native-finance-overlay ${className}`} data-source-layout={layout}
    viewBox="0 0 640 480" preserveAspectRatio="xMidYMid meet" role="dialog" aria-modal="true" aria-label={label}>
    <foreignObject width="640" height="480"><div className="native-finance-canvas">{children}</div></foreignObject>
  </svg>;
}

export function FinanceConfirm({ owner, ready, onClick }: { owner: boolean; ready: boolean; onClick: () => void }) {
  const button = financeArt["ui_botan_02.png"];
  return <button type="button" className="native-finance-confirm" aria-label={owner ? "Continue" : "Waiting for player"}
    disabled={!ready} onClick={onClick} style={button ? {backgroundImage:`url("${button}")`} : undefined}>{button ? null : "2"}</button>;
}

export function FinanceArrow({ className }: { className: string }) {
  return financeArt["ui_ya_06.png"] ? <img className={className} src={financeArt["ui_ya_06.png"]} alt="to" />
    : <span className={className}>→</span>;
}
