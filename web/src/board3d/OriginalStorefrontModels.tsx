import { Canvas, useThree } from "@react-three/fiber";
import { useEffect, useMemo } from "react";
import { ExtrudeGeometry, Shape } from "three";
import { RoundedBoxGeometry } from "three/addons/geometries/RoundedBoxGeometry.js";

export interface OriginalStorefrontModelProps { ownerColor?: string; scale?: number }
export type OriginalStorefrontVariant = "merchant" | "midnight";

function FitStorefrontCamera({ variant }: { variant: OriginalStorefrontVariant }) {
  const { camera, size } = useThree();
  useEffect(() => {
    if (!("zoom" in camera)) return;
    camera.zoom = Math.min(size.width, size.height) / (variant === "merchant" ? 3.5 : 3.1);
    camera.lookAt(0, variant === "merchant" ? 1.05 : .92, 0);
    camera.updateProjectionMatrix();
  }, [camera, size.height, size.width, variant]);
  return null;
}

function Box({ p, s, color, rotation = [0, 0, 0], glow }: {
  p: [number, number, number]; s: [number, number, number]; color: string;
  rotation?: [number, number, number]; glow?: boolean;
}) {
  return <mesh position={p} rotation={rotation} castShadow receiveShadow>
    <boxGeometry args={s} />
    <meshStandardMaterial color={color} roughness={.72} metalness={.04}
      emissive={glow ? color : "#000"} emissiveIntensity={glow ? .25 : 0} />
  </mesh>;
}

function RoundedBox({ p, s, color, radius = .06, glow }: {
  p: [number, number, number]; s: [number, number, number]; color: string; radius?: number; glow?: boolean;
}) {
  const geometry = useMemo(() => new RoundedBoxGeometry(s[0], s[1], s[2], 2, radius), [radius, s]);
  useEffect(() => () => geometry.dispose(), [geometry]);
  return <mesh position={p} geometry={geometry} castShadow receiveShadow>
    <meshStandardMaterial color={color} roughness={.58} metalness={.04}
      emissive={glow ? color : "#000"} emissiveIntensity={glow ? .22 : 0} />
  </mesh>;
}

function MerchantRoof() {
  const geometry = useMemo(() => {
    const gable = new Shape();
    gable.moveTo(-.98, 0); gable.lineTo(.98, 0); gable.lineTo(0, .76); gable.closePath();
    return new ExtrudeGeometry(gable, { depth: 1.48, bevelEnabled: true, bevelSegments: 2, bevelSize: .045, bevelThickness: .04 });
  }, []);
  useEffect(() => () => geometry.dispose(), [geometry]);
  return <mesh geometry={geometry} position={[0, 1.25, -.74]} castShadow receiveShadow>
    <meshStandardMaterial color="#34756c" roughness={.68} />
  </mesh>;
}

function Window({ x, y, z, width = .5, rotation = 0 }: { x: number; y: number; z: number; width?: number; rotation?: number }) {
  return <group position={[x, y, z]} rotation={[0, rotation, 0]}>
    <Box p={[0, 0, 0]} s={[width + .09, .55, .065]} color="#315568" />
    <Box p={[0, 0, .04]} s={[width, .46, .025]} color="#8ec9d2" glow />
    <Box p={[0, 0, .065]} s={[.03, .46, .02]} color="#f6e5bd" />
    <Box p={[0, 0, .065]} s={[width, .03, .02]} color="#f6e5bd" />
  </group>;
}

export function MerchantStorefrontModel({ ownerColor = "#54a96b", scale = 1 }: OriginalStorefrontModelProps) {
  return <group scale={scale}>
    <RoundedBox p={[0, .07, 0]} s={[1.9, .14, 1.48]} color="#9b7959" radius={.05} />
    <RoundedBox p={[0, .68, 0]} s={[1.72, 1.2, 1.3]} color="#edc58c" radius={.08} />
    <MerchantRoof />
    <Window x={-.48} y={.68} z={.66} width={.55} />
    <Window x={.48} y={.68} z={.66} width={.43} />
    <Window x={-.87} y={.72} z={-.2} width={.52} rotation={-Math.PI / 2} />
    <Box p={[0, .57, .7]} s={[.38, .9, .08]} color="#23615a" />
    <Box p={[0, .67, .75]} s={[.27, .57, .02]} color="#84c5cc" glow />
    <group position={[0, 1.16, .82]} rotation={[-.18, 0, 0]}>
      <RoundedBox p={[0, 0, 0]} s={[1.78, .08, .54]} color={ownerColor} radius={.03} />
      {[-.72, -.48, -.24, 0, .24, .48, .72].map((x, i) => <mesh key={x} position={[x, -.13, .25]} castShadow>
        <sphereGeometry args={[.15, 12, 7]} /><meshStandardMaterial color={i % 2 ? "#fff0c7" : ownerColor} roughness={.75} />
      </mesh>)}
    </group>
    <Box p={[.55, 1.94, -.3]} s={[.25, .62, .27]} color="#cda880" />
    <Box p={[.55, 2.25, -.3]} s={[.34, .08, .35]} color="#765943" />
    <group position={[-.7, .16, .42]}>
      <mesh castShadow><cylinderGeometry args={[.16, .2, .28, 12]} /><meshStandardMaterial color="#b66d42" /></mesh>
      <mesh position={[0, .22, 0]} castShadow><sphereGeometry args={[.21, 10, 7]} /><meshStandardMaterial color="#57985b" /></mesh>
    </group>
    <group position={[.59, 1.71, .79]}>
      <RoundedBox p={[0, 0, 0]} s={[.65, .34, .09]} color="#f5dfac" radius={.07} />
      {[-.17, .17].map((x) => <mesh key={x} position={[x, .01, .065]} castShadow>
        <torusGeometry args={[.12, .035, 8, 18]} /><meshStandardMaterial color="#243a42" roughness={.48} />
      </mesh>)}
      <Box p={[0, .01, .065]} s={[.12, .035, .035]} color="#243a42" />
    </group>
  </group>;
}

export function ArcadeStorefrontModel({ ownerColor = "#54a96b", scale = 1 }: OriginalStorefrontModelProps) {
  return <group scale={scale}>
    <RoundedBox p={[0, .07, 0]} s={[2.0, .14, 1.43]} color="#8f7659" radius={.05} />
    <RoundedBox p={[0, .62, 0]} s={[1.86, 1.1, 1.28]} color="#e9d6ad" radius={.1} />
    <RoundedBox p={[0, 1.25, 0]} s={[2.0, .2, 1.42]} color="#466d70" radius={.09} />
    <RoundedBox p={[0, 1.39, -.08]} s={[1.48, .18, 1.18]} color="#658a85" radius={.08} />
    <Box p={[-.43, .64, .65]} s={[.84, .7, .07]} color="#315568" />
    <Box p={[-.43, .64, .7]} s={[.73, .59, .025]} color="#8ec9d2" glow />
    {[-.66, -.43, -.2].map((x) => <Box key={x} p={[x, .64, .73]} s={[.025, .59, .02]} color="#f5e6bd" />)}
    <Window x={-.94} y={.66} z={-.08} width={.55} rotation={-Math.PI / 2} />
    <Box p={[.43, .55, .66]} s={[.42, .86, .08]} color="#315568" />
    <Box p={[.43, .66, .71]} s={[.3, .57, .025]} color="#7ebfc7" glow />
    <RoundedBox p={[0, 1.43, .72]} s={[1.7, .4, .12]} color="#b85b42" radius={.1} />
    <RoundedBox p={[0, 1.43, .79]} s={[1.42, .21, .025]} color="#f4d57f" radius={.05} glow />
    {[-.67, -.45, -.23, 0, .23, .45, .67].map((x) => <mesh key={x} position={[x, 1.43, .82]}>
      <sphereGeometry args={[.035, 8, 6]} /><meshStandardMaterial color="#fff1b1" emissive="#f4d57f" emissiveIntensity={.6} />
    </mesh>)}
    <Box p={[0, 1.06, .74]} s={[1.96, .1, .16]} color={ownerColor} glow />
    <Box p={[-.88, .62, .72]} s={[.07, .76, .07]} color="#f1c866" glow />
    <Box p={[.88, .62, .72]} s={[.07, .76, .07]} color="#f1c866" glow />
    <Box p={[-.43, .22, .78]} s={[.92, .17, .28]} color="#a44e3c" />
    <Box p={[-.43, .35, .78]} s={[.82, .1, .22]} color="#f1cb72" />
    {[[-.68, .41], [-.43, .41], [-.18, .41]].map(([x, y], index) => <group key={x} position={[x, y, .82]}>
      <Box p={[0, 0, 0]} s={[.18, .12, .025]} color={index === 1 ? "#f5dfac" : ownerColor} />
      <Box p={[0, -.15, 0]} s={[.18, .12, .025]} color={index === 1 ? ownerColor : "#f5dfac"} />
    </group>)}
  </group>;
}

export function OriginalStorefrontModel({ variant, ...props }: OriginalStorefrontModelProps & { variant: OriginalStorefrontVariant }) {
  return variant === "midnight" ? <ArcadeStorefrontModel {...props} /> : <MerchantStorefrontModel {...props} />;
}

export function OriginalStorefrontPreview({ variant, ownerColor, className, rotationY = .04 }: {
  variant: OriginalStorefrontVariant; ownerColor?: string; className?: string; rotationY?: number;
}) {
  return <Canvas className={className} orthographic shadows dpr={[1, 2]}
    camera={{ position: [-2.8, 2.35, 5], zoom: 32, near: .1, far: 30 }}
    gl={{ alpha: true, antialias: true, preserveDrawingBuffer: true }}>
    <ambientLight intensity={1.45} />
    <FitStorefrontCamera variant={variant} />
    <directionalLight position={[-3, 5, 4]} intensity={2.1} color="#fff0d4" castShadow shadow-mapSize={[1024, 1024]} />
    <directionalLight position={[4, 2, 1]} intensity={.48} color="#c7ddff" />
    <group rotation={[0, rotationY, 0]}>
      <OriginalStorefrontModel variant={variant} ownerColor={ownerColor} />
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, -.01, 0]} receiveShadow>
        <circleGeometry args={[1.45, 40]} /><shadowMaterial transparent opacity={.2} />
      </mesh>
    </group>
  </Canvas>;
}
