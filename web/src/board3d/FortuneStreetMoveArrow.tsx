import { useEffect, useRef, useState, type ReactNode } from "react";
import { useFrame } from "@react-three/fiber";
import { AnimationMixer, type Object3D, Mesh, MeshBasicMaterial, SRGBColorSpace, TextureLoader } from "three";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { clone } from "three/addons/utils/SkeletonUtils.js";
import { TRODAIN_PLAYER_PALETTES } from "../fortuneStreetBoard";
import { playbackSpeed } from "../playback";

const models = import.meta.glob<string>("../../../.runtime/fortune-street-trodain/obj_ui_game_039.glb", {
  query: "?url", eager: true, import: "default",
});
const colors = import.meta.glob<string>("../../../.runtime/fortune-street-trodain/obj_ui_cursor_*.png", {
  query: "?url", eager: true, import: "default",
});
const modelUrl = Object.values(models).at(0);
const paletteUrls = new Map(Object.entries(colors).map(([path, url]) => [path.split("/").at(-1), url]));
const modelsByPalette = new Map<number, ReturnType<typeof loadArrow>>();
const loader = new GLTFLoader();
const textures = new TextureLoader();
let source: ReturnType<GLTFLoader["loadAsync"]> | undefined;

async function loadArrow(palette: number) {
  const textureUrl = paletteUrls.get(`obj_ui_cursor_${String(palette).padStart(2, "0")}.png`);
  if (!modelUrl || !textureUrl) throw new Error("Missing local movement arrow");
  source ??= loader.loadAsync(modelUrl).catch(error => { source = undefined; throw error; });
  const [gltf, map] = await Promise.all([source, textures.loadAsync(textureUrl)]);
  map.colorSpace = SRGBColorSpace;
  map.flipY = false;
  const model = clone(gltf.scene);
  model.traverse(item => {
    if (!(item instanceof Mesh)) return;
    const materials = Array.isArray(item.material) ? item.material : [item.material];
    const replacements = materials.map(original => {
      const material = original.clone() as MeshBasicMaterial;
      material.map = map;
      material.depthWrite = false;
      material.depthTest = false;
      return material;
    });
    item.material = Array.isArray(item.material) ? replacements : replacements[0];
    item.renderOrder = 1000;
  });
  return { model, clip: gltf.animations[0] };
}

export function FortuneStreetMoveArrow({ playerId, reduced, fallback }: {
  playerId: number; reduced: boolean; fallback: ReactNode;
}) {
  const [actor, setActor] = useState<Object3D>();
  const mixer = useRef<AnimationMixer | undefined>(undefined);
  useEffect(() => {
    if (!modelUrl) return;
    const palette = TRODAIN_PLAYER_PALETTES[playerId] ?? 2;
    let request = modelsByPalette.get(palette);
    if (!request) {
      request = loadArrow(palette);
      modelsByPalette.set(palette, request);
      request.catch(() => modelsByPalette.delete(palette));
    }
    let active = true;
    let instance: Object3D | undefined;
    void request.then(({ model, clip }) => {
      if (!active) return;
      instance = clone(model);
      if (clip) {
        mixer.current = new AnimationMixer(instance);
        mixer.current.clipAction(clip).play();
        mixer.current.update(0);
      }
      setActor(instance);
    }).catch(() => { if (active) setActor(undefined); });
    return () => {
      active = false;
      if (instance && mixer.current) {
        mixer.current.stopAllAction();
        mixer.current.uncacheRoot(instance);
      }
      mixer.current = undefined;
    };
  }, [playerId]);
  useFrame((_, delta) => { if (!reduced) mixer.current?.update(delta * playbackSpeed()); });
  return actor ? <group name="native-movement-arrow" scale={0.4}><primitive object={actor} /></group> : fallback;
}
