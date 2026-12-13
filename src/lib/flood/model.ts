import artifact from "../../../docs/reports/tide-d1-v2/final/model.json";
import { sha } from "./weather";

export const modelHash = sha(artifact);
export const ridge =
  modelHash === "3e72c3beb0a4643538df643ccb9d4187133564c968d45c756c6f6e86dca3261c" ? artifact.model : null;
