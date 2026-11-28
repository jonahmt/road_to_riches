import { useId, type CSSProperties } from "react";
import { financeWindow, genericPackAsset } from "./assets/gameAssetPack";
import { NativeBitmapText } from "./NativeBitmapText";
import "./nativeMessagePopup.css";

const whiteWindow = financeWindow(13);
const confirmGlyph = genericPackAsset("message.confirm");

export function NativeMessagePopup({ message, hint, enabled, continueLabel, onContinue, className }: {
  message: string;
  hint: string;
  enabled: boolean;
  continueLabel: string;
  onContinue: () => void;
  className?: string;
}) {
  const messageId = useId();
  const style = whiteWindow
    ? { "--native-message-window": `url("${whiteWindow}")` } as CSSProperties
    : undefined;

  return <button type="button" className={`native-message-popup ${className ?? ""}`}
    data-message-frame={whiteWindow ? "ui_window_13" : undefined}
    aria-label={continueLabel} aria-describedby={messageId} disabled={!enabled}
    style={style} onClick={onContinue}>
    {whiteWindow ? <>
      <span id={messageId} className="native-bitmap-sr-only">{message}</span>
      <span className="native-message-popup-text" aria-hidden="true">
        {message.split(/(\s+)/).map((word, index) => /\s/.test(word)
          ? word
          : <span className="native-message-popup-word" key={index}>
              <NativeBitmapText text={word} referenceHeight={21} />
            </span>)}
      </span>
    </> : <span id={messageId} className="native-message-popup-text">{message}</span>}
    {enabled && confirmGlyph
      ? <span className="native-message-confirm-glyph" aria-hidden="true"
          style={{ backgroundImage: `url("${confirmGlyph}")` }} />
      : <small>{hint}</small>}
  </button>;
}
