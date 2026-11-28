import { ClosingBellIcon } from "./ClosingBellIcon";
import { useId } from "react";
import { TRODAIN_PLAYER_COLORS } from "./fortuneStreetBoard";
import type { GameState, SquareInfo } from "./protocol";
import "./fortuneStreetMinimap.css";
import { uiAsset } from "./assets/gameAssetPack";

const atlas = uiAsset("map.minimap");
export const hasFortuneStreetMinimap = !!atlas;

type Cell = [column: number, row: number];
const suits: Record<string, Cell> = { HEART: [0, 0], SPADE: [1, 0], DIAMOND: [2, 0], CLUB: [3, 0] };
const special: Record<string, Cell> = {
  BOON: [4, 0], TAKE_A_BREAK: [0, 1], VENTURE: [3, 1], ARCADE: [2, 1], BANK: [0, 6],
};
const shops: Cell[] = [[2, 2], [1, 2], [3, 3], [3, 2]];

function cell(square: SquareInfo): Cell {
  if (square.type === "SUIT") return suits[square.suit ?? ""] ?? [4, 1];
  if (square.type === "SHOP") return shops[square.property_owner ?? -1] ?? [0, 2];
  return special[square.type] ?? [4, 1];
}

export function FortuneStreetMinimap({ state, viewBox, onViewBoard }: { state: GameState; viewBox: string; onViewBoard?: () => void }) {
  const imageId = useId();
  const active = state.players[state.current_player_index]?.player_id;
  // A shared square displays the current player's marker above its other occupants.
  const players = [...state.players].sort((a, b) => Number(a.player_id === active) - Number(b.player_id === active));
  return <aside className="board-minimap original-minimap" aria-label="Board minimap">
    <svg viewBox={viewBox} preserveAspectRatio="xMidYMid meet" role="img" aria-label="Miniature board and player locations">
      <defs><image id={imageId} href={atlas} width={96} height={132} /></defs>
      {state.board.squares.map(square => {
        if (square.type === "CLOSING_BELL") return <svg key={square.id} x={square.position[0] - 2} y={square.position[1] - 2}
          width={4} height={4} viewBox="0 0 12 12" data-square-id={square.id}>
          <title>Closing Bell</title>
          <rect x=".5" y=".5" width="11" height="11" rx="1" fill="#473c6b" stroke="#d4af70" />
          <g transform="translate(6 5.8) scale(.48)"><ClosingBellIcon /></g>
        </svg>;
        const [c, r] = cell(square);
        return <svg key={square.id} x={square.position[0] - 2} y={square.position[1] - 2}
          width={4} height={4} viewBox={`${c * 12} ${r * 12} 12 12`} data-square-id={square.id}>
          <use href={`#${imageId}`} />
        </svg>;
      })}
      {players.filter(player => !player.bankrupt).map(player => {
        const square = state.board.squares.find(s => s.id === player.position);
        return square && <g key={player.player_id} className={`minimap-player${player.player_id === active ? " is-active" : ""}`}>
          <circle cx={square.position[0]} cy={square.position[1]} r={player.player_id === active ? 1.8 : 1.35}
            fill={TRODAIN_PLAYER_COLORS[player.player_id]} stroke="#fff" strokeWidth={0.32}>
            <title>{`Player ${player.player_id + 1}${player.player_id === active ? ", current player" : ""}`}</title>
          </circle>
          {player.player_id === active && <circle cx={square.position[0]} cy={square.position[1]} r={2.2}
            fill="none" stroke="#fff0a3" strokeWidth={0.3} opacity={0.95} aria-hidden="true" />}
        </g>;
      })}
    </svg>
    {onViewBoard && <button type="button" className="minimap-view-board" onClick={onViewBoard}
      aria-label="View full board"><span aria-hidden="true">−</span> View board</button>}
  </aside>;
}
