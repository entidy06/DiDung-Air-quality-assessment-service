/** All decision times are epoch milliseconds. Windows are half-open in UTC+7. */
export const HOUR = 3600000,
  DAY = HOUR * 24,
  SLOT = 3 * HOUR;
export const iso = (time: number) => new Date(time).toISOString();
export const dateICT = (time: number) => iso(time + 7 * HOUR).slice(0, 10);
export const midnight = (time: number) => Date.parse(dateICT(time) + "T00:00+07:00");
export const clock = (time: number) => iso(time + 7 * HOUR).slice(11, 16);
export type WindowName = "current" | "next" | "tomorrow";
export function period(now: number, window: WindowName) {
  const day = midnight(now);
  const daily = window === "tomorrow";
  const decision = daily ? day + 12 * HOUR : day + Math.floor((now - day) / SLOT) * SLOT;
  const start = daily ? day + DAY : decision + (window === "next" ? SLOT : 0);
  return { decision, start, end: start + (daily ? DAY : SLOT), daily };
}
export type Period = ReturnType<typeof period>;
export type Station = "phu_an" | "nha_be";
export type Geometry =
  { type: "Point"; coordinates: number[] } | { type: "LineString"; coordinates: number[][] };
export type Site = {
  site_id: string;
  revision: number;
  street_name: string;
  display_name: string;
  from_name: string | null;
  to_name: string | null;
  geometry: Geometry | null;
  anchor_lon: number | null;
  anchor_lat: number | null;
  active: boolean;
  reviewed_at: string | null;
  zone_id: string | null;
  rain_sensitive: boolean | null;
  tide_sensitive: boolean | null;
  station_links: { station: Station; verified: boolean; source: string; from: string; until: string }[];
  station_review?: {
    station: Station | null; reviewed_at: string; waterway: string | null; shore_m: number | null;
    reason?: string | null;
    route?: { names: string[]; control: "kenh_te" | "unknown" };
  };
  evidence: { source: string; known_from: string };
};
export function located(site: Site) {
  const g = site.geometry;
  if (!g || !site.active || !site.reviewed_at || !site.street_name?.trim()) return false;
  const points = g.type === "Point" ? [g.coordinates] : g.type === "LineString" ? g.coordinates : [];
  return (
    Array.isArray(points) &&
    points.length >= (g.type === "Point" ? 1 : 2) &&
    points.every(
      (p) =>
        Array.isArray(p) &&
        p.length === 2 &&
        p.every(Number.isFinite) &&
        p[0] > 106.29 &&
        p[0] < 107.08 &&
        p[1] > 10.3 &&
        p[1] < 11.21,
    ) &&
    points.some(([x, y]) => x === site.anchor_lon && y === site.anchor_lat)
  );
}

export type Ridge = { intercept_m: number; coefficients_m: number[]; mean: number[]; scale: number[] };
export function predict(model: Ridge, station: Station, high: number, low: number) {
  const values = [high, station === "phu_an" ? 0 : 1, high - low];
  if (
    high < low ||
    !["phu_an", "nha_be"].includes(station) ||
    [model.coefficients_m, model.mean, model.scale].some(
      (v) => v.length !== 3 || !v.every(Number.isFinite),
    ) ||
    model.scale.some((x) => x <= 0)
  )
    return null;
  const m =
    high +
    model.intercept_m +
    values.reduce(
      (sum, value, i) => sum + (model.coefficients_m[i] * (value - model.mean[i])) / model.scale[i],
      0,
    );
  return Number.isFinite(m) ? m : null;
}

export type RainDay = { day: string; slots: (number | null)[] };
export function threshold(history: RainDay[], q = 0.9) {
  const days = new Map(history.map((d) => [d.day, d.slots]));
  const wet = [...days.values()].map((slots) =>
    slots.filter((x): x is number => x !== null && Number.isFinite(x) && x > 0),
  );
  const values = wet.flat().sort((a, b) => a - b);
  const count = wet.filter((row) => row.length).length;
  const i = (values.length - 1) * q,
    a = Math.floor(i);
  const mm =
    values.length >= 40 && count >= 20 ? values[a] + (values[Math.ceil(i)] - values[a]) * (i - a) : null;
  return { mm, wet: values.length, days: count, q };
}
type Peak = { at: string; level: number };
export type Bulletin = { peaks: Peak[]; incomplete: string[]; limits: number[] };
export type Forecast = { station: Station; source: string; issued: string; data: Bulletin };
export type Advisory = {
  issuer: string;
  text: string;
  source: string;
  from: string;
  until: string;
  area: string;
  site_ids: string[];
};
export type Rain = { slots: (number | null)[]; threshold: ReturnType<typeof threshold>; run: string | null };
export function rainSummary(slots: Rain["slots"]) {
  const valid = slots.filter((v): v is number => v !== null && Number.isFinite(v) && v >= 0);
  return { valid, max: valid.length ? Math.max(...valid) : null };
}
export function stationSignal(f: Forecast, p: Period, model: Ridge | null) {
  const { peaks, incomplete, limits } = f.data;
  const day = dateICT(p.start);
  const list = peaks
    .filter((v) => Date.parse(v.at) >= p.start && Date.parse(v.at) < p.end && Number.isFinite(v.level))
    .sort((a, b) => b.level - a.level);
  const complete =
    !incomplete.includes(day) && new Set(list.map((v) => Date.parse(v.at))).size === list.length;
  const high = list[0]?.level ?? null;
  const season = day.slice(5) >= "09-01" && day.slice(5) <= "11-30" && day >= "2026-09-01";
  const eligible =
    p.daily &&
    season &&
    complete &&
    list.length === 2 &&
    dateICT(Date.parse(f.issued)) === dateICT(p.decision);
  const ridge = model && eligible ? predict(model, f.station, list[0].level, list[1].level) : null;
  const known =
    limits.length === 3 && limits.every((v, i) => Number.isFinite(v) && (!i || v > limits[i - 1]));
  const raw = known && high !== null && high >= limits[0];
  const extra = known && !raw && ridge !== null && ridge >= limits[0];
  const flag = raw || extra ? true : complete && known ? false : null;
  const reason = !known
    ? "NO_LIMITS"
    : raw
      ? "OFFICIAL_PEAK"
      : extra
        ? "RIDGE_ONLY"
        : !complete
          ? "INCOMPLETE_PEAKS"
          : !list.length
            ? "NO_PEAK"
            : "BELOW_I";
  return {
    station: f.station,
    issued: f.issued,
    source: f.source,
    peaks: list,
    high,
    ridge,
    flag,
    reason,
    complete,
    grade: known && high !== null ? limits.filter((m) => high >= m).length : null,
    model_status: !p.daily
      ? "slot"
      : !season
        ? "outside_season"
        : ridge === null
          ? "unavailable"
          : "v2-ridge-100",
  };
}
export function verifiedLinks(site: Site, p: Period) {
  if (!located(site) || !site.tide_sensitive || !(Date.parse(site.reviewed_at!) <= p.decision)) return [];
  return site.station_links.filter(
    (link) => link.verified === true && link.source && Date.parse(link.from) <= p.decision && Date.parse(link.until) >= p.end,
  );
}

export function assess(
  site: Site,
  p: Period,
  rain: Rain,
  forecasts: Forecast[],
  model: Ridge | null,
  advisories: Advisory[] = [],
) {
  const reasons: string[] = [];
  const known = located(site) && Date.parse(site.reviewed_at!) <= p.decision;
  const mm = rain.threshold.mm;
  const { valid, max } = rainSummary(rain.slots);
  const windows = rain.slots.flatMap((v, i) =>
    mm !== null && v !== null && Number.isFinite(v) && v >= mm
      ? [clock(p.start + i * SLOT) + "–" + clock(p.start + (i + 1) * SLOT)]
      : [],
  );
  const rainReady = known && !!site.zone_id && site.rain_sensitive === true;
  const rainFlag =
    !rainReady || mm === null
      ? null
      : windows.length
        ? true
        : valid.length === (p.daily ? 8 : 1)
          ? false
          : null;
  if (!rainReady) reasons.push("NO_RAIN_LINK");
  if (valid.length !== (p.daily ? 8 : 1)) reasons.push("MISSING_RAIN");
  if (mm === null) reasons.push("NO_THRESHOLD");
  if (rainFlag) reasons.push("RAIN_P90");
  const links = verifiedLinks(site, p);
  const stations = forecasts.map((f) => ({
    ...stationSignal(f, p, model),
    linked: links.some((l) => l.station === f.station),
  }));
  const linked = stations.filter((s) => s.linked);
  const selected =
    linked.find((s) => s.reason === "OFFICIAL_PEAK") ?? linked.find((s) => s.flag) ?? linked[0];
  const tideFlag = selected?.flag
    ? true
    : links.length && linked.length === links.length && linked.every((s) => s.flag === false)
      ? false
      : null;
  if (!links.length) reasons.push("NO_STATION_LINK");
  if (linked.length < links.length) reasons.push("MISSING_BULLETIN");
  reasons.push(...linked.map((s) => s.reason));
  const direct = advisories.filter(
    (a) =>
      known &&
      a.site_ids.includes(site.site_id) &&
      Date.parse(a.from) < p.end &&
      Date.parse(a.until) > p.start,
  );
  const result =
    rainFlag && tideFlag
      ? "both"
      : rainFlag
        ? "rain"
        : tideFlag
          ? "tide"
          : direct.length
            ? "advisory"
            : rainFlag === false && tideFlag === false
              ? "below"
              : "unknown";
  return {
    result,
    rain_flag: rainFlag,
    tide_flag: tideFlag,
    zone_id: site.zone_id,
    rain_run: rain.run,
    rain_3h_mm: p.daily ? null : (valid[0] ?? null),
    rain_max_3h_mm: max,
    rain_windows: windows,
    rain_slots: rain.slots,
    p90_mm: mm,
    threshold: rain.threshold,
    station_id: selected?.station ?? null,
    stations,
    advisories: direct,
    tide_basis: !tideFlag ? "none" : selected?.reason === "RIDGE_ONLY" ? "ridge_only" : "official_peak",
    raw_daily_max_m: p.daily ? (selected?.high ?? null) : null,
    ridge_daily_max_m: selected?.ridge ?? null,
    model: selected?.model_status ?? null,
    reason_codes: reasons,
  };
}
export type Detail = ReturnType<typeof assess>;
