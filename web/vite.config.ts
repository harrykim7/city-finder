import { readFileSync } from "node:fs";
import { cloudflare } from "@cloudflare/vite-plugin";
import react from "@vitejs/plugin-react";
import { defineConfig, type Plugin } from "vite";

/** Stops a build for the web while the data still holds figures we have no permission to publish. */
const publishable: Plugin = {
  name: "publishable-data",
  apply: "build",
  buildStart() {
    const data = JSON.parse(readFileSync(new URL("./public/data/cities.json", import.meta.url), "utf8"));
    if (!data.publishable)
      this.error("The city data includes sources that need permission. Rebuild it with: build.py --public (see docs/METHODS.md)");
  },
};

export default defineConfig({
  // The Cloudflare plugin has nothing to do in unit tests.
  plugins: [publishable, react(), !process.env.VITEST && cloudflare()],
  environments: { client: { build: { rollupOptions: { input: ["index.html", "methods.html"] } } } },
});
