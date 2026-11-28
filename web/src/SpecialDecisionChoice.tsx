import { FinanceChoice } from "./FortuneStreetFinanceChoice";
import { NativeBitmapText } from "./NativeBitmapText";
import { readableType } from "./format";
import type { InputRequest } from "./protocol";
import { scriptDecisionOptions } from "./scriptDecision";
import { cannonTargetOptions } from "./cannonTargetSelection";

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
    prompt={request.type === "VACANT_PLOT_TYPE" ? "Choose a building type." : "Renovate this shop?"}
    actions={[
      ...labels.map(label => ({ label: readableType(label), choose: () => submit(label), disabled: pending })),
      ...(request.type === "RENOVATE" ? [{ label: "Skip", choose: () => submit(null), disabled: pending, back: true }] : []),
    ]}
  >
    <p className="native-special-choice-context">
      <NativeBitmapText text={request.type === "VACANT_PLOT_TYPE" ? "Build on the vacant plot" : "Choose an upgrade or skip"} referenceHeight={16} />
    </p>
  </FinanceChoice>;
}

export function CannonTargetChoice({ request, pending, submit }: {
  request: InputRequest;
  pending: boolean;
  submit: (value: unknown) => void;
}) {
  const targets = cannonTargetOptions(request.data.targets);
  return <FinanceChoice prompt="Choose a cannon target." actions={targets.map(target => ({
    label: target.label,
    choose: () => submit(target.playerId),
    disabled: pending,
  }))} />;
}
