import type { ComponentProps } from "react";
import { SquarePicker } from "./SquarePicker";
import { FortuneStreetPurchaseAssets } from "./FortuneStreetPurchaseAssets";
import { FortuneStreetShopPanel } from "./FortuneStreetShopPanel";
import "./nativeFinanceSquarePicker.css";

export function NativeFinanceSquarePicker(props: ComponentProps<typeof SquarePicker>) {
  const square = props.state.board.squares.find((candidate) => candidate.id === props.selection.selectedSquareId) ?? null;
  const shop = square?.type === "SHOP" ? square : null;
  return <div className={`native-finance-picker ${shop ? "is-shop-selected" : "is-non-shop-selected"}`} data-finance-picker="true">
    <SquarePicker {...props} renderShopPreview={false} />
    {shop && <>
      <FortuneStreetPurchaseAssets state={props.state} playerId={props.playerId} showToggle={false} />
      <FortuneStreetShopPanel square={shop} price={props.facts.rent ?? 0} capital={props.facts.capital ?? 0} />
    </>}
  </div>;
}
