import { defineConfig, globalIgnores } from "eslint/config";
import nextVitals from "eslint-config-next/core-web-vitals";
import nextTs from "eslint-config-next/typescript";

const eslintConfig = defineConfig([
  ...nextVitals,
  ...nextTs,
  globalIgnores([
    "node_modules/**",
    ".next/**",
    "out/**",
    "build/**",
    "next-env.d.ts",
    "didung-flood-ml/.venv/**",
    "didung-flood-ml/reports/flood-watch-v4/compiled/**",
    "didung-flood-ml/reports/flood-watch-v5/v58-runtime/**",
  ]),
]);

export default eslintConfig;
