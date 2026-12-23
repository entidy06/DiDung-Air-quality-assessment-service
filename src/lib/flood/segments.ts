import { readFile } from 'node:fs/promises';
import { createAdminClient } from '../supabase/admin';
import { roadHash, sha256, trendBucket, trendManifest, trendModel } from './trend-files';
import { dateICT, midnight, SLOT, type Period } from './assessment';
import details from './trend-details.json';
import { areaEstimates, hasNearbyRoad, minimumEstimate, type Area, type Point } from './nearby';

const root = 'didung-flood-ml/reports/flood-watch-v5/';
const expectedModel = 'f48c74cf4a647d00e1e17f5a727b75ae602d28fe4f7c301ff128ae58a6b24946';
type Road = {
  road: string; zone: string; coordinates: [number, number][];
  length: number; depression: number; distance: number;
};
type Row = { id: string; rank: number; driver: number; parts?: number[] };
type Artifact = {
  audit: string; model: string; roads: Record<string, Road>;
  windows: Record<'current' | 'next', { run: string; rows: Row[] }>;
};
type Rain = { status: string; slots: (number | null)[]; received_at: string; run: string };
let cached: Artifact | undefined;
const fold = (s: string) => s.toLowerCase().normalize('NFD').replace(/\p{M}/gu, '').replaceAll('đ', 'd');

export async function segmentRanking(key: 'current' | 'next', p: Period, run: string, query: string) {
  const raw = await readFile(root + 'audit.json');
  const hash = sha256(raw);
  if (cached?.audit !== hash) {
    const file: Artifact = JSON.parse(await readFile(root + 'segments-v54.json', 'utf8'));
    if (file.model !== expectedModel || file.audit !== hash) return null;
    cached = file;
  }
  const { roads, windows } = cached;
  const window = windows[key];
  const audit = JSON.parse(raw.toString()).windows[key];
  if (window.run !== run || audit.id !== run || Date.parse(audit.decision) !== p.decision ||
      Date.parse(audit.start) !== p.start || Date.parse(audit.end) !== p.end || !window.rows.length) return null;
  const rain = new Map<string, number>();
  const zones = Object.entries<Rain>(audit.rain);
  for (const [zone, r] of zones) {
    const amount = r.slots[0];
    if (r.status === 'on_time' && amount !== null && Number.isFinite(amount) && amount >= 0 &&
        Date.parse(r.run) <= Date.parse(r.received_at) && Date.parse(r.received_at) <= p.decision)
      rain.set(zone, amount);
  }
  return ranking(p, query, roads, window.rows, rain, zones.length, run, expectedModel, null);
}

let trendRoads: Artifact['roads'] | undefined;
const history: Record<string, Record<string, number[]>> = details.history;

function nearbyRanking(p: Period, rows: Row[], roads: Artifact['roads'], center?: Point, areas?: Area[]) {
  if (details.model !== trendModel || !Number.isFinite(details.reference)) throw Error('Trend reference mismatch');
  const estimates = rows.map(({ id, parts }) => {
    // V7 stores four additive terms relative to the frozen Trend reference.
    if (!parts) throw Error('Missing Trend terms');
    const logit = parts.reduce((sum, value) => sum + value, details.reference);
    const rawEstimate = 1 / (1 + Math.exp(-logit));
    return { id, coordinates: roads[id].coordinates, rawEstimate };
  });
  if (areas) return { start: p.start, decision: p.decision, items: areaEstimates(areas, estimates) };
  const items = estimates.flatMap(({ id, coordinates, rawEstimate }) => {
    if (!(rawEstimate >= minimumEstimate)) return [];
    const { road } = roads[id];
    const evidence = history[id];
    const historicalCause = !evidence ? null : evidence.Combined || (evidence.Rain && evidence['High tide'])
      ? 'both' : evidence.Rain ? 'rain' : evidence['High tide'] ? 'tide' : null;
    return [{ id, road, coordinates, rawEstimate, historicalCause } as const];
  });
  return { start: p.start, decision: p.decision, items, center, covered: center && hasNearbyRoad(roads, center) };
}

export async function trendRanking(p: Period, query: string, nearby: boolean | Area[] = false, center?: Point) {
  if (p.daily) return null;
  const bucket = nearby && process.env.NEXT_PUBLIC_FLOOD_MODE === 'live' && process.env.FLOOD_STORAGE_BUCKET;
  if (bucket && bucket !== trendBucket) throw Error('Invalid FloodNet bucket');
  const storage = bucket ? createAdminClient().storage.from(bucket) : null;
  async function read(path: string) {
    if (!storage) return readFile(path).catch(error => {
      if (error.code === 'ENOENT') return null;
      throw error;
    });
    const { data, error } = await storage.download(path.slice(root.length));
    if (error?.statusCode === '404' || error?.statusCode === 'NoSuchKey') return null;
    if (error) throw Error(`FloodNet download failed: ${path}`);
    return Buffer.from(await data.arrayBuffer());
  }
  const day = dateICT(p.start), slot = (p.start - midnight(p.start)) / SLOT;
  const folder = `${root}v70/${day}/`;
  const [manifest, freeze] = await Promise.all([
    read(folder + 'manifest.json'), read(`${root}v62/forecasts/${day}/freeze.json`),
  ]);
  if (!manifest || !freeze) return null;
  const info = trendManifest(day, manifest, freeze);
  if (!info?.slots[slot]) return null;
  if (!trendRoads) {
    const raw = await read(root + 'v70/roads.json');
    if (!raw || sha256(raw) !== roadHash) return null;
    trendRoads = JSON.parse(raw.toString()) as Artifact['roads'];
  }
  const raw = await read(folder + slot + '.json');
  if (!raw || sha256(raw) !== info.slots[slot]) return null;
  const values: [string, number, number, ...number[]][] = JSON.parse(raw.toString());
  const rows: Row[] = [], rain = new Map<string, number>(), seen = new Set<string>();
  if (values.length !== 25681) return null;
  for (const [id, rank, amount, ...parts] of values) {
    const zone = trendRoads[id]?.zone;
    if (!zone || seen.has(id) || (rank !== rows.length + 1 && rank !== rows.at(-1)?.rank) ||
        !Number.isFinite(amount) || amount < 0 || (rain.has(zone) && rain.get(zone) !== amount) ||
        parts.length !== 4 || !parts.every(Number.isFinite)) return null;
    seen.add(id);
    rain.set(zone, amount);
    rows.push({ id, rank, driver: -1, parts });
  }
  if (rain.size !== 14) return null;
  if (nearby) return nearbyRanking(p, rows, trendRoads, center, Array.isArray(nearby) ? nearby : undefined);
  return ranking(p, query, trendRoads, rows, rain, 14, info.slots[slot], trendModel, info.ready_ict);
}

function ranking(p: Period, query: string, roads: Artifact['roads'], rows: Row[], rain: Map<string, number>,
                 zones: number, run: string, model: string, ready: string | null) {
  const needle = fold(query.trim()).replace(/^duong\s+/, '');
  let matches = rows;
  if (needle) {
    const exact: Row[] = [], partial: Row[] = [];
    for (const row of rows) {
      const name = fold(roads[row.id].road);
      if (name === needle) exact.push(row);
      else if (name.includes(needle)) partial.push(row);
    }
    matches = exact.length ? exact : partial;
  }
  const items = [];
  for (const row of matches) {
    if (items.length >= 5 && row.rank !== items[4].rank) break;
    const road = roads[row.id];
    const amount = rain.get(road.zone);
    if (amount === undefined || !Number.isInteger(row.rank) || row.rank < 1 || row.rank > rows.length ||
        ![road.length, road.depression, road.distance].every(Number.isFinite) || road.coordinates.length < 2 ||
        !road.coordinates.every(([x, y]) => x > 106.29 && x < 107.08 && y > 10.3 && y < 11.21)) return null;
    items.push({ ...road, ...row, rain: amount, probability: null, cause: null });
  }
  return { run, model, ...(ready ? { ready_ict: ready } : {}), start: p.start, end: p.end, decision: p.decision, items,
    total: rows.length, excluded: Object.keys(roads).length - rows.length, zones, eligibleZones: rain.size };
}
