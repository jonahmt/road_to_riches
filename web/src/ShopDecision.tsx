import { useId } from "react";
import type { InputRequest, SquareInfo } from "./protocol";
import { NativeBitmapText } from "./NativeBitmapText";
import "./fortuneStreetShopPanel.css";

export function ShopDecision({ request, square, pending, onSubmit }: {
  request: InputRequest;
  square: SquareInfo;
  pending: boolean;
  onSubmit: (value: boolean) => void;
}) {
  const title = useId();
  const isStop = request.type === "CONFIRM_STOP";
  const canDecline = !isStop || request.data.can_undo === true;
  return (
    <section className="tile-decision" role="dialog" aria-modal="true"
      aria-labelledby={title} aria-busy={pending} data-square={square.id}>
      <h2 className="wii-message-strip" id={title}><NativeBitmapText text={isStop ? "Stop here?" : "Buy this shop?"} referenceHeight={20} /></h2>
      <div className="tile-decision-actions">
        <button type="button" data-ui-confirm disabled={pending}
          aria-label={isStop ? "Yes, stop here" : "Yes, buy this shop"} onClick={() => onSubmit(true)}><NativeBitmapText text="Yes" referenceHeight={20} /></button>
        {canDecline && <button type="button" data-ui-back disabled={pending}
          aria-label={isStop ? "No, undo step" : "No, decline purchase"} onClick={() => onSubmit(false)}><NativeBitmapText text="No" referenceHeight={20} /></button>}
      </div>
    </section>
  );
}
