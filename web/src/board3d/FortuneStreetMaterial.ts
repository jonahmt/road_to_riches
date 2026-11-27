import {
  ClampToEdgeWrapping,
  FrontSide,
  GLSL3,
  LinearFilter,
  Mesh,
  MirroredRepeatWrapping,
  NearestFilter,
  NoColorSpace,
  RawShaderMaterial,
  RepeatWrapping,
  TextureLoader,
  Vector3,
  type IUniform,
  type Material,
  type Object3D,
  type Texture,
} from "three";

type RGBA = [number, number, number, number];

interface Channel {
  matColor: RGBA;
  ambColor: RGBA;
  matColorSource: number;
  ambColorSource: number;
  lightingEnabled: boolean;
  litMask: number;
}
interface Combiner {
  inputs: number[];
  op: number;
  bias: number;
  scale: number;
  clamp: boolean;
  outputReg: number;
}

interface Stage {
  color: Combiner;
  alpha: Combiner;
  channelId: number;
  texMap: number;
  texCoordId: number;
  konstColorSel: number;
  konstAlphaSel: number;
  textureSwapTable: number;
  rasterSwapTable: number;
}

interface Sampler {
  textureName: string;
  texMap: number;
  wrapS: number;
  wrapT: number;
  minFilter: number;
  magFilter: number;
}

interface MaterialDefinition {
  name: string;
  samplers: Sampler[];
  texgens: {
    index: number;
    source: string;
    mapMode: number;
    refLight: number;
    srtMatrix: number[][];
    effectMatrix: number[][];
  }[];
  lighting: {
    channels: {
      color: Channel;
      alpha: Channel;
    }[];
  };
  tev: {
    stages: Stage[];
    registers: { raw: RGBA }[];
    constants: { raw: RGBA }[];
  };
  rop: {
    blendMode: number;
    srcFactor: number;
    dstFactor: number;
    depthTest: boolean;
    depthFunc: number;
    depthWrite: boolean;
    cullMode: number;
  };
  alphaTest: {
    compareA: number;
    compareB: number;
    op: number;
  };
}

export interface FortuneStreetMaterialManifest {
  schemaVersion: number;
  materialsByName: Record<string, MaterialDefinition>;
  texturesByName: Record<string, { pngDataUrl: string }>;
  lighting: {
    lights: {
      id: number;
      enabled: boolean;
      isSpecular: boolean;
      direction: [number, number, number];
    }[];
  };
}

function requireState(ok: boolean, feature: string): asserts ok {
  if (!ok) throw new Error("Unsupported Wii material state: " + feature);
}

function vec(values: number[]): string {
  if (!values.every(Number.isFinite)) throw new Error("Invalid material coefficient");
  return "vec" + values.length + "(" + values.map((n) => n.toFixed(9)).join(",") + ")";
}

function colorInput(id: number): string {
  const colors = [
    "tex.rgb",
    "ivec3(tex.a)",
    "ras.rgb",
    "ivec3(ras.a)",
    "ivec3(255)",
    "ivec3(128)",
    "k.rgb",
    "ivec3(0)",
  ];
  if (id < 8) return id % 2 ? `ivec3(reg${id >> 1}.a)` : `reg${id >> 1}.rgb`;
  requireState(id <= 15, "color selector " + id);
  return colors[id - 8];
}

function alphaInput(id: number): string {
  requireState(id >= 0 && id <= 7, "alpha selector " + id);
  return id < 4 ? `reg${id}.a` : ["tex.a", "ras.a", "k.a", "0"][id - 4];
}

function konst(id: number, palette: { raw: RGBA }[], rgb: boolean): number[] {
  let values: number[];
  if (id < 8) {
    values = [255, 224, 192, 160, 128, 96, 64, 32].slice(id, id + 1);
  } else if (rgb && id >= 12 && id <= 15) {
    return palette[id - 12].raw.slice(0, 3);
  } else {
    requireState(id >= 16 && id <= 31, "constant selector " + id);
    values = [palette[id % 4].raw[(id - 16) >> 2]];
  }
  return rgb ? Array(3).fill(values[0]) : values;
}

function stageCode(stage: Stage, material: MaterialDefinition): string {
  for (const unit of [stage.color, stage.alpha]) {
    requireState(unit.op === 0 && unit.bias === 0 && unit.clamp && unit.scale < 3, "TEV operation");
  }
  requireState(stage.textureSwapTable === 0 && stage.rasterSwapTable === 0, "channel swizzle");
  requireState(stage.channelId === 0 || stage.channelId === 7, "raster channel");
  requireState(
    material.samplers.some((s) => s.texMap === stage.texMap) &&
      material.texgens.some((g) => g.index === stage.texCoordId),
    "texture binding",
  );
  const k = [
    ...konst(stage.konstColorSel, material.tev.constants, true),
    ...konst(stage.konstAlphaSel, material.tev.constants, false),
  ];
  const inputs = stage.color.inputs.map((selector, i) =>
    `ivec4(${colorInput(selector)}, ${alphaInput(stage.alpha.inputs[i])})`,
  );
  const scale = [1 << stage.color.scale, 1 << stage.alpha.scale];
  // The GX interpolation coefficient spans 0..256. Scaling takes place before the rounding step.
  return `{
    ivec4 tex = ivec4(round(texture(map${stage.texMap}, coord${stage.texCoordId}) * 255.0));
    ivec4 ras = ${stage.channelId === 7 ? "ivec4(0)" : "ivec4(round(raster * 255.0))"};
    ivec4 k = ivec4(${k.join(",")});
    ivec4 a = ${inputs[0]}, b = ${inputs[1]}, c = ${inputs[2]}, d = ${inputs[3]};
    ivec4 scale = ivec4(${scale[0]}, ${scale[0]}, ${scale[0]}, ${scale[1]});
    ivec4 interpolated = (a * 256 + (b - a) * (c + c / 128)) * scale;
    ivec4 value = clamp(d * scale + (interpolated + 128) / 256, 0, 255);
    reg${stage.color.outputReg}.rgb = value.rgb;
    reg${stage.alpha.outputReg}.a = value.a;
  }`;
}

function rasterComponent(channel: Channel, component: "rgb" | "a"): string {
  const material = channel.matColorSource === 1 ? "color" : vec(channel.matColor);
  if (!channel.lightingEnabled) return material + "." + component;
  // These archived channels specify no diffuse lights. Runtime overrides are a separate game state.
  requireState(channel.litMask === 0, "diffuse light mask");
  const ambient = channel.ambColorSource === 1 ? "color" : vec(channel.ambColor);
  return material + "." + component + " * " + ambient + "." + component;
}

function createGxMaterial(def: MaterialDefinition, maps: Texture[], manifest: FortuneStreetMaterialManifest) {
  const rop = def.rop;
  const translucent = rop.blendMode === 1;
  requireState(
    rop.blendMode === 0 || (translucent && rop.srcFactor === 4 && rop.dstFactor === 5),
    "blending",
  );
  requireState(rop.depthFunc === 3 && rop.cullMode === 2, "depth or culling");
  requireState(
    def.alphaTest.compareA === 7 && def.alphaTest.compareB === 7 && def.alphaTest.op === 0,
    "alpha test",
  );
  const channels = def.lighting.channels[0];
  const uniforms: Record<string, IUniform> = {};
  const varying = def.texgens.map((g) => "vec2 coord" + g.index + ";");
  const specularLights: string[] = [];
  const coordinates = def.texgens.map((g) => {
    let input: string;
    if (g.mapMode === 0 && g.source === "TEX0") input = "uv";
    else if (g.mapMode === 1 && g.source === "NORMAL") {
      input = "vec2(0.5) + vec2(0.5,-0.5)*viewNormal.xy";
    } else {
      requireState(g.mapMode === 4 && g.source === "NORMAL", "texture coordinate generation");
      const light = manifest.lighting.lights.find((l) => l.id === g.refLight && l.enabled);
      requireState(!!light, "referenced specular-map light");
      const name = "light" + g.index;
      uniforms[name] = { value: new Vector3(...light.direction).normalize() };
      specularLights.push("uniform vec3 " + name + ";");
      const look = light.isSpecular ? "-" + name : "normalize(eyeAxis - " + name + ")";
      input = `specularUV(worldNormal, ${look})`;
    }
    requireState(
      g.effectMatrix.every((row, i) => row.every((v, j) => v === Number(i === j))),
      "texture effect matrix",
    );
    const [s, t] = g.srtMatrix;
    return `{ vec3 st = vec3(${input}, 1.0); coord${g.index} = vec2(dot(st, ${vec(s)}), dot(st, ${vec(t)})); }`;
  });
  def.samplers.forEach((sampler, i) => {
    uniforms["map" + sampler.texMap] = { value: maps[i] };
  });
  const vertexShader = `
    precision highp float;
    uniform mat4 modelViewMatrix, projectionMatrix, viewMatrix;
    uniform mat3 normalMatrix;
    in vec3 position, normal;
    in vec4 color;
    in vec2 uv;
    out vec4 raster;
    ${varying.map((s) => "out " + s).join("\n")}
    ${specularLights.join("\n")}
    vec2 specularUV(vec3 normalWorld, vec3 look) {
      vec3 up = (abs(look.x) + abs(look.z) < 0.000001) ? vec3(0,0,sign(look.y)) : vec3(0,1,0);
      vec3 right = normalize(cross(up, look));
      vec3 top = cross(look, right);
      return vec2(0.5 + 0.5 * dot(normalWorld,right), 0.5 - 0.5 * dot(normalWorld,top));
    }
    void main() {
      vec3 viewNormal = normalize(normalMatrix * normal);
      mat3 inverseView = transpose(mat3(viewMatrix));
      vec3 worldNormal = inverseView * viewNormal;
      vec3 eyeAxis = inverseView[2];
      ${coordinates.join("\n")}
      raster = vec4(${rasterComponent(channels.color, "rgb")}, ${rasterComponent(channels.alpha, "a")});
      gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
    }`;
  const fragmentShader = `
    precision highp float;
    precision highp int;
    in vec4 raster;
    out vec4 result;
    ${varying.map((s) => "in " + s).join("\n")}
    ${def.samplers.map((sampler) => `uniform sampler2D map${sampler.texMap};`).join("\n")}
    void main() {
      ${def.tev.registers.map((register, i) => `ivec4 reg${i} = ivec4(${register.raw.join(",")});`).join("\n")}
      ${def.tev.stages.map((stage) => stageCode(stage, def)).join("\n")}
      result = vec4(vec3(reg0.rgb) / 255.0, ${translucent ? "float(reg0.a) / 255.0" : "1.0"});
    }`;
  return new RawShaderMaterial({
    name: def.name,
    glslVersion: GLSL3,
    uniforms,
    vertexShader,
    fragmentShader,
    side: FrontSide,
    transparent: translucent,
    depthTest: rop.depthTest,
    depthWrite: rop.depthWrite,
  });
}

export async function applyFortuneStreetMaterials(
  root: Object3D,
  manifest: FortuneStreetMaterialManifest,
) {
  requireState(manifest.schemaVersion === 1, "material manifest version");
  const loader = new TextureLoader();
  const wrap = [ClampToEdgeWrapping, RepeatWrapping, MirroredRepeatWrapping];
  const textures = new Map<string, Promise<Texture>>();
  const replacements = new Map<string, Promise<Material>>();
  function loadSampler(s: Sampler): Promise<Texture> {
    const key = [s.textureName, s.wrapS, s.wrapT, s.minFilter, s.magFilter].join("/");
    const existing = textures.get(key);
    if (existing) return existing;
    const record = manifest.texturesByName[s.textureName];
    requireState(
      !!record?.pngDataUrl &&
        s.minFilter <= 1 &&
        s.magFilter <= 1 &&
        !!wrap[s.wrapS] &&
        !!wrap[s.wrapT],
      "texture sampler " + s.textureName,
    );
    const task = loader.loadAsync(record.pngDataUrl).then((tex) => {
      tex.colorSpace = NoColorSpace;
      tex.flipY = false;
      tex.generateMipmaps = false;
      tex.wrapS = wrap[s.wrapS];
      tex.wrapT = wrap[s.wrapT];
      tex.magFilter = s.magFilter === 0 ? NearestFilter : LinearFilter;
      tex.minFilter = s.minFilter === 0 ? NearestFilter : LinearFilter;
      return tex;
    });
    textures.set(key,task);
    return task;
  }
  function replacement(material: Material): Promise<Material> {
    let newMaterial = replacements.get(material.name);
    if (newMaterial) return newMaterial;
    const def = manifest.materialsByName[material.name];
    requireState(!!def, "material " + material.name);
    newMaterial = Promise.all(def.samplers.map(loadSampler)).then((maps) =>
      createGxMaterial(def, maps, manifest),
    );
    replacements.set(material.name,newMaterial);
    return newMaterial;
  }
  const meshes: Mesh[] = [];
  root.traverse((node) => {
    if (node instanceof Mesh) meshes.push(node);
  });
  await Promise.all(
    meshes.map(async (mesh) => {
      mesh.material = Array.isArray(mesh.material)
        ? await Promise.all(mesh.material.map(replacement))
        : await replacement(mesh.material);
    }),
  );
}
