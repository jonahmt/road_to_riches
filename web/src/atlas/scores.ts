import type { Realm } from "./catalog.ts";

export type Score = { title: string; file: string; loopStart: number; loopEnd: number };
let loading: Promise<Partial<Record<Realm, Score>>> | undefined;
export async function theme(realm: Realm): Promise<Score | undefined> {
  try {
    loading ??= fetch("/atlas/music/scores.json").then(r => {
      if (!r.ok) throw new Error(String(r.status));
      return r.json();
    });
    const score = (await loading)[realm];
    if (score?.file === realm + ".flac" && score.loopEnd > score.loopStart && score.loopStart > 0) {
      return score;
    }
  } catch {
    loading = undefined;
  }
}
