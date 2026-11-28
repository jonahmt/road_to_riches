const manifests = import.meta.glob<{ cues: Record<string, { file: string; volume: number; loopStart?: number | null }> }>(
  "../../../../.runtime/fortune-street-audio/manifest.json", { eager: true, import: "default" },
);
const waves = import.meta.glob<string>("../../../../.runtime/fortune-street-audio/*.wav",
  { eager: true, query: "?no-inline&url", import: "default" },
);

export const audio = new Map<string, { url: string; volume: number; loopStart?: number | null }>();
const manifest = Object.values(manifests)[0];
const byFilename = new Map(Object.entries(waves).map(([path, value]) => [path.split("/").pop(), value]));
for (const [role, cue] of Object.entries(manifest?.cues ?? {})) {
  const url = byFilename.get(cue.file);
  if (url) audio.set(role, { url, volume: cue.volume, loopStart: cue.loopStart });
}
