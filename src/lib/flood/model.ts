import { readFileSync } from "node:fs";
import type { Ridge } from "./assessment";
import { sha } from "./weather";

// Parse like the snapshot writer: Turbopack's JSON import rounds some model values.
const artifact: { model: Ridge } = JSON.parse(readFileSync("docs/reports/tide-d1-v2/final/model.json", "utf8"));
export const modelHash = sha(artifact);
export const ridge =
  modelHash === "3e72c3beb0a4643538df643ccb9d4187133564c968d45c756c6f6e86dca3261c" ? artifact.model : null;
