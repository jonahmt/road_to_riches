import { useEffect, useState } from "react";
import { Group } from "three";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { applyFortuneStreetMaterials, type FortuneStreetMaterialManifest } from "./FortuneStreetMaterial";

type HeartAsset = "tile" | "marker";

// Vite resolves local URL strings at build time; GLTFLoader fetches the binary
// models only when a native heart is first rendered. Clean checkouts have no matches.
const modelModules = import.meta.glob<string>("../../../.runtime/fortune-street-models/{obj_mass_heart01,obj_mark_heart01}.glb", {
  query: "?url", import: "default", eager: true,
});
const manifestModules = import.meta.glob<FortuneStreetMaterialManifest>("../../../.runtime/fortune-street-materials/materials.json", {
  import: "default",
});
const tileUrl = Object.entries(modelModules).find(([key]) => key.endsWith("obj_mass_heart01.glb"))?.[1];
const markerUrl = Object.entries(modelModules).find(([key]) => key.endsWith("obj_mark_heart01.glb"))?.[1];
const loadManifest = Object.values(manifestModules)[0];
export const hasLocalFortuneStreetHeartAssets = Boolean(tileUrl && markerUrl && loadManifest);

let sharedModels: Promise<Record<HeartAsset, Group>> | undefined;

async function loadModels(): Promise<Record<HeartAsset, Group>> {
  if (!sharedModels) {
    sharedModels = (async () => {
      if (!tileUrl || !markerUrl || !loadManifest) throw new Error("Local Fortune Street heart assets are unavailable");
      const manifest = await loadManifest();
      const loader = new GLTFLoader();
      const [tile, marker] = await Promise.all([
        loader.loadAsync(tileUrl), loader.loadAsync(markerUrl),
      ]);
      await Promise.all([
        applyFortuneStreetMaterials(tile.scene, manifest),
        applyFortuneStreetMaterials(marker.scene, manifest),
      ]);
      return { tile: tile.scene, marker: marker.scene };
    })().catch((error: unknown) => {
      // Permit another attempt after a transient local dev-server or GPU failure.
      sharedModels = undefined;
      throw error;
    });
  }
  return sharedModels;
}

export function FortuneStreetHeart({ asset, onReady }: { asset: HeartAsset; onReady?: () => void }) {
  const [model, setModel] = useState<Group | null>(null);
  useEffect(() => {
    if (!hasLocalFortuneStreetHeartAssets) return;
    let mounted = true;
    void loadModels().then((models) => {
      if (!mounted) return;
      setModel(models[asset].clone(true));
      onReady?.();
    }).catch((error: unknown) => {
      console.info("Native Fortune Street heart asset unavailable; using board artwork fallback.", error);
    });
    return () => { mounted = false; };
  }, [asset, onReady]);
  if (!model) return null;
  return <primitive object={model} scale={0.4} />;
}
