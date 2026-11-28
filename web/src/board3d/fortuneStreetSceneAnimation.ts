import { AnimationClip, Color, Material, Matrix3, Mesh, Object3D, RawShaderMaterial, SRGBColorSpace, Texture, Vector4 } from "three";

export function sceneClipWithLocalScales(model: string, clip: AnimationClip): AnimationClip {
  if (model !== "gim_bg001_kamome01") return clip;
  const wingScale = clip.tracks.find(({ name }) => name === "joint2.scale");
  if (!wingScale?.values.every((value) => value === 5)) return clip;

  // The older seagull export repeats its body's inherited 5× scale in every
  // wing segment. Preserve the GLB's local bind scale on those child bones.
  return new AnimationClip(clip.name, clip.duration,
    clip.tracks.filter(({ name }) => !/^joint[2-9]\.scale$/.test(name)), clip.blendMode);
}

type Curve = number | [frame: number, value: number, tangent: number][];
type SrtChannels = [Curve, Curve, Curve, Curve, Curve];
interface ColorChannel {
  mask: number;
  values: number[];
}

export interface MaterialAnimation<Channel> {
  lastFrame: number;
  loop: boolean;
  materials: Record<string, Channel>;
}

export interface SceneMaterialAnimations {
  textureAnimations?: Record<string, MaterialAnimation<SrtChannels>>;
  colorAnimations?: Record<string, MaterialAnimation<ColorChannel>>;
}

interface Setting {
  speed: number;
  startFrame: number;
  loop: boolean;
}

export interface ResolvedMaterialAnimation<Channel> {
  setting: Setting;
  animation: MaterialAnimation<Channel>;
}

type SceneMaterial = Material & { color?: Color; map?: Texture };
type ResolvedSrt = ResolvedMaterialAnimation<SrtChannels>;
type ResolvedColor = ResolvedMaterialAnimation<ColorChannel>;

function sample(curve: Curve, frame: number) {
  if (typeof curve === "number") return curve;
  const first = curve[0], last = curve[curve.length - 1];
  if (frame <= first[0]) return first[1];
  if (frame >= last[0]) return last[1];
  const end = curve.findIndex(([keyFrame]) => keyFrame > frame);
  const [a, b] = [curve[end - 1], curve[end]];
  const width = b[0] - a[0];
  const t = (frame - a[0]) / width;
  const t2 = t * t, t3 = t2 * t;
  return (2 * t3 - 3 * t2 + 1) * a[1] + (t3 - 2 * t2 + t) * width * a[2]
    + (-2 * t3 + 3 * t2) * b[1] + (t3 - t2) * width * b[2];
}

function frameAt(binding: ResolvedMaterialAnimation<unknown>, seconds: number, frameRate: number) {
  const { setting, animation } = binding;
  const phase = setting.startFrame + seconds * frameRate * setting.speed;
  const end = animation.lastFrame;
  return setting.loop && end > 0
    ? ((phase % end) + end) % end
    : Math.max(0, Math.min(phase, end));
}

function updateTexture(matrix: Matrix3, channels: SrtChannels, frame: number) {
  const [s, t, angle, x, y] = channels.map((channel) => sample(channel, frame));
  const sin = Math.sin(angle * Math.PI / 180), cos = Math.cos(angle * Math.PI / 180);
  matrix.set(
    s * cos, s * sin, s * (-0.5 * cos - (0.5 * sin - 0.5) - x),
    -t * sin, t * cos, t * (-0.5 * cos + (0.5 * sin - 0.5) + y) + 1,
    0, 0, 1,
  );
}

function sampleColor(channel: ColorChannel, base: number, frame: number) {
  const last = channel.values.length - 1;
  const index = Math.min(last, Math.floor(frame));
  const next = Math.min(last, index + 1);
  const ratio = frame - Math.floor(frame);
  const a = channel.values[index], b = channel.values[next];
  return [24, 16, 8, 0].map((offset) => {
    const av = (a >>> offset) & 255;
    const bv = (b >>> offset) & 255;
    const animatedByte = Math.round(av + (bv - av) * ratio);
    return ((((base & channel.mask) >>> offset) & 255) | animatedByte) / 255;
  });
}

export function bindSceneMaterialAnimations(
  instance: Object3D,
  textureBinding: ResolvedSrt | undefined,
  colorBinding: ResolvedColor | undefined,
  frameRate: number,
) {
  const materialCopies = new Map<SceneMaterial, SceneMaterial>();
  const restore: (() => void)[] = [];
  const dispose: (() => void)[] = [];
  const update: ((seconds: number) => void)[] = [];

  function bindMaterial(source: SceneMaterial) {
    const srt = textureBinding?.animation.materials[source.name];
    const color = colorBinding?.animation.materials[source.name];
    const nativeUniforms = source instanceof RawShaderMaterial ? source.uniforms : undefined;
    if ((!srt || (!source.map && !nativeUniforms?.gxTex0)) && !color) return source;
    const bound = materialCopies.get(source);
    if (bound) return bound;
    const material = source.clone();
    materialCopies.set(source, material);
    dispose.push(() => material.dispose());
    if (material instanceof RawShaderMaterial) {
      const nativeTex: Matrix3 | undefined = material.uniforms.gxTex0?.value;
      const nativeColor: Vector4 | undefined = material.uniforms.gxMat0?.value;
      if (srt && textureBinding && nativeTex) {
        update.push((seconds) => updateTexture(nativeTex, srt, frameAt(textureBinding, seconds, frameRate)));
      }
      if (color && colorBinding && nativeColor) {
        const base = nativeColor.toArray().reduce((value, component) => (value << 8) | Math.round(component * 255), 0);
        update.push((seconds) => {
          const [r, g, b, a] = sampleColor(color, base, frameAt(colorBinding, seconds, frameRate));
          nativeColor.set(r, g, b, a);
        });
      }
      return material;
    }
    if (srt && source.map && textureBinding) {
      const texture = source.map.clone();
      material.map = texture;
      texture.matrixAutoUpdate = false;
      texture.needsUpdate = true;
      dispose.push(() => texture.dispose());
      update.push((seconds) => updateTexture(texture.matrix, srt, frameAt(textureBinding, seconds, frameRate)));
    }
    if (color && colorBinding) {
      const base = ((source.color?.getHex(SRGBColorSpace) ?? 0xffffff) << 8)
        | Math.round(source.opacity * 255);
      if (color.values.some((value) => (((base & color.mask) | value) & 255) < 255)) {
        material.transparent = true;
      }
      update.push((seconds) => {
        const [r, g, b, a] = sampleColor(color, base, frameAt(colorBinding, seconds, frameRate));
        material.color?.setRGB(r, g, b, SRGBColorSpace);
        material.opacity = a;
      });
    }
    return material;
  }

  instance.traverse((object) => {
    if (!(object instanceof Mesh)) return;
    const source = object.material;
    object.material = Array.isArray(source) ? source.map(bindMaterial) : bindMaterial(source);
    restore.push(() => { object.material = source; });
  });
  return {
    sample(seconds: number) { update.forEach((sample) => sample(seconds)); },
    dispose() {
      restore.forEach((reset) => reset());
      dispose.forEach((release) => release());
    },
  };
}
