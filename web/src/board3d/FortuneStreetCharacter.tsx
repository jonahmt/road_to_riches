import { useContext, useEffect, useRef, useState, type ReactNode } from "react";
import { useFrame } from "@react-three/fiber";
import { AnimationMixer, Group, LoopOnce, LoopRepeat, Object3D, type AnimationAction } from "three";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { clone as cloneSkinned } from "three/addons/utils/SkeletonUtils.js";
import { playbackSpeed as matchPlaybackSpeed } from "../playback";
import { TextureReadinessContext } from "./textures";
import {
  CASTLE_TRODAIN_CHARACTER_ROSTER,
  characterForPlayer,
  type FortuneStreetSeat,
} from "./fortuneStreetCharacterRoster";

// Eager URL modules avoid Vite's dev-server MIME issue with lazy GLB module imports.
// The binary remains lazy: GLTFLoader fetches it only after the component is mounted.
const characterUrls = import.meta.glob<string>(
  "../../../.runtime/fortune-street-characters/{ch_mii_01,ch_nt_ddk,ch_nt_ctr,ch_nt_dkk}.glb",
  { eager: true, query: "?url", import: "default" },
);
const headUrls = import.meta.glob<string>(
  "../../../.runtime/fortune-street-characters/guest-b-head.glb",
  { eager: true, query: "?url", import: "default" },
);
const defaultRoster = CASTLE_TRODAIN_CHARACTER_ROSTER;
const loader = new GLTFLoader();

export const fortuneStreetCharacterAssetsAvailable = (
  roster: readonly FortuneStreetSeat[] = defaultRoster,
) => roster.every(({ character }) => {
  const bodyExists = Object.keys(characterUrls).some((path) => path.endsWith(`/${character.modelKey}.glb`));
  const headExists = !character.headModelKey || Object.keys(headUrls).some((path) => path.endsWith(`/${character.headModelKey}.glb`));
  return bodyExists && headExists;
});

export type FortuneStreetCharacterProps = {
  playerId: number;
  stride?: { current: number };
  action?: FortuneStreetCharacterAction;
  reduced: boolean;
  fallback?: ReactNode;
  roster?: readonly FortuneStreetSeat[];
};

export type FortuneStreetCharacterAction = "waiting" | "dice_throw" | "dice_spinning" | "dice_rolled" | "celebrate";

/** Optional native skinned actor. A fallback supplied by the caller stays visible until its GLB loads. */
export function FortuneStreetCharacter({ playerId, stride, action, reduced, fallback = null, roster = defaultRoster }: FortuneStreetCharacterProps) {
  const character = characterForPlayer(playerId, roster);
  const pending = useContext(TextureReadinessContext);
  const nativeRoot = useRef<Group>(null);
  const mixer = useRef<AnimationMixer | null>(null);
  const idleAction = useRef<AnimationAction | null>(null);
  const runActions = useRef<AnimationAction[]>([]);
  const eventActions = useRef<Partial<Record<FortuneStreetCharacterAction, AnimationAction>>>({});
  const previousStride = useRef(-1);
  const runStep = useRef(-1);
  const previousAction = useRef<FortuneStreetCharacterAction | undefined>(undefined);
  const [isLoaded, setIsLoaded] = useState(false);
  const reducedMotion = useRef(reduced);
  reducedMotion.current = reduced;

  useEffect(() => {
    if (!character) return;
    const path = Object.keys(characterUrls).find((candidate) => candidate.endsWith(`/${character.modelKey}.glb`));
    const url = path ? characterUrls[path] : undefined;
    const headPath = character.headModelKey
      ? Object.keys(headUrls).find((candidate) => candidate.endsWith(`/${character.headModelKey}.glb`))
      : undefined;
    const headUrl = headPath ? headUrls[headPath] : undefined;
    if (!url || (character.headModelKey && !headUrl)) return;

    setIsLoaded(false);
    const ticket = {};
    pending?.add(ticket);
    let cancelled = false;
    let ticketReleased = false;
    const releaseTicket = () => {
      if (!ticketReleased) {
        ticketReleased = true;
        pending?.delete(ticket);
      }
    };
    loader.load(url, (gltf) => {
      if (cancelled || !nativeRoot.current) { releaseTicket(); return; }
      const actor = cloneSkinned(gltf.scene);
      actor.name = `native-character-${playerId}`;
      actor.scale.setScalar(character.scale ?? 0.1);
      actor.visible = !headUrl;
      nativeRoot.current.add(actor);
      const boneName = character.headBone ?? "HeadAttach";
      const attachment = headUrl ? findBone(actor, boneName) : null;
      if (headUrl && attachment) loader.load(headUrl, (headGltf) => {
          if (cancelled || !nativeRoot.current) return;
          const head = headGltf.scene;
          head.name = `native-character-head-${playerId}`;
          head.scale.setScalar(character.headScale ?? 1);
          if (character.headPosition) head.position.set(...character.headPosition);
          attachment.add(head);
          actor.visible = true;
          setIsLoaded(true);
          releaseTicket();
        }, undefined, () => {
          if (cancelled) { releaseTicket(); return; }
          if (actor.parent) actor.parent.remove(actor);
          setIsLoaded(false);
          releaseTicket();
        });
      else if (headUrl) {
        nativeRoot.current.remove(actor);
        setIsLoaded(false);
        releaseTicket();
        return;
      }
      const animationMixer = new AnimationMixer(actor);
      const idle = gltf.animations.find((clip) => clip.name === (character.idleClip ?? "idle"));
      const runNames = [character.runClip ?? "run", character.alternateRunClip].filter((name): name is string => !!name);
      const runs = runNames.map((name) => gltf.animations.find((clip) => clip.name === name))
        .filter((clip): clip is typeof gltf.animations[number] => !!clip);
      const eventClips: Array<[FortuneStreetCharacterAction, string | undefined]> = [
        ["waiting", character.waitClip],
        ["dice_throw", character.diceThrowClip],
        ["dice_spinning", character.diceSpinningClip],
        ["dice_rolled", character.diceRolledClip],
        ["celebrate", character.celebrateClip],
      ];
      const eventActionsByType: Partial<Record<FortuneStreetCharacterAction, AnimationAction>> = {};
      for (const [type, name] of eventClips) {
        const clip = name ? gltf.animations.find((candidate) => candidate.name === name) : undefined;
        if (clip) eventActionsByType[type] = configure(animationMixer.clipAction(clip),
          type === "dice_throw" || type === "dice_rolled" || type === "celebrate");
      }
      idleAction.current = idle ? configure(animationMixer.clipAction(idle)) : null;
      runActions.current = runs.map((clip) => configure(animationMixer.clipAction(clip)));
      eventActions.current = eventActionsByType;
      previousStride.current = -1;
      runStep.current = -1;
      previousAction.current = undefined;
      mixer.current = animationMixer;
      if (!headUrl) { setIsLoaded(true); releaseTicket(); }
      chooseAction(stride?.current ?? -1, reducedMotion.current, idleAction.current,
        runActions.current[0] ?? null, runActions.current, undefined,
        Object.values(eventActions.current).filter((candidate): candidate is AnimationAction => !!candidate));
    }, undefined, () => {
      // A clean checkout has no ignored art directory; caller's existing figure remains the fallback.
      if (cancelled) { releaseTicket(); return; }
      setIsLoaded(false);
      releaseTicket();
    });

    return () => {
      cancelled = true;
      mixer.current?.stopAllAction();
      mixer.current = null;
      idleAction.current = null;
      runActions.current = [];
      eventActions.current = {};
      releaseTicket();
      if (nativeRoot.current) nativeRoot.current.clear();
    };
  }, [character?.modelKey, character?.scale, character?.headModelKey, character?.headBone,
    character?.headScale, character?.headPosition, pending]);

  useFrame((_, delta) => {
    const activeMixer = mixer.current;
    if (!activeMixer) return;
    const currentStride = stride?.current ?? -1;
    if (currentStride >= 0 && previousStride.current < 0) runStep.current++;
    previousStride.current = currentStride >= 0 ? currentStride : -1;
    if (action !== previousAction.current) {
      if (action === "dice_spinning") eventActions.current.dice_throw?.stop();
      previousAction.current = action;
    }
    const runIndex = runStep.current >= 0 ? runStep.current % Math.max(1, runActions.current.length) : 0;
    const runAction = runActions.current[runIndex] ?? null;
    let eventAction = action ? eventActions.current[action] : undefined;
    if (action === "dice_spinning") {
      const throwAction = eventActions.current.dice_throw;
      eventAction = throwAction && (!throwAction.paused || throwAction.isRunning())
        ? throwAction : eventActions.current.dice_spinning;
    }
    if (action === "waiting" && currentStride >= 0) eventAction = undefined;
    const specialActions = Object.values(eventActions.current).filter((candidate): candidate is AnimationAction => !!candidate);
    chooseAction(currentStride, reducedMotion.current, idleAction.current, runAction,
      runActions.current, eventAction, specialActions);
    if (!reducedMotion.current) activeMixer.update(delta * matchPlaybackSpeed());
  });

  if (!character) return <>{fallback}</>;
  return <group>
    {!isLoaded && fallback}
    <group ref={nativeRoot} />
  </group>;
}

function configure(action: AnimationAction, once = false) {
  action.setLoop(once ? LoopOnce : LoopRepeat, once ? 1 : Infinity);
  action.clampWhenFinished = once;
  action.enabled = true;
  action.setEffectiveWeight(0);
  return action;
}

function chooseAction(
  stride: number,
  reduced: boolean,
  idle: AnimationAction | null,
  run: AnimationAction | null,
  allRuns: AnimationAction[] = [run].filter((action): action is AnimationAction => !!action),
  special?: AnimationAction,
  allSpecial: AnimationAction[] = [],
) {
  if (reduced) {
    idle?.stop();
    allRuns.forEach((action) => action.stop());
    allSpecial.forEach((action) => action.stop());
    return;
  }
  const shouldRun = stride >= 0 && run;
  const next = special ?? (shouldRun ? run : idle ?? run);
  if (next && !next.isRunning() && !(next.clampWhenFinished && next.paused)) {
    next.reset().setEffectiveWeight(1).setEffectiveTimeScale(1).play();
  }
  if (next) next.setEffectiveTimeScale(1);
  if (idle && idle !== next) idle.stop();
  for (const action of allRuns) if (action !== next) action.stop();
  for (const action of allSpecial) if (action !== next) action.stop();
  if (next && next === run && shouldRun) run.setEffectiveTimeScale(1.15);
}

function findBone(root: Object3D, name: string): Object3D | null {
  let found: Object3D | null = null;
  root.traverse((node) => {
    if ((node as Object3D & { isBone?: boolean }).isBone && node.name === name) found = node;
  });
  return found;
}
