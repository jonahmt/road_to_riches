import { gameClock } from "./gameClock.ts";

// Changing the playback rate preserves the position of running CSS animations
// and scales their delays, including the die's timed handoff to the HUD.
export function bindAnimationSpeed(root: HTMLElement) {
  if (typeof root.getAnimations !== "function") return () => {};

  function retime(target: Element, subtree: boolean) {
    for (const animation of target.getAnimations({ subtree })) {
      if (animation.playbackRate !== gameClock.speed) animation.playbackRate = gameClock.speed;
    }
  }

  // Include animations still in their delay phase. Ignore per-frame transforms
  // and text counter updates so there is no need to scan the board every frame.
  const observer = new MutationObserver(records => {
    if (records.some(record => record.type === "attributes" ||
      Array.from(record.addedNodes).some(node => node.nodeType === 1))) retime(root, true);
  });
  function onStart(event: Event) {
    if (gameClock.speed !== 1 && event.target instanceof Element) retime(event.target, false);
  }
  function update() {
    observer.disconnect();
    retime(root, true);
    if (gameClock.speed !== 1) observer.observe(root, {
      subtree: true, childList: true, attributes: true,
      attributeFilter: ["class", "hidden", "open", "data-stage", "data-phase", "data-view"],
    });
  }
  update();
  const unsubscribe = gameClock.subscribe(update);
  root.addEventListener("animationstart", onStart, true);
  root.addEventListener("transitionrun", onStart, true);
  return () => {
    unsubscribe();
    observer.disconnect();
    root.removeEventListener("animationstart", onStart, true);
    root.removeEventListener("transitionrun", onStart, true);
  };
}
