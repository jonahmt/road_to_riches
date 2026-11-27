import type { CSSProperties } from "react";
import { nativeUiTexture } from "./nativeGameUiAssets";
import { NativeBitmapText } from "./NativeBitmapText";
import "./TurnMenu.css";

const ACTIONS = [
  ["roll", "Roll"],
  ["sell_stock", "Sell Stock"],
  ["buy_shop", "Buy Shop"],
  ["sell_shop", "Sell Shop"],
  ["trade", "Trade"],
  ["auction", "Auction"],
] as const;

export function TurnMenu({ nativeTrodain, responsePending, onSubmit }: {
  nativeTrodain: boolean;
  responsePending: boolean;
  onSubmit: (value: unknown) => void;
}) {
  const cssVars = {
    "--menu-frame-a": nativeUiTexture("ui_window_17a.png") ? `url("${nativeUiTexture("ui_window_17a.png")}")` : "none",
    "--menu-frame-b": nativeUiTexture("ui_window_17b.png") ? `url("${nativeUiTexture("ui_window_17b.png")}")` : "none",
    "--menu-frame-c": nativeUiTexture("ui_window_17c.png") ? `url("${nativeUiTexture("ui_window_17c.png")}")` : "none",
    "--menu-frame-d": nativeUiTexture("ui_window_17d.png") ? `url("${nativeUiTexture("ui_window_17d.png")}")` : "none",
  } as CSSProperties;
  return (
    <div
      className="turn-menu native-turn-menu"
      role="group"
      aria-label="Turn actions"
      data-native-turn-actions
      data-source-layout="ui_menu_009c.brlyt"
      style={cssVars}
    >
      <span className="native-menu-frame native-menu-frame-a" aria-hidden="true" />
      <span className="native-menu-frame native-menu-frame-b" aria-hidden="true" />
      <span className="native-menu-frame native-menu-frame-c" aria-hidden="true" />
      <span className="native-menu-frame native-menu-frame-d" aria-hidden="true" />
      <div className="action-grid">
        {ACTIONS.map(([value, label]) => (
          <button
            key={value}
            type="button"
            className="secondary native-turn-action"
            data-turn-action={value}
            aria-label={label}
            disabled={responsePending}
            onClick={() => onSubmit(value)}
          >
            <span className="native-turn-action-label">{nativeTrodain ? <NativeBitmapText text={label} size={15} /> : label}</span>
          </button>
        ))}
      </div>
      <p className="turn-menu-help">{nativeTrodain ? <NativeBitmapText text="WASD / arrows to choose · Enter / Space to confirm" size={11} /> : "WASD / arrows to choose · Enter / Space to confirm"}</p>
    </div>
  );
}
