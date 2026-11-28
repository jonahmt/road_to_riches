import { audio } from "@game-audio-pack";

export type GameSound =
  | "menu-confirm" | "menu-cancel" | "menu-cursor"
  | "dice-shake" | "dice-throw" | "dice-roll" | "piece-step" | "suit-collect"
  | "rent-pay" | "shop-buy" | "shop-sell" | "shop-invest" | "stock-price-up" | "stock-price-down"
  | "shop-price-up"
  | "venture-window" | "venture-cursor" | "venture-reveal";

let context: AudioContext | undefined;
let master: GainNode | undefined;
const buffers = new Map<string, Promise<AudioBuffer | undefined>>();

export function prepareGameAudio() {
  if (!audio.size || typeof AudioContext !== "function") return;
  const unlock = (event: Event) => {
    if (!event.isTrusted) return;
    if (!context) {
      try {
        context = new AudioContext();
      } catch {
        return;
      }
      master = context.createGain();
      master.gain.value = 0.65;
      master.connect(context.destination);
      const decoder = context;
      for (const [role, { url }] of audio) {
        buffers.set(role, fetch(url).then(response => {
          if (!response.ok) throw new Error("Game sound download failed");
          return response.arrayBuffer();
        }).then(bytes => decoder.decodeAudioData(bytes)).catch(() => undefined));
      }
    }
    if (context.state !== "running") void context.resume().catch(() => undefined);
  };
  window.addEventListener("pointerdown", unlock, { capture: true, passive: true });
  window.addEventListener("keydown", unlock, true);
  window.addEventListener("keyup", unlock, true);
  return () => {
    window.removeEventListener("pointerdown", unlock, true);
    window.removeEventListener("keydown", unlock, true);
    window.removeEventListener("keyup", unlock, true);
  };
}

export const gameAudioAvailable = audio.size > 0;

/** One-shot effects retain the archive gain. Cleanup can stop effects tied to a live phase. */
export function playGameSound(role: GameSound): () => void {
  const pending = buffers.get(role);
  const asset = audio.get(role);
  const output = master;
  const player = context;
  if (!pending || !asset || !output || !player || document.hidden) return () => {};

  const requested = performance.now();
  let canceled = false;
  let source: AudioBufferSourceNode | undefined;
  const stop = () => {
    canceled = true;
    source?.stop();
    source = undefined;
  };
  const visibilityChanged = () => {
    if (document.hidden) stop();
  };
  void pending.then(buffer => {
    if (!buffer || canceled || document.hidden || player.state !== "running" || performance.now() - requested > 300) return;
    const node = player.createBufferSource();
    source = node;
    node.buffer = buffer;
    if (role === "dice-shake" && asset.loopStart != null) {
      node.loopStart = asset.loopStart;
      node.loop = true;
      document.addEventListener("visibilitychange", visibilityChanged);
    }
    const gain = player.createGain();
    gain.gain.value = asset.volume;
    node.connect(gain).connect(output);
    node.onended = () => {
      document.removeEventListener("visibilitychange", visibilityChanged);
      node.disconnect();
      gain.disconnect();
      source = undefined;
    };
    node.start();
  });
  return stop;
}
