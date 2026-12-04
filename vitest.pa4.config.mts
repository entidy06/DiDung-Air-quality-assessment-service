import { defineConfig } from "vitest/config";
import baseline from "./vitest.config.mts";

export default defineConfig({
  ...baseline,
  test: { ...baseline.test, include: ["tests/**/*.pa4-api.ts"] },
});
