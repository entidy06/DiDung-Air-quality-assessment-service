import { createAdminClient } from "@/lib/supabase/admin";
import { assess, dateICT, DAY, HOUR, iso, located, midnight, period, SLOT, threshold } from "./assessment";
import type { Advisory, Bulletin, Forecast, Period, Site, Station } from "./assessment";
import { modelHash, ridge } from "./model";
import { fetchRun, sha } from "./weather";

type Db = ReturnType<typeof createAdminClient>;
type Input<T> = {
  id: string;
  source_key: string;
  issued_at: string;
  source_url: string;
  received_at: string;
  payload: T;
};
type WeatherInput = Input<Awaited<ReturnType<typeof fetchRun>>[number]["payload"] & { historical?: boolean }>;
const conflict = "kind,source_key,issued_at,sha256";
const RULES = "4.1";

async function prepareWeather(db: Db, ids: string[], now: number) {
  const day = midnight(now);
  const target = period(now + HOUR, "current");
  const runs = new Set([target.start, target.end].map((t) => dateICT(t - DAY) + "T06:00"));
  if (target.decision === day + 12 * HOUR && now < target.decision) runs.add(dateICT(day) + "T00:00");
  let missed = 0;
  for (const run of runs) {
    const keys = ids.map((id) => id + ":" + run.slice(11, 13));
    const { data } = await db
      .from("flood_inputs")
      .select("source_key,payload")
      .eq("kind", "ifs")
      .in("source_key", keys)
      .eq("issued_at", run + ":00Z")
      .throwOnError();
    const missing = ids.filter(
      (_, i) =>
        !data.some(
          (v) => v.source_key === keys[i] && !v.payload.historical && !v.payload.slots.includes(null),
        ),
    );
    if (!missing.length) continue;
    try {
      const rows = await fetchRun(missing, run);
      await db
        .from("flood_inputs")
        .upsert(rows, { onConflict: conflict, ignoreDuplicates: true })
        .throwOnError();
    } catch {
      missed++;
    }
  }
  return { runs: runs.size, missed };
}

async function weather(db: Db, key: string, p: Period) {
  const day = midnight(p.decision),
    target = midnight(p.start);
  const cycle = p.daily ? "00" : "06",
    source = key + ":" + cycle;
  const { data } = await db
    .from("flood_inputs")
    .select("*")
    .eq("kind", "ifs")
    .eq("source_key", source)
    .gte("valid_from", iso(day - 90 * DAY))
    .lte("valid_from", iso(target))
    .lte("issued_at", iso(p.decision))
    .lte("received_at", iso(p.decision))
    .order("received_at", { ascending: false })
    .throwOnError();
  const rows = data as WeatherInput[];
  const history = new Map<string, WeatherInput>();
  for (const r of rows) {
    if (r.payload.day < dateICT(day) && !history.has(r.payload.day)) history.set(r.payload.day, r);
  }
  const inputs = [...history.values()];
  const stats = threshold(inputs.map((r) => r.payload));
  const payload = {
    ...stats,
    inputs: inputs.map((r) => r.id).sort(),
    first: dateICT(day - 90 * DAY),
    last: dateICT(day - DAY),
  };
  const digest = sha(payload);
  const meta = {
    kind: "threshold",
    source_key: source,
    issued_at: iso(day),
    valid_from: iso(day),
    valid_to: iso(day + DAY),
    payload,
    sha256: digest,
  };
  await db.from("flood_inputs").upsert(meta, { onConflict: conflict, ignoreDuplicates: true }).throwOnError();
  const { data: summary } = await db
    .from("flood_inputs")
    .select("id")
    .eq("kind", "threshold")
    .eq("source_key", source)
    .eq("issued_at", iso(day))
    .eq("sha256", digest)
    .single()
    .throwOnError();
  const live = rows.find((v) => v.payload.day === dateICT(target) && !v.payload.historical);
  const slots = live?.payload.slots ?? Array(8).fill(null);
  return {
    rain: {
      threshold: stats,
      run: live?.issued_at ?? null,
      slots: p.daily ? slots : [slots[(p.start - target) / SLOT]],
    },
    ids: live ? [live.id, summary.id] : [summary.id],
  };
}

async function latest(db: Db, kind: "bulletin" | "advisory", p: Period) {
  // Resolve replacements first, including withdrawals outside the requested window.
  const query = db
    .from("flood_inputs")
    .select("*")
    .eq("kind", kind)
    .lte("received_at", iso(p.decision))
    .lte("issued_at", iso(p.decision));
  if (kind === "bulletin") query.gte("issued_at", iso(p.decision - DAY));
  const { data } = await query
    .order("issued_at", { ascending: false })
    .order("received_at", { ascending: false })
    .throwOnError();
  const seen = new Set<string>();
  return data.filter((r) => {
    if (seen.has(r.source_key)) return false;
    seen.add(r.source_key);
    if (r.payload.withdrawn) return false;
    if (kind === "advisory") return Date.parse(r.valid_from) < p.end && Date.parse(r.valid_to) > p.start;
    return (
      p.decision - Date.parse(r.issued_at) <= DAY &&
      Date.parse(r.valid_from) <= p.start &&
      Date.parse(r.valid_to) >= p.end &&
      (!p.daily || dateICT(Date.parse(r.issued_at)) === dateICT(p.decision))
    );
  });
}

async function publish(db: Db, sites: Site[], p: Period) {
  const key = {
    horizon: p.daily ? "day" : "3h",
    decision_at: iso(p.decision),
    valid_from: iso(p.start),
    rules_version: RULES,
  };
  const active = sites.filter((site) => located(site) && Date.parse(site.reviewed_at!) <= p.decision);
  if (!active.length) return "no_sites";
  const manifest = active.map((s) => ({ site_id: s.site_id, revision: s.revision }));
  const draft = {
    ...key,
    valid_to: iso(p.end),
    model_sha256: p.daily && ridge ? modelHash : null,
    site_manifest: manifest,
  };
  await db
    .from("flood_runs")
    .upsert(draft, { onConflict: "decision_at,horizon,valid_from,rules_version", ignoreDuplicates: true })
    .throwOnError();
  const { data: run } = await db.from("flood_runs").select("*").match(key).single().throwOnError();
  if (run.state !== "building") return run.state;
  if (
    run.site_manifest.length !== manifest.length ||
    manifest.some(
      (s, i) => s.site_id !== run.site_manifest[i].site_id || s.revision !== run.site_manifest[i].revision,
    )
  )
    throw Error("Catalogue changed");
  const zones = [...new Set(active.flatMap((s) => (s.zone_id ? [s.zone_id] : [])))];
  const [weatherRecords, bulletins, notices] = await Promise.all([
    Promise.all(zones.map((zone) => weather(db, zone, p))),
    latest(db, "bulletin", p),
    latest(db, "advisory", p),
  ]);
  const forecasts: Forecast[] = bulletins.map((r) => ({
    station: r.source_key as Station,
    source: r.source_url,
    issued: r.issued_at,
    data: r.payload as Bulletin,
  }));
  const advisories: Advisory[] = notices.map((r) => ({
    area: r.payload.area,
    issuer: r.payload.issuer,
    text: r.payload.text,
    site_ids: r.payload.site_ids,
    from: r.valid_from,
    until: r.valid_to,
    source: r.source_url,
  }));
  const refs: { run_id: string; site_id: string; input_id: string }[] = [];
  const results = active.map((site) => {
    const item = site.zone_id ? weatherRecords[zones.indexOf(site.zone_id)] : null;
    const rain = item?.rain ?? {
      slots: Array(p.daily ? 8 : 1).fill(null),
      threshold: threshold([]),
      run: null,
    };
    const detail = assess(site, p, rain, forecasts, ridge, advisories);
    const { result, rain_flag, tide_flag, tide_basis } = detail;
    const identity = { run_id: run.id, site_id: site.site_id };
    for (const input_id of [...(item?.ids ?? []), ...bulletins.map((v) => v.id), ...notices.map((v) => v.id)])
      refs.push({ ...identity, input_id });
    return { ...identity, revision: site.revision, result, rain_flag, tide_flag, tide_basis, detail };
  });
  await db
    .from("flood_assessments")
    .upsert(results, { onConflict: "run_id,site_id", ignoreDuplicates: true })
    .throwOnError();
  if (refs.length)
    await db
      .from("flood_assessment_inputs")
      .upsert(refs, { onConflict: "run_id,site_id,input_id", ignoreDuplicates: true })
      .throwOnError();
  const { data: stored } = await db
    .from("flood_assessments")
    .select("site_id,revision,detail")
    .eq("run_id", run.id)
    .throwOnError();
  const { data: links } = await db
    .from("flood_assessment_inputs")
    .select("site_id,input_id")
    .eq("run_id", run.id)
    .throwOnError();
  if (
    stored.length !== active.length ||
    !results.every((r) =>
      stored.some(
        (s) => s.site_id === r.site_id && s.revision === r.revision && s.detail.result === r.result,
      ),
    ) ||
    links.length !== refs.length ||
    !refs.every((r) => links.some((l) => r.site_id === l.site_id && r.input_id === l.input_id))
  )
    throw Error("Incomplete run");
  await db
    .from("flood_runs")
    .update({ state: "published", published_at: iso(Date.now()) })
    .eq("id", run.id)
    .eq("state", "building")
    .throwOnError();
  return "published";
}

export async function syncFlood(now: number) {
  const db = createAdminClient();
  const { data } = await db
    .from("flood_sites")
    .select("*")
    .eq("active", true)
    .order("site_id")
    .throwOnError();
  const sites = data as Site[];
  const ids = [...new Set(sites.flatMap((s) => (s.zone_id ? [s.zone_id] : [])))];
  if (new Date(now).getUTCMinutes() >= 30) return prepareWeather(db, ids, now);
  const windows = [period(now, "current"), period(now, "next"), period(now, "tomorrow")].filter(
    (p) => p.decision <= now,
  );
  return Promise.all(windows.map((p) => publish(db, sites, p)));
}
