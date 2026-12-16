import { importInputs } from "./flood-data.mjs";
const [kind, flag] = process.argv.slice(2);
if (!["ifs", "bulletin", "advisory"].includes(kind) || (flag && flag !== "--reviewed")) {
  throw Error("Expected ifs, bulletin or advisory [--reviewed]");
}
await importInputs(kind, flag === "--reviewed");
