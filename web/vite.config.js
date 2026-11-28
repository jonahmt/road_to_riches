import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";
import { fileURLToPath, URL } from "node:url";
import { selectGameAssetPack } from "./assetPackSelection.js";

export default defineConfig(() => {
  const pack = selectGameAssetPack(process.env.VITE_GAME_ASSET_PACK);
  return {
  plugins: [react()],
  resolve: {
    alias: {
      "@game-asset-pack": fileURLToPath(new URL(`./src/assets/packs/${pack}.ts`, import.meta.url)),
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
