import { useLayoutEffect, useRef, useState } from "react";
import { installUiKeyboardNavigation } from "./uiKeyboardNavigation";
import "./uiKeyboardNavigation.css";

export function UiKeyboardNavigation({ showHelp, onToggleSpeed }: { showHelp: boolean; onToggleSpeed: () => void }) {
  const anchor = useRef<HTMLDivElement>(null);
  const [help, setHelp] = useState("");
  useLayoutEffect(() => {
    const root = anchor.current?.closest<HTMLElement>('main');
    if (root) return installUiKeyboardNavigation(root, setHelp, onToggleSpeed);
  }, [onToggleSpeed]);
  return <div ref={anchor} className="ui-navigation-help" role="status" hidden={!showHelp || !help}>{help}</div>;
}
