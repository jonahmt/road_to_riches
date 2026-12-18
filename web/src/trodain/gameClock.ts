export type GameSpeed = 1 | 1.5 | 2;

type Wait = {
  deadline: number;
  fire: () => void;
  handle: ReturnType<typeof globalThis.setTimeout>;
};

let speed: GameSpeed = 1;
let wallAnchor = 0;
let gameAnchor = 0;
let nextId = 1;
const waits = new Map<number, Wait>();
const listeners = new Set<() => void>();

function now(wallTime = performance.now()): number {
  return gameAnchor + (wallTime - wallAnchor) * speed;
}

function setSpeed(value: GameSpeed): void {
  if (value === speed) return;
  const wallTime = performance.now();
  // Anchor both timelines before changing the slope so animation phases never jump.
  gameAnchor = now(wallTime);
  wallAnchor = wallTime;
  speed = value;
  for (const wait of waits.values()) {
    globalThis.clearTimeout(wait.handle);
    const remaining = Math.max(0, wait.deadline - gameAnchor);
    wait.handle = globalThis.setTimeout(wait.fire, Math.ceil(remaining / speed));
  }
  for (const listener of listeners) listener();
}

export const gameClock = {
  get speed(): GameSpeed { return speed; },
  setSpeed,
  now,

  // Callers retain a stable ID even when the native timer is replaced.
  setTimeout(fn: () => void, ms: number): number {
    const id = nextId++;
    const delay = Math.max(0, ms);
    const fire = () => {
      if (waits.delete(id)) fn();
    };
    waits.set(id, {
      deadline: now() + delay,
      fire,
      handle: globalThis.setTimeout(fire, Math.ceil(delay / speed)),
    });
    return id;
  },

  clearTimeout(id?: number): void {
    if (id === undefined) return;
    const wait = waits.get(id);
    if (!wait) return;
    globalThis.clearTimeout(wait.handle);
    waits.delete(id);
  },

  subscribe(listener: () => void): () => void {
    listeners.add(listener);
    return () => { listeners.delete(listener); };
  },
};
