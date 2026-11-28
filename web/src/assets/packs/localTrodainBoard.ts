import type { AssetPackMeta } from "../assetPackContract";
import { legacyBoardRoles, referenceCharacterRoster, referencePortraitFiles } from "./referenceBoardMappings";

// This adapter supplies paths only. The derived models and textures stay in the
// local extraction directory and are served by the opt-in review server.
const local = typeof location !== "undefined" && ["127.0.0.1", "localhost", "[::1]"].includes(location.hostname);
const path = (family: string, file: string) => `/local-trodain/${family}/${file}`;

export const packMeta: AssetPackMeta = { id: "reference", referenceFallback: false };

export function asset(role: string): string | undefined {
  if (!local) return undefined;
  switch (role) {
    case "board.materialManifest": return path("trodain", "materials.json");
    case "scene.manifest": return path("scene", "scene.json");
    case "scene.materialManifest": return path("scene", "materials.json");
    case "suit.materialManifest": return path("materials", "materials.json");
    case "identity.shopNames": return path("shop-names", "shop-names.json");
    case "movementArrow.model": return path("trodain", "obj_ui_game_039.glb");
  }
  if (role.startsWith("board.object.")) {
    const model = legacyBoardRoles[role.slice(13)];
    return model ? path("trodain", `${model}.glb`) : undefined;
  }
  const scene = /^scene\.model\.(model-\d{3}\.glb)$/.exec(role);
  if (scene) return path("scene", scene[1]);
  if (role.startsWith("identity.portrait.")) {
    const portrait = referencePortraitFiles[role.slice(18)];
    return portrait ? path("portraits", portrait) : undefined;
  }
  const character = /^character\.(?:body|head)\.(ch_mii_01|ch_nt_(?:ctr|ddk|dkk)|guest-b-head)$/.exec(role);
  if (character) return path("characters", `${character[1]}.glb`);
  const arrow = /^movementArrow\.palette\.(0[1-48])$/.exec(role);
  if (arrow) return path("trodain", `obj_ui_cursor_${arrow[1]}.png`);
  return undefined;
}

export function text(role: string): string | undefined {
  if (!local) return undefined;
  if (role === "board3d.localBackdrop") return "true";
  if (role === "board3d.characterRoster") return referenceCharacterRoster;
  if (role.startsWith("board.materialKey.")) return legacyBoardRoles[role.slice(18)];
}
