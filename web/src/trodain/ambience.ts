import * as THREE from "three";

type Animate = (timeSeconds: number) => void;

// The animated vertices are found in buffer order. Bridge small gaps (e.g.
// the ink edge of a flag) to avoid separate GPU calls for a few components.
function uploadChanges(
  attribute: THREE.BufferAttribute | THREE.InterleavedBufferAttribute,
  vertices: readonly { i: number }[],
) {
  const interleaved = attribute instanceof THREE.InterleavedBufferAttribute;
  const buffer = interleaved ? attribute.data : attribute;
  const stride = interleaved ? attribute.data.stride : attribute.itemSize;
  const runs: { start: number; end: number }[] = [];
  for (const { i } of vertices) {
    const last = runs.at(-1);
    if (last && i - last.end <= 16) last.end = i + 1;
    else runs.push({ start: i, end: i + 1 });
  }
  buffer.setUsage(THREE.DynamicDrawUsage);
  return () => {
    if (!runs.length) return;
    // Three clears ranges on upload, but culled towers may skip many frames.
    buffer.clearUpdateRanges();
    for (const { start, end } of runs) buffer.addUpdateRange(start * stride, (end - start) * stride);
    buffer.needsUpdate = true;
  };
}

// The Blender export combines each pennant, its ink edge and its tower in one
// mesh. Move just the free cloth above the roof, keeping the pole fixed.
function pennant(mesh: THREE.Mesh, poleX: number, roof: number): Animate {
  const position = mesh.geometry.getAttribute("position");
  const cloth: { i: number; x: number; y: number; z: number }[] = [];
  for (let i = 0; i < position.count; i++) {
    const x = position.getX(i) - poleX;
    const y = position.getY(i);
    if (x > 0.11 && y > roof) cloth.push({ i, x, y, z: position.getZ(i) });
  }
  const upload = uploadChanges(position, cloth);
  return t => {
    const gust = 0.75 + 0.25 * Math.sin(t * 1.3 - poleX);
    for (const { i, x, y, z } of cloth) {
      const phase = 3.8 * t - 3.3 * x - 0.5 * poleX;
      position.setY(i, y + 0.045 * x * gust * Math.cos(phase));
      position.setZ(i, z + 0.12 * x * gust * Math.sin(phase));
    }
    upload();
  };
}

function fountains(mesh: THREE.Mesh): Animate {
  const position = mesh.geometry.getAttribute("position");
  const color = mesh.geometry.getAttribute("color");
  const water: { i: number; x: number; z: number; r: number; g: number; b: number; stream: boolean; phase: number; dz: number }[] = [];
  // Both basins are baked into one Y-up mesh, with centers at z = ±13.45.
  // The blue-green paint separates water from stone at the same elevation.
  for (let i = 0; i < position.count; i++) {
    const x = position.getX(i), y = position.getY(i), z = position.getZ(i);
    const r = color.getX(i), g = color.getY(i), b = color.getZ(i);
    if (b < 0.1 || r >= b || y < 0.41 || y > 1.365) continue;
    const dz = z - 13.45 * Math.sign(z);
    const stream = y > 0.44 || Math.abs(y - 0.416) < 0.00001;
    // Points on each glint share a height. Keep the entire brushstroke together.
    const phase = stream ? 6 * (1.361 - y) : (y - 0.413) * 2100;
    water.push({ i, x, z, r, g, b, stream, phase: phase + Math.sign(z), dz });
  }
  const uploadPosition = uploadChanges(position, water);
  const uploadColor = uploadChanges(color, water);
  return t => {
    for (const { i, x, z, r, g, b, stream, phase, dz } of water) {
      const wave = Math.sin(t * (stream ? 7 : 2.3) - phase);
      if (!stream) {
        position.setX(i, x + 0.038 * wave);
        position.setZ(i, z + 0.018 * Math.cos(t * 2.3 - phase));
      } else {
        // Keep the upper lip still, widening the falling ribbon near impact.
        const spread = 0.018 * (1.361 - position.getY(i)) * wave;
        position.setX(i, x + x * spread);
        position.setZ(i, z + dz * spread);
      }
      const light = 0.97 + 0.22 * wave;
      color.setXYZ(i, r * light, g * light, b * light);
    }
    uploadPosition();
    uploadColor();
  };
}

export function addAmbience(scene: THREE.Scene, assets: Map<string, THREE.Group>): Animate {
  const animate: Animate[] = [];
  // Mutate only the already-loaded geometry. Scene disposal owns every buffer.
  for (const key of ["castle", "courtyard"]) {
    const group = assets.get(key);
    if (group?.parent !== scene) continue;
    group.traverse(object => {
      if (!(object instanceof THREE.Mesh)) return;
      switch (object.userData.name) {
        case "Gatehouse tower": animate.push(pennant(object, -6.1, 18.85)); break;
        case "Gatehouse tower.001": animate.push(pennant(object, 6.1, 18.85)); break;
        case "Lantern and royal standard": animate.push(pennant(object, 0, 25.72)); break;
        case "Corner tower": animate.push(pennant(object, -22.7, 16.5)); break;
        case "Corner tower.001": animate.push(pennant(object, 22.7, 16.5)); break;
        case "Twin fountains": animate.push(fountains(object)); break;
      }
    });
  }
  return t => { for (const step of animate) step(t); };
}
