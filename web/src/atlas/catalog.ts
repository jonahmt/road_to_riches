import type { SquareInfo } from "../protocol.ts";

export const worlds = [
  ["river-town", "Willow Quays", "#b7d9dd", "Meadow"],
  ["great-hall", "Hall of the Crown", "#a69588", "Citadel"],
  ["ski-resort", "Snowbell Summit", "#c6e5ee", "Alpine"],
  ["shrine", "Shrine of Spring", "#eac6c1", "Sanctuary"],
  ["storm-plains", "Thunderfields", "#697da1", "Tempest"],
  ["frostfire", "Frostfire Peak", "#a7ccdf", "Glacier"],
  ["sun-dunes", "The Saffron Bazaar", "#ffce95", "Oasis"],
  ["starfall", "Starfall Observatory", "#241e50", "Celestial"],
  ["sky-harbor", "Zephyr Harbor", "#ffcca6", "Skyways"],
  ["clockwork", "The Brass Quarter", "#b4aca7", "Clockwork"],
  ["coral", "The Sunken Court", "#4ca8ba", "Reef"],
  ["moon-garden", "Mooncap Garden", "#535690", "Nocturne"],
  ["glasshouse", "The Lily Palace", "#c1dfcd", "Conservatory"],
  ["pirate-cove", "Smuggler’s Cove", "#455180", "Seaside"],
  ["honeyvale", "Honeyvale", "#f5d699", "Apiary"],
  ["cloud-library", "The Cloud Archives", "#b9c7f3", "Library"],
  ["autumn-fair", "Amberleaf Fair", "#f9c687", "Harvest"],
  ["toy-railway", "The Nursery Express", "#ebc69e", "Toyland"],
  ["crystal-forge", "The Crystal Forge", "#493264", "Underworld"],
  ["aurora", "Northern Lights", "#326185", "Fjord"],
  ["opera", "The Velvet Stage", "#97707d", "Masquerade"],
  ["dragon-bones", "Dragonbone Pass", "#c6ae89", "Expedition"],
  ["sugar-isles", "The Sugar Isles", "#ffdae3", "Confectionery"],
  ["jungle-temple", "Temple of Jade", "#88c3aa", "Rainforest"],
] as const;
export type World = typeof worlds[number];
export type Realm = World[0];

export function selectedWorld(search = typeof location === "undefined" ? "" : location.search) {
  const key = new URLSearchParams(search).get("realm");
  return worlds.find(([slug]) => key === slug);
}
export const courtName = selectedWorld()?.[1] ?? "Castle Trodain";

export const live = {
  CANNON: "cannon", STOCKBROKER: "stockbroker", VACANT_PLOT: "vacant-plot",
  VP_CHECKPOINT: "checkpoint", VP_TAX_OFFICE: "tax-office", SWITCH: "switch",
  ROLL_ON: "roll-on", BACKSTREET: "backstreet", DOORWAY: "doorway", BOOM: "boom",
  SUIT_YOURSELF: "suit-yourself", CHANGE_OF_SUIT: "change-of-suit",
} as const;
const dials = ["spade", "heart", "diamond", "club"].map(suit => "change-of-suit-" + suit);
const plots = ["circus", "balloonport", "shrine", "home", "woodshop", "pet-shop"];
const curios = ["treasure-chest", "hourglass", "dragon-egg", "ship-in-a-bottle", "spellbook",
  "catapult", "wishing-well", "drawbridge", "postal-owl", "phoenix-feather"];

const transport = ["royal-carriage", "flying-carpet", "gondola", "minecart", "sleigh",
  "airship", "locomotive", "longship"];
const dice = ["die-ivory", "die-royal", "die-fire", "die-glacier", "die-floral",
  "die-celestial", "die-haunted", "die-mechanical"];
export const models = [...Object.values(live), ...dials, ...plots, ...curios, ...transport, ...dice];
export function modelTitle(slug: string): string {
  if (slug.startsWith("die-")) return modelTitle(slug.slice(4)) + " Die";
  return slug.replace(/^change-of-suit-/, "dial · ").replaceAll("-", " ")
    .replace(/\b\w/g, c => c.toUpperCase()).replace(" Of ", " of ").replace(" In A ", " in a ");
}
export function family(slug: string) {
  if (dice.includes(slug)) return "Dice";
  if (transport.includes(slug)) return "Carriages & craft";
  if (curios.includes(slug)) return "Curios";
  if (plots.includes(slug)) return "Plot concepts";
  if (dials.includes(slug)) return "Suit dials";
  return "Board squares";
}
export function squareModel(square: Pick<SquareInfo, "type" | "suit">): string | undefined {
  const dial = "change-of-suit-" + square.suit?.toLowerCase();
  if (square.type === "CHANGE_OF_SUIT" && dials.includes(dial)) return dial;
  return Object.hasOwn(live, square.type) ? live[square.type as keyof typeof live] : undefined;
}

export function portalColor(square: Pick<SquareInfo, "type" | "custom_vars">) {
  if (square.type !== "DOORWAY" && square.type !== "BACKSTREET") return undefined;
  const color = square.custom_vars?.[square.type.toLowerCase() + "_color"];
  return typeof color === "string" && /^#[0-9a-f]{6}$/i.test(color) ? color : "#56cfff";
}

export function isProperty(type: string) {
  return type === "SHOP" || type === "VP_TAX_OFFICE" || type === "VP_CHECKPOINT" || type === "VACANT_PLOT";
}
export function specialLabel(square: SquareInfo) {
  switch (square.type) {
    case "VP_TAX_OFFICE": return "TAX OFFICE";
    case "VP_CHECKPOINT": return square.checkpoint_toll || "CHECKPOINT";
    case "VACANT_PLOT": return square.shop_current_value ?? "VACANT PLOT";
    default: return square.suit ?? square.type;
  }
}

// The world and the miniature called "shrine" need distinct shareable URLs.
export function readPlate(hash:string) {
  const fragment=hash.replace(/^#/,"");
  const current=worlds.findIndex(w=>w[0]===fragment);
  const piece=current===-1 ? models.indexOf(fragment.replace(/^piece\//,"")) : -1;
  return {current: Math.max(0,current), piece: Math.max(0,piece), mini: piece>=0};
}

export function plateHash(slug:string,mini:boolean) {
  return (mini?"#piece/":"#")+slug;
}
