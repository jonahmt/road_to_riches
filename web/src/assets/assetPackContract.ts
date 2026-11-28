export type GameAssetPackId = "reference" | "project" | "none";
export type AssetPackMeta = Readonly<{ id: GameAssetPackId; referenceFallback: boolean }>;
