import { uiAsset } from "./assets/gameAssetPack";
import { characterForPlayer } from "./board3d/fortuneStreetCharacterRoster";
import { districtShopExpansion, districtShopStage } from "./districtShopExpansion";
import { NativeBitmapText } from "./NativeBitmapText";
import { NativeMessagePopup } from "./NativeMessagePopup";
import type { PresentationState } from "./presentationQueue";
import "./districtShopExpansion.css";

const wiiConfirm = uiAsset("finance.confirm") ?? null;

function ordinal(count: number) {
  const common = ["", "first", "second", "third", "fourth", "fifth", "sixth", "seventh", "eighth", "ninth", "tenth"];
  if (common[count]) return common[count];
  const last = count % 10;
  const suffix = count % 100 >= 11 && count % 100 <= 13 ? "th" : ["th", "st", "nd", "rd"][last] ?? "th";
  return `${count}${suffix}`;
}

function Text({ text, gold }: { text: string; gold?: boolean }) {
  return <NativeBitmapText text={text} referenceHeight={21} className={gold ? "district-shop-gold" : undefined} />;
}

export function DistrictShopExpansionPopup({ presentation, assignedPlayerId, onContinue }: {
  presentation: PresentationState;
  assignedPlayerId: number | null;
  onContinue: () => void;
}) {
  const expansion = districtShopExpansion(presentation);
  const stage = districtShopStage(presentation);
  if (!expansion || !stage) return null;
  const shop = stage.type === "shop" ? expansion.shops[stage.index] : null;
  const owner = presentation.requiresAcknowledgment && presentation.playerId === assignedPlayerId;
  const ready = owner && !presentation.acknowledgmentPending && presentation.canContinue === true;
  const playerName = characterForPlayer(presentation.playerId)?.displayName ?? `Player ${presentation.playerId + 1}`;
  const district = expansion.districtName.replace(/^District /, "");
  const notice = stage.type === "monopoly"
    ? `${playerName} achieves total domination of district ${district}!`
    : `That's your ${ordinal(expansion.ownedCount)} shop in district ${district}, ${playerName}!`;
  const priceDelta = shop ? shop.newRent - shop.oldRent : 0;
  const priceDirection = priceDelta < 0 ? "fall" : "rise";
  const firstLine = priceDelta === 0 ? "Shop price stays the same." : `${Math.abs(priceDelta)} G ${priceDirection} in shop prices!`;
  const message = shop ? `${firstLine}\nMax. capital becomes ${shop.newMaxCapital} G.` : notice;
  const displayText = shop ? <>
    <span className="district-shop-message-line">{priceDelta === 0
      ? <Text text={firstLine} />
      : <><Text text={`${Math.abs(priceDelta)} `} /><Text text="G" gold /><Text text={` ${priceDirection} in shop prices!`} /></>}
    </span>
    <span className="district-shop-message-line">
      <Text text={`Max. capital becomes ${shop.newMaxCapital} `} /><Text text="G" gold /><Text text="." />
    </span>
  </> : undefined;
  const cameraReady = presentation.phase !== "enter";
  const waitingForOwner = presentation.requiresAcknowledgment && !owner && !presentation.serverResolved;
  const show = (waitingForOwner || presentation.phase !== "exit" && presentation.phase !== "complete") &&
    (stage.type === "intro" || stage.type === "monopoly" || stage.type === "shop" && cameraReady);
  return <section className="district-shop-expansion" role="dialog" aria-modal="true" aria-label="District shop expansion"
    data-district-shop-stage={stage.type === "intro" ? "message" : stage.type} data-district-shop-square={shop?.squareId}
    data-district-shop-camera-ready={stage.type === "shop" ? cameraReady : undefined}>
    {show && <NativeMessagePopup
      message={message} displayText={displayText} className={`district-shop-message is-${stage.type}`}
      hint="" confirmArt={wiiConfirm} confirmFallback="②"
      enabled={ready} continueLabel={owner ? "Continue" : "District shop expansion"}
      onContinue={onContinue} />}
  </section>;
}
