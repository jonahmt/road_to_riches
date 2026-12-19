import { selectedWorld } from "../atlas/catalog.ts";
import { theme } from "../atlas/scores.ts";

const phrases = {
  enter: [293.66, 440, 587.33],
  buy: [659.25, 880],
  suit: [880, 1174.66, 1318.51],
  stock: [493.88, 659.25],
  pay: [440, 329.63, 246.94],
  promotion: [392, 493.88, 587.33, 783.99],
  victory: [293.66, 440, 587.33, 739.99, 880, 1174.66],
};
type Cue = keyof typeof phrases | "click" | "dice" | "step" | "card";

// Bake each short cue once. The quiet upper partial fades before the string.
function synthesize(ctx: AudioContext, cue: Cue) {
  const rate = ctx.sampleRate;
  const notes = cue === "dice" || cue === "click" || cue === "step" || cue === "card"
    ? null : phrases[cue];
  const spacing = cue === "victory" ? 0.135 : 0.085;
  const seconds = notes ? (notes.length - 1) * spacing + 0.56 : cue === "dice" ? 0.52 : 0.14;
  const sound = ctx.createBuffer(1, Math.ceil(seconds * rate), rate);
  const samples = sound.getChannelData(0);
  function strike(at: number, hz: number, level: number, decay: number, noise = 0) {
    const start = Math.round(at * rate);
    const end = Math.min(samples.length, start + Math.ceil(7 * decay * rate));
    for (let i = start; i < end; i++) {
      const t = (i - start) / rate;
      const phase = t * hz * 2 * Math.PI;
      const fade = Math.exp(-t / decay);
      const tone = Math.sin(phase) + 0.32 * fade * Math.sin(phase * 2.012);
      const grit = noise ? noise * (Math.random() - 0.5) * fade : 0;
      samples[i] += level * Math.min(1, t * 500) * fade * (tone + grit);
    }
  }
  if (notes) {
    notes.forEach((hz, i) => strike(i * spacing, hz, 0.095, 0.08));
  } else if (cue === "dice") {
    [0, 0.047, 0.103, 0.19, 0.301, 0.397].forEach((t, i) =>
      strike(t, 490 + (i * 197) % 340, 0.105 - i * 0.011, 0.016, 1.8));
  } else if (cue === "step") {
    strike(0, 153, 0.096, 0.02, 0.86);
    strike(0.043, 243, 0.044, 0.013, 0.9);
  } else if (cue === "card") {
    strike(0, 460, 0.032, 0.02, 3);
    strike(0.045, 910, 0.047, 0.013, 1.4);
  } else {
    strike(0, 732, 0.052, 0.013, 0.35);
  }
  return sound;
}

const MUSIC_LEVEL = .24;
const SWITCH_SECONDS = .03;
const STOCK_START = 14336 / 32000;
const STOCK_END = 291092 / 32000;

type Track = { source: AudioBufferSourceNode; gain: GainNode };
type MatchMusic = {
  controller: AbortController;
  musicBus: GainNode;
  promotion?: AudioBuffer;
  fanfare?: Track;
  loading: boolean;
  open: boolean;
  board?: Track;
  exchange?: Track;
  stockClip?: Promise<AudioBuffer | undefined>;
};

async function loadTrack(ctx: AudioContext, url: string, signal: AbortSignal) {
  try {
    const response = await fetch(url, { signal });
    if (!response.ok || signal.aborted) return;
    const bytes = await response.arrayBuffer();
    if (!signal.aborted) return await ctx.decodeAudioData(bytes);
  } catch {
    // Optional audio may be missing or unsupported. Keep the current mix.
  }
}

function startLoop(ctx: AudioContext, output: GainNode, buffer: AudioBuffer,
  start: number, end: number, level: number, paused = false): Track | undefined {
  try {
    const source = ctx.createBufferSource();
    source.buffer = buffer;
    source.loop = true;
    source.loopStart = start;
    source.loopEnd = end;
    if (paused) source.playbackRate.value = 0;
    const gain = ctx.createGain();
    gain.gain.value = level;
    source.connect(gain);
    gain.connect(output);
    source.start(0);
    return { source, gain };
  } catch {
    // A failed source must not silence the existing track.
    return undefined;
  }
}

function fade(track: Track, level: number, now: number, seconds = SWITCH_SECONDS) {
  const gain = track.gain.gain;
  const current = gain.value;
  gain.cancelScheduledValues(now);
  gain.setValueAtTime(current, now);
  gain.linearRampToValueAtTime(level, now + seconds);
}

function endTrack(track: Track | undefined, now: number, seconds: number) {
  if (!track) return;
  const { source, gain } = track;
  const disconnect = () => { source.disconnect(); gain.disconnect(); };
  if (seconds > 0) {
    fade(track, 0, now, seconds);
    source.onended = disconnect;
    source.stop(now + seconds);
  } else {
    source.stop();
    disconnect();
  }
}

export class CourtSound {
  private ctx?: AudioContext;
  private output?: GainNode;
  private enabled = false;
  private match?: MatchMusic;
  private clips = new Map<Cue, AudioBuffer>();

  enable(value: boolean): void {
    this.enabled = value;
    if (typeof AudioContext === "undefined") return;
    try {
      const ctx = this.ctx ??= new AudioContext();
      if (!this.output) {
        this.output = ctx.createGain();
        this.output.gain.value = value ? 1 : 0;
        this.output.connect(ctx.destination);
      } else {
        // Muting changes the mix without pausing the match's musical clock.
        this.output.gain.setTargetAtTime(value ? 1 : 0, ctx.currentTime, .006);
      }
      if (ctx.state !== "running") {
        void ctx.resume().catch(() => {
          if (this.ctx === ctx) this.dispose();
        });
      }
    } catch {
      // Audio can be unavailable even on browsers exposing the API.
      this.dispose();
    }
  }

  async startMusic(): Promise<void> {
    const ctx = this.ctx;
    const output = this.output;
    if (!ctx || !output) return;
    if (!this.match) {
      // Duck both scores together when the broker opens during a promotion.
      const musicBus = ctx.createGain();
      musicBus.connect(output);
      const controller = new AbortController();
      const next: MatchMusic = { controller, musicBus, loading: false, open: false };
      this.match = next;
      void loadTrack(ctx, "/trodain/promotion.wav", controller.signal).then(clip => {
        if (this.match === next && clip?.numberOfChannels === 2) next.promotion = clip;
      });
    }
    const match = this.match;
    if (match.board || match.loading) return;
    match.loading = true;
    const world = selectedWorld();
    let score = world ? await theme(world[0]) : undefined;
    const signal = match.controller.signal;
    if (signal.aborted) return;
    let buffer = score ? await loadTrack(ctx, "/atlas/music/" + score.file, signal) : undefined;
    if (score && buffer && (buffer.numberOfChannels !== 2 || buffer.duration < score.loopEnd)) buffer = undefined;
    if (!buffer && !signal.aborted) {
      score = undefined;
      buffer = await loadTrack(ctx, "/trodain/pennants.flac", signal);
    }
    match.loading = false;
    if (this.match !== match || !buffer) return;
    // The stock file can finish decoding first. Save the opening until exit.
    const paused = !!match.exchange;
    match.board = startLoop(ctx, match.musicBus, buffer, score?.loopStart ?? 14.4, score?.loopEnd ?? 115.2, paused ? 0 : MUSIC_LEVEL, paused);
  }

  async setExchangeOpen(open: boolean): Promise<void> {
    // The local recording is not packaged with the production client.
    if (import.meta.env?.PROD) return;
    const { ctx, output, match } = this;
    if (!ctx || !output || !match) return;
    match.open = open;
    if (open) {
      // Keep a single in-flight or decoded clip per match. A close while it
      // loads still warms the cache but must never cause a delayed switch.
      match.stockClip ??= loadTrack(ctx, "/.runtime/stock.wav", match.controller.signal);
      const clip = await match.stockClip;
      if (this.match !== match || !match.open || match.exchange || !clip ||
          clip.numberOfChannels !== 2 || clip.duration < STOCK_END) return;
      match.exchange = startLoop(ctx, match.musicBus, clip, STOCK_START, STOCK_END, 0);
      if (!match.exchange) return;
      fade(match.exchange, MUSIC_LEVEL, ctx.currentTime);
    } else {
      if (!match.exchange) return;
      endTrack(match.exchange, ctx.currentTime, SWITCH_SECONDS);
      match.exchange = undefined;
    }
    if (match.board) {
      // Freeze Pennants after fading out. Cancel a pending freeze on quick
      // exits and resume the same source before fading it back in.
      const now = ctx.currentTime;
      const rate = match.board.source.playbackRate;
      rate.cancelScheduledValues(now);
      rate.setValueAtTime(open ? 0 : 1, now + (open ? SWITCH_SECONDS : 0));
      fade(match.board, open ? 0 : MUSIC_LEVEL, now);
    }
  }

  stopMusic(fadeSeconds = 0): void {
    const match = this.match;
    if (!match) return;
    this.match = undefined;
    match.controller.abort();
    const now = this.ctx?.currentTime ?? 0;
    endTrack(match.fanfare, now, fadeSeconds);
    endTrack(match.exchange, now, fadeSeconds);
    endTrack(match.board, now, fadeSeconds);
  }

  play(name: Cue): void {
    const ctx = this.ctx;
    if (!ctx || !this.output || !this.enabled) return;
    try {
      const source = ctx.createBufferSource();
      const match = this.match;
      if (name === "promotion" && match?.promotion) {
        const now = ctx.currentTime;
        endTrack(match.fanfare, now, .03);
        const gain = ctx.createGain();
        gain.gain.value = .36;
        gain.connect(this.output);
        source.buffer = match.promotion;
        source.connect(gain);
        source.onended = () => {
          if (match.fanfare?.source === source) match.fanfare = undefined;
          source.disconnect();
          gain.disconnect();
        };
        source.start();
        match.fanfare = { source, gain };
        const level = match.musicBus.gain;
        level.cancelScheduledValues(now);
        level.setValueAtTime(level.value, now);
        level.linearRampToValueAtTime(.15, now + .065);
        level.setValueAtTime(.15, now + 2.1);
        level.linearRampToValueAtTime(1, now + match.promotion.duration);
        return;
      }
      const clip = this.clips.get(name) ?? synthesize(ctx, name);
      this.clips.set(name, clip);
      source.buffer = clip;
      source.connect(this.output);
      source.onended = () => source.disconnect();
      source.start();
    } catch {
      // An interrupted audio device must never block a game action.
    }
  }

  dispose(): void {
    this.stopMusic();
    const ctx = this.ctx;
    this.ctx = undefined;
    this.output?.disconnect();
    this.output = undefined;
    this.clips.clear();
    if (ctx && ctx.state !== "closed") void ctx.close().catch(() => {});
  }
}
