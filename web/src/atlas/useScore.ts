import { useEffect, useState } from "react";
import type { Realm } from "./catalog.ts";
import { theme, type Score } from "./scores.ts";

type Status = { enabled: boolean; busy: boolean; title: string };
const idle: Status = { enabled: false, busy: false, title: "" };

// The player owns one source and one in-flight selection. Pausing a loaded
// source retains its position. Browsing while paused only reads score titles.
export class GalleryPlayer {
  private publish: (status: Status) => void;
  private realm?: Realm;
  private title = "";
  private enabled = false;
  private context?: AudioContext;
  private transition?: Promise<void>;
  private pending?: AbortController;
  private decoding?: Promise<void>;
  private track?: { source: AudioBufferSourceNode; gain: GainNode };

  constructor(publish: (status: Status) => void) {
    this.publish = publish;
  }

  private status() {
    this.publish({ title: this.title, enabled: this.enabled, busy: this.enabled && !this.track });
  }

  private stop() {
    this.pending?.abort();
    if (!this.track) return;
    const { source, gain } = this.track;
    source.stop();
    source.disconnect();
    gain.disconnect();
    this.track = undefined;
  }

  private close() {
    this.stop();
    this.enabled = false;
    this.transition = undefined;
    void this.context?.close().catch(() => {});
    this.context = undefined;
  }

  dispose() {
    this.close();
    this.realm = undefined;
    this.title = "";
  }

  private fail() {
    this.close();
    this.title = "Audio unavailable";
    this.status();
  }

  async select(realm: Realm) {
    this.stop();
    this.realm = realm;
    this.title = "";
    await this.refresh(realm);
  }

  async toggle() {
    if (!this.realm) return;
    try {
      // Both creation and resume have to happen during the user gesture.
      const ctx = this.context ??= new AudioContext();
      this.enabled = !this.enabled;
      this.transition = this.enabled ? ctx.resume() : ctx.suspend();
    } catch {
      this.fail();
      return;
    }
    await this.refresh(this.realm);
  }

  private async refresh(realm: Realm) {
    this.pending?.abort();
    this.pending = new AbortController();
    const { signal } = this.pending;
    this.status();
    try {
      const [score] = await Promise.all([theme(realm), this.transition]);
      if (signal.aborted) return;
      if (!score) throw new Error("Missing theme");
      this.title = score.title;
      this.status();
      const ctx = this.context;
      if (!this.enabled || !ctx || this.track) return;

      // decodeAudioData cannot be aborted. Wait before fetching the next
      // large file and discard any selections superseded during that wait.
      await this.decoding;
      if (signal.aborted) return;
      const response = await fetch("/atlas/music/" + score.file, { signal });
      if (signal.aborted) return;
      if (!response.ok) throw new Error("Missing soundtrack");
      const bytes = await response.arrayBuffer();
      if (signal.aborted) return;
      const job = ctx.decodeAudioData(bytes);
      this.decoding = job.then(() => {}, () => {});
      const buffer = await job;
      if (signal.aborted) return;
      if (buffer.numberOfChannels !== 2 || buffer.duration < score.loopEnd) {
        throw new Error("Incomplete soundtrack");
      }
      this.start(ctx, buffer, score);
      this.status();
    } catch {
      if (!signal.aborted) this.fail();
    }
  }

  private start(ctx: AudioContext, buffer: AudioBuffer, score: Score) {
    const source = ctx.createBufferSource();
    source.buffer = buffer;
    source.loop = true;
    source.loopStart = score.loopStart;
    source.loopEnd = score.loopEnd;
    const gain = ctx.createGain();
    gain.gain.value = 0;
    gain.gain.linearRampToValueAtTime(.68, ctx.currentTime + .18);
    source.connect(gain);
    gain.connect(ctx.destination);
    source.start();
    this.track = { source, gain };
  }
}

export function useScore(realm: Realm) {
  const [status, setStatus] = useState(idle);
  const [player] = useState(() => new GalleryPlayer(setStatus));
  useEffect(() => () => player.dispose(), [player]);
  useEffect(() => { void player.select(realm); }, [player, realm]);
  return { ...status, toggle: () => void player.toggle() };
}
