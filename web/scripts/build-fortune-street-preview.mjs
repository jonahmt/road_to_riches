import { readFile, writeFile } from "node:fs/promises";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { build } from "vite";

const web = fileURLToPath(new URL("../", import.meta.url));
const runtime = path.resolve(web, "../.runtime");
const modelDirectory = process.argv[2] || path.join(runtime, "fortune-street-models");
const materialFile = process.argv[3] || path.join(runtime, "fortune-street-materials", "materials.json");
const output = path.join(runtime, "fortune-street-preview.html");
const names = ["obj_mass_heart01", "obj_mark_heart01", "obj_build01_01"];
const models = Object.fromEntries(await Promise.all(names.map(async (name) => [
  name, (await readFile(path.join(modelDirectory, name + ".glb"))).toString("base64"),
])));
const manifest = JSON.parse(await readFile(materialFile, "utf8"));
const result = await build({
  root: web,
  configFile: false,
  build: {
    write: false,
    lib: {
      entry: path.join(web, "src/board3d/fortuneStreetPreview.ts"),
      name: "FortuneStreetPreview",
      formats: ["iife"],
    },
  },
});
const chunks = (Array.isArray(result) ? result : [result]).flatMap((part) => part.output);
if (chunks.length !== 1 || chunks[0].type !== "chunk") {
  throw new Error("The offline viewer must compile to a single JavaScript file");
}
const template = await readFile(path.join(web, "scripts/fortune-street-preview.html"), "utf8");
const data = JSON.stringify({ models, manifest }).replaceAll("<", "\\u003c");
const script = chunks[0].code.replace(/<\/script/gi, "<\\/script");
const html = template.replace("<!-- preview data -->", () => '<script type="application/json" id="assets">' + data + "</script>")
  .replace("<!-- preview script -->", () => "<script>" + script + "</script>");
await writeFile(output, html);
console.log(output);
