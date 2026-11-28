import { useEffect, type CSSProperties, type ReactNode } from "react";
import type { GameState } from "./protocol";
import type { PresentationState } from "./presentationQueue";
import { PLAYER_COLORS } from "./boardColors";
import { TRODAIN_PLAYER_COLORS } from "./fortuneStreetBoard";
import "./venturePresentation.css";
import { genericPackAsset, uiAsset, ventureCardFace } from "./assets/gameAssetPack";

import { NativeMessagePopup } from "./NativeMessagePopup";

const nativeGridCorner = genericPackAsset("venture.grid.01");
const nativeGridSide = genericPackAsset("venture.grid.02");
const nativeGridTop = genericPackAsset("venture.grid.03");
const nativeGridInner = genericPackAsset("venture.grid.04");
const nativeRibbon = genericPackAsset("venture.ribbon");
const nativeBack = uiAsset("venture.back");
const hasNativeGridFrame = Boolean(nativeGridCorner && nativeGridSide && nativeGridTop);

export type VentureCells = (number | null)[][];

export function isVentureGrid(value: unknown): value is VentureCells {
  return Array.isArray(value) && value.length === 8 && value.every((row: unknown) =>
    Array.isArray(row) && row.length === 8 && row.every((cell: unknown) =>
      cell === null || (typeof cell === "number" && Number.isInteger(cell) && cell >= 0)));
}

export function ventureOwnerColor(owner: number, native: boolean) {
  const colors = native ? TRODAIN_PLAYER_COLORS : PLAYER_COLORS;
  return colors[owner % colors.length];
}

export function VentureBack({ native }: { native?: boolean }) {
  if (native && nativeBack) {
    return <svg className="venture-native-tile" viewBox="0 0 32 32" aria-hidden="true">
      <image href={nativeBack} width="64" height="32" />
    </svg>;
  }
  return <svg className="venture-back" viewBox="0 0 80 80" aria-hidden="true"><path d="M14 68Q12 40 40 35Q68 40 66 68Z" fill="#7aa5bb" stroke="#31506a" strokeWidth="3"/><ellipse cx="40" cy="35" rx="21" ry="23" fill="#a2cfdd" stroke="#31506a" strokeWidth="3"/><path d="M16 20Q15 3 40 4Q65 3 64 20L68 25Q40 33 12 25Z" fill="#44738e" stroke="#31506a" strokeWidth="3"/><ellipse cx="32" cy="37" rx="4" ry="6" fill="white"/><ellipse cx="49" cy="37" rx="4" ry="6" fill="white"/><circle cx="33" cy="38" r="2" fill="#18354a"/><circle cx="48" cy="38" r="2" fill="#18354a"/><path d="M33 50Q40 55 47 50" fill="none" stroke="#31506a" strokeWidth="3"/></svg>;
}

const framePieces = [
  ["top-left", nativeGridCorner], ["top", nativeGridTop], ["top-right", nativeGridCorner],
  ["left", nativeGridSide], ["right", nativeGridSide],
  ["bottom-left", nativeGridCorner], ["bottom", nativeGridTop], ["bottom-right", nativeGridCorner],
] as const;

export function VentureGridFrame({ children, native }: { children: ReactNode; native: boolean }) {
  return <div className="venture-grid-panel" data-pane={native ? "w_board_00" : undefined}
    data-native-pieces={native && hasNativeGridFrame || undefined}
    style={native && nativeGridInner
      ? { "--venture-grid-inner-corner": `url("${nativeGridInner}")` } as CSSProperties : undefined}>
    {native && hasNativeGridFrame && <div className="venture-frame-pieces" aria-hidden="true">
      {framePieces.map(([position, url]) => <div key={position} data-piece={position}
        style={{ backgroundImage: `url("${url}")` }} />)}
    </div>}
    {children}
  </div>;
}

function BackdropGrid({ presentation, state, reveal, native }: {
  presentation: PresentationState;
  state?: GameState | null;
  reveal?: boolean;
  native: boolean;
}) {
  const cells = presentation.after?.venture_grid?.cells ?? state?.venture_grid?.cells;
  if (!isVentureGrid(cells)) return null;
  const row = presentation.data.row;
  const col = presentation.data.col;
  return <div className={`venture-grid-shell venture-reference-grid ${reveal ? "behind-card" : ""}`} aria-hidden="true">
    <VentureGridFrame native={native}>
      <div className="venture-grid-board">
        {cells.flatMap((owners, r) => owners.map((owner, c) => {
          const selected = Number.isInteger(row) && Number.isInteger(col)
            ? r === row && c === col
            : owner !== null && presentation.before?.venture_grid?.cells?.[r]?.[c] === null;
          return <div key={`${r}:${c}`} data-owner={owner ?? undefined}
            className={`venture-grid-cell ${owner === null ? "is-open" : "is-claimed"} ${selected ? "is-selected" : ""}`}
            style={owner === null ? undefined : { "--venture-owner-color": ventureOwnerColor(owner, native) } as CSSProperties}>
            <VentureBack native={native} />
            {selected && reveal && <b className="venture-selected-number">{presentation.data.card_id as number}</b>}
          </div>;
        }))}
      </div>
    </VentureGridFrame>
  </div>;
}

export function VentureSelectionResult({ presentation, native }: { presentation: PresentationState; native: boolean }) {
  return <div className={`venture-selection-result ${native ? "is-native-venture-grid" : ""}`}
    aria-label={`Player ${presentation.playerId} selected a venture card`}>
    <BackdropGrid presentation={presentation} native={native} />
  </div>;
}

function presentationAction(presentation: PresentationState, assignedPlayerId: number | null) {
  const owner = !presentation.requiresAcknowledgment || presentation.playerId === assignedPlayerId;
  return {
    enabled: owner && !presentation.acknowledgmentPending && presentation.canContinue !== false,
    label: owner ? "Continue" : `Waiting for Player ${presentation.playerId}`,
    hint: presentation.acknowledgmentPending ? "Continuing…"
      : !owner ? `Waiting for Player ${presentation.playerId}…`
      : presentation.canContinue === false ? "" : "Enter / Continue",
  };
}

function useVentureConfirm(enabled: boolean, onContinue: () => void) {
  useEffect(() => {
    function onKeyDown(event: KeyboardEvent) {
      if (document.body.dataset.gameplayHotkeysSuppressed === "true" ||
          event.altKey || event.ctrlKey || event.metaKey || !["Enter", " "].includes(event.key)) return;
      event.preventDefault();
      event.stopPropagation();
      if (enabled && !event.repeat) onContinue();
    }
    window.addEventListener("keydown", onKeyDown, true);
    return () => window.removeEventListener("keydown", onKeyDown, true);
  }, [enabled, onContinue]);
}

export function VentureCardResult({ presentation, assignedPlayerId, onContinue }: {
  presentation: PresentationState;
  assignedPlayerId: number | null;
  onContinue: () => void;
}) {
  const { enabled, label, hint } = presentationAction(presentation, assignedPlayerId);
  useVentureConfirm(enabled, onContinue);
  const luckyRoll = presentation.type === "lucky_roll_result";
  const message = String(presentation.data.message ??
    (luckyRoll ? `You rolled ${presentation.data.value} and received ${presentation.data.amount}G!` : ""));
  return <div className="venture-result-dialog" role="dialog" aria-modal="true"
    aria-label={luckyRoll ? "Lucky Roll result" : "Venture Card result"} data-phase={presentation.phase}>
    <NativeMessagePopup message={message} hint={hint} enabled={enabled} onContinue={onContinue}
      continueLabel={enabled ? "Continue from Venture Card result" : label} />
  </div>;
}
function CardArt({id}:{id:number}) {
  const die=<g><rect x="47" y="38" width="106" height="106" rx="18" fill="#fffdf0" stroke="#243a50" strokeWidth="5"/>{[[73,64],[127,64],[100,91],[73,118],[127,118]].map(([x,y])=><circle key={`${x}:${y}`} cx={x} cy={y} r="9" fill="#253749"/>)}</g>;
  return <svg className="venture-card-art" viewBox="0 0 200 210" aria-hidden="true">
    <circle cx="100" cy="100" r="86" fill="#c6dfec"/><path d="M100 8L120 68L183 38L143 95L194 134L129 130L136 194L100 143L56 193L65 128L7 132L57 96L20 40L79 68Z" fill="#fff5c0" opacity=".9"/>
    {id===1?<g fill="#f5c358" stroke="#644720" strokeWidth="4"><path d="M100 30L127 68H111V96H140V80L176 107L140 134V118H111V151H127L100 187L73 151H89V118H59V134L23 107L59 80V96H89V68H73Z"/></g>
    : id===2||id===4?<>{die}<text x="100" y="190" textAnchor="middle" fontSize="36" fontWeight="900" fill="#ae7724" stroke="#fff" strokeWidth="1">{id===4?"× 40":"ROLL!"}</text></>
    : id===3?<><ellipse cx="100" cy="127" rx="76" ry="35" fill="#724b9b" stroke="#d3b5ff" strokeWidth="9"/><ellipse cx="100" cy="127" rx="51" ry="19" fill="#1b3455"/><path d="M100 30L133 71H114V123H86V71H67Z" fill="#ffe298" stroke="#785628" strokeWidth="4"/><circle cx="35" cy="60" r="8" fill="#fff"/><circle cx="157" cy="45" r="6" fill="#fff"/></>
    : <g transform="translate(36 36) rotate(-7 64 67)"><rect width="128" height="140" rx="10" fill="#fffef4" stroke="#35516c" strokeWidth="4"/>{["♠","♥","♦","♣"].map((s,i)=><text key={s} x={i%2?92:35} y={i<2?64:120} fontSize="53" textAnchor="middle" fill={["#37a6da","#e45591","#e4b31f","#56a94b"][i]}>{s}</text>)}</g>}
  </svg>;
}
export function VentureCardReveal({ presentation, assignedPlayerId, onContinue, native = false, state }: {
  presentation: PresentationState;
  assignedPlayerId: number | null;
  onContinue: () => void;
  native?: boolean;
  state?: GameState | null;
}) {
  const id = Number(presentation.data.card_id);
  const { enabled, label, hint } = presentationAction(presentation, assignedPlayerId);
  useVentureConfirm(enabled, onContinue);
  const description = String(presentation.data.description ?? "");
  const art = native ? ventureCardFace(id) : undefined;
  return <div className={`venture-cinematic ${native ? "is-native-venture-grid is-native-venture-reveal" : ""}`}
    role="dialog" aria-modal="true" aria-labelledby="venture-card-title"
    data-phase={presentation.phase} data-source-layout={native ? "ui_game_027.brlyt" : undefined}>
    <BackdropGrid presentation={presentation} state={state} reveal native={native} />
    <article className="venture-tall-card" style={{ "--card-player": ventureOwnerColor(presentation.playerId, native) } as CSSProperties}>
      <div className="venture-number-ribbon" style={native && nativeRibbon
        ? { backgroundImage: `url("${nativeRibbon}")` } : undefined}>
        Card No. <strong>{Number.isFinite(id) ? id : "?"}</strong>
      </div>
      {art ? <img className="venture-card-art" src={art} alt="" /> : <CardArt id={id} />}
      <strong id="venture-card-title">{String(presentation.data.name ?? "Venture Card")}</strong>
      <span className="venture-card-recipient">Player {presentation.playerId}</span>
    </article>
    {native
      ? <NativeMessagePopup className="venture-explanation-native" message={description}
          hint={hint} enabled={enabled} continueLabel={enabled ? "Continue from Venture Card" : label} onContinue={onContinue} />
      : <button className="venture-explanation" disabled={!enabled} onClick={onContinue}
          aria-label={enabled ? "Continue from Venture Card" : label}>
          <span>{description}</span><small>{hint}</small>
        </button>}
  </div>;
}
