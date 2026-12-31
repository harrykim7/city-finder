import { defineConfig } from "cf/config";

// Static files only: no Worker script, database or storage. Scoring runs in the visitor's browser.
export default defineConfig({
  worker: {
    name: "city-finder",
    compatibilityDate: "2026-12-31",
  },
});
