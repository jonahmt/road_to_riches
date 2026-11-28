import { characterRosterDescriptor } from "../assets/board3dAssetPack";
import { resolveCharacterRosterDescriptor } from "./characterRosterDescriptor";
export { parseCharacterRosterDescriptor, resolveCharacterRosterDescriptor } from "./characterRosterDescriptor";

export type FortuneStreetCharacterSource = {
  /** Stable rig identifier retained for roster compatibility. */
  modelKey: string;
  /** Semantic pack role; custom packs can replace a seat without copying reference filenames. */
  assetId?: string;
  displayName: string;
  portraitKey?: string;
  provenance: "original" | "surrogate";
  note?: string;
  idleClip?: string;
  runClip?: string;
  alternateRunClip?: string;
  waitClip?: string;
  diceThrowClip?: string;
  diceSpinningClip?: string;
  diceRolledClip?: string;
  celebrateClip?: string;
  headModelKey?: string;
  headAssetId?: string;
  headBone?: string;
  headScale?: number;
  headPosition?: readonly [number, number, number];
  /** Scale from native model units into this board's world units. */
  scale?: number;
};

export type FortuneStreetSeat = {
  playerId: number;
  character: FortuneStreetCharacterSource;
};

/** Reference Castle Trodain (ST7E01) seating, in server player_id order. */
export const CASTLE_TRODAIN_CHARACTER_ROSTER: readonly FortuneStreetSeat[] = [
  {
    playerId: 0,
    character: {
      modelKey: "ch_mii_01",
      displayName: "Guest B",
      portraitKey: "guest-b",
      provenance: "original",
      note: "Body ID 35 resolves to ch_mii_01; outfit TEX0 and face textures use Guest B's saved RFL profile.",
      idleClip: "100",
      runClip: "300_02",
      alternateRunClip: "300_01",
      waitClip: "101",
      diceThrowClip: "400_s",
      diceSpinningClip: "400_m",
      diceRolledClip: "400_e",
      headModelKey: "guest-b-head",
      headBone: "HeadAttach",
      headScale: 0.1,
      headPosition: [0, -0.3, 0],
      scale: 0.25536,
    },
  },
  {
    playerId: 1,
    character: {
      modelKey: "ch_nt_ddk",
      displayName: "Diddy Kong",
      portraitKey: "diddy-kong",
      provenance: "original",
      diceThrowClip: "ch_nt_ddk_dice_s",
      diceSpinningClip: "ch_nt_ddk_dice_m",
      diceRolledClip: "ch_nt_ddk_dice_e",
      celebrateClip: "ch_nt_ddk_goal",
      waitClip: "ch_nt_ddk_stand_02",
      scale: 0.266,
    },
  },
  {
    playerId: 2,
    character: {
      modelKey: "ch_nt_ctr",
      displayName: "Birdo",
      portraitKey: "birdo",
      provenance: "original",
      diceThrowClip: "ch_nt_ctr_dice_s",
      diceSpinningClip: "ch_nt_ctr_dice_m",
      diceRolledClip: "ch_nt_ctr_dice_e",
      celebrateClip: "ch_nt_ctr_goal",
      waitClip: "ch_nt_ctr_stand_02",
      scale: 0.266,
    },
  },
  {
    playerId: 3,
    character: {
      modelKey: "ch_nt_dkk",
      displayName: "Donkey Kong",
      portraitKey: "donkey-kong",
      provenance: "original",
      diceThrowClip: "ch_nt_dkk_dice_s",
      diceSpinningClip: "ch_nt_dkk_dice_m",
      diceRolledClip: "ch_nt_dkk_dice_e",
      celebrateClip: "ch_nt_dkk_goal",
      waitClip: "ch_nt_dkk_stand_02",
      scale: 0.25536,
    },
  },
] as const;

/** Active pack roster; seat IDs remain authoritative server player IDs. */
export const GENERIC_CHARACTER_ROSTER: readonly FortuneStreetSeat[] = Array.from({ length: 4 }, (_, playerId) => ({
  playerId, character: { modelKey: `seat-${playerId}`, displayName: `Player ${playerId + 1}`, provenance: "surrogate" },
}));
export const DEFAULT_CHARACTER_ROSTER = resolveCharacterRosterDescriptor<FortuneStreetSeat>(characterRosterDescriptor(), GENERIC_CHARACTER_ROSTER);

/** Lookup stays replaceable so other boards or matches can pass their own seats. */
export function characterForPlayer(
  playerId: number,
  roster: readonly FortuneStreetSeat[] = DEFAULT_CHARACTER_ROSTER,
): FortuneStreetCharacterSource | undefined {
  return roster.find((seat) => seat.playerId === playerId)?.character;
}
