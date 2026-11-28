import { Canvas, useThree } from "@react-three/fiber";
import { useEffect, useLayoutEffect, useState } from "react";
import { Box3, Mesh, Vector3, type Group, type OrthographicCamera } from "three";
import { shopRankArt } from "../assets/gameAssetPack";
import { boardObjectModel } from "../assets/board3dAssetPack";
import { nativeBoardModel } from "./FortuneStreetBoardObjects";

function FramedShop({ model }: { model: Group }) {
  const { camera, size, invalidate } = useThree();
  useLayoutEffect(() => {
    const previewCamera = camera as OrthographicCamera;
    previewCamera.lookAt(0, 0, 0);
    previewCamera.zoom = Math.min(size.width, size.height) / 2.2;
    previewCamera.updateProjectionMatrix();
    invalidate();
  }, [camera, invalidate, size.width, size.height]);
  return <primitive object={model} />;
}

export function NativeShopRankArt({ rank, owner }: { rank: number; owner: number | null }) {
  const role = `building.shop.${rank}` as const;
  const art = shopRankArt(rank);
  const [painted, setPainted] = useState<{ rank: number; owner: number | null; model: Group }>();
  const model = painted?.rank === rank && painted.owner === owner ? painted.model : undefined;
  useEffect(() => {
    if (!boardObjectModel(role)) return;
    let mounted = true;
    nativeBoardModel(role, owner ?? -1).then((source) => {
      if (!mounted) return;
      const model = source.clone(true);
      // The original board shadow belongs to the ground, not the inspector.
      const bounds = new Box3();
      model.updateMatrixWorld(true);
      model.traverse((object) => {
        if (!(object instanceof Mesh) || Array.isArray(object.material)) return;
        if (/sdw$/i.test(object.material.name)) {
          object.visible = false;
          return;
        }
        const meshBounds = new Box3().setFromObject(object);
        bounds.union(meshBounds);
      });
      if (bounds.isEmpty()) return;
      const center = bounds.getCenter(new Vector3());
      const extent = bounds.getSize(new Vector3());
      const scale = 2 / Math.max(extent.x, extent.y, extent.z);
      model.scale.setScalar(scale);
      model.position.copy(center).multiplyScalar(-scale);
      setPainted({ rank, owner, model });
    }).catch(() => {});
    return () => { mounted = false; };
  }, [rank, role, owner]);
  return <div className="native-shop-rank-art" aria-hidden="true">
    {model ? <Canvas orthographic frameloop="demand" dpr={[1, 1.5]}
      events={() => ({ enabled: false, priority: 0 })}
      camera={{ position: [6, 4.6, 10], near: .1, far: 32 }}
      gl={{ alpha: true, antialias: true }} fallback={art ? <img src={art} alt="" /> : undefined}>
      <FramedShop model={model} />
    </Canvas> : art && <img src={art} alt="" />}
  </div>;
}
