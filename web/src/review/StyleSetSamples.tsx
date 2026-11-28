import { OriginalGoldToken, OriginalOwnershipMark, OriginalTurnActions, type OriginalGameVariant } from "../OriginalGameOverlays";
import { OriginalShopArtwork, type OriginalShopArt } from "../OriginalShopTransaction";
import "./styleSetSamples.css";

type SampleStage = "turn-menu" | "purchase" | "settled" | "rent";

const doNothing = () => {};

const sampleActions = [
  ["roll", "Roll"], ["view_board", "View board"], ["sell_stock", "Sell stocks"],
  ["manage_shops", "Manage shops"], ["other", "Other"],
].map(([key, label]) => ({ key, label, onSelect: doNothing }));

export function StyleSetSamples({ variant, artwork, onOpenStage, captureBaseUrl }: {
  variant: OriginalGameVariant;
  artwork: OriginalShopArt;
  onOpenStage: (stage: SampleStage) => void;
  captureBaseUrl: string | null;
}) {
  const stages: ReadonlyArray<{ stage: SampleStage; label: string }> = [
    { stage: "turn-menu", label: "Turn menu" },
    { stage: "purchase", label: "Shop purchase" },
    { stage: "settled", label: "Purchase complete" },
    { stage: "rent", label: "Rent payment" },
  ];

  return <div className="style-set-samples">
    <div className="style-set-stage-links" aria-label="Completed 3D stage previews">
      {stages.map(({ stage, label }) => <button type="button" key={stage}
        onClick={() => onOpenStage(stage)}>
        <img src={captureBaseUrl ? `${captureBaseUrl}/${variant}-${stage}.png` : `/review-captures/${variant}-${stage}.webp`}
          data-fallback={`/review-captures/${variant}-${stage}.webp`} alt=""
          onError={(event) => { if (event.currentTarget.src.endsWith(".png")) event.currentTarget.src = event.currentTarget.dataset.fallback ?? ""; }} />
        <strong>{label}</strong><span>Show live 3D above</span>
      </button>)}
    </div>
    <div className="original-game-ui style-set-assets" data-variant={variant}>
      <figure className="style-set-action-sample">
        <OriginalTurnActions variant={variant} entries={[sampleActions[0]]} />
        <figcaption>Action shape</figcaption>
      </figure>
      <figure className="style-set-model-sample">
        <img src={`/review-captures/${variant}-storefront.webp`} alt=""
          onError={(event) => { event.currentTarget.src = `/review-captures/${variant}-purchase.webp`; }} />
        <figcaption>Rendered storefront</figcaption>
      </figure>
      <figure><OriginalShopArtwork art="mark" variant={variant} /><figcaption>{artwork === "mark" ? "Selected shop mark" : "Shop mark"}</figcaption></figure>
      <figure><span><OriginalGoldToken /></span><figcaption>Gold</figcaption></figure>
      <figure><span><OriginalOwnershipMark /></span><figcaption>Ownership</figcaption></figure>
    </div>
  </div>;
}
