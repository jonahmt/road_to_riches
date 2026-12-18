import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import { BufferAttribute, DynamicDrawUsage, Mesh, Scene } from "three";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { addAmbience } from "../src/trodain/ambience.ts";

for (const asset of ["castle", "courtyard"]) {
  test(`${asset} uploads only the changing regions, even after culled frames`, async () => {
    const bytes = readFileSync(new URL(`../public/trodain/${asset}.glb`, import.meta.url));
    const { scene: group } = await new GLTFLoader().parseAsync(Uint8Array.from(bytes).buffer, "");
    const scene = new Scene();
    scene.add(group);
    const animate = addAmbience(scene, new Map([[asset, group]]));
    const attributes: BufferAttribute[] = [];
    group.traverse(mesh => {
      if (!(mesh instanceof Mesh)) return;
      for (const attr of Object.values(mesh.geometry.attributes)) {
        if (attr instanceof BufferAttribute && attr.usage === DynamicDrawUsage) attributes.push(attr);
      }
    });
    // Five flag positions, or the fountain positions and colours.
    assert.equal(attributes.length, asset === "castle" ? 5 : 2);
    const original = attributes.map(attr => attr.array.slice());
    animate(0.2);
    const ranges = attributes.map(attr => structuredClone(attr.updateRanges));
    // No renderer clears these when the mesh is outside the frustum.
    for (let i = 1; i <= 12; i++) animate(i / 3);
    for (const [index, attr] of attributes.entries()) {
      assert.deepEqual(attr.updateRanges, ranges[index]);
      assert.ok(attr.version > 0);
      const count = attr.updateRanges.reduce((total, range) => total + range.count, 0);
      assert.ok(count < attr.array.length * (asset === "castle" ? 0.02 : 0.25));
      let changed = 0;
      for (let i = 0; i < attr.array.length; i++) {
        if (attr.array[i] === original[index][i]) continue;
        changed++;
        assert.ok(attr.updateRanges.some(r => i >= r.start && i < r.start + r.count),
          `Component ${i} changed outside an upload range`);
      }
      assert.ok(changed > 0);
      attr.clearUpdateRanges();
    }
    animate(5);
    assert.deepEqual(attributes.map(attr => attr.updateRanges), ranges);
  });
}
