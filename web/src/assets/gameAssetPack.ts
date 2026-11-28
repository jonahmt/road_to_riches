import { asset, packMeta, text } from "@game-asset-pack";

export { packMeta };
export type UiAssetRole =
  | "venture.back"
  | "venture.frame"
  | "shop.rank.frame"
  | "stock.certificate"
  | "map.minimap"
  | "die.glint"
  | "die.star"
  | "finance.confirm"
  | "finance.arrow"
  | "promotion.banner"
  | "status.numberAtlas"
  | "status.strip.left"
  | "status.strip.right"
  | "status.cursor"
  | "status.coin"
  | "status.suitBack";
export const uiAsset = (role: UiAssetRole): string | undefined => asset(role);
export const ventureCardFace = (id: number): string | undefined => asset(`venture.card.${id}`);
export const shopRankArt = (rank: number): string | undefined => asset(`shop.rank.${rank}`);
export const originalShopStorefrontArt = (): string | undefined => asset("shop.purchase.illustration");
export const financeWindow = (frame: number): string | undefined => asset(`finance.window.${frame}`);
export const seatPortrait = (key: string | undefined): string | undefined => key ? asset(`portrait.${key}`) : undefined;
export const suitIcon = (suit: string): string | undefined => asset(`suit.${suit.toLowerCase()}`);
export const fontSheet = (page: string): string | undefined => asset(`font.sheet.${page.split("/").pop() ?? page}`);
export const nativeUiManifestText = (): string | undefined => text("native-ui-manifest");
export const statusTexture = (role: "numberAtlas"|"strip.left"|"strip.right"|"cursor"|"coin"|"suitBack"): string | undefined => asset(`status.${role}`);
export const shopNames = (): Record<string, string> | undefined => {
  const source = text("shop-names");
  return source ? JSON.parse(source) as Record<string, string> : undefined;
};
export const genericPackAsset = asset;
