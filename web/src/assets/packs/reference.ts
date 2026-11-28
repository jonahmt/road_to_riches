import type { AssetPackMeta } from "../assetPackContract";
import { legacyBoardRoles, referenceCharacterRoster, referencePortraitFiles } from "./referenceBoardMappings";

const gameArt = import.meta.glob<string>("../../../../.runtime/fortune-street-game-art/*.{png,json}", { eager: true, query: "?url", import: "default" });
const nativeUi = import.meta.glob<string>("../../../../.runtime/fortune-street-ui-native/**/*.{png,json}", { eager: true, query: "?url", import: "default" });
const localUi = import.meta.glob<string>("../../../../.runtime/fortune-street-ui/*.png", { eager: true, query: "?url", import: "default" });
const rawNativeUi = import.meta.glob<string>("../../../../.runtime/fortune-street-ui-native/manifest.json", { eager: true, query: "?raw", import: "default" });
const rawGameArt = import.meta.glob<string>("../../../../.runtime/fortune-street-game-art/*.json", { eager: true, query: "?raw", import: "default" });
const boardObjects = import.meta.glob<string>("../../../../.runtime/fortune-street-trodain/*.{glb,png,json}", { eager: true, query: "?url", import: "default" });
const boardScene = import.meta.glob<string>("../../../../.runtime/fortune-street-board-scene/*.{glb,json}", { eager: true, query: "?url", import: "default" });
const characters = import.meta.glob<string>("../../../../.runtime/fortune-street-characters/*.glb", { eager: true, query: "?url", import: "default" });
const suitModels = import.meta.glob<string>("../../../../.runtime/fortune-street-models/*.glb", { eager: true, query: "?url", import: "default" });
const suitMaterials = import.meta.glob<string>("../../../../.runtime/fortune-street-materials/materials.json", { eager: true, query: "?url", import: "default" });

const urls = new Map<string, string>();
for (const [path, url] of Object.entries({ ...gameArt, ...nativeUi, ...localUi })) urls.set(path.split("/").pop() ?? path, url);
for (const [path, url] of Object.entries(boardObjects)) {
  const file = path.split("/").pop() ?? path;
  urls.set(file === "materials.json" ? "board.materialManifest" : file.startsWith("obj_ui_cursor_") ? `movementArrow.palette.${file.slice(14, 16)}` : file === "obj_ui_game_039.glb" ? "movementArrow.model" : `board.object.${file.replace(/\.glb$/, "")}`, url);
}
for (const [path, url] of Object.entries(boardScene)) {
  const file = path.split("/").pop() ?? path;
  urls.set(file === "scene.json" ? "scene.manifest" : file === "materials.json" ? "scene.materialManifest" : `scene.model.${file}`, url);
}
for (const [path, url] of Object.entries(characters)) {
  const file = path.split("/").pop()!.replace(/\.glb$/, "");
  urls.set(`character.${file === "guest-b-head" ? "head" : "body"}.${file}`, url);
}
for (const [path, url] of Object.entries(suitModels)) urls.set(`suit.model.${path.split("/").pop()!.replace(/\.glb$/, "")}`, url);
for (const url of Object.values(suitMaterials)) urls.set("suit.materialManifest", url);
const raw = Object.values(rawNativeUi)[0];
const shopNames = Object.entries(rawGameArt).find(([path]) => path.endsWith("/shop-names.json"))?.[1];
for (const [role, legacy] of Object.entries(legacyBoardRoles)) {
  const match = Object.entries(boardObjects).find(([path]) => path.endsWith(`/${legacy}.glb`));
  if (match) urls.set(`board.object.${role}`, match[1]);
}

export const packMeta: AssetPackMeta = { id: "reference", referenceFallback: false };
const fixedRoles: Record<string, string> = {
  "venture.back":"venture-back.png", "venture.frame":"venture-frame.png", "shop.rank.frame":"rank.png",
  "message.confirm":"ui_botan_01.png",
  "stock.certificate":"stock-certificate.png", "map.minimap":"minimap.png", "die.glint":"die-glint.png", "die.star":"die-star.png",
  "finance.stock.changeMask":"ui_kabu_yaji_01.png", "finance.confirm":"ui_botan_02.png", "finance.arrow":"ui_ya_06.png", "promotion.banner":"ui_levelup01_ja.png",
  "status.numberAtlas":"ui_number01.png", "status.strip.left":"ui_st_01a.png", "status.strip.right":"ui_st_01b.png",
  "status.cursor":"ui_ya09.png", "status.coin":"ui_coin_02.png", "status.suitBack":"ui_mark_back2.png",
};
function captured(role: string, expression: RegExp): string | undefined {
  return role.match(expression)?.[1];
}
function uiFilename(role: string): string | undefined {
  const gridPiece = captured(role, /^venture\.grid\.(0[1-4])$/);
  if (gridPiece) return `ui_chance_card_w${gridPiece}.png`;
  if (role === "venture.ribbon") return "ui_chance_card_01.png";
  const card = captured(role, /^venture\.card\.(\d+)$/);
  if (card) return `card-${card}.png`;
  const shopRank = captured(role, /^shop\.rank\.(\d+)$/);
  if (shopRank) return `shop-${shopRank}.png`;
  const portrait = captured(role, /^portrait\.(.+)$/);
  if (portrait) return referencePortraitFiles[portrait];
  const suit = captured(role, /^suit\.(spade|heart|diamond|club)$/);
  if (suit) return `ui_${suit}2.png`;
  const fontPage = captured(role, /^font\.sheet\.(.+)$/);
  if (fontPage) return fontPage;
  const financeFrame = captured(role, /^finance\.window\.(\d+)$/);
  if (financeFrame) return `finance-window-${financeFrame}.png`;
  return fixedRoles[role];
}
export function asset(role: string): string | undefined {
  const filename = uiFilename(role);
  return filename ? urls.get(filename) : urls.get(role);
}
export function text(role: string): string | undefined {
  if (role === "native-ui-manifest") return raw;
  if (role === "shop-names") return shopNames;
  if (role === "board3d.characterRoster") return referenceCharacterRoster;
  if (role.startsWith("board.materialKey.")) return legacyBoardRoles[role.slice(18)];
}
