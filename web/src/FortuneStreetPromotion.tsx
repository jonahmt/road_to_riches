import { useEffect, useState } from "react";
import { NativeBitmapText } from "./NativeBitmapText";
import { formatGold } from "./format";
import { playbackNow } from "./playback";
import type { PresentationState } from "./presentationQueue";
import "./fortuneStreetPromotion.css";

import { financeArt as art, nativeFrameStyle as frameStyle, FinanceCanvas, FinanceConfirm, FinanceArrow } from "./FortuneStreetFinanceFrame";

// ui_game_028_Tag00.brlan, the scale and opacity keys for n_levelup.
const bannerScale = [[45, 4.571], [57, 1.017], [64, 1.08], [70, .98], [77, 1.03], [83, 1]];
function sample(keys: number[][], t: number) {
  const next = keys.findIndex(([frame]) => frame >= t);
  if (next === -1) return keys[keys.length - 1][1];
  if (next === 0) return keys[0][1];
  const [a, start] = keys[next - 1], [b, end] = keys[next];
  return start + (end - start) * (t - a) / (b - a);
}

export function FortuneStreetPromotion({ presentation, assignedPlayerId, onContinue, suits }: {
  presentation: PresentationState; assignedPlayerId: number | null; onContinue: () => void; suits: Record<string, string>;
}) {
  const [salaryOpened, setSalaryOpened] = useState(false);
  const [localElapsed, setLocalElapsed] = useState(0);
  useEffect(() => {
    if (presentation.coordinated) return;
    const start = playbackNow();
    const id = window.setInterval(() => {
      const elapsed = playbackNow() - start;
      setLocalElapsed(elapsed);
      if (elapsed >= 3600) window.clearInterval(id);
    }, 25);
    return () => window.clearInterval(id);
  }, [presentation.coordinated]);
  const elapsed = presentation.elapsed ?? localElapsed;
  const frame = elapsed * 60 / 1000;
  const owner = !presentation.requiresAcknowledgment || presentation.playerId === assignedPlayerId;
  const salary = salaryOpened || ((!owner || !presentation.requiresAcknowledgment) && elapsed >= 2750);
  const level = frame >= 95 && !salary;
  const ready = owner && !presentation.acknowledgmentPending &&
    (salary ? presentation.canContinue !== false : level);
  function advance() {
    if (!ready) return;
    if (salary) onContinue();
    else setSalaryOpened(true);
  }
  useEffect(() => {
    function handle(event: KeyboardEvent) {
      if (document.body.dataset.gameplayHotkeysSuppressed === "true") return;
      if (![" ", "Enter", "Escape", "ArrowUp", "ArrowDown", "ArrowLeft", "ArrowRight", "w", "a", "s", "d"].includes(event.key.length === 1 ? event.key.toLowerCase() : event.key)) return;
      event.preventDefault();
      event.stopPropagation();
      if (!event.repeat && (event.key === "Enter" || event.key === " ")) advance();
    }
    window.addEventListener("keydown", handle, true);
    return () => window.removeEventListener("keydown", handle, true);
  });
  const data = presentation.data;
  const previous = Number(data.previous_level ?? 1), next = Number(data.next_level ?? previous + 1);
  const rows = [["Basic salary", data.base_bonus], ["Promotion bonus", data.level_bonus], ["Shop bonus", data.shop_bonus]];
  if (Number(data.comeback_bonus)) rows.push(["Comeback bonus", data.comeback_bonus]);
  const button = <FinanceConfirm owner={owner} ready={ready} onClick={advance} />;
  return <FinanceCanvas layout="ui_game_028.brlyt" className="native-promotion-overlay" label="Promotion">
        {!level && !salary && <div className="promotion-native-banner" style={{
          opacity: sample([[44, 0], [54, 1], [90, 1], [95, 0]], frame),
          transform: `translate(-50%, -50%) scale(${sample(bannerScale, frame)})`,
        }}>{art["ui_levelup01_ja.png"] ? <img src={art["ui_levelup01_ja.png"]} alt="Promotion!" /> : "Promotion!"}</div>}
        {level && <div className="promotion-native-level native-finance-frame" style={frameStyle(13)}>
          <div className="promotion-native-suits">{["SPADE","HEART","DIAMOND","CLUB"].map((suit, i) =>
            suits[suit] ? <img key={suit} src={suits[suit]} alt={suit.toLowerCase()} /> : <span key={suit}>{["♠","♥","♦","♣"][i]}</span>)}</div>
          <div className="promotion-native-message"><NativeBitmapText text="You returned to the bank with all the suits." size={14}/>
            <NativeBitmapText text="You get a promotion!" size={14}/></div>
          <div className="promotion-native-levels">{[previous, next].map((value, i) => <div key={i}>
            <NativeBitmapText text="Level" size={14}/><NativeBitmapText className="promotion-native-number" text={String(value)} numeric preserveInk size={27}/>
          </div>)}</div>
          <FinanceArrow className="promotion-native-arrow"/>
          {button}
        </div>}
        {salary && <>
          <div className="promotion-native-salary-message native-finance-frame" style={frameStyle(13)}>
            <NativeBitmapText text="Your promotion comes with a pay packet, too!" size={15}/>{button}
          </div>
          <div className="promotion-native-pay native-finance-frame" style={frameStyle(16)}>
            <dl>{rows.map(([label,value]) => <div key={String(label)}><dt><NativeBitmapText text={String(label)} size={14}/></dt>
              <dd><NativeBitmapText text={formatGold(Number(value ?? 0)) + "G"} size={15}/></dd></div>)}
              <div className="promotion-native-total"><dt><NativeBitmapText text="Total" size={14}/></dt>
                <dd><NativeBitmapText text={formatGold(Number(data.total_bonus ?? 0)) + "G"} size={18}/></dd></div>
            </dl>
          </div>
        </>}
  </FinanceCanvas>;
}
