import { FinanceChoice } from "./FortuneStreetFinanceChoice";
import { NativeBitmapText } from "./NativeBitmapText";
import { readableType } from "./format";
import type { InputRequest } from "./protocol";
import { scriptDecisionOptions } from "./scriptDecision";
import { cannonTargetOptions } from "./cannonTargetSelection";
import { characterForPlayer } from "./board3d/fortuneStreetCharacterRoster";
import { PlayerPortrait } from "./board3d/PlayerPortrait";
import { nativePlayerPortrait } from "./nativeGameUiAssets";
import { TRODAIN_PLAYER_COLORS } from "./fortuneStreetBoard";
import type { GameState } from "./protocol";
import "./specialDecisionChoice.css";

const vacantPlotLabels: Record<string, string> = {
  VP_CHECKPOINT: "Checkpoint", VP_CIRCUS: "Circus tent", VP_BALLOONPORT: "Balloonport",
  VP_TAX_OFFICE: "Tax office", VP_HOME: "Your home", VP_ESTATE_AGENCY: "Estate agency",
  VP_THREE_STAR_SHOP: "3-star shop",
};
const vacantPlotLabel = (value: string) => vacantPlotLabels[value] ?? readableType(value.replace(/^VP_/, ""));

export function SpecialDecisionChoice({ request, pending, submit }: {
  request: InputRequest;
  pending: boolean;
  submit: (value: unknown) => void;
}) {
  if (request.type === "SCRIPT_DECISION") {
    const options = scriptDecisionOptions(request.data.options);
    return <FinanceChoice prompt={String(request.data.prompt ?? "Make a choice.")} actions={options.map(option => ({
      label: option.label,
      choose: () => submit(option.value),
      disabled: pending,
    }))} />;
  }

  const options = Array.isArray(request.data.options) ? request.data.options : [];
  const labels = options.map(option => String(option));
  return <FinanceChoice
    prompt={request.type === "VACANT_PLOT_TYPE" ? "Build what?" : "Renovate into what?"}
    actions={[
      ...labels.map(label => ({ label: vacantPlotLabel(label), choose: () => submit(label), disabled: pending })),
      ...(request.type === "RENOVATE" ? [{ label: "Skip", choose: () => submit(null), disabled: pending, back: true }] : []),
    ]}
  >
    {request.type === "VACANT_PLOT_TYPE" && <p className="native-special-choice-context">
      <NativeBitmapText text="Build on the vacant land?" referenceHeight={16} />
    </p>}
  </FinanceChoice>;
}

export function CannonTargetChoice({ request, state, pending, submit }: {
  request: InputRequest;
  state: GameState;
  pending: boolean;
  submit: (value: unknown) => void;
}) {
  const targets = cannonTargetOptions(request.data.targets);
  return <section className="native-cannon-choice" role="dialog" aria-modal="true" aria-labelledby="native-cannon-prompt" data-ui-scope>
    <h2 className="wii-message-strip" id="native-cannon-prompt"><NativeBitmapText text="Target who?" referenceHeight={20}/></h2>
    <div className="native-cannon-targets">{targets.map(target => {
      const identity = characterForPlayer(target.playerId);
      const portrait = nativePlayerPortrait(identity?.portraitKey);
      const player = state.players.find(candidate => candidate.player_id === target.playerId);
      return <button type="button" key={target.playerId} disabled={pending} onClick={() => submit(target.playerId)}>
        <span className="native-cannon-portrait">{portrait ? <img src={portrait} alt=""/> :
          <PlayerPortrait color={TRODAIN_PLAYER_COLORS[target.playerId % TRODAIN_PLAYER_COLORS.length]} playerId={target.playerId}/>}</span>
        <strong><NativeBitmapText text={identity?.displayName ?? `Player ${target.playerId + 1}`} referenceHeight={18}/></strong>
        <small><NativeBitmapText text={`Square ${player?.position ?? target.position}`} referenceHeight={14}/></small>
      </button>;
    })}</div>
  </section>;
}
