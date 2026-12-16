// Export the same feature collection used by the web, without a live DB.
import { writeFileSync, readFileSync } from "node:fs";
import { read, root } from "./flood-data.mjs";
import { illustration } from "../didung-flood-ml/reports/flood-watch-v4/compiled/src/lib/flood/illustration.js";
import { collection } from "../didung-flood-ml/reports/flood-watch-v4/compiled/src/lib/flood/collection.js";
import { period, HOUR } from "../src/lib/flood/assessment.ts";

const dir = "docs/reports/flood-watch-v4";
const write = (file, map) => {
  writeFileSync(dir + "/" + file + ".geojson", JSON.stringify(map, null, 2) + "\n");
  console.log(
    file,
    map.features.map((f) => [f.id, f.geometry.type, f.properties.result]),
  );
};
write("demo", illustration("tomorrow"));
const day = "2026-11-28";
const sites = read(dir + "/sites.json");
const rows = readFileSync(root + "/daily.jsonl", "utf8")
  .trim()
  .split("\n")
  .map((line) => JSON.parse(line))
  .filter((r) => r.day === day)
  .map((r) => ({ site_id: r.site, revision: 1, detail: r.detail }));
if (!rows.length) throw Error("Missing replay day");
write(
  "replay-" + day,
  collection(
    "tomorrow",
    period(Date.parse(day + "T00:00+07:00") - 12 * HOUR, "tomorrow"),
    sites,
    rows,
    "ready",
    "retrospective-" + day,
    [],
    "illustration",
  ),
);
