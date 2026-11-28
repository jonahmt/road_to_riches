import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";
import { fileURLToPath, URL } from "node:url";
import { selectGameAssetPack } from "./assetPackSelection.js";

export default defineConfig(() => {
  const pack = selectGameAssetPack(process.env.VITE_GAME_ASSET_PACK);
  const localBackdrop = process.env.VITE_LOCAL_TRODAIN_BACKDROP === "1";
  if (localBackdrop && pack !== "project") {
    throw new Error("The local Trodain backdrop requires the project UI pack.");
  }
  const packModule = (name) => fileURLToPath(new URL(`./src/assets/packs/${name}.ts`, import.meta.url));
  return {
  plugins: [react()],
  resolve: {
    alias: {
      "@game-asset-pack": packModule(pack),
      "@board-asset-pack": packModule(localBackdrop ? "localTrodainBoard" : pack),
    },
  },
  server: {
    host: "127.0.0.1",
    port: 5173,
    proxy: {
      "/api/design-review": "http://127.0.0.1:15227",
    },
  },
  build: {
    rollupOptions: {
      input: {
        game: fileURLToPath(new URL("./index.html", import.meta.url)),
        review: fileURLToPath(new URL("./review.html", import.meta.url)),
      },
    },
  },
  };
});
