// Reconstruct the 12 December noon cutoff. Never import this report into the live tables.
import { execFileSync } from "node:child_process";
import { writeFileSync } from "node:fs";
import { read, root } from "./flood-data.mjs";
import { DAY, midnight, period, predict, stationSignal, threshold } from "../src/lib/flood/assessment.ts";
import { normalize, sha } from "../src/lib/flood/weather.ts";

const decision = Date.parse("2026-12-12T12:00:00+07:00");
const day = period(decision, "tomorrow");
const artifact = read("docs/reports/tide-d1-v2/final/model.json");
const modelHash = sha(artifact);
if (modelHash !== "3e72c3beb0a4643538df643ccb9d4187133564c968d45c756c6f6e86dca3261c") {
  throw Error("Ridge V2 weights differ from the approved version");
}
const source = "https://www.phongchonglutbaotphcm.gov.vn/phocadownload/2026/12-2026/HCMC_TVHN_20261212.pdf";
const pdfHash = "e04cb920710f7bd3b212dfce7da3c0ce335c7ae2fcd3f5245a88867113bfe3ce";
const rows = JSON.parse(
  execFileSync(
    "didung-flood-ml/.venv/bin/python",
    [
      "didung-flood-ml/src/flood_inputs.py",
      "bulletin",
      "didung-flood-ml/data/raw/tide/v3/2026-12/HCMC_TVHN_20261212.pdf",
      "2026-12-12",
      source,
      "--stdout",
    ],
    { encoding: "utf8" },
  ),
);
const forecasts = rows.map((r) => {
  if (r.sha256 !== pdfHash || !(Date.parse(r.issued_at) <= decision))
    throw Error("Incorrect bulletin edition");
  return {
    station: r.source_key,
    issued: r.issued_at,
    source,
    data: { ...r.payload, peaks: r.payload.peaks.filter((v) => Date.parse(v.at) < day.end) },
  };
});
const estimates = forecasts.map((f) => {
  const signal = stationSignal(f, day, null);
  if (!signal.complete || signal.peaks.length !== 2) throw Error("Missing forecast peaks");
  const [high, low] = signal.peaks.map((v) => v.level);
  const ridge = predict(artifact.model, f.station, high, low);
  if (ridge === null) throw Error("Invalid weights");
  return { station: f.station, high, low, ridge, correction_m: ridge - high };
});

function load(start, cycle) {
  const name = new Date(start + 7 * 3600000).toISOString().slice(0, 10);
  const { zone, run, response } = read(root + "/ifs/" + name + "-" + cycle + ".json");
  const row = normalize(zone, run, response);
  if (
    Date.parse(row.valid_from) !== start ||
    Date.parse(row.issued_at) > decision ||
    row.payload.cycle !== cycle
  )
    throw Error("Wrong IFS run");
  return row;
}
function rain(start, cycle) {
  const target = load(start, cycle);
  const history = Array.from({ length: 90 }, (_, i) => load(midnight(decision) - (i + 1) * DAY, cycle));
  if (history.some((r) => r.source_key !== target.source_key || Date.parse(r.valid_to) > decision))
    throw Error("Inconsistent IFS history");
  const stats = threshold(history.map((r) => r.payload));
  if (stats.mm === null || target.payload.slots.includes(null)) throw Error("Incomplete rain coverage");
  return {
    run: target.issued_at,
    zone: target.source_key.split(":").slice(0, -1).join(":"),
    threshold: stats,
    slots: target.payload.slots,
  };
}
const snapshot = {
  decision,
  modelHash,
  pdfHash,
  forecasts,
  estimates,
  outsideTrainingSeason: true,
  daily: rain(day.start, "00"),
  short: rain(midnight(decision), "06"),
};
writeFileSync("docs/reports/flood-watch-v4/local-2026-12-13.json", JSON.stringify(snapshot, null, 2) + "\n");
console.log(estimates, snapshot.daily);
