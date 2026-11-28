export const GAME_ASSET_PACK_IDS = ["reference", "project", "none"];

export function selectGameAssetPack(value) {
  const selected = value ?? "project";
  if (!GAME_ASSET_PACK_IDS.includes(selected)) {
    throw new Error(`Unknown VITE_GAME_ASSET_PACK=${JSON.stringify(selected)}; expected ${GAME_ASSET_PACK_IDS.join(", ")}.`);
  }
  return selected;
}
