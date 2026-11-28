import { useFrame } from "@react-three/fiber";
import { useMemo, useRef } from "react";
import { AdditiveBlending, type Group, type Mesh, type MeshBasicMaterial } from "three";
import { playbackNow } from "../playback";
import { boardPoint, TILE_TOP } from "./geometry";

const SPARKS = 8;
const SMOKE_VERTEX = `
  varying vec2 puffUv;
  void main() {
    puffUv = uv;
    gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
  }
`;
const SMOKE_FRAGMENT = `
  uniform float density;
  varying vec2 puffUv;
  float lobe(vec2 center, vec2 radius) {
    return 1.0 - smoothstep(0.38, 1.0, length((puffUv - center) / radius));
  }
  void main() {
    float cloud = max(lobe(vec2(.49, .49), vec2(.30, .34)), lobe(vec2(.28, .37), vec2(.23, .24)));
    cloud = max(cloud, lobe(vec2(.72, .39), vec2(.24, .26)));
    cloud = max(cloud, lobe(vec2(.59, .66), vec2(.20, .28)));
    gl_FragColor = vec4(1.0, .985, .95, cloud * density);
  }
`;

export function DistrictShopRise({ position, reduced }: {
  position: readonly [number, number];
  reduced: boolean;
}) {
  const startedAt = useRef<number | null>(null);
  const ring = useRef<MeshBasicMaterial>(null);
  const shine = useRef<MeshBasicMaterial>(null);
  const sparks = useRef<Group>(null);
  const smoke = useRef<Mesh>(null);
  const smokeUniforms = useMemo(() => ({ density: { value: 0 } }), []);
  useFrame(({camera}) => {
    if (startedAt.current === null) startedAt.current = playbackNow();
    const elapsed = (playbackNow() - startedAt.current) / 1000;
    if (ring.current) ring.current.opacity = reduced ? .48 : .40 + .30 * Math.max(0, 1 - elapsed / .7);
    if (shine.current) shine.current.opacity = reduced ? .2 : .55 * Math.max(0, 1 - elapsed / .62);
    if (smoke.current) {
      const progress = Math.min(1, elapsed / .65);
      smokeUniforms.density.value = Math.min(1, progress * 9) * (1 - progress) ** 2 * .68;
      smoke.current.position.set(.12 + progress * .42, .46 + progress * 1.65, 1.18);
      smoke.current.scale.setScalar(.60 + progress * 1.02);
      smoke.current.quaternion.copy(camera.quaternion);
    }
    sparks.current?.children.forEach((spark, index) => {
      const angle = index * Math.PI * 2 / SPARKS;
      const rise = Math.min(1, elapsed * (1 + index % 3 * .22));
      const radius = 1.25 + rise * 1.4;
      spark.position.set(Math.cos(angle) * radius, .40 + rise * 3.0, Math.sin(angle) * radius);
      spark.quaternion.copy(camera.quaternion);
      spark.scale.setScalar(Math.sin(Math.PI * rise) * (.28 + .08 * (index % 3)));
    });
  });
  return <group position={boardPoint(position, TILE_TOP + .055)}>
    <mesh rotation={[-Math.PI / 2, 0, 0]}>
      <ringGeometry args={[1.55, 1.96, 48]} />
      <meshBasicMaterial ref={ring} color="#ffd774" transparent depthWrite={false} blending={AdditiveBlending} />
    </mesh>
    <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, -.01, 0]}>
      <circleGeometry args={[1.84, 48]} />
      <meshBasicMaterial ref={shine} color="#fff0ad" transparent depthWrite={false} blending={AdditiveBlending} />
    </mesh>
    {!reduced && <mesh ref={smoke}>
      <planeGeometry args={[3.6, 2.25]} />
      <shaderMaterial uniforms={smokeUniforms} vertexShader={SMOKE_VERTEX} fragmentShader={SMOKE_FRAGMENT}
        transparent depthWrite={false} />
    </mesh>}
    {!reduced && <group ref={sparks}>{Array.from({length: SPARKS}, (_, index) =>
      <group key={index} scale={0}>
        <mesh rotation={[0, 0, Math.PI / 4]}>
          <planeGeometry args={[.42, .42]} />
          <meshBasicMaterial color="#fff7b6" transparent depthWrite={false} blending={AdditiveBlending} />
        </mesh>
        {[0, Math.PI / 2].map(angle => <mesh key={angle} rotation={[0, 0, angle]}>
          <planeGeometry args={[.16, 1.55]} />
          <meshBasicMaterial color="#ffc755" transparent opacity={.82} depthWrite={false} blending={AdditiveBlending} />
        </mesh>)}
      </group>)}
    </group>}
  </group>;
}
