import type { AssetPackMeta } from "../assetPackContract";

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
const legacyBoardRoles: Record<string, string> = {
  "tile.shop":"obj_mass_normal01", "tile.bank":"obj_mass_bank01", "building.bank":"obj_bld_bank01",
  "tile.arcade":"obj_mass_casino01", "building.arcade":"obj_bld_casino01_ja", "tile.venture":"obj_mass_chance01",
  "marker.venture":"obj_mark_card01", "tile.boon":"obj_mass_lucky01", "tile.break":"obj_mass_holiday01",
  "price.board":"obj_board01", "price.digits":"obj_price01", "sign.closed":"obj_sign01_ja", "die":"obj_dice01",
  ...Object.fromEntries(Array.from({length:7},(_,i)=>[`building.shop.${i+1}`,`obj_build01_0${i+1}`])),
  ...Object.fromEntries(["heart","diamond","spade","club"].flatMap(s=>[[`suit.${s}.tile`,`obj_mass_${s === "club" ? "clover" : s}01`],[`suit.${s}.marker`,`obj_mark_${s === "club" ? "clover" : s}01`]])),
};
const referenceCharacterRoster = JSON.stringify([
  {playerId:0,character:{modelKey:"ch_mii_01",assetId:"ch_mii_01",displayName:"Guest B",portraitKey:"guest-b",provenance:"original",idleClip:"100",runClip:"300_02",alternateRunClip:"300_01",waitClip:"101",diceThrowClip:"400_s",diceSpinningClip:"400_m",diceRolledClip:"400_e",headModelKey:"guest-b-head",headAssetId:"guest-b-head",headBone:"HeadAttach",headScale:.1,headPosition:[0,-.3,0],scale:.25536}},
  {playerId:1,character:{modelKey:"ch_nt_ddk",assetId:"ch_nt_ddk",displayName:"Diddy Kong",portraitKey:"diddy-kong",provenance:"original",diceThrowClip:"ch_nt_ddk_dice_s",diceSpinningClip:"ch_nt_ddk_dice_m",diceRolledClip:"ch_nt_ddk_dice_e",celebrateClip:"ch_nt_ddk_goal",waitClip:"ch_nt_ddk_stand_02",scale:.266}},
  {playerId:2,character:{modelKey:"ch_nt_ctr",assetId:"ch_nt_ctr",displayName:"Birdo",portraitKey:"birdo",provenance:"original",diceThrowClip:"ch_nt_ctr_dice_s",diceSpinningClip:"ch_nt_ctr_dice_m",diceRolledClip:"ch_nt_ctr_dice_e",celebrateClip:"ch_nt_ctr_goal",waitClip:"ch_nt_ctr_stand_02",scale:.266}},
  {playerId:3,character:{modelKey:"ch_nt_dkk",assetId:"ch_nt_dkk",displayName:"Donkey Kong",portraitKey:"donkey-kong",provenance:"original",diceThrowClip:"ch_nt_dkk_dice_s",diceSpinningClip:"ch_nt_dkk_dice_m",diceRolledClip:"ch_nt_dkk_dice_e",celebrateClip:"ch_nt_dkk_goal",waitClip:"ch_nt_dkk_stand_02",scale:.25536}},
]);
for (const [role, legacy] of Object.entries(legacyBoardRoles)) {
  const match = Object.entries(boardObjects).find(([path]) => path.endsWith(`/${legacy}.glb`));
  if (match) urls.set(`board.object.${role}`, match[1]);
}

export const packMeta: AssetPackMeta = { id: "reference", referenceFallback: false };
const fixedRoles: Record<string, string> = {
  "venture.back":"venture-back.png", "venture.frame":"venture-frame.png", "shop.rank.frame":"rank.png",
  "stock.certificate":"stock-certificate.png", "map.minimap":"minimap.png", "die.glint":"die-glint.png", "die.star":"die-star.png",
  "finance.confirm":"ui_botan_02.png", "finance.arrow":"ui_ya_06.png", "promotion.banner":"ui_levelup01_ja.png",
  "status.numberAtlas":"ui_number01.png", "status.strip.left":"ui_st_01a.png", "status.strip.right":"ui_st_01b.png",
  "status.cursor":"ui_ya09.png", "status.coin":"ui_coin_02.png", "status.suitBack":"ui_mark_back2.png",
};
const portraitFiles: Record<string, string> = {
  "guest-b": "guest-b.png",
  birdo: "ctr.png",
  "diddy-kong": "ddk.png",
  "donkey-kong": "dkk.png",
};
function captured(role: string, expression: RegExp): string | undefined {
  return role.match(expression)?.[1];
}
function uiFilename(role: string): string | undefined {
  const card = captured(role, /^venture\.card\.(\d+)$/);
  if (card) return `card-${card}.png`;
  const shopRank = captured(role, /^shop\.rank\.(\d+)$/);
  if (shopRank) return `shop-${shopRank}.png`;
  const portrait = captured(role, /^portrait\.(.+)$/);
  if (portrait) return portraitFiles[portrait];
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
