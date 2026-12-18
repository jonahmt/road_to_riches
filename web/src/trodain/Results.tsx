import { courtName } from "../atlas/catalog.ts";
import { type CSSProperties, useEffect, useRef } from "react";

import { formatGold, netWorth, stockValue } from "../format";
import type { GameState } from "../protocol";
import { ownerColors } from "./models";
import { Portrait } from "./Portrait";
import "./results.css";

interface ResultsProps {
  state: GameState;
  winner: number | null;
  onBack: () => void;
}

function Crown() {
  return (
    <svg className="tr-crown" viewBox="0 0 228 74" aria-hidden="true" stroke="#101c31" strokeWidth="2.5" strokeLinejoin="round">
      {[1, -1].map((sign) => (
        <g key={sign} transform={sign === 1 ? undefined : "translate(228) scale(-1 1)"} fill="#d8ad63">
          <path d="M15 25Q42 60 89 60" fill="none" stroke="#d8ad63" />
          <path d="M36 43Q18 41 8 20Q28 23 36 43ZM49 50Q35 44 36 22Q52 32 49 50ZM66 56Q52 51 55 34Q68 39 66 56Z" />
          <path d="M49 51Q30 43 15 52Q32 61 49 51ZM70 57Q49 53 37 65Q57 70 70 57Z" />
        </g>
      ))}
      <path fill="#ffdc83" d="M84 52 72 15 97 31 114 6 131 31 156 15 144 52Z" />
      <path stroke="none" fill="#d59539" d="M114 9 115 49 144 49 154 19 131 34Z" />
      <path fill="var(--champion)" d="M114 22 123 34 114 45 105 34Z" />
      <path fill="#ffe9a5" d="M82 51Q114 43 146 51L144 62Q114 55 84 62Z" />
      <path stroke="none" fill="#fff6d2" d="M138 37 141 47 151 50 141 53 138 63 135 53 125 50 135 47Z" />
    </svg>
  );
}

export function Results({ state, winner, onBack }: ResultsProps) {
  const dialog = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    const view = dialog.current!;
    view.showModal();
    return () => view.close();
  }, []);

  // A player can win at the bank while another player's net worth is higher.
  const standings = state.players
    .map((player) => {
      const worth = netWorth(state, player);
      const stocks = stockValue(state, player);
      return { player, worth, stocks, shops: worth - player.ready_cash - stocks };
    })
    .sort((a, b) => b.worth - a.worth);
  const color = (id: number) => ownerColors[id % ownerColors.length];
  const rows = [
    ["Net worth", standings.map(s => s.worth)],
    ["Cash", standings.map(s => s.player.ready_cash)],
    ["Stocks", standings.map(s => s.stocks)],
    ["Shops", standings.map(s => s.shops)],
    ["Level", standings.map(s => s.player.level)],
  ] as const;

  return (
    <dialog
      ref={dialog}
      className="tr-results"
      style={{ "--champion": winner === null ? "#c19253" : color(winner) } as CSSProperties}
      aria-labelledby="tr-result-title"
      onCancel={(event) => {
        event.preventDefault();
        onBack();
      }}
    >
      <header className="tr-winner">
        <Crown />
        <p>{courtName}</p>
        <h2 id="tr-result-title">{winner === null ? "Match complete" : winner === 0 ? "You win!" : `Player ${winner} wins!`}</h2>
      </header>
      <div className="tr-target">Target <b>{formatGold(state.board.target_networth)}</b></div>
      <table aria-label="Final standings by net worth">
        <colgroup>
          <col className="tr-labels"/>
          {standings.map(({player}) => <col key={player.player_id}
            style={{ "--banner": color(player.player_id) } as CSSProperties}/>)}
        </colgroup>
        <thead>
          <tr>
            <th scope="col">Rank</th>
            {standings.map(({ player, worth }) => {
              const id = player.player_id;
              const rank = standings.findIndex((entry) => entry.worth === worth) + 1;
              return <th key={id} scope="col" className={winner === id ? "tr-champion" : undefined}
                aria-label={`${id === 0 ? "You" : "Player " + id}, rank ${rank}`}
                style={{ "--banner": color(id) } as CSSProperties}>
                <Portrait index={id}/><b>{rank}</b>
              </th>;
            })}
          </tr>
        </thead>
        <tbody>
          {rows.map(([label, values], index) => <tr key={label} style={{ "--order": index } as CSSProperties}>
            <th scope="row">{label}</th>
            {values.map((value, i) => <td key={standings[i].player.player_id}>{formatGold(value)}</td>)}
          </tr>)}
          <tr style={{ "--order": rows.length } as CSSProperties}>
            <th scope="row">Player</th>
            {standings.map(({player}) => <td key={player.player_id}>
              {player.player_id === 0 ? "You" : `Player ${player.player_id}`}{player.bankrupt && <small>Out</small>}
            </td>)}
          </tr>
        </tbody>
      </table>
      <button type="button" onClick={onBack}>Back to courtyard</button>
    </dialog>
  );
}
