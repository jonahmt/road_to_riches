import type { ReactNode } from "react";
import { OriginalGoldToken, OriginalOwnershipMark, OriginalRentReceipt, OriginalTurnActions, type OriginalGameVariant } from "../OriginalGameOverlays";
import { OriginalShopArtwork, OriginalShopTransaction, type OriginalShopArt } from "../OriginalShopTransaction";
import { reviewFixtureState } from "../reviewSceneTransport";
import "./styleSetSamples.css";

type SampleStage = "turn-menu" | "purchase" | "settled" | "rent";

const pending = reviewFixtureState();
const acquired = reviewFixtureState(true);
const pendingShop = pending.board.squares.find((shop) => shop.id === 5)!;
const acquiredShop = acquired.board.squares.find((shop) => shop.id === pendingShop.id)!;
const price = pendingShop.shop_current_value ?? 0;
const cashBefore = pending.players[0].ready_cash;
const cashAfter = acquired.players[0].ready_cash;
const doNothing = () => {};

const sampleActions = [
  ["roll", "Roll"], ["view_board", "View board"], ["sell_stock", "Sell stocks"],
  ["manage_shops", "Manage shops"], ["other", "Other"],
].map(([key, label]) => ({ key, label, onSelect: doNothing }));

function sampleView(stage: SampleStage, variant: OriginalGameVariant, artwork: OriginalShopArt) {
  if (stage === "turn-menu") return <OriginalTurnActions variant={variant} entries={sampleActions} />;
  if (stage === "purchase") return <OriginalShopTransaction variant={variant} art={artwork}
    state={pending} square={pendingShop} actorId={0} price={price} responsePending={false} onDecision={doNothing} />;
  if (stage === "settled") return <OriginalShopTransaction variant={variant} art={artwork}
    state={acquired} square={acquiredShop} actorId={0} price={price} responsePending={false} onDecision={doNothing}
    settled={{ cashBefore, cashAfter }} />;
  return <OriginalRentReceipt variant={variant} payer="Player 1" owner="Player 2"
    amount={pendingShop.shop_base_rent ?? 0} controls={{ owner: true, ready: true, onClick: doNothing }} />;
}

export function StyleSetStage({ stage, variant, artwork, hero = false }: {
  stage: SampleStage;
  variant: OriginalGameVariant;
  artwork: OriginalShopArt;
  hero?: boolean;
}) {
  return <div className={`style-sample-board${hero ? " is-hero" : ""}`}>
    <div className="app-shell style-sample-content" aria-hidden="true" inert>
      {sampleView(stage, variant, artwork)}
    </div>
  </div>;
}

export function StyleSetSamples({ variant, artwork, onOpenStage }: {
  variant: OriginalGameVariant;
  artwork: OriginalShopArt;
  onOpenStage: (stage: SampleStage) => void;
}) {
  const stages: ReadonlyArray<{ stage: SampleStage; label: string; view: ReactNode }> = [
    { stage: "turn-menu", label: "Turn menu", view: sampleView("turn-menu", variant, artwork) },
    { stage: "purchase", label: "Shop purchase", view: sampleView("purchase", variant, artwork) },
    { stage: "settled", label: "Purchase complete", view: sampleView("settled", variant, artwork) },
    { stage: "rent", label: "Rent payment", view: sampleView("rent", variant, artwork) },
  ];

  return <div className="style-set-samples">
    <div className="style-set-thumbnails">
      {stages.map(({ stage, label, view }) => <figure className="style-set-stage" key={stage}>
        <div className="style-sample-board">
          <div className="app-shell style-sample-content" aria-hidden="true" inert>{view}</div>
        </div>
        <figcaption>{label}</figcaption>
        <button type="button" className="style-sample-open"
          aria-label={`Open ${label.toLowerCase()}`} onClick={() => onOpenStage(stage)} />
      </figure>)}
    </div>
    <div className="original-game-ui style-set-assets" data-variant={variant}>
      <figure><OriginalShopArtwork art="storefront" /><figcaption>Storefront</figcaption></figure>
      <figure><OriginalShopArtwork art="mark" /><figcaption>Shop mark</figcaption></figure>
      <figure><span><OriginalGoldToken /></span><figcaption>Gold</figcaption></figure>
      <figure><span><OriginalOwnershipMark /></span><figcaption>Ownership</figcaption></figure>
    </div>
  </div>;
}
