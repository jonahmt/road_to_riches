import { gameClock } from "./gameClock";
import { type CSSProperties, useEffect, useState } from "react";
import { SUIT_COLORS } from "../boardColors";
import { formatGold } from "../format";
import type { PresentationState } from "../presentationQueue";
import { suitMarks, team } from "./Locator";
import "./arcade.css";

interface ArcadeProps {
  presentation: PresentationState;
  assignedPlayerId: number | null;
  onContinue: () => void;
}

type Suit = keyof typeof suitMarks;
const suits = Object.keys(suitMarks) as Suit[];
const stops = [1200, 1700, 2200];
const isSuit = (value: unknown): value is Suit =>
  typeof value === "string" && Object.hasOwn(suitMarks, value);

function SymbolArt({ suit }: { suit: Suit }) {
  return <svg viewBox="-2 -2 24 24" aria-hidden="true">
    <path d={suitMarks[suit]} transform="translate(0 .75)" fill="#17243d" stroke="#17243d" strokeWidth="1.35"/>
    <path d={suitMarks[suit]} fill={SUIT_COLORS[suit]} stroke="#17243d" strokeLinejoin="round" strokeWidth=".98"/>
    <path d={suitMarks[suit]} transform="translate(1.9 1.65) scale(.81)" fill="none" stroke="#ffffe8" strokeWidth=".38" opacity=".78"/>
    <path fill="#fffdec" d="M6.9 4.3 7.5 7 9.8 7.6 7.5 8.2 6.9 10.8 6.3 8.2 4 7.6 6.3 7Z"/>
  </svg>;
}

function Reel({ index, face, spinning }: { index: number; face: Suit; spinning: boolean }) {
  // The intermediate artwork is decorative. Only the supplied face is a result.
  const strip = spinning ? Array.from({ length: 10 + index * 4 }, (_, i) => suits[(i + index) % suits.length]) : [];
  const position = suits.indexOf(face);
  return <div className="ta-window" aria-hidden="true">
    <div className={spinning ? "ta-rolling" : undefined} style={{ animationDuration: stops[index] + "ms" }}>
      {strip.map((s, i) => <SymbolArt key={i} suit={s}/>)}
      <SymbolArt suit={suits[(position + suits.length - 1) % suits.length]}/>
      <SymbolArt suit={face}/>
      <SymbolArt suit={suits[(position + 1) % suits.length]}/>
    </div>
  </div>;
}

function Prize({ value, three = false }: { value: unknown; three?: boolean }) {
  const amount = typeof value === "number" ? formatGold(value) : "—";
  return <div>
    <span aria-hidden="true"><SymbolArt suit="HEART"/><SymbolArt suit="HEART"/><SymbolArt suit={three ? "HEART" : "CLUB"}/></span>
    {three ? "Three" : "Two"} alike <b>{amount}</b>
  </div>;
}

function Cabinet({ presentation, assignedPlayerId, onContinue }: ArcadeProps) {
  const { type, playerId, data, acknowledgmentPending, requiresAcknowledgment } = presentation;
  const intro = type === "arcade_intro";
  const [spinning, setSpinning] = useState(() =>
    !intro && typeof window !== "undefined" && !window.matchMedia("(prefers-reduced-motion: reduce)").matches);
  const mine = assignedPlayerId === playerId;
  const owner = !requiresAcknowledgment || mine;
  const ready = owner && !acknowledgmentPending && !spinning;
  const reels = intro ? suits.slice(0, 3) : Array.isArray(data.reels) ? data.reels.filter(isSuit) : [];
  const amount = Number(data.amount);
  const name = mine ? "You" : `Player ${playerId}`;

  useEffect(() => {
    if (!spinning) return;
    const timer = gameClock.setTimeout(() => setSpinning(false), stops[2] + 90);
    return () => gameClock.clearTimeout(timer);
  }, [spinning]);

  useEffect(() => {
    function keydown(event: KeyboardEvent) {
      if (document.body.dataset.gameplayHotkeysSuppressed === "true") return;
      const confirm = event.key === "Enter" || event.key === " ";
      if (!confirm && !/^(Escape|Arrow\w+|[wasd])$/i.test(event.key)) return;
      event.preventDefault();
      event.stopPropagation();
      if (confirm && !event.repeat && ready) onContinue();
    }
    window.addEventListener("keydown", keydown, true);
    return () => window.removeEventListener("keydown", keydown, true);
  }, [ready, onContinue]);

  return <div className="ta-overlay" role="dialog" aria-modal="true" aria-labelledby="ta-title">
    <div className="ta-stage" data-stage={intro ? "intro" : spinning ? "spin" : "result"}>
      <section className="ta-machine" style={{ "--ta-player": team[playerId % team.length] } as CSSProperties}>
        <h2 id="ta-title">Suit Reels</h2>
        <div className="ta-ribbon"><i aria-hidden="true"/>Arcade · {name} · Level {String(data.level)}</div>
        <div className="ta-reels" role="img" aria-label={intro ? "Three suit reels" : spinning ? "Reels spinning" : reels.join(", ").toLowerCase()}>
          {reels.map((face, i) => <Reel key={i} index={i} face={face} spinning={spinning}/>)}
        </div>
        <aside className="ta-prizes" aria-label="Payouts">
          <Prize three value={data.triple_prize}/>
          <Prize value={data.pair_prize}/>
        </aside>
      </section>
      <div className="ta-display">
        <div role="status" aria-atomic="true">
          {intro ? <span>Match the suits to win a prize</span> : spinning ? <strong>Good luck!</strong> :
            amount > 0 ? <><span>{name} {mine ? "win" : "wins"}</span><strong className="ta-gain">+{formatGold(amount)}</strong></>
            : <strong>No prize this time</strong>}
        </div>
        {owner ? <button type="button" autoFocus disabled={!ready} onClick={onContinue}>
          {acknowledgmentPending ? "Continuing…" : intro ? "Spin the reels" : "Continue"}
        </button> : <span className="ta-wait">Waiting for Player {playerId}…</span>}
      </div>
    </div>
  </div>;
}

export default function Arcade(props: ArcadeProps) {
  return <Cabinet key={props.presentation.requestId} {...props}/>;
}
