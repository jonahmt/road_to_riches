import { useEffect, useState } from "react";
import { Group } from "three";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { applyFortuneStreetMaterials, type FortuneStreetMaterialManifest } from "./FortuneStreetMaterial";
import { loadPackJson, suitMaterialManifest, suitModel } from "../assets/board3dAssetPack";

type HeartAsset = "tile" | "marker";

// Vite resolves local URL strings at build time; GLTFLoader fetches the binary
// models only when a native heart is first rendered. Clean checkouts have no matches.
const tileUrl = suitModel("heart", "tile");
const markerUrl = suitModel("heart", "marker");
const manifestUrl = suitMaterialManifest();
export const hasLocalFortuneStreetHeartAssets = Boolean(tileUrl && markerUrl);

let sharedModels: Promise<Record<HeartAsset, Group>> | undefined;

async function loadModels(): Promise<Record<HeartAsset, Group>> {
  if (!sharedModels) {
    sharedModels = (async () => {
      if (!tileUrl || !markerUrl) throw new Error("Local heart assets are unavailable");
      const manifest = manifestUrl ? await loadPackJson<FortuneStreetMaterialManifest>(manifestUrl) : undefined;
      const loader = new GLTFLoader();
      const [tile, marker] = await Promise.all([
        loader.loadAsync(tileUrl), loader.loadAsync(markerUrl),
      ]);
      if (manifest) await Promise.all([applyFortuneStreetMaterials(tile.scene, manifest), applyFortuneStreetMaterials(marker.scene, manifest)]);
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
