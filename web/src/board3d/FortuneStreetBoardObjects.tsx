import { useContext, useEffect, useMemo, useRef, useState, type ReactNode } from "react";
import { useFrame } from "@react-three/fiber";
import { Group, Mesh, Vector3 } from "three";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { fortuneStreetShopRank, TRODAIN_PLAYER_PALETTES } from "../fortuneStreetBoard";
import type { SquareInfo } from "../protocol";
import { applyFortuneStreetMaterials, type FortuneStreetMaterialManifest } from "./FortuneStreetMaterial";
import { ClosingBell, ClosingBellFace } from "./ClosingBell";
import { playbackNow } from "../playback";
import { TILE_TOP } from "./geometry";
import { TextureReadinessContext } from "./textures";
import { boardMaterialManifest, boardObjectMaterialKey, boardObjectModel, loadPackJson, type BoardModelRole } from "../assets/board3dAssetPack";

let manifest: Promise<FortuneStreetMaterialManifest> | undefined;
const loader = new GLTFLoader();
const originals = new Map<string, Promise<Group>>();
const appearances = new Map<string, Promise<Group>>();

export const hasNativeBoardObjects = Boolean(boardObjectModel("tile.shop"));

function sourceModel(role: BoardModelRole) {
  let promise = originals.get(role);
  if (!promise) {
    const url = boardObjectModel(role);
    if (!url) throw new Error("Missing board asset role " + role);
    promise = loader.loadAsync(url).then(gltf => gltf.scene);
    originals.set(role, promise);
    promise.catch(() => originals.delete(role));
  }
  return promise;
}

export function nativeBoardModel(role: BoardModelRole, owner = -1, district = -1) {
  const key = [role, owner, district].join("/");
  let promise = appearances.get(key);
  if (!promise) {
    const manifestUrl = boardMaterialManifest();
    if (manifestUrl) manifest ??= loadPackJson<FortuneStreetMaterialManifest>(manifestUrl).catch(error => { manifest = undefined; throw error; });
    promise = Promise.all([sourceModel(role), manifest]).then(async ([original, materialData]) => {
      const group = original.clone(true);
      // The Wii uses a neutral texture at index zero. The roster selects each original player palette.
      const ownerPalette = TRODAIN_PLAYER_PALETTES[owner] ?? 0;
      const withPalette = (base: string, index: number) => base + "." + String(index).padStart(2, "0");
      const overrides: Record<string, string> = {};
      const materialKey = boardObjectMaterialKey(role);
      if (role === "tile.shop") {
        overrides["Is01_body_00.00"] = withPalette("Is01_body_00", ownerPalette);
        overrides["obj_color_00.00"] = withPalette("obj_color_00", district + 1);
      } else if (role.startsWith("building.shop.") && materialKey) {
        overrides[materialKey + ".00"] = withPalette(materialKey, ownerPalette);
      }
      if (materialData) await applyFortuneStreetMaterials(group, materialData, materialKey, overrides);
      group.name = role;
      return group;
    });
    appearances.set(key, promise);
    promise.catch(() => appearances.delete(key));
  }
  return promise;
}

const fixed: Record<string, [BoardModelRole | "", BoardModelRole?]> = {
  BANK: ["tile.bank", "building.bank"], ARCADE: ["tile.arcade", "building.arcade"],
  VENTURE: ["tile.venture"], SUIT_YOURSELF: ["", "marker.suit-yourself"], BOON: ["tile.boon"], TAKE_A_BREAK: ["tile.break"], CLOSING_BELL: ["tile.break"],
};
const suits: Record<string, string> = { HEART: "heart", DIAMOND: "diamond", SPADE: "spade", CLUB: "club" };

function squareModels(square: SquareInfo, price: number) {
  if (square.type === "SHOP") {
    // The six bounds in Gm::Place::RankTable select the seven shop models.
    const tier = fortuneStreetShopRank(square.property_owner === null ? square.shop_base_rent ?? 0 : price);
    return ["tile.shop", `building.shop.${tier}`, square.property_owner === null ? "price.board" : "price.digits"] as BoardModelRole[];
  }
  if (square.type === "SUIT") {
    const suit = suits[square.suit ?? ""];
    return [`suit.${suit}.tile`, `suit.${suit}.marker`] as BoardModelRole[];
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

export function NativeBoardTile({ square, price, occupied, reduced, anchor, fallback, storefront, rise }: {
  square: SquareInfo; price: number; occupied: boolean; reduced: boolean; rise?: string;
  anchor: () => HTMLSpanElement | undefined; fallback: ReactNode; storefront?: ReactNode;
}) {
  const [floor = "", nativeObject = "", digits = ""] = squareModels(square, price);
  const closingBell = square.type === "CLOSING_BELL";
  const object = storefront ? "" : nativeObject;
  const floorAvailable = Boolean(floor && boardObjectModel(floor));
  const closed = square.property_owner !== null && square.statuses.some(status => status.type === "closed");
  const pending = useContext(TextureReadinessContext);
  const owner = square.property_owner ?? -1, district = square.property_district ?? -1;
  const [loaded, setLoaded] = useState<{ floor?: Group; object?: Group; digits?: Group; closedSign?: Group }>();
  const mark = useRef<Group>(null);
  const storefrontGroup = useRef<Group>(null);
  const riseStart = useRef(0);
  useEffect(() => { if (rise) riseStart.current = playbackNow(); }, [rise]);
  const point = useMemo(() => new Vector3(), []);
  useEffect(() => {
    if (!floorAvailable && !object) { setLoaded(undefined); return; }
    let mounted = true;
    const ticket = {};
    pending?.add(ticket);
    const optionalModel = (role: BoardModelRole | "", roleOwner = -1) => role && boardObjectModel(role)
      ? nativeBoardModel(role, roleOwner) : undefined;
    Promise.all([floorAvailable && floor ? nativeBoardModel(floor, owner, district) : undefined, optionalModel(object, owner),
      optionalModel(digits), closed ? optionalModel("sign.closed") : undefined]).then(([f, o, d, sign]) => {
      if (mounted) setLoaded({ floor: f?.clone(true), object: o?.clone(true), digits: d, closedSign: sign?.clone(true) });
    }).catch(error => {
      if (mounted) { setLoaded(undefined); console.warn("Unable to load native board square", error); }
    }).finally(() => pending?.delete(ticket));
    return () => { mounted = false; pending?.delete(ticket); };
  }, [floor, floorAvailable, object, digits, owner, district, closed, pending]);
  const priceModel = useMemo(() => {
    if (!loaded?.digits) return;
    const mesh = loaded.digits.clone(true);
    return { mesh, geometries: priceDigits(mesh, price) };
  }, [loaded?.digits, price]);
  useEffect(() => () => priceModel?.geometries.forEach(g => g.dispose()), [priceModel]);
  const rotates = object.startsWith("marker.") || object.endsWith(".marker");
  useFrame(({ clock, camera, size }) => {
    const progress = rise && !reduced ? Math.min(1, Math.max(0, (playbackNow() - riseStart.current) / 620)) : 1;
    const lift = Math.sin(progress * Math.PI) * .62;
    if (storefrontGroup.current) storefrontGroup.current.position.y = lift;
    if (!mark.current) return;
    mark.current.position.y = lift / .4;
    if (rotates && !reduced) mark.current.rotation.y = clock.elapsedTime * 1.5;
    const element = anchor();
    if (!element) return;
    point.set(0, rotates ? 5 : 2, 0);
    mark.current.localToWorld(point).project(camera);
    element.style.transform = `translate(${(point.x + 1) * size.width / 2 - 1}px,${(1 - point.y) * size.height / 2 - 1}px)`;
  });
  if (!loaded?.floor && !loaded?.object) return fallback;
  return <>
    {!loaded.floor && fallback}
    <group name={"native-square-" + square.id} scale={0.4} position={[0, TILE_TOP, 0]}>
      {loaded.floor && <primitive object={loaded.floor} />}
      {closingBell && <ClosingBellFace />}
      <group ref={mark} scale={occupied ? 0.6 : 1} position={occupied ? [-2.4, 0, -2.5] : [0, 0, 0]}>
        {loaded.object && <primitive object={loaded.object} />}
        {closingBell && <group scale={2.5}><ClosingBell /></group>}
      </group>
      {loaded.closedSign && <primitive object={loaded.closedSign} />}
      {priceModel && <primitive object={priceModel.mesh} />}
    </group>
    {loaded.floor && storefront && <group ref={storefrontGroup}>{storefront}</group>}
  </>;
}
