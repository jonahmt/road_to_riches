/** Optional art decoded from the local English game archive. */
const textureModules = import.meta.glob<string>(
  "../../.runtime/fortune-street-ui-native/textures/*.png",
  { query: "?url", import: "default", eager: true },
);
const portraitModules = import.meta.glob<string>(
  "../../.runtime/fortune-street-ui-native/portraits/*.png",
  { query: "?url", import: "default", eager: true },
);
const textureUrls = Object.fromEntries(
  Object.entries(textureModules).map(([path, url]) => [path.split("/").pop() ?? "", url]),
);
const portraitUrls = Object.fromEntries(
  Object.entries(portraitModules).map(([path, url]) => [path.split("/").pop() ?? "", url]),
);
const portraitFileByKey: Record<string, string> = {
  "guest-b": "guest-b.png",
  birdo: "ctr.png",
  "diddy-kong": "ddk.png",
  "donkey-kong": "dkk.png",
};
export function nativeUiTexture(filename: string): string | undefined {
  return textureUrls[filename];
}
export function nativePlayerPortrait(portraitKey: string | undefined): string | undefined {
  const filename = portraitKey ? portraitFileByKey[portraitKey] : undefined;
  return filename ? portraitUrls[filename] : undefined;
}
