import { useLayoutEffect, useRef, type ReactNode } from "react";
import { createPortal } from "react-dom";

/** The auction's WebGL actors and the other commerce panes share this 640×480 stage. */
export function CommerceStage({ label, className, layout, children }: {
  label: string; className: string; layout: string; children: ReactNode;
}) {
  const frame = useRef<HTMLDivElement>(null);
  useLayoutEffect(() => {
    const element = frame.current;
    if (!element) return;
    const fit = () => element.style.setProperty("--commerce-scale",
      String(Math.min(element.clientWidth / 640, element.clientHeight / 480)));
    fit();
    const observer = new ResizeObserver(fit);
    observer.observe(element);
    return () => observer.disconnect();
  }, []);
  return createPortal(<div ref={frame} className={`commerce-stage game-modal-scrim ${className}`}
    data-source-layout={layout} role="dialog" aria-modal="true" aria-label={label} data-ui-scope>
    <div className="native-finance-canvas">{children}</div>
  </div>, document.querySelector("main.app-shell") ?? document.body);
}
