import type { SquareInfo } from "../protocol";

type Square = Pick<SquareInfo, "id" | "position">;

// Start at the player's square, or the closest eligible spot when it isn't for sale.
export function initialSquare(squares: Square[], origin: Square | undefined): number | null {
  if (!origin) return squares[0]?.id ?? null;
  const [x, y] = origin.position;
  const distance = (s: Square) => Math.hypot(s.position[0] - x, s.position[1] - y);
  return squares.reduce<Square | undefined>((best, s) =>
    !best || distance(s) < distance(best) ? s : best, undefined)?.id ?? null;
}

type Direction = "w" | "a" | "s" | "d";

// A/D step along a row. W/S enter the next available row at the nearest
// column. This guarantees a route to every property even across gaps in a district.
export function nextSquare(squares: Square[], from: number, direction: Direction): number {
  const origin = squares.find(s => s.id === from);
  if (!origin) return squares[0]?.id ?? from;
  const [x, y] = origin.position;
  const horizontal = direction === "a" || direction === "d";
  const sign = direction === "a" || direction === "w" ? -1 : 1;
  const candidates = squares.filter(s => sign * (horizontal ? s.position[0] - x : s.position[1] - y) > 0);
  candidates.sort((a, b) =>
    Math.abs(a.position[1] - y) - Math.abs(b.position[1] - y) ||
    Math.abs(a.position[0] - x) - Math.abs(b.position[0] - x) ||
    a.id - b.id);
  return candidates[0]?.id ?? from;
}

interface SquareKeys {
  squares: Square[];
  selected: number;
  select: (id: number) => void;
  confirm: (id: number) => void;
  menu: () => void;
}

export function bindSquareKeys({ squares, selected, select, confirm, menu }: SquareKeys, target = window) {
  function keydown(event: KeyboardEvent) {
    if (event.defaultPrevented || event.altKey || event.ctrlKey || event.metaKey || event.isComposing) return;
    if (target.document.body.dataset.gameplayHotkeysSuppressed === "true") return;
    if (target.document.querySelector(".court-growth, .court-loader, .tr-results[open]")) return;
    const key = event.key.toLowerCase();
    if (key !== "escape" && key !== " " && key !== "w" && key !== "a" && key !== "s" && key !== "d") return;
    event.preventDefault();
    event.stopImmediatePropagation();
    if (event.repeat) return;
    if (key === "escape") menu();
    else if (key === " ") {
      if (squares.some(s => s.id === selected)) confirm(selected);
    } else {
      const next = nextSquare(squares, selected, key);
      if (next === selected) return;
      selected = next;
      select(next);
    }
  }
  target.addEventListener("keydown", keydown, { capture: true });
  return () => target.removeEventListener("keydown", keydown, { capture: true });
}
