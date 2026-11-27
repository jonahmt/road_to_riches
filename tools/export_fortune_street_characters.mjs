#!/usr/bin/env node
/** Export a textured, skinned BRRES model with selected native CHR0 clips to GLB. */

import { createHash } from "node:crypto";
import { readFile, writeFile, mkdir, lstat, symlink } from "node:fs/promises";
import { basename, dirname, join, resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";
import { deflateSync } from "node:zlib";

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const DEFAULT_REFERENCE = join(ROOT, ".runtime/char-export-reference");
const DEFAULT_OUTPUT = join(ROOT, ".runtime/fortune-street-characters");
const REFERENCE_COMMIT = "66211a5d3a61178f9f3a674474040b08a1b41636";

function parseArgs(argv) {
  const options = { clip: [], replace_texture: [], material_color: [] };
  for (let i = 0; i < argv.length; i++) {
    const arg = argv[i];
    if (arg === "--help" || arg === "-h") options.help = true;
    else if (arg === "--scene-model") options.scene_model = true;
    else if (["--archive", "--animation-archive", "--model", "--clip", "--idle-clip", "--run-clip", "--out", "--reference", "--replace-texture", "--material-color"].includes(arg)) {
      const value = argv[++i];
      if (!value) throw new Error(`Missing value for ${arg}`);
      const key = arg.slice(2).replaceAll("-", "_");
      if (key === "clip" || key === "replace_texture" || key === "material_color") options[key].push(value);
      else options[key] = value;
    } else throw new Error(`Unknown argument: ${arg}`);
  }
  return options;
}

function decompressLz11(bytes) {
  if (bytes[0] !== 0x11) return bytes;
  if (bytes.length < 4) throw new Error("Truncated LZ11 header");
  let size = bytes[1] | (bytes[2] << 8) | (bytes[3] << 16);
  let cursor = 4;
  if (!size) {
    if (bytes.length < 8) throw new Error("Truncated extended LZ11 header");
    size = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength).getUint32(4, true);
    cursor = 8;
  }
  if (!size || size > 512 * 1024 * 1024) throw new Error(`Invalid LZ11 output size: ${size}`);
  const output = new Uint8Array(size);
  let written = 0;
  try {
    while (written < size) {
      const flags = bytes[cursor++];
      for (let bit = 7; bit >= 0 && written < size; bit--) {
        const first = bytes[cursor++];
        if (!(flags & (1 << bit))) { output[written++] = first; continue; }
        const second = bytes[cursor++];
        const marker = first >>> 4;
        let length, distance;
        if (marker === 0) {
          const third = bytes[cursor++];
          length = (((first & 0xF) << 4) | (second >>> 4)) + 0x11;
          distance = (((second & 0xF) << 8) | third) + 1;
        } else if (marker === 1) {
          const third = bytes[cursor++], fourth = bytes[cursor++];
          length = (((first & 0xF) << 12) | (second << 4) | (third >>> 4)) + 0x111;
          distance = (((third & 0xF) << 8) | fourth) + 1;
        } else {
          length = marker + 1;
          distance = (((first & 0xF) << 8) | second) + 1;
        }
        if (distance > written || written + length > size) throw new Error("Invalid LZ11 back-reference");
        for (let i = 0; i < length; i++) { output[written] = output[written - distance]; written++; }
      }
    }
  } catch (error) {
    if (error instanceof RangeError) throw new Error("Truncated LZ11 payload");
    throw error;
  }
  return output;
}

function stripExporterExtras(bytes, materialColors = []) {
  const source = Buffer.from(bytes.buffer, bytes.byteOffset, bytes.byteLength);
  if (source.toString("ascii", 0, 4) !== "glTF" || source.readUInt32LE(4) !== 2) {
    throw new Error("GLTFExporter returned an invalid GLB header");
  }
  let offset = 12;
  let removedExtraBytes = 0;
  const chunks = [];
  while (offset < source.length) {
    if (offset + 8 > source.length) throw new Error("Truncated GLB chunk header");
    const length = source.readUInt32LE(offset);
    const type = source.readUInt32LE(offset + 4);
    const end = offset + 8 + length;
    if (end > source.length) throw new Error("Truncated GLB chunk payload");
    let payload = source.subarray(offset + 8, end);
    if (type === 0x4E4F534A) {
      const document = JSON.parse(payload.toString("utf8").trimEnd());
      const strip = (value) => {
        if (!value || typeof value !== "object") return;
        if (!Array.isArray(value) && Object.hasOwn(value, "extras")) {
          removedExtraBytes += Buffer.byteLength(JSON.stringify(value.extras));
          delete value.extras;
        }
        for (const child of Object.values(value)) strip(child);
      };
      strip(document);
      for (const override of materialColors) {
        const [name, encoded] = override.split("=", 2);
        const channels = encoded?.replace(/^#/, "").match(/.{2}/g)?.map((byte) => parseInt(byte, 16) / 255);
        if (!name || !channels || ![3, 4].includes(channels.length) || channels.some((channel) => !Number.isFinite(channel))) {
          throw new Error(`Invalid --material-color ${override}; use NAME=#RRGGBB or NAME=#RRGGBBAA`);
        }
        const material = (document.materials ?? []).find((entry) => entry.name === name);
        if (!material) throw new Error(`Material color override target is missing: ${name}`);
        material.pbrMetallicRoughness ??= {};
        material.pbrMetallicRoughness.baseColorFactor = channels.length === 3 ? [...channels, 1] : channels;
      }
      const raw = Buffer.from(JSON.stringify(document));
      const paddedLength = (raw.length + 3) & ~3;
      payload = Buffer.alloc(paddedLength, 0x20);
      raw.copy(payload);
    }
    chunks.push({ type, payload });
    offset = end;
  }
  const totalLength = 12 + chunks.reduce((sum, chunk) => sum + 8 + chunk.payload.length, 0);
  const header = Buffer.alloc(12);
  header.write("glTF", 0, "ascii");
  header.writeUInt32LE(2, 4);
  header.writeUInt32LE(totalLength, 8);
  const body = chunks.map(({ type, payload }) => {
    const chunkHeader = Buffer.alloc(8);
    chunkHeader.writeUInt32LE(payload.length, 0);
    chunkHeader.writeUInt32LE(type, 4);
    return Buffer.concat([chunkHeader, payload]);
  });
  return { data: Buffer.concat([header, ...body]), removedExtraBytes };
}

function crc32(bytes) {
  let crc = 0xFFFFFFFF;
  for (const byte of bytes) {
    crc ^= byte;
    for (let bit = 0; bit < 8; bit++) crc = (crc >>> 1) ^ ((crc & 1) ? 0xEDB88320 : 0);
  }
  return (crc ^ 0xFFFFFFFF) >>> 0;
}

function pngChunk(tag, payload) {
  const type = Buffer.from(tag);
  const length = Buffer.alloc(4);
  length.writeUInt32BE(payload.length);
  const checksum = Buffer.alloc(4);
  checksum.writeUInt32BE(crc32(Buffer.concat([type, payload])));
  return Buffer.concat([length, type, payload, checksum]);
}

function encodeRgbaPng(width, height, rgba) {
  if (!width || !height || rgba.length !== width * height * 4) throw new Error("Invalid decoded TEX0 pixels");
  const rows = Buffer.alloc(height * (width * 4 + 1));
  for (let y = 0; y < height; y++) {
    const row = y * (width * 4 + 1);
    Buffer.from(rgba.buffer, rgba.byteOffset + y * width * 4, width * 4).copy(rows, row + 1);
  }
  const header = Buffer.alloc(13);
  header.writeUInt32BE(width, 0);
  header.writeUInt32BE(height, 4);
  header[8] = 8;
  header[9] = 6;
  return Buffer.concat([
    Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]),
    pngChunk("IHDR", header), pngChunk("IDAT", deflateSync(rows)), pngChunk("IEND", Buffer.alloc(0)),
  ]);
}

// Three.js GLTFExporter is browser-first. Its DataTexture export needs only this
// tiny canvas surface; TEX0 is already decoded RGBA, so no browser image APIs are needed.
function installPngCanvas() {
  if (typeof globalThis.OffscreenCanvas !== "undefined") return;
  globalThis.ImageData = class ImageData {
    constructor(data, width, height) { this.data = data; this.width = width; this.height = height; }
  };
  globalThis.OffscreenCanvas = class OffscreenCanvas {
    constructor(width, height) { this.width = width; this.height = height; this.pixels = null; }
    getContext() {
      return {
        putImageData: (image) => { this.pixels = image.data; },
        translate() {}, scale() {},
      };
    }
    async convertToBlob() {
      if (!this.pixels) throw new Error("GLTFExporter did not provide decoded RGBA pixels");
      return new Blob([encodeRgbaPng(this.width, this.height, this.pixels)], { type: "image/png" });
    }
  };
  globalThis.FileReader = class FileReader {
    readAsArrayBuffer(blob) {
      blob.arrayBuffer().then((value) => {
        this.result = value;
        this.onload?.({ target: this });
        this.onloadend?.({ target: this });
      }).catch((error) => this.onerror?.(error));
    }
  };
}

function autoAnimationNames(available) {
  const names = [...available];
  const idle = names.find((name) => /(?:^|_)stand_?01$/i.test(name))
    ?? names.find((name) => /stand|idle/i.test(name));
  const run = names.find((name) => /(?:walk_left|walk_02|run)/i.test(name));
  return { idle, run };
}

function usage() {
  return `Export original Wii character BRRES to a skinned GLB with native CHR0 clips.

Usage:
  node tools/export_fortune_street_characters.mjs --archive FILE.brres|FILE.cmpres [options]

Options:
  --model NAME       MDL0 name (defaults to the BRRES filename)
  --animation-archive FILE  Optional separate CHR0 source (also accepts .cmpres)
  --replace-texture OLD=NEW Replace a native BRRES texture reference; repeatable
  --material-color NAME=#RRGGBB Set an exported glTF base color; repeatable
  --clip NAME        Include a CHR0 clip; repeatable. CHR0 is sampled at 60 Hz.
  --idle-clip NAME   Rename this source clip to the glTF animation name "idle"
  --run-clip NAME    Rename this source clip to the glTF animation name "run"
  --scene-model      Export a weighted scene model, allowing bind-pose/single clips without idle/run roles
  --out FILE.glb     Output GLB (default .runtime/fortune-street-characters/<model>.glb)
  --reference DIR    WiiListZ MKWii Advanced Editor source checkout

Exact Castle Trodain roster (Guest B, Diddy Kong, Birdo, Donkey Kong):
  tools/export_fortune_street_trodain_characters.sh VANILLA-FILES [--output DIR] [--node EXECUTABLE]

Setup with the project's existing web dependencies (Node.js 18+, no native/system dependencies):
  pnpm --dir web install --frozen-lockfile
  git clone https://github.com/WiiListZ/mkwii-advanced-editor.git .runtime/char-export-reference
  git -C .runtime/char-export-reference checkout ${REFERENCE_COMMIT}
  ln -s ../../web/node_modules .runtime/char-export-reference/node_modules

The upstream converter is MIT licensed; its LICENSE is kept in the checkout.
`;
}

async function main() {
  const args = parseArgs(process.argv.slice(2));
  if (args.help) { process.stdout.write(usage()); return; }
  if (!args.archive) throw new Error("--archive is required\n" + usage());

  const archivePath = resolve(args.archive);
  const reference = resolve(args.reference ?? DEFAULT_REFERENCE);
  const sourceNodeModules = join(reference, "node_modules/three/package.json");
  if (!(await exists(sourceNodeModules))) {
    throw new Error(`The local WiiListZ parser checkout needs Three.js resolution at ${sourceNodeModules}; see --reference.`);
  }
  const modelName = args.model ?? basename(archivePath).replace(/\.(brres|cmpres)$/i, "");
  const data = new Uint8Array(await readFile(archivePath));
  const [brresModule, modelModule, exportModule] = await Promise.all([
    import(pathToFileURL(join(reference, "web/js/formats/brres.js"))),
    import(pathToFileURL(join(reference, "web/js/editor/brresmodel.js"))),
    import(pathToFileURL(join(reference, "web/js/editor/brres-export.js"))),
  ]);
  const brres = brresModule.parseBRRES(decompressLz11(data));
  const animationArchivePath = args.animation_archive ? resolve(args.animation_archive) : archivePath;
  const animationData = args.animation_archive ? new Uint8Array(await readFile(animationArchivePath)) : data;
  const animationBrres = args.animation_archive
    ? brresModule.parseBRRES(decompressLz11(animationData)) : brres;
  const model = modelModule.mainModel(brres, modelName);
  if (!model || model.name !== modelName) throw new Error(`MDL0 model not found: ${modelName}`);
  if (!args.scene_model && model.bones.length < 2) throw new Error(`Model ${modelName} has no character skeleton`);

  const textureReplacements = args.replace_texture.map((entry) => {
    const [from, to] = entry.split("=", 2);
    if (!from || !to || !brres.textures.has(to)) throw new Error(`Invalid texture replacement ${entry}`);
    let count = 0;
    for (const material of model.materials) for (const layer of material.layers) {
      if (layer.texture === from) { layer.texture = to; count++; }
    }
    if (!count) throw new Error(`Model ${modelName} has no layer using ${from}`);
    return { from, to, count };
  });

  const auto = args.scene_model ? {} : autoAnimationNames(animationBrres.chr.keys());
  const idleSource = args.idle_clip ?? auto.idle;
  const runSource = args.run_clip ?? auto.run;
  const requested = new Set(args.clip);
  if (idleSource) requested.add(idleSource);
  if (runSource) requested.add(runSource);
  if (!requested.size && !args.scene_model) throw new Error(`No CHR0 clips selected for ${modelName}`);
  const selected = [...requested].map((name) => {
    const source = animationBrres.chr.get(name);
    if (!source) throw new Error(`CHR0 clip not found: ${name}`);
    const role = args.scene_model ? name : name === idleSource ? "idle" : name === runSource ? "run" : name;
    return { source, role };
  });
  if (!args.scene_model && (!selected.some(({ role }) => role === "idle") || !selected.some(({ role }) => role === "run"))) {
    throw new Error(`Model ${modelName} needs authored idle and run clips; pass --idle-clip and --run-clip.`);
  }

  installPngCanvas();
  const clips = selected.map(({ source, role }) => ({ ...source, name: role }));
  const exported = await exportModule.exportBRRESModelGLB(brres, model, { animations: clips });
  const packed = stripExporterExtras(exported.data, args.material_color);
  const outputPath = resolve(args.out ?? join(DEFAULT_OUTPUT, `${modelName}.glb`));
  await mkdir(dirname(outputPath), { recursive: true });
  await writeFile(outputPath, packed.data);
  const manifest = {
    schemaVersion: 1,
    model: modelName,
    sourceArchive: basename(archivePath),
    sourceSha256: createHash("sha256").update(data).digest("hex"),
    exporter: "WiiListZ/mkwii-advanced-editor web/js/editor/brres-export.js",
    exporterCommit: REFERENCE_COMMIT,
    exporterLicense: "MIT",
    glb: basename(outputPath),
    animations: Object.fromEntries(selected.map(({ source, role }) => [role, source.name])),
    animationArchive: basename(animationArchivePath),
    animationArchiveSha256: createHash("sha256").update(animationData).digest("hex"),
    skeletonBones: model.bones.length,
    meshParts: model.objects.length,
    texturedMaterials: [...new Set(model.materials.filter((material) => material.layers.some((layer) => brres.textures.has(layer.texture))).map((material) => material.name))].length,
    removedExporterExtraBytes: packed.removedExtraBytes,
    textureReplacements,
    materialColorOverrides: args.material_color,
  };
  const manifestPath = outputPath.replace(/\.glb$/i, ".json");
  await writeFile(manifestPath, JSON.stringify(manifest, null, 2) + "\n");
  process.stdout.write(`Exported ${manifest.model}: ${manifest.skeletonBones} bones, ${exported.animations} clips -> ${outputPath}\n`);
}

async function exists(path) {
  try { await lstat(path); return true; } catch { return false; }
}

main().catch((error) => {
  process.stderr.write(`Character export failed: ${error instanceof Error ? error.message : String(error)}\n`);
  process.exitCode = 1;
});
