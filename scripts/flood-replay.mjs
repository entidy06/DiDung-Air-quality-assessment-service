import { writeFileSync } from "node:fs";
import {
  assess,
  dateICT,
  DAY,
  HOUR,
  midnight,
  period,
  predict,
  SLOT,
  threshold,
} from "../src/lib/flood/assessment.ts";
import { history, read, root } from "./flood-data.mjs";
import { sha } from "../src/lib/flood/weather.ts";

const dir = "docs/reports/flood-watch-v4";
const sites = read(dir + "/sites.json");
const { pairs, tide, rain, events, zones } = read(root + "/replay.json");
const model = read("docs/reports/tide-d1-v2/final/model.json");
const hash = sha(model);
const delta = pairs.map((p) =>
  Math.abs(predict(model.model, p.station_id, p.forecast_peak_m, p.forecast_second_m) - p.predicted_m),
);
const maxError = Math.max(...delta);
if (delta.length !== 161 || !(maxError <= 1e-8)) throw Error("Ridge reproduction failed");
const issues = tide.sort((a, b) => Date.parse(b.issued_at) - Date.parse(a.issued_at));
function sources(p, delay = 0) {
  return ["phu_an", "nha_be"].flatMap((station) => {
    const item = issues.find(
      (v) =>
        v.source_key === station &&
        Date.parse(v.issued_at) + delay <= p.decision &&
        p.decision - Date.parse(v.issued_at) <= DAY &&
        Date.parse(v.valid_from) <= p.start &&
        Date.parse(v.valid_to) >= p.end &&
        (!p.daily || dateICT(Date.parse(v.issued_at)) === dateICT(p.decision)),
    );
    return item ? [{ station, data: item.payload, source: item.source_url, issued: item.issued_at }] : [];
  });
}
// Explicitly retrospective. OSM and the CSGT list postdate the 2025 season.
const illustration = sites.map((site) => ({
  ...site,
  reviewed_at: site.active ? "2025-08-31T00:00+07:00" : null,
}));
const start = Date.parse("2025-09-01T00:00+07:00");
const decisions = [],
  counts = [];
for (const q of [0.85, 0.9, 0.95]) {
  const totals = [0, 1].map(() => ({
    keys: 0,
    rain: 0,
    tide: 0,
    both: 0,
    unknown: 0,
    missingRain: 0,
    noThreshold: 0,
    stations: 0,
    delayedStations: 0,
  }));
  const flagged = new Set(),
    weeks = {};
  for (let i = 0; i < 728; i++) {
    const past = Array.from({ length: Math.ceil(i / 8) }, (_, d) => ({
      day: dateICT(start + d * DAY),
      slots: rain.slice(8 * d, Math.min(i, 8 * d + 8)),
    }));
    const limit = threshold(past, q);
    for (const lead of [0, 1]) {
      const k = i + lead;
      if (k >= 728) continue;
      const p = period(start + i * SLOT, lead ? "next" : "current");
      const forecasts = sources(p),
        stat = totals[lead];
      stat.stations += forecasts.length;
      stat.delayedStations += sources(p, 3 * HOUR).length;
      for (const site of illustration) {
        const value = site.zone_id && midnight(p.start) <= p.decision ? rain[k] : null;
        const answer = assess(
          site,
          p,
          { slots: [value], threshold: site.zone_id ? limit : threshold([]), run: null },
          forecasts,
          null,
        );
        stat.keys++;
        if (value === null) stat.missingRain++;
        if (site.zone_id && limit.mm === null) stat.noThreshold++;
        if (answer.rain_flag) stat.rain++;
        if (answer.tide_flag) stat.tide++;
        if (answer.result === "both") stat.both++;
        if (answer.result === "unknown") stat.unknown++;
        if (answer.rain_flag || answer.tide_flag) {
          const key = site.site_id + ":" + k;
          if (!flagged.has(key)) {
            flagged.add(key);
            const week = site.site_id + ":" + dateICT(start + Math.floor(k / 56) * 7 * DAY);
            weeks[week] = (weeks[week] ?? 0) + 3;
          }
        }
        if (q === 0.9)
          decisions.push({
            site: site.site_id,
            at: new Date(p.decision).toISOString(),
            target: new Date(p.start).toISOString(),
            result: answer.result,
            reasons: answer.reason_codes,
            mm: value,
            p90: answer.p90_mm,
            editions: forecasts.map((f) => f.source),
          });
      }
    }
  }
  counts.push({ q, totals, hours: flagged.size * 3, weeks });
}
const archive = history();
const cycles = archive.filter((v) => v.payload.cycle === "00");
const daily = [],
  eligible = { rain: 0, official: 0, combined: 0, withRidge: 0, common: 0 };
for (const row of cycles) {
  if (row.payload.day < "2026-09-01" || row.payload.day > "2026-11-30") continue;
  const p = period(Date.parse(row.valid_from) - 12 * HOUR, "tomorrow");
  const limit = threshold(
    cycles
      .filter(
        (v) =>
          Date.parse(v.valid_to) <= midnight(p.decision) &&
          Date.parse(v.valid_from) >= midnight(p.decision) - 90 * DAY,
      )
      .map((v) => v.payload),
  );
  const forecasts = sources(p);
  for (const site of illustration.filter((s) => s.active)) {
    const data = { slots: row.payload.slots, threshold: limit, run: row.issued_at };
    const d = assess(site, p, data, forecasts, model.model);
    if (d.rain_flag !== null && d.tide_flag !== null) {
      eligible.common++;
      const raw = assess(site, p, data, forecasts, null);
      if (d.rain_flag) eligible.rain++;
      if (raw.tide_flag) eligible.official++;
      if (d.rain_flag || raw.tide_flag) eligible.combined++;
      if (d.rain_flag || d.tide_flag) eligible.withRidge++;
    }
    daily.push({ site: site.site_id, day: row.payload.day, detail: d });
  }
}
// Only R3 has candidate records in the reviewed event inventory.
const siteR3 = sites.find((s) => s.site_id === "R3");
const prior = events.filter(
  (e) =>
    siteR3.active &&
    siteR3.evidence.known_from <= e.day &&
    Date.parse(siteR3.reviewed_at) <= Date.parse(e.day + "T00:00+07:00") + e.slot * SLOT,
);
const report = {
  model: { hash, n: delta.length, maxError },
  zones,
  illustration_2025: counts,
  rows: decisions.length,
  excluded_events: events.filter((e) => !prior.includes(e)),
  eligible_groups: new Set(prior.map((e) => e.group)).size,
  archive: archive.length,
  illustration_2026: {
    days: new Set(daily.map((d) => d.day)).size,
    commonDenominator: eligible,
    rainOnly: daily.filter((d) => d.detail.rain_flag).length,
    ridgeOnlyAtStation: daily
      .filter((d) => d.site === "R3")
      .flatMap((d) => d.detail.stations)
      .filter((s) => s.reason === "RIDGE_ONLY").length,
  },
};
writeFileSync(root + "/slots.jsonl", decisions.map((d) => JSON.stringify(d)).join("\n") + "\n");
writeFileSync(root + "/daily.jsonl", daily.map((d) => JSON.stringify(d)).join("\n") + "\n");
writeFileSync(dir + "/benchmark.json", JSON.stringify(report, null, 2) + "\n");
console.log(
  report.model,
  report.rows,
  report.illustration_2026,
  counts.map((c) => c.hours),
);
