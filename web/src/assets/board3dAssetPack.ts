import { asset as genericPackAsset, packMeta, text as packText } from "@board-asset-pack";

export { packMeta };
export const usesLocalTrodainBackdrop = packText("board3d.localBackdrop") === "true";
export const localTrodainPortrait = (key: string | undefined) =>
  usesLocalTrodainBackdrop && key ? genericPackAsset(`identity.portrait.${key}`) : undefined;
export const localTrodainShopNames = () =>
  usesLocalTrodainBackdrop ? genericPackAsset("identity.shopNames") : undefined;

/**
 * 3D pack contract:
 * - GLBs use ordinary glTF materials unless the optional matching material-manifest role is supplied.
 * - Scene manifests name arbitrary `scene.model.<file>` roles; their filenames need not match the reference pack.
 * - `board3d.characterRoster` is JSON with stable playerId seats, semantic assetId/headAssetId values,
 *   scale/attachment transforms, and arbitrary glTF clip names in the idle/run/wait/dice/celebrate fields.
 * - Missing roles are expected: every consumer retains its existing procedural renderer fallback.
 */

export type BoardModelRole = "die" | `tile.${string}` | `building.${string}` | `marker.${string}` | `price.${string}` | `sign.${string}` | `suit.${string}.${"tile"|"marker"}`;
export const boardObjectModel = (role: BoardModelRole) => genericPackAsset(`board.object.${role}`);
export const boardObjectMaterialKey = (role: BoardModelRole) => packText(`board.materialKey.${role}`);
export const boardMaterialManifest = () => genericPackAsset("board.materialManifest");
export const sceneManifest = () => genericPackAsset("scene.manifest");
export const sceneMaterialManifest = () => genericPackAsset("scene.materialManifest");
export const sceneModel = (file: string) => genericPackAsset(`scene.model.${file}`);
export const characterBody = (id: string) => genericPackAsset(`character.body.${id}`);
export const characterHead = (id: string) => genericPackAsset(`character.head.${id}`);
export const movementArrowModel = () => genericPackAsset("movementArrow.model");
export const movementArrowPalette = (index: number) => genericPackAsset(`movementArrow.palette.${String(index).padStart(2, "0")}`);
export const suitModel = (suit: string, kind: "tile" | "marker") => boardObjectModel(`suit.${suit}.${kind}`);
export const suitMaterialManifest = () => genericPackAsset("suit.materialManifest");
export const characterRosterDescriptor = () => packText("board3d.characterRoster");

export async function loadPackJson<T>(url: string | undefined): Promise<T> {
  if (!url) throw new Error("Asset-pack JSON role is unavailable");
  const response = await fetch(url);
  if (!response.ok) throw new Error(`Unable to load asset-pack JSON (${response.status})`);
  return response.json() as Promise<T>;
}
