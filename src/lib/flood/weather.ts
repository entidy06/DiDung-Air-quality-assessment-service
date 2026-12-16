import { createHash } from "node:crypto";

export const endpoint = "https://single-runs-api.open-meteo.com/v1/forecast";
export const zones: Record<string, [number, number]> = { "ifs:10.72056:106.69611": [10.720562, 106.69611] };
export const sha = (value: unknown) => createHash("sha256").update(JSON.stringify(value)).digest("hex");
type ResponseRow = {
  latitude: number;
  longitude: number;
  utc_offset_seconds: number;
  hourly_units: { precipitation: string };
  hourly: { time: string[]; precipitation: (number | null)[] };
};
export function normalize(zone: string, run: string, row: ResponseRow, center = zones[zone]) {
  const [lat, lon] = center;
  const { time, precipitation } = row.hourly;
  if (
    row.utc_offset_seconds !== 0 ||
    row.hourly_units.precipitation !== "mm" ||
    !(Math.abs(row.latitude - lat) < 0.00005 && Math.abs(row.longitude - lon) < 0.00005) ||
    !Array.isArray(time) ||
    !Array.isArray(precipitation) ||
    time.length !== precipitation.length ||
    time[0] !== run ||
    !/^\d{4}-\d\d-\d\dT(00|06):00$/.test(run)
  )
    throw Error("Invalid IFS edition");
  const cycle = run.slice(11, 13);
  const start = Date.parse(run.slice(0, 10) + "T17:00Z"); // next local midnight
  const hours = new Map<number, number | null>();
  time.forEach((t, i) => {
    const at = Date.parse(t + "Z"),
      v = precipitation[i];
    if (!Number.isFinite(at) || at % 3600000) throw Error("Invalid IFS time");
    hours.set(at, !hours.has(at) && v !== null && Number.isFinite(v) && v >= 0 ? v : null);
  });
  const values = Array.from({ length: 24 }, (_, i) => hours.get(start + (i + 1) * 3600000) ?? null);
  const slots = Array.from({ length: 8 }, (_, i) => {
    const three = values.slice(3 * i, 3 * i + 3);
    return three.every((v): v is number => v !== null) ? three.reduce((a, b) => a + b, 0) : null;
  });
  const valid_to = new Date(start + 86400000).toISOString();
  const payload = { day: valid_to.slice(0, 10), cycle, slots, hours: values, model: "ecmwf_ifs", lat, lon };
  return {
    kind: "ifs",
    source_key: zone + ":" + cycle,
    issued_at: run + ":00Z",
    valid_from: new Date(start).toISOString(),
    valid_to,
    source_url: endpoint,
    payload,
    sha256: sha(payload),
  };
}
export async function fetchRun(ids: string[], run: string, centers = zones) {
  const params = new URLSearchParams({
    latitude: ids.map((k) => centers[k][0]).join(","),
    longitude: ids.map((k) => centers[k][1]).join(","),
    models: "ecmwf_ifs",
    timezone: "UTC",
    hourly: "precipitation",
    forecast_days: "3",
    cell_selection: "nearest",
    run,
  });
  const response = await fetch(endpoint + "?" + params, {
    cache: "no-store",
    signal: AbortSignal.timeout(12000),
  });
  if (!response.ok) throw Error(`IFS unavailable: ${response.status}`);
  const body = await response.json();
  const rows = Array.isArray(body) ? body : [body];
  if (rows.length !== ids.length) throw Error("IFS response count mismatch");
  return ids.map((id, i) => normalize(id, run, rows[i], centers[id]));
}
