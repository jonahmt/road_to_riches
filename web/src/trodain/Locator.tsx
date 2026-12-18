import { DISTRICT_BORDER_COLORS, SUIT_COLORS, UNOWNED_MINIMAP_SHOP_COLOR } from "../boardColors";
import type { GameState, SquareInfo } from "../protocol";

export const team = ["#377bdc", "#de4044", "#f9b625", "#26aa67"];

export const suitMarks = {
  SPADE: "M10 1C8 4 1 7 1 12C1 16 6 18 9 14Q9 17 6 19H14Q11 17 11 14C14 18 19 16 19 12C19 7 12 4 10 1Z",
  HEART: "M10 19C7 15 1 12 1 7C1 2 7 0 10 5C13 0 19 2 19 7C19 12 13 15 10 19Z",
  DIAMOND: "M10 0L18 10L10 20L2 10Z",
  CLUB: "M7 9C3 4 7 1 10 1S17 4 13 9C19 6 22 15 16 16Q13 17 11 14Q11 17 14 19H6Q9 17 9 14Q7 17 4 16C-2 15 1 6 7 9Z",
};

interface LocatorProps {
  state: GameState;
  overview: boolean;
  onOverview: () => void;
  colors?: readonly string[];
}

// A four-unit tile occupies eleven units in the inset map.
const project = (n: number) => 16 + 2.75 * n;

function Mark({ square }: { square: SquareInfo }) {
  if (square.suit) return <path d={suitMarks[square.suit as keyof typeof suitMarks]}
    fill={SUIT_COLORS[square.suit]} transform="translate(-4.8 -4.8) scale(.48)" />;
  switch (square.type) {
    case "BANK":
      return <path fill="#ffdc78" d="M0-4.5L4.5-2V-1H-4.5V-2ZM-3.5 0H-2V3H-3.5ZM-.8 0H.8V3H-.8ZM2 0H3.5V3H2ZM-4.4 3H4.4V4.4H-4.4Z" />;
    case "BOON":
      return <path fill="#ffd95c" d="M0-4.8L1.1-1.5H4.6L1.75.57L2.82 3.88L0 1.83L-2.82 3.88L-1.75.57L-4.6-1.5H-1.1Z" />;
    case "TAKE_A_BREAK":
      return <path fill="#ffe5a0" d="M-2.2-4A4.5 4.5 0 1 0 4 2.2Q-2.7 2.7-2.2-4Z"/>;
    case "VENTURE":
      return <path fill="none" stroke="#ff8dbd" strokeWidth="1.9" strokeLinecap="round"
        d="M-2.7-1.8C-2.7-4.8 2.6-4.9 2.6-2.1C2.6 0 0-.5 0 1M0 3.5V3.6"/>;
    case "ARCADE":
      return <path fill="#ffbe61" fillRule="evenodd" d="M-4 4L-1.2-4H1.2L4 4H2L1.4 2H-1.4L-2 4ZM0-2L-.8.6H.8Z" />;
    default:
      return null;
  }
}

export function LocatorMap({ state, colors = team, district }: Pick<LocatorProps, "state" | "colors"> & { district?: number }) {
  const squares = state.board.squares;
  const players = state.players.filter(p => !p.bankrupt);
  const active = state.players[state.current_player_index];
  const byId = new Map(squares.map(s => [s.id, s]));
  return <svg viewBox="0 0 120 120" aria-hidden="true" style={{ display: "block", width: "100%" }}>
      {squares.map(s => {
        const shop = s.type === "SHOP";
        const owner = s.property_owner;
        const color = owner === null ? UNOWNED_MINIMAP_SHOP_COLOR : colors[owner % colors.length];
        const selected = shop && s.property_district === district;
        return <g opacity={district == null || !shop || selected ? 1 : .42} key={s.id} transform={`translate(${project(s.position[0])} ${project(s.position[1])})`}>
          <rect x="-5" y="-5" width="10" height="10" strokeWidth="1"
            stroke={shop ? DISTRICT_BORDER_COLORS[s.property_district ?? 0] : "#fff5d4"}
            fill={shop ? color : "#090e18"} />
          {selected && <rect x="-5.4" y="-5.4" width="10.8" height="10.8" fill="none" rx=".8"
            stroke="#ffe178" strokeWidth="1.6"/>}
          {shop
            ? <path d="M-4 4V-4H4" stroke="#ffefca88" fill="none"/>
            : <Mark square={s}/>}
        </g>;
      })}
      {players.map(p => {
        const square = byId.get(p.position);
        if (!square) return null;
        const stack = players.filter(other => other.position === p.position);
        const i = stack.indexOf(p);
        const here = p === active;
        const dx = stack.length === 1 ? 0 : i % 2 ? 4 : -4;
        const dy = stack.length < 3 ? 0 : i < 2 ? -4 : 4;
        const r = stack.length === 1 ? 5.3 : 3.4;
        return <g key={p.player_id} transform={`translate(${project(square.position[0]) + dx} ${project(square.position[1]) + dy})`}>
          {here && <circle r={r + 1.6} stroke="#101321" strokeWidth="1" fill="#ffe187"/>}
          <circle r={r} stroke={here ? "#fffcee" : "#12182a"} strokeWidth="1.25"
            fill={colors[p.player_id % colors.length]}/>
          <circle cx="-1.1" cy="-1.3" r={r * .32} fill="#ffffff88" />
        </g>;
      })}
    </svg>
}

export function Locator({ state, colors = team, overview, onOverview }: LocatorProps) {
  return <button type="button" className="th-map" onClick={onOverview}
    aria-label={overview ? "Return to courtyard" : "View board"} aria-pressed={overview}
    style={{
      position: "absolute", bottom: "var(--locator-bottom)",
      left: "max(var(--margin), 14.6vw - var(--locator) / 2)",
      width: "var(--locator)", aspectRatio: "1", pointerEvents: "auto",
      padding: 0, border: 0, borderRadius: "9%", background: "#081223a6",
      boxShadow: "inset 0 0 0 1px #ffdc8566, 0 2px 5px #080c1699",
    }}>
    <LocatorMap state={state} colors={colors}/>
    <span aria-hidden="true" style={{
      position: "absolute", top: "calc(100% + 3px)", left: 0, width: "max-content",
      minWidth: "100%", display: "flex", gap: ".4em", alignItems: "center",
      color: "#fff5d4", fontSize: "clamp(10px, calc(var(--locator) * .105), 17px)",
      lineHeight: 1.35, fontWeight: 650, background: "#081223dd", borderRadius: "1em",
      padding: ".09em .77em .09em .38em", border: "1px solid #ffe7ac99",
    }}>
      <svg width="1.1em" height="1.1em" viewBox="0 0 18 18" fill="none" stroke="currentColor" strokeWidth="1.5">
        <path d="M2 4L7 2L11 4L16 2V14L11 16L7 14L2 16ZM7 2V14M11 4V16" />
      </svg>
      {overview ? "Return" : "View board"}
    </span>
  </button>;
}
