import { localTrodainPortrait } from "./assets/board3dAssetPack";
import { seatPortrait } from "./assets/gameAssetPack";

/** Semantic facade for the selected UI pack and private roster identity. */
export function nativePlayerPortrait(key: string | undefined) {
  return seatPortrait(key) ?? localTrodainPortrait(key);
}
