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
  private clips = new Map<Cue, AudioBuffer>();

  enable(value: boolean): void {
    if (!value) return this.dispose();
    if (typeof AudioContext === "undefined") return;
    try {
      const ctx = this.ctx ??= new AudioContext();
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

  play(name: Cue): void {
    const ctx = this.ctx;
    if (!ctx) return;
    const source = ctx.createBufferSource();
    const clip = this.clips.get(name) ?? synthesize(ctx, name);
    this.clips.set(name, clip);
    source.buffer = clip;
    source.connect(ctx.destination);
    source.onended = () => source.disconnect();
    source.start();
  }

  dispose(): void {
    const ctx = this.ctx;
    this.ctx = undefined;
    this.clips.clear();
    if (ctx && ctx.state !== "closed") void ctx.close().catch(() => {});
  }
}
