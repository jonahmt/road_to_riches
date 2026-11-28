import { useEffect, useMemo } from "react";
import { CanvasTexture, SRGBColorSpace, Vector2 } from "three";

const bellProfile = [
  [0, .55], [.60, .55], [.66, .6], [.66, .67], [.59, .71],
  [.52, .82], [.46, 1.03], [.43, 1.30], [.38, 1.48],
  [.30, 1.59], [.19, 1.64], [.08, 1.66], [0, 1.66],
].map(([r, y]) => new Vector2(r, y));

/** An exchange desk bell, in board units so the piece and tile remain legible together. */
export function ClosingBell({ dimmed = false }: { dimmed?: boolean }) {
  return <group name="Closing Bell">
    <mesh position={[0, .10, 0]} castShadow receiveShadow>
      <cylinderGeometry args={[.69, .83, .20, 24]} />
      <meshStandardMaterial color={dimmed ? "#302939" : "#52291b"} roughness={.48} />
    </mesh>
    <mesh position={[0, .23, 0]} castShadow>
      <cylinderGeometry args={[.64, .71, .10, 24]} />
      <meshStandardMaterial color={dimmed ? "#493b2c" : "#9b4d2c"} roughness={.36} />
    </mesh>
    <mesh position={[0, .49, 0]}>
      <cylinderGeometry args={[.14, .19, .48, 20]} />
      <meshStandardMaterial color={dimmed ? "#5b482c" : "#a75d25"} metalness={.24} roughness={.37} />
    </mesh>
    <mesh castShadow>
      <latheGeometry args={[bellProfile, 32]} />
      <meshStandardMaterial color={dimmed ? "#84634a" : "#f3b64b"} metalness={.28} roughness={.24} />
    </mesh>
    <mesh position={[0, .68, 0]} rotation={[Math.PI / 2, 0, 0]}>
      <torusGeometry args={[.62, .038, 8, 32]} />
      <meshStandardMaterial color={dimmed ? "#846d46" : "#ffe080"} metalness={.16} roughness={.29} />
    </mesh>
    <mesh position={[0, 1.70, 0]}>
      <cylinderGeometry args={[.080, .12, .20, 16]} />
      <meshStandardMaterial color={dimmed ? "#745c3b" : "#ba751e"} metalness={.25} roughness={.28} />
    </mesh>
    <mesh position={[0, 1.81, 0]} scale={[1.2, .54, 1.2]} castShadow>
      <sphereGeometry args={[.19, 20, 12]} />
      <meshStandardMaterial color={dimmed ? "#846d46" : "#ffda6b"} metalness={.23} roughness={.22} />
    </mesh>
  </group>;
}

function createFace() {
  const canvas = document.createElement("canvas");
  canvas.width = canvas.height = 256;
  const ctx = canvas.getContext("2d")!;
  const enamel = ctx.createLinearGradient(0, 0, 256, 256);
  enamel.addColorStop(0, "#4a4267");
  enamel.addColorStop(1, "#27243f");
  ctx.fillStyle = enamel;
  ctx.fillRect(0, 0, 256, 256);
  ctx.strokeStyle = "#ca9d59";
  ctx.lineWidth = 3;
  ctx.strokeRect(8, 8, 240, 240);
  ctx.strokeStyle = "#746583";
  ctx.lineWidth = 2;
  ctx.strokeRect(14, 14, 228, 228);
  ctx.strokeStyle = "#716285";
  ctx.beginPath();
  ctx.arc(128, 114, 74, 0, Math.PI * 2);
  ctx.stroke();
  ctx.font = "900 23px Arial, sans-serif";
  ctx.textAlign = "center";
  ctx.fillStyle = "#fff0b6";
  ctx.fillText("CLOSING BELL", 128, 224);
  const texture = new CanvasTexture(canvas);
  texture.colorSpace = SRGBColorSpace;
  texture.anisotropy = 4;
  return texture;
}

/** Fits the inset of the original special-tile foundation without covering its bevel or shadow. */
export function ClosingBellFace() {
  const map = useMemo(createFace, []);
  useEffect(() => () => map.dispose(), [map]);
  return <mesh position={[0, -.075, 0]} rotation={[-Math.PI / 2, 0, 0]} receiveShadow>
    <planeGeometry args={[7.61, 7.61]} />
    <meshStandardMaterial map={map} roughness={.58} />
  </mesh>;
}
