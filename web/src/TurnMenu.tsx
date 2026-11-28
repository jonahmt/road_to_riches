import { useState } from "react";
import { NativeBitmapText } from "./NativeBitmapText";
import { playGameSound } from "./gameAudio";
import { OriginalTurnActions } from "./OriginalGameOverlays";
import { packMeta } from "./assets/gameAssetPack";
import { useShopDesignSelection } from "./shopDesignSelection";
import "./TurnMenu.css";

const ACTIONS = [
  ["roll", "Roll"],
  ["sell_stock", "Sell Stock"],
  ["buy_shop", "Buy Shop"],
  ["sell_shop", "Sell Shop"],
  ["trade", "Trade"],
  ["auction", "Auction"],
] as const;

type Action = (typeof ACTIONS)[number][0];

export function TurnMenu({ nativeTrodain, projectOriginal = false, responsePending, onSubmit, onViewBoard }: {
  nativeTrodain: boolean;
  projectOriginal?: boolean;
  responsePending: boolean;
  onSubmit: (value: unknown) => void;
  onViewBoard?: () => void;
}) {
  const [submenu, setSubmenu] = useState<"root" | "shops" | "other">("root");
  const changePage = (page: typeof submenu) => {
    playGameSound(page === "root" ? "menu-cancel" : "menu-confirm");
    setSubmenu(page);
  };
  const viewBoard = () => {
    if (!onViewBoard) return;
    playGameSound("menu-confirm");
    onViewBoard();
  };
  const shopDesign = useShopDesignSelection();
  const text = (label: string, size = 15) => nativeTrodain ? <NativeBitmapText text={label} size={size} /> : label;
  const actionButton = (value: Action, label: string) => <button key={value} type="button"
    className="secondary native-turn-action" data-turn-action={value} aria-label={label}
    disabled={responsePending} onClick={() => onSubmit(value)}><span className="native-turn-action-label">{text(label)}</span></button>;
  const nativeRows = submenu === "root" ? <>
    {actionButton("roll", "Roll")}
    <button type="button" className="secondary native-turn-action" data-turn-action="view_board"
      disabled={responsePending || !onViewBoard} onClick={viewBoard}><span className="native-turn-action-label">{text("View board")}</span></button>
    {actionButton("sell_stock", "Sell stocks")}
    <button type="button" className="secondary native-turn-action" data-turn-action="manage_shops"
      disabled={responsePending} aria-expanded={false} onClick={() => changePage("shops")}><span className="native-turn-action-label">{text("Manage shops")}</span></button>
    <button type="button" className="secondary native-turn-action" data-turn-action="other"
      disabled={responsePending} aria-expanded={false} onClick={() => changePage("other")}><span className="native-turn-action-label">{text("Other")}</span></button>
  </> : <>
    <button type="button" className="secondary native-turn-action native-turn-back" onClick={() => changePage("root")} disabled={responsePending}>
      <span className="native-turn-action-label">{text("‹ Back")}</span>
    </button>
    {(submenu === "shops" ? ACTIONS.slice(2, 4) : ACTIONS.slice(4)).map(([value, label]) => actionButton(value, label))}
  </>;

  if (projectOriginal && packMeta.id === "project") {
    const entries = submenu === "root" ? [
      {key:"roll",label:"Roll",onSelect:()=>onSubmit("roll")},
      {key:"view_board",label:"View board",onSelect:viewBoard,disabled:!onViewBoard},
      {key:"sell_stock",label:"Sell stocks",onSelect:()=>onSubmit("sell_stock")},
      {key:"manage_shops",label:"Manage shops",onSelect:()=>changePage("shops"),expanded:false},
      {key:"other",label:"Other",onSelect:()=>changePage("other"),expanded:false},
    ] : [
      {key:"back",label:"‹ Back",onSelect:()=>changePage("root"),back:true},
      ...(submenu === "shops" ? ACTIONS.slice(2,4) : ACTIONS.slice(4)).map(([key,label]) => ({key,label,onSelect:()=>onSubmit(key)})),
    ];
    return <OriginalTurnActions variant={shopDesign.variant} entries={entries.map(entry => ({...entry,
      disabled:responsePending || ("disabled" in entry && Boolean(entry.disabled))}))}/>;
  }

  return (
    <div className={`turn-menu native-turn-menu${nativeTrodain ? " is-native-trodain" : ""}`} role="group"
      aria-label="Turn actions" data-native-turn-actions data-source-layout="ui_menu_009c.brlyt"
      data-menu-page={submenu}>
      <div className="action-grid">
        {nativeTrodain ? nativeRows : ACTIONS.map(([value, label]) => actionButton(value, label))}
      </div>
      {!nativeTrodain && <p className="turn-menu-help">{text("WASD / arrows: choose · Enter / Space: confirm", 11)}</p>}
    </div>
  );
}
