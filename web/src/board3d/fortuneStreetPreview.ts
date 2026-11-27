import { Group, Material, Mesh, OrthographicCamera, PerspectiveCamera, Scene, Vector3, WebGLRenderer } from "three";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { applyFortuneStreetMaterials, type FortuneStreetMaterialManifest } from "./FortuneStreetMaterial";

import { fortuneStreetGameCameraPose } from "./fortuneStreetGameCamera";

interface PreviewAssets {
  models: Record<string, string>;
  manifest: FortuneStreetMaterialManifest;
}

async function renderPreview() {
  const status = document.querySelector<HTMLElement>("#status")!;
  const canvas = document.querySelector("canvas")!;
  const shading = document.querySelector<HTMLInputElement>("#shading")!;
  const assets: PreviewAssets = JSON.parse(document.querySelector("#assets")!.textContent!);
  const renderer = new WebGLRenderer({ canvas, alpha: true, antialias: true });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
  const scene = new Scene();
  const mode = document.querySelector<HTMLSelectElement>("#camera-mode")!;
  const gameCamera = new PerspectiveCamera();
  const camera = new OrthographicCamera(-18, 18, 12, -12, 0.1, 200);
  const controls = new OrbitControls(camera, canvas);
  controls.enablePan = false;
  controls.minZoom = 0.6;
  controls.maxZoom = 8;
  controls.maxPolarAngle = Math.PI * 0.77;

  const loader = new GLTFLoader();
  async function load(name: string) {
    const bytes = Uint8Array.from(atob(assets.models[name]), (char) => char.charCodeAt(0));
    return (await loader.parseAsync(bytes.buffer, "")).scene;
  }
  const [tile, heart, shop] = await Promise.all([
    load("obj_mass_heart01"), load("obj_mark_heart01"), load("obj_build01_01"),
  ]);
  const suit = new Group();
  suit.add(tile, heart);
  suit.position.x = -5.5;
  shop.position.x = 6;
  scene.add(suit, shop);

  const original = new Map<Mesh, Material | Material[]>();
  scene.traverse((node) => {
    if (node instanceof Mesh) original.set(node, node.material);
  });
  await applyFortuneStreetMaterials(scene, assets.manifest);
  const shaded = new Map([...original.keys()].map((mesh) => [mesh, mesh.material]));
  const draw = () => renderer.render(scene, mode.value === "inspect" ? camera : gameCamera);
  shading.disabled = false;
  shading.onchange = () => {
    for (const [mesh, material] of shading.checked ? shaded : original) mesh.material = material;
    draw();
  };
  const reset = () => {
    controls.target.set(0, 2, 0);
    camera.position.copy(controls.target).add(new Vector3(13, 15, 31));
    camera.zoom = 1;
    camera.updateProjectionMatrix();
    controls.update();
    draw();
  };
  const resize = () => {
    const { clientWidth: width, clientHeight: height } = canvas;
    if (!width || !height) return;
    const aspect = width / height;
    const halfHeight = Math.max(7.75, 14 / aspect);
    gameCamera.aspect = aspect;
    gameCamera.updateProjectionMatrix();
    camera.left = -halfHeight * aspect;
    camera.right = halfHeight * aspect;
    camera.top = halfHeight;
    camera.bottom = -halfHeight;
    camera.updateProjectionMatrix();
    renderer.setSize(width, height, false);
    draw();
  };
  function frameSelection() {
    const inspect = mode.value === "inspect";
    controls.enabled = inspect;
    if (inspect) reset();
    else {
      const pose = fortuneStreetGameCameraPose(mode.value === "dice" ? "dice" : "avatar", [-5.5, 0, 0], 0, 1);
      gameCamera.position.set(...pose.eye);
      gameCamera.lookAt(...pose.target);
      gameCamera.fov = pose.projection.fovDegrees;
      gameCamera.near = pose.projection.near;
      gameCamera.far = pose.projection.far;
      gameCamera.updateProjectionMatrix();
      draw();
    }
    status.textContent = inspect ? "Drag to orbit · Scroll or pinch to zoom" : "Gameplay framing centred on the heart square";
  }
  mode.onchange = frameSelection;
  controls.addEventListener("change", draw);
  document.querySelector("button")!.onclick = frameSelection;
  new ResizeObserver(resize).observe(canvas);
  reset();
  resize();
  status.textContent = "Drag to orbit · Scroll or pinch to zoom";
  document.body.dataset.ready = "true";
}

renderPreview().catch((error: unknown) => {
  document.querySelector("#status")!.textContent =
    error instanceof Error ? error.message : String(error);
});
