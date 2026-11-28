export const legacyBoardRoles: Record<string, string> = {
  "tile.shop":"obj_mass_normal01", "tile.bank":"obj_mass_bank01", "building.bank":"obj_bld_bank01",
  "tile.arcade":"obj_mass_casino01", "building.arcade":"obj_bld_casino01_ja", "tile.venture":"obj_mass_chance01",
  "marker.suit-yourself":"obj_mark_card01", "tile.boon":"obj_mass_lucky01", "tile.break":"obj_mass_holiday01",
  "price.board":"obj_board01", "price.digits":"obj_price01", "sign.closed":"obj_sign01_ja", "die":"obj_dice01",
  ...Object.fromEntries(Array.from({length:7},(_,i)=>[`building.shop.${i+1}`,`obj_build01_0${i+1}`])),
  ...Object.fromEntries(["heart","diamond","spade","club"].flatMap(s=>[[`suit.${s}.tile`,`obj_mass_${s === "club" ? "clover" : s}01`],[`suit.${s}.marker`,`obj_mark_${s === "club" ? "clover" : s}01`]])),
};
export const referenceCharacterRoster = JSON.stringify([
  {playerId:0,character:{modelKey:"ch_mii_01",assetId:"ch_mii_01",displayName:"Guest B",portraitKey:"guest-b",provenance:"original",idleClip:"100",runClip:"300_02",alternateRunClip:"300_01",waitClip:"101",diceThrowClip:"400_s",diceSpinningClip:"400_m",diceRolledClip:"400_e",headModelKey:"guest-b-head",headAssetId:"guest-b-head",headBone:"HeadAttach",headScale:.1,headPosition:[0,-.3,0],scale:.25536}},
  {playerId:1,character:{modelKey:"ch_nt_ddk",assetId:"ch_nt_ddk",displayName:"Diddy Kong",portraitKey:"diddy-kong",provenance:"original",diceThrowClip:"ch_nt_ddk_dice_s",diceSpinningClip:"ch_nt_ddk_dice_m",diceRolledClip:"ch_nt_ddk_dice_e",celebrateClip:"ch_nt_ddk_goal",waitClip:"ch_nt_ddk_stand_02",scale:.266}},
  {playerId:2,character:{modelKey:"ch_nt_ctr",assetId:"ch_nt_ctr",displayName:"Birdo",portraitKey:"birdo",provenance:"original",diceThrowClip:"ch_nt_ctr_dice_s",diceSpinningClip:"ch_nt_ctr_dice_m",diceRolledClip:"ch_nt_ctr_dice_e",celebrateClip:"ch_nt_ctr_goal",waitClip:"ch_nt_ctr_stand_02",scale:.266}},
  {playerId:3,character:{modelKey:"ch_nt_dkk",assetId:"ch_nt_dkk",displayName:"Donkey Kong",portraitKey:"donkey-kong",provenance:"original",diceThrowClip:"ch_nt_dkk_dice_s",diceSpinningClip:"ch_nt_dkk_dice_m",diceRolledClip:"ch_nt_dkk_dice_e",celebrateClip:"ch_nt_dkk_goal",waitClip:"ch_nt_dkk_stand_02",scale:.25536}},
]);

export const referencePortraitFiles: Record<string, string> = {
  "guest-b": "guest-b.png",
  birdo: "ctr.png",
  "diddy-kong": "ddk.png",
  "donkey-kong": "dkk.png",
};
