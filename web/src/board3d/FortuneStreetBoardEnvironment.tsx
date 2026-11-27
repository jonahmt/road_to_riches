import { useContext, useEffect, useMemo, useRef, useState, type ReactNode } from "react";
import { useFrame } from "@react-three/fiber";
import { AnimationMixer, LoopOnce, LoopRepeat } from "three";
import { GLTFLoader, type GLTF } from "three/addons/loaders/GLTFLoader.js";
import { clone } from "three/addons/utils/SkeletonUtils.js";
import { playbackSpeed } from "../playback";
import { FORTUNE_STREET_BOARD_UNITS_PER_NATIVE_UNIT } from "./fortuneStreetGameCamera";
import { bindSceneMaterialAnimations, type SceneMaterialAnimations } from "./fortuneStreetSceneAnimation";
import { applyFortuneStreetMaterials, type FortuneStreetMaterialManifest } from "./FortuneStreetMaterial";
import type { Point3 } from "./geometry";
import { TextureReadinessContext } from "./textures";

interface Transform {
  position: Point3;
  rotationDegrees: Point3;
  scale: Point3;
}

interface SceneAnimation {
  type: string;
  source: string;
  speed: number;
  startFrame: number;
  loop: boolean;
}

interface Placement extends Transform {
  name: string;
  model: string;
  timeline: string;
  url: string;
  animations: SceneAnimation[];
}

interface SceneManifest extends SceneMaterialAnimations {
  schemaVersion: number;
  objects: Placement[];
  boardOrigin: Point3;
  sceneTransform: Transform;
  animationFrameRate: number;
}

const manifests = import.meta.glob<SceneManifest>(
  "../../../.runtime/fortune-street-board-scene/scene.json",
  { import: "default" },
);
const materialManifests = import.meta.glob<FortuneStreetMaterialManifest>(
  "../../../.runtime/fortune-street-board-scene/materials.json",
  { import: "default" },
);
const urls = import.meta.glob<string>(
  "../../../.runtime/fortune-street-board-scene/model-*.glb",
  { query: "?url", import: "default", eager: true },
);
const readManifest: (() => Promise<SceneManifest>) | undefined = Object.values(manifests).at(0);
const modelUrls = new Map(Object.entries(urls).map(([path, url]) => [path.split("/").at(-1), url]));

export const hasFortuneStreetBoardEnvironment = Boolean(readManifest && modelUrls.size);

interface Environment {
  manifest: SceneManifest;
  models: Map<string, GLTF>;
}

let environmentPromise: Promise<Environment> | undefined;

function loadEnvironment() {
  if (!readManifest) return Promise.reject(new Error("Local scene manifest is unavailable"));
  if (!environmentPromise) {
    environmentPromise = (async () => {
      const manifest = await readManifest();
      if (manifest.schemaVersion !== 1 || !manifest.objects.length) {
        throw new Error("Unsupported Fortune Street scene manifest");
      }
      const loader = new GLTFLoader();
      const entries = await Promise.all([...new Set(manifest.objects.map((object) => object.url))]
        .map(async (fileName) => {
          const url = modelUrls.get(fileName);
          if (!url) throw new Error(`Missing scene model ${fileName}`);
          return [fileName, await loader.loadAsync(url)] as const;
        }));
      const materialManifest = await Object.values(materialManifests).at(0)?.().catch(() => undefined);
      if (materialManifest?.schemaVersion === 1) {
        await Promise.all(entries.map(async ([fileName, gltf]) => {
          const placements = manifest.objects.filter((placement) => placement.url === fileName);
          const srtMaterials = new Set<string>();
          const colorMaterials = new Set<string>();
          for (const placement of placements) {
            for (const { type, source } of placement.animations) {
              if (type === "TLRtsa") {
                Object.keys(manifest.textureAnimations?.[source]?.materials ?? {})
                  .forEach((name) => srtMaterials.add(name));
              } else if (type === "TLRcla") {
                Object.keys(manifest.colorAnimations?.[source]?.materials ?? {})
                  .forEach((name) => colorMaterials.add(name));
              }
            }
          }
          await applyFortuneStreetMaterials(gltf.scene, materialManifest, placements[0].model, {},
            { srtMaterials, colorMaterials });
        }));
      }
      return { manifest, models: new Map(entries) };
    })().catch((error: unknown) => {
      environmentPromise = undefined;
      throw error;
    });
  }
  return environmentPromise;
}

const DEGREES_TO_RADIANS = Math.PI / 180;

function SceneModel({ source, placement, manifest }: {
  source: GLTF; placement: Placement; manifest: SceneManifest;
}) {
  const frameRate = manifest.animationFrameRate;
  const instance = useMemo(() => clone(source.scene), [source]);
  const mixer = useMemo(() => new AnimationMixer(instance), [instance]);
  const settings = placement.animations.find(({ type, source }) =>
    type === "TLCharaAnim" && source.endsWith(".rcha"));
  const clipName = settings?.source.slice(0, -5);
  const clip = source.animations.find((animation) => animation.name === clipName);
  useEffect(() => {
    if (!settings || !clip || !(frameRate > 0)) return;
    const action = mixer.clipAction(clip);
    action.setLoop(settings.loop ? LoopRepeat : LoopOnce, settings.loop ? Infinity : 1);
    action.clampWhenFinished = !settings.loop;
    action.setEffectiveTimeScale(settings.speed);
    action.play();
    action.time = Math.min(Math.max(0, settings.startFrame) / frameRate, clip.duration);
    mixer.update(0);
    return () => { mixer.stopAllAction(); mixer.uncacheRoot(instance); };
  }, [clip, frameRate, instance, mixer, settings]);
  const materialPlayback = useRef<ReturnType<typeof bindSceneMaterialAnimations> | null>(null);
  const seconds = useRef(0);
  useEffect(() => {
    const textureSetting = placement.animations.find(({ type }) => type === "TLRtsa");
    const colorSetting = placement.animations.find(({ type }) => type === "TLRcla");
    const textureAnimation = textureSetting && manifest.textureAnimations?.[textureSetting.source];
    const colorAnimation = colorSetting && manifest.colorAnimations?.[colorSetting.source];
    if (!textureAnimation && !colorAnimation) return;
    const bindings = bindSceneMaterialAnimations(
      instance,
      textureAnimation && textureSetting && { setting: textureSetting, animation: textureAnimation },
      colorAnimation && colorSetting && { setting: colorSetting, animation: colorAnimation },
      frameRate,
    );
    seconds.current = 0;
    materialPlayback.current = bindings;
    bindings.sample(0);
    return () => {
      materialPlayback.current = null;
      bindings.dispose();
    };
  }, [frameRate, instance, manifest, placement]);
  useFrame((_, delta) => {
    if (materialPlayback.current) {
      seconds.current += delta * playbackSpeed();
      materialPlayback.current.sample(seconds.current);
    }
    if (clip && settings?.speed) mixer.update(delta * playbackSpeed());
  });

  const [x, y, z] = placement.rotationDegrees.map((degrees) => degrees * DEGREES_TO_RADIANS);
  return (
    <group name={placement.name} position={placement.position}
      rotation={[x, y, z, "ZYX"]} scale={placement.scale}>
      <primitive object={instance} />
    </group>
  );
}

function EnvironmentScene({ environment }: { environment: Environment }) {
  const { manifest, models } = environment;
  const transform = manifest.sceneTransform;
  const [x, y, z] = transform.rotationDegrees.map((degrees) => degrees * DEGREES_TO_RADIANS);
  return (
    <group name="local-board-environment" position={manifest.boardOrigin}
      scale={FORTUNE_STREET_BOARD_UNITS_PER_NATIVE_UNIT}>
      <group position={transform.position} rotation={[x, y, z, "ZYX"]} scale={transform.scale}>
        {manifest.objects.map((placement, index) => (
          <SceneModel key={`${placement.timeline}:${placement.name}:${index}`} placement={placement}
            manifest={manifest} source={models.get(placement.url)!} />
        ))}
      </group>
    </group>
  );
}

export function FortuneStreetBoardEnvironment({ onReady, fallback }: {
  onReady?: () => void;
  fallback?: ReactNode;
} = {}) {
  const [environment, setEnvironment] = useState<Environment | null>(null);
  const [failed, setFailed] = useState(false);
  const pending = useContext(TextureReadinessContext);
  useEffect(() => {
    if (!hasFortuneStreetBoardEnvironment) return;
    let active = true;
    const ticket = {};
    pending?.add(ticket);
    void loadEnvironment().then((result) => {
      if (!active) return;
      setEnvironment(result);
      onReady?.();
    }).catch((error: unknown) => {
      console.info("Local Fortune Street scene unavailable.", error);
      if (active) setFailed(true);
    }).finally(() => pending?.delete(ticket));
    return () => {
      active = false;
      pending?.delete(ticket);
    };
  }, [onReady, pending]);
  return environment ? <EnvironmentScene environment={environment} />
    : failed || !hasFortuneStreetBoardEnvironment ? fallback ?? null : null;
}
