import { useContext, useEffect, useMemo, useRef, useState, type ReactNode } from "react";
import { useFrame } from "@react-three/fiber";
import { Group, Mesh, Vector3 } from "three";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { fortuneStreetShopRank, TRODAIN_PLAYER_PALETTES } from "../fortuneStreetBoard";
import type { SquareInfo } from "../protocol";
import { applyFortuneStreetMaterials, type FortuneStreetMaterialManifest } from "./FortuneStreetMaterial";
import { TILE_TOP } from "./geometry";
import { TextureReadinessContext } from "./textures";

const files = import.meta.glob<string>("../../../.runtime/fortune-street-trodain/*.glb", {
  query: "?url", eager: true, import: "default",
});
const urls = new Map(Object.entries(files).map(([path, url]) => [path.split("/").pop()!.slice(0, -4), url]));
const manifestFiles = import.meta.glob<FortuneStreetMaterialManifest>("../../../.runtime/fortune-street-trodain/materials.json", { import: "default" });
const readManifest = Object.values(manifestFiles)[0];
let manifest: Promise<FortuneStreetMaterialManifest> | undefined;
const loader = new GLTFLoader();
const originals = new Map<string, Promise<Group>>();
const appearances = new Map<string, Promise<Group>>();

export const hasNativeBoardObjects = urls.has("obj_mass_normal01") && !!readManifest;

function sourceModel(name: string) {
  let promise = originals.get(name);
  if (!promise) {
    const url = urls.get(name);
    if (!url) throw new Error("Missing native board object " + name);
    promise = loader.loadAsync(url).then(gltf => gltf.scene);
    originals.set(name, promise);
    promise.catch(() => originals.delete(name));
  }
  return promise;
}

export function nativeBoardModel(name: string, owner = -1, district = -1) {
  const key = [name, owner, district].join("/");
  let promise = appearances.get(key);
  if (!promise) {
    manifest ??= readManifest().catch(error => { manifest = undefined; throw error; });
    promise = Promise.all([sourceModel(name), manifest]).then(async ([original, materialData]) => {
      const group = original.clone(true);
      // The Wii uses a neutral texture at index zero. The roster selects each original player palette.
      const ownerPalette = TRODAIN_PLAYER_PALETTES[owner] ?? 0;
      const withPalette = (base: string, index: number) => base + "." + String(index).padStart(2, "0");
      const overrides: Record<string, string> = {};
      if (name === "obj_mass_normal01") {
        overrides["Is01_body_00.00"] = withPalette("Is01_body_00", ownerPalette);
        overrides["obj_color_00.00"] = withPalette("obj_color_00", district + 1);
      } else if (name.startsWith("obj_build01_")) {
        overrides[name + ".00"] = withPalette(name, ownerPalette);
      }
      await applyFortuneStreetMaterials(group, materialData, name, overrides);
      group.name = name;
      return group;
    });
    appearances.set(key, promise);
    promise.catch(() => appearances.delete(key));
  }
  return promise;
}

const fixed: Record<string, [string, string?]> = {
  BANK: ["obj_mass_bank01", "obj_bld_bank01"],
  ARCADE: ["obj_mass_casino01", "obj_bld_casino01_ja"],
  VENTURE: ["obj_mass_chance01", "obj_mark_card01"],
  BOON: ["obj_mass_lucky01"],
  TAKE_A_BREAK: ["obj_mass_holiday01"],
};
const suits: Record<string, string> = { HEART: "heart", DIAMOND: "diamond", SPADE: "spade", CLUB: "clover" };

function squareModels(square: SquareInfo, price: number) {
  if (square.type === "SHOP") {
    // The six bounds in Gm::Place::RankTable select the seven shop models.
    const tier = fortuneStreetShopRank(square.property_owner === null ? square.shop_base_rent ?? 0 : price);
    const building = "obj_build01_0" + tier;
    return ["obj_mass_normal01", building, square.property_owner === null ? "obj_board01" : "obj_price01"];
  }
  if (square.type === "SUIT") {
    const suit = suits[square.suit ?? ""];
    return ["obj_mass_" + suit + "01", "obj_mark_" + suit + "01"];
  }
  return fixed[square.type] ?? [];
}

function priceDigits(model: Group, amount: number) {
  const value = Math.max(0, Math.floor(amount)).toString();
  const ownedGeometry = [];
  for (const item of model.getObjectsByProperty("type", "Mesh")) {
    const mesh = item as Mesh;
    const material = Array.isArray(mesh.material) ? mesh.material[0] : mesh.material;
    const numberMaterial = /^mat_number(\d+)$/.exec(material.name);
    if (!numberMaterial) continue;
    const place = Number(numberMaterial[1]);
    const digit = value.at(-place);
    mesh.visible = digit !== undefined;
    if (!digit) continue;
    mesh.geometry = mesh.geometry.clone();
    ownedGeometry.push(mesh.geometry);
    const uv = mesh.geometry.getAttribute("uv");
    for (let i = 0; i < uv.count; i++) uv.setX(i, uv.getX(i) + Number(digit) / 16);
  }
  return ownedGeometry;
}

export function NativeBoardTile({ square, price, occupied, reduced, anchor, fallback }: {
  square: SquareInfo; price: number; occupied: boolean; reduced: boolean;
  anchor: () => HTMLSpanElement | undefined; fallback: ReactNode;
}) {
  const [floor = "", object = "", digits = ""] = squareModels(square, price);
  const closed = square.property_owner !== null && square.statuses.some(status => status.type === "closed");
  const pending = useContext(TextureReadinessContext);
  const owner = square.property_owner ?? -1, district = square.property_district ?? -1;
  const [loaded, setLoaded] = useState<{ floor: Group; object?: Group; digits?: Group; closedSign?: Group }>();
  const mark = useRef<Group>(null);
  const point = useMemo(() => new Vector3(), []);
  useEffect(() => {
    if (!floor) return;
    let mounted = true;
    const ticket = {};
    pending?.add(ticket);
    Promise.all([nativeBoardModel(floor, owner, district), object ? nativeBoardModel(object, owner) : undefined,
      digits ? nativeBoardModel(digits) : undefined, closed ? nativeBoardModel("obj_sign01_ja") : undefined]).then(([f, o, d, sign]) => {
      if (mounted) setLoaded({ floor: f.clone(true), object: o?.clone(true), digits: d, closedSign: sign?.clone(true) });
    }).catch(error => {
      if (mounted) { setLoaded(undefined); console.warn("Unable to load native board square", error); }
    }).finally(() => pending?.delete(ticket));
    return () => { mounted = false; pending?.delete(ticket); };
  }, [floor, object, digits, owner, district, closed, pending]);
  const priceModel = useMemo(() => {
    if (!loaded?.digits) return;
    const mesh = loaded.digits.clone(true);
    return { mesh, geometries: priceDigits(mesh, price) };
  }, [loaded?.digits, price]);
  useEffect(() => () => priceModel?.geometries.forEach(g => g.dispose()), [priceModel]);
  const rotates = object.startsWith("obj_mark_");
  useFrame(({ clock, camera, size }) => {
    if (!mark.current) return;
    if (rotates && !reduced) mark.current.rotation.y = clock.elapsedTime * 1.5;
    const element = anchor();
    if (!element) return;
    point.set(0, rotates ? 5 : 2, 0);
    mark.current.localToWorld(point).project(camera);
    element.style.transform = `translate(${(point.x + 1) * size.width / 2 - 1}px,${(1 - point.y) * size.height / 2 - 1}px)`;
  });
  if (!loaded) return fallback;
  return <group name={"native-square-" + square.id} scale={0.4} position={[0, TILE_TOP, 0]}>
    <primitive object={loaded.floor} />
    <group ref={mark} scale={occupied ? 0.6 : 1} position={occupied ? [-2.4, 0, -2.5] : [0, 0, 0]}>
      {loaded.object && <primitive object={loaded.object} />}
    </group>
    {loaded.closedSign && <primitive object={loaded.closedSign} />}
    {priceModel && <primitive object={priceModel.mesh} />}
  </group>;
}
