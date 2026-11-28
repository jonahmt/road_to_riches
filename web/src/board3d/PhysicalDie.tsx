import "./fortuneStreetDice.css";
import { playbackNow } from "../playback";
import { Component, type ReactNode, useEffect, useMemo, useRef, useState } from "react";
import { Canvas, useFrame } from "@react-three/fiber";
import { Group, Mesh, NeutralToneMapping } from "three";
import { RoundedBoxGeometry } from "three/addons/geometries/RoundedBoxGeometry.js";
import { DIE_PIPS, DICE_ROLL_DURATION_MS } from "../dicePresentation";
import { NATIVE_DIE_TUMBLE_MS } from "./fortuneStreetDieMotion";
import { DIE_FACES, physicalDieFaceValue, physicalDieRotation, physicalDieSpin } from "./dieGeometry";

import { hasNativeBoardObjects, nativeBoardModel } from "./FortuneStreetBoardObjects";
import { boardObjectModel } from "../assets/board3dAssetPack";

interface DieProps {
  native: boolean;
  value: number;
  rolling: boolean;
  spinning?: boolean;
  startedAt: number;
  fallback: ReactNode;
}

class DieBoundary extends Component<{ children: ReactNode; fallback: ReactNode }, { failed: boolean }> {
  state = { failed: false };
  static getDerivedStateFromError() { return { failed: true }; }
  render() { return this.state.failed ? this.props.fallback : this.props.children; }
}

export default function PhysicalDie(props: DieProps) {
  const root = useRef<HTMLDivElement>(null);
  const [failed, setFailed] = useState(false);
  const [reduced, setReduced] = useState(() => window.matchMedia("(prefers-reduced-motion: reduce)").matches);
  useEffect(() => {
    const query = window.matchMedia("(prefers-reduced-motion: reduce)");
    const update = () => setReduced(query.matches);
    query.addEventListener("change", update);
    return () => query.removeEventListener("change", update);
  }, []);
  useEffect(() => {
    const canvas = root.current?.querySelector("canvas");
    const lost = (event: Event) => { event.preventDefault(); setFailed(true); };
    canvas?.addEventListener("webglcontextlost", lost);
    return () => canvas?.removeEventListener("webglcontextlost", lost);
  }, []);
  if (failed) return props.fallback;
  return <DieBoundary fallback={props.fallback}>
    <div className="solid-die-canvas" ref={root}>
      <Canvas orthographic dpr={[1, 1.75]}
        camera={{ left: -1.55, right: 1.55, top: 1.55, bottom: -1.55,
          position: [0, 0, 8], near: 0.1, far: 30 }}
        frameloop={props.rolling && !reduced ? "always" : "demand"}
        gl={{ alpha: true, antialias: true, toneMapping: NeutralToneMapping }} fallback={props.fallback}>
        <ambientLight intensity={1.5} />
        <directionalLight position={[-3, 5, 6]} intensity={2.4} />
        <directionalLight position={[4, -2, -2]} intensity={0.5} color="#8bbdce" />
        <DieMesh native={props.native} value={props.value} rolling={props.rolling && !reduced} startedAt={props.startedAt} spinning={props.spinning} />
      </Canvas>
    </div>
  </DieBoundary>;
}

function DieMesh({ native, value, rolling, startedAt, spinning }: Omit<DieProps, "fallback">) {
  const group = useRef<Group>(null);
  const geometry = useMemo(() => new RoundedBoxGeometry(2, 2, 2, 5, 0.10), []);
  const [source, setSource] = useState<Group>();
  useEffect(() => {
    if (!native || !hasNativeBoardObjects || !boardObjectModel("die")) { setSource(undefined); return; }
    let active = true;
    nativeBoardModel("die").then(model => { if (active) setSource(model); })
      .catch(error => console.warn("Native die unavailable", error));
    return () => { active = false; };
  }, [native]);
  const die = useMemo(() => {
    if (!source || value < 1 || value > 9) return;
    const model = source.clone(true);
    const geometries = [];
    if (value > 6) {
      for (const object of model.getObjectsByProperty("type", "Mesh")) {
        const mesh = object as Mesh;
        mesh.geometry = mesh.geometry.clone();
        geometries.push(mesh.geometry);
        const uv = mesh.geometry.getAttribute("uv");
        for (let i = 0; i < uv.count; i++) uv.setY(i, uv.getY(i) + 0.5);
      }
    }
    return { model, geometries };
  }, [source, value]);
  useEffect(() => () => die?.geometries.forEach(g => g.dispose()), [die]);
  // Wii atlas order on the exported cube is +Y, -X, +Z, -Z, +X, -Y.
  const facing = die ? [2, 4, 1, 6, 3, 5][(value - 1) % 6] : value;
  const rotation = physicalDieRotation(facing);
  useEffect(() => () => geometry.dispose(), [geometry]);
  useFrame(() => {
    if (!group.current) return;
    if (spinning && rolling) {
      const time = (playbackNow() - startedAt) / 1000;
      group.current.rotation.set(time * (native ? 17 : 4.8), time * (native ? 12 : 3.2), native ? time * 6.3 : 0);
      return;
    }
    const progress = rolling ? Math.min(1, Math.max(0, (playbackNow() - startedAt) / (native ? NATIVE_DIE_TUMBLE_MS : DICE_ROLL_DURATION_MS))) : 1;
    group.current.rotation.set(...physicalDieSpin(facing, progress));
  });
  if (die) return <group rotation={[0.12, -0.24, -0.025]}>
    <group ref={group} rotation={rotation}><primitive object={die.model} scale={1 / 6.94} /></group>
  </group>;
  return <group ref={group} rotation={rotation}>
    <mesh geometry={geometry}>
      <meshStandardMaterial color="#ffffff" roughness={0.35} metalness={0} />
    </mesh>
    {DIE_FACES.map((face) => <group key={face.value} position={face.position} rotation={face.rotation}>
      {(DIE_PIPS[physicalDieFaceValue(face.value, value)] ?? []).map((pip) =>
        <mesh key={pip} position={[((pip - 1) % 3 - 1) * 0.47, (1 - Math.floor((pip - 1) / 3)) * 0.47, 0]}>
          <circleGeometry args={[0.16, 24]} />
          <meshStandardMaterial color="#101010" roughness={0.58} />
        </mesh>)}
    </group>)}
  </group>;
}
