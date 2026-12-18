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

export class CourtSound {
  private ctx?: AudioContext;
  private output?: GainNode;
  private enabled = false;
  private loading?: AbortController;
  private music?: AudioBufferSourceNode;
  private musicGain?: GainNode;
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
    if (!ctx || !output || this.loading || this.music) return;
    const request = this.loading = new AbortController();
    try {
      const response = await fetch("/trodain/pennants.flac", { signal: request.signal });
      if (!response.ok || request.signal.aborted) return;
      const bytes = await response.arrayBuffer();
      if (request.signal.aborted) return;
      const buffer = await ctx.decodeAudioData(bytes);
      // Decoding cannot be cancelled. An earlier match may finish loading
      // after the player has returned to the courtyard or started a rematch.
      if (request.signal.aborted) return;
      const gain = this.musicGain = ctx.createGain();
      gain.gain.value = .24;
      gain.connect(output);
      const source = this.music = ctx.createBufferSource();
      source.buffer = buffer;
      // Play the opening and pickup once, then repeat the 56-bar phrase.
      source.loop = true;
      source.loopStart = 14.4;
      source.loopEnd = 115.2;
      source.connect(gain);
      source.start(0);
    } catch {
      // A cancelled request or unavailable FLAC decoder leaves cues intact.
      if (!request.signal.aborted) this.stopMusic();
    } finally {
      if (this.loading === request) this.loading = undefined;
    }
  }

  stopMusic(fadeSeconds = 0): void {
    this.loading?.abort();
    this.loading = undefined;
    const source = this.music;
    const gain = this.musicGain;
    this.music = undefined;
    this.musicGain = undefined;
    const disconnect = () => {
      source?.disconnect();
      gain?.disconnect();
    };
    if (source && gain && this.ctx && fadeSeconds > 0) {
      // Ease into the victory cue without cutting off a held note mid-wave.
      const now = this.ctx.currentTime;
      gain.gain.setValueAtTime(gain.gain.value, now);
      gain.gain.linearRampToValueAtTime(0, now + fadeSeconds);
      source.onended = disconnect;
      source.stop(now + fadeSeconds);
    } else {
      try { source?.stop(); } catch { /* Playback never started. */ }
      disconnect();
    }
  }

  play(name: Cue): void {
    const ctx = this.ctx;
    if (!ctx || !this.output || !this.enabled) return;
    try {
      const source = ctx.createBufferSource();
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
