import type { AssetPackMeta } from "../assetPackContract";
import manifest from "../project-pack/manifest.json";

const files = import.meta.glob<string>("../project-pack/**/*.{png,jpg,jpeg,webp,svg,glb,json}", { eager: true, query: "?url", import: "default" });
const textFiles = import.meta.glob<string>("../project-pack/**/*.{json,txt}", { eager: true, query: "?raw", import: "default" });
const urls = new Map(Object.entries(files).map(([path, url]) => [path.replace(/^.*\/project-pack\//, ""), url]));
const rawText = new Map(Object.entries(textFiles).map(([path, contents]) => [path.replace(/^.*\/project-pack\//, ""), contents]));
const config = manifest as { assets?: Record<string,string>; texts?: Record<string,string>; textFiles?: Record<string,string> };
export const packMeta: AssetPackMeta = { id: "project", referenceFallback: false };
export function asset(role: string): string | undefined { const path=config.assets?.[role]; return path ? urls.get(path) : undefined; }
export function text(role: string): string | undefined {
  const path = config.textFiles?.[role];
  return config.texts?.[role] ?? (path ? rawText.get(path) : undefined);
}
