// Development only. Run from repo root with Node 22 --experimental-strip-types.
import { existsSync, mkdirSync, renameSync, statSync, writeFileSync } from 'node:fs';
import { setTimeout as delay } from 'node:timers/promises';
import { read, root } from './flood-data.mjs';
import { assess, dateICT, DAY, iso, midnight, period, SLOT, threshold } from '../src/lib/flood/assessment.ts';
import { fetchRun, normalize, sha, zones } from '../src/lib/flood/weather.ts';

const out = 'didung-flood-ml/reports/flood-watch-v5';
const useDb = process.argv.includes('--supabase');
const v52 = process.argv.includes('--stations-v52');
if (v52 && process.argv.includes('--stations')) throw Error('Choose one station review version');
const stations = v52 ? 'v52' : process.argv.includes('--stations') ? 'v51' : null;
if (stations && !useDb) throw Error('Station reviews require --supabase');
let sites = read('docs/reports/flood-watch-v5/sites.json');
const siteZones = [...new Set(sites.filter(s => s.active).map(s => s.zone_id))].sort();
const ids = useDb ? read('docs/reports/flood-watch-v5/zones.json') : siteZones;
if (siteZones.some(id => !ids.includes(id))) throw Error('Missing site zone');
const centers = { ...zones };
for (const id of ids) {
  if (!/^ifs:1[01]\.\d{5}:10[67]\.\d{5}$/.test(id)) throw Error('Invalid IFS zone');
  centers[id] ??= id.split(':').slice(1).map(Number);
}
mkdirSync(`${out}/ifs`, { recursive: true });
function save(path, value) {
  const temp = `${path}.${process.pid}.tmp`;
  writeFileSync(temp, JSON.stringify(value) + '\n');
  renameSync(temp, path);
}
const modified = path => iso(statSync(path).mtimeMs);
const files = new Map();
let failures = 0, downloads = 0;
async function load(day, cycle, fetchMissing = true) {
  const key = `${dateICT(day)}-${cycle}.json`;
  if (files.has(key)) return files.get(key);
  const run = `${dateICT(day - DAY)}T${cycle}:00`;
  const path = `${out}/ifs/${key}`, old = `${root}/ifs/${key}`;
  const rows = existsSync(path) ? read(path) : {};
  const regional = `${out}/ifs-regions/${key}`;
  if (useDb && existsSync(regional)) {
    for (const [id, r] of Object.entries(read(regional))) rows[id] ??= r;
  }
  if (existsSync(old)) {
    const cached = read(old);
    if (cached.run !== run) throw Error('Wrong archived cycle');
    rows[cached.zone] ??= { ...normalize(cached.zone, run, cached.response), received_at: modified(old) };
  }
  for (const [id, row] of Object.entries(rows)) {
    const { hours, slots, model, lat, lon } = row.payload;
    if (row.kind !== 'ifs' || model !== 'ecmwf_ifs' || row.payload.cycle !== cycle ||
        `ifs:${lat.toFixed(5)}:${lon.toFixed(5)}` !== id || hours.length !== 24 || slots.length !== 8 ||
        [...hours, ...slots].some(v => v !== null && !(Number.isFinite(v) && v >= 0)) ||
        Date.parse(row.valid_from) !== day || Date.parse(row.valid_to) !== day + DAY ||
        row.source_key !== `${id}:${cycle}` || row.issued_at !== `${run}:00Z` || row.payload.day !== dateICT(day)
        || row.sha256 !== sha(row.payload) || !(Date.parse(row.received_at) >= Date.parse(row.issued_at)))
      throw Error(`Invalid cached forecast ${key} ${id}`);
  }
  const missing = (day < today ? siteZones : ids).filter(id => !rows[id] || rows[id].payload.slots.includes(null));
  if (fetchMissing && missing.length && failures < 3 && Date.parse(`${run}Z`) <= Date.now()) {
    try {
      if (downloads++) await delay(650);
      const response = await fetchRun(missing, run, centers);
      const received_at = iso(Date.now());
      response.forEach((r, i) => {
        if (!rows[missing[i]] || !r.payload.slots.includes(null)) rows[missing[i]] = { ...r, received_at };
      });
      save(path, rows);
    } catch (error) {
      failures += error.message.includes('429') ? 3 : 1;
      console.warn(run, error.message);
    }
  }
  files.set(key, rows);
  return rows;
}

const now = Date.now(), today = midnight(now);
for (const [day, cycle] of [[today, '06'], [today + DAY, '06'], [today + DAY, '00']]) await load(day, cycle);
if (process.argv.includes('--history') || useDb) {
  for (let i = 0; i <= 90; i++) {
    for (const cycle of ['06', '00']) await load(today - i * DAY, cycle, process.argv.includes('--history'));
  }
}
console.log({ zones: ids, downloads, failures });
if (midnight(Date.now()) !== today) throw Error('Date changed during download; rerun flood-local');
const artifact = read('docs/reports/tide-d1-v2/final/model.json');
const modelHash = sha(artifact);
if (modelHash !== '3e72c3beb0a4643538df643ccb9d4187133564c968d45c756c6f6e86dca3261c')
  throw Error('Unexpected Ridge V2 weights');
const path = `${root}/bulletin.json`;
let bulletins = existsSync(path) ? read(path).map(r => ({ ...r, received_at: modified(path) })) : [];
let source = { storage: 'files' };
if (useDb) {
  const { readBack } = await import('./flood-local-db.mjs');
  ({ sites, bulletins, source } = await readBack(out, sites, files, bulletins, stations));
}
const generated = Date.now();
if (midnight(generated) !== today) throw Error('Date changed during import; rerun flood-local');
const snapshot = { generated_at: iso(generated), sites, modelHash, windows: {} };
const audit = { generated_at: iso(generated), source, modelHash, windows: {} };
if (useDb) {
  // Separate from cutoff-qualified windows. Never pass preview inputs to assess or the web API.
  const start = today + DAY;
  const rows = files.get(`${dateICT(start)}-06.json`);
  audit.preview = { start: iso(start), end: iso(start + SLOT), run: sha(rows),
    rain: Object.fromEntries(ids.filter(id => rows[id]).map(id => [id, {
      received_at: rows[id].received_at, slots: [rows[id].payload.slots[0]], sha256: rows[id].sha256,
    }])) };
}
for (const window of ['current', 'next', 'tomorrow']) {
  const p = period(generated, window);
  if (p.decision > generated) continue;
  const cycle = p.daily ? '00' : '06';
  const target = await load(midnight(p.start), cycle, false);
  const past = await Promise.all(Array.from({ length: 90 }, (_, i) => load(today - (i + 1) * DAY, cycle, false)));
  const timely = r => r && Date.parse(r.received_at) <= p.decision && Date.parse(r.issued_at) <= p.decision;
  const rain = {}, sources = {};
  for (const id of ids) {
    const history = siteZones.includes(id) ? past.map(rows => rows[id]).filter(timely) : [];
    const row = target[id], valid = timely(row);
    const stats = threshold(history.map(r => r.payload));
    const slots = valid ? row.payload.slots : Array(8).fill(null);
    rain[id] = { threshold: stats, run: valid ? row.issued_at : null,
      slots: p.daily ? slots : [slots[(p.start - midnight(p.start)) / SLOT]] };
    sources[id] = { ...rain[id], received_at: row?.received_at ?? null, sha256: row?.sha256 ?? null,
      status: valid ? 'on_time' : row ? 'late_excluded' : 'missing', days: history.length,
      historyHash: sha(history.map(r => r.sha256)) };
  }
  const forecasts = bulletins.filter(r => timely(r) && !r.payload.withdrawn &&
    p.decision - Date.parse(r.issued_at) <= DAY && Date.parse(r.valid_from) <= p.start &&
    Date.parse(r.valid_to) >= p.end && (!p.daily || dateICT(Date.parse(r.issued_at)) === dateICT(p.decision)))
    .map(r => ({ station: r.source_key, source: r.source_url, issued: r.issued_at, data: r.payload }));
  const rows = sites.filter(s => s.active && Date.parse(s.reviewed_at) <= p.decision)
    .map(s => ({ site_id: s.site_id, revision: s.revision,
      detail: assess(s, p, rain[s.zone_id], forecasts, artifact.model) }));
  const run = { ...p, rows, id: sha({ p, rows, sites, modelHash }) };
  snapshot.windows[window] = run;
  audit.windows[window] = { id: run.id, decision: iso(p.decision), start: iso(p.start), end: iso(p.end),
    rain: sources, bulletin: bulletins.map(r => ({ sha256: r.sha256, received_at: r.received_at,
      station: r.source_key, used: forecasts.some(f => f.station === r.source_key) })),
    assessed: rows.length, results: rows.map(r => [r.site_id, r.detail.result, r.detail.reason_codes]) };
  console.log(window, iso(p.start), rows.length, 'assessed,', Object.values(sources).filter(r => r.status === 'on_time').length, 'timely zones');
}
save(`${out}/audit.json`, audit);
save(`${out}/local.json`, snapshot);
