import { useId, useState, type ReactNode } from "react";
import { NativeBitmapText } from "./NativeBitmapText";
import { formatGold } from "./format";
import type { InputRequest } from "./protocol";

export function FinanceChoice({ prompt, actions, children, spatial = false }: {
  prompt: string;
  actions: { label: string; choose: () => void; disabled?: boolean; back?: boolean }[];
  children?: ReactNode;
  spatial?: boolean;
}) {
  const id = useId();
  return <section className="tile-decision native-finance-choice" role={spatial ? "group" : "dialog"}
    aria-modal={spatial ? undefined : true} aria-labelledby={id} data-ui-scope>
    <h2 className="wii-message-strip" id={id}>{prompt.split("\n").map(line =>
      <span key={line} className="native-finance-line"><NativeBitmapText text={line} referenceHeight={20}/></span>)}</h2>
    {children}
    <div className="tile-decision-actions">{actions.map(action =>
      <button type="button" key={action.label} disabled={action.disabled} onClick={action.choose}
        data-ui-back={action.back || undefined}><NativeBitmapText text={action.label} referenceHeight={20}/></button>)}</div>
  </section>;
}

export function NativeAuctionBid({ request, pending, submit }: {
  request: InputRequest; pending: boolean; submit: (amount: number | null) => void;
}) {
  const minimum = Number(request.data.min_bid), cash = Number(request.data.cash);
  const [value, setValue] = useState(String(minimum));
  const bid = Number(value);
  const valid = value !== "" && Number.isSafeInteger(bid) && bid >= minimum && bid <= cash;
  return <FinanceChoice prompt="This shop is currently up for auction." actions={[
    {label:"Place bid", choose:() => submit(bid), disabled:pending || !valid},
    {label:"Pass", choose:() => submit(null), disabled:pending, back:true},
  ]}>
    <div className="native-auction-amount">
      <div><NativeBitmapText text="Minimum bid" referenceHeight={17}/><strong>{formatGold(minimum)}G</strong></div>
      <div><NativeBitmapText text="Ready cash" referenceHeight={17}/><strong>{formatGold(cash)}G</strong></div>
      <label><NativeBitmapText text="Bid" referenceHeight={20}/><input aria-label="Bid amount" type="number" min={minimum} max={cash}
        value={value} step="1" onChange={e => setValue(e.target.value)} disabled={pending}/></label>
    </div>
  </FinanceChoice>;
}
