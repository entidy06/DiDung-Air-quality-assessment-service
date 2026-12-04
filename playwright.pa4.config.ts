import { defineConfig } from "@playwright/test";
import baseline from "./playwright.config";

export default defineConfig(baseline, {
  testMatch: "**/*.pa4-web.ts",
  grepInvert: /@optional\b/,
  outputDir: "test-results-pa4",
});
