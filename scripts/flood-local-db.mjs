import { execFileSync } from 'node:child_process';
import { copyFileSync, mkdirSync, readdirSync, readFileSync } from 'node:fs';
import { createHash } from 'node:crypto';
import { resolve } from 'node:path';
import { isDeepStrictEqual } from 'node:util';
import { createClient } from '@supabase/supabase-js';
import { iso } from '../src/lib/flood/assessment.ts';

function stationRevisions(sites, version) {
  const dir = 'docs/reports/flood-watch-v5';
  const hash = bytes => createHash('sha256').update(bytes).digest('hex');
  const bytes = readFileSync(`${dir}/stations-${version}.json`);
  const reportHash = hash(bytes);
  const expected = version === 'v52'
    ? '33db854009e9474a2ea56d429210914ec4c17cef849dd413e19def9e5e142fe8'
    : '07554ad21ba8ccb65aa4806333351de4ebbe6deca6df52161b67c843362db3a4';
  if (reportHash !== expected) throw Error(`Review changed ${version} station report before import`);
  const { reviews, reviewed_at, sha256, sources } = JSON.parse(bytes);
  if (!['sites.json', 'catalog.json'].every(name => hash(readFileSync(`${dir}/${name}`)) === sha256[name]) ||
      !(Date.parse(reviewed_at) <= Date.now()) || Object.keys(reviews).length !== sites.length)
    throw Error('Station review does not match local catalog');
  return sites.map(site => {
    const review = reviews[site.site_id];
    if (review?.revision !== site.revision) throw Error(`Station revision mismatch: ${site.site_id}`);
    const station_links = review.station ? [{ station: review.station, verified: false, status: 'estimated',
      source: sources['HCMC_water.gpkg'], reviewed_at }] : [];
    return { ...site, revision: version === 'v52' ? 52001 : 51001, active: false, reviewed_at, station_links,
      evidence: { ...site.evidence, reportHash, review } };
  });
}

// Separate CLI project: the main migration directory contains production HTTP cron jobs.
export async function readBack(out, sites, files, bulletins, stations) {
  const revisions = stations ? stationRevisions(sites, stations) : [];
  const workdir = resolve(out, 'db');
  const dir = `${workdir}/supabase/migrations`;
  const migrations = ['20261022160533_create_provinces_and_locations.sql', '20261213112000_create_flood_watch.sql'];
  mkdirSync(dir, { recursive: true });
  if (readdirSync(dir).some(file => !migrations.includes(file))) throw Error('Unexpected local migration');
  for (const file of migrations) copyFileSync(`supabase/migrations/${file}`, `${dir}/${file}`);
  const cli = (...args) => JSON.parse(execFileSync('npx', ['--yes', 'supabase@3.6.0', ...args,
    '--workdir', workdir, '--output-format', 'json'], {
    env: { ...process.env, SUPABASE_EXPERIMENTAL_STACK_ENABLED: '1' }, encoding: 'utf8', stdio: ['ignore', 'pipe', 'inherit'],
  }));
  cli('start', '--runtime', 'native', '--exclude', 'auth,realtime,storage,functions,studio,mail,analytics,pooler', '--eager');
  const { identity, runtime, env, readiness } = cli('status');
  if (identity.project_root !== workdir || runtime !== 'native' || readiness !== 'ready' ||
      !/^http:\/\/127\.0\.0\.1:\d+$/.test(env.API_URL) || !env.SECRET_KEY) throw Error('Local stack not ready');
  const db = createClient(env.API_URL, env.SECRET_KEY, { auth: { persistSession: false, autoRefreshToken: false } });
  const inputs = [...files.values()].flatMap(rows => Object.values(rows)).concat(bulletins);
  const onConflict = 'kind,source_key,issued_at,sha256';
  await db.from('flood_sites').upsert([...sites, ...revisions], { onConflict: 'site_id,revision', ignoreDuplicates: true }).throwOnError();
  for (let i = 0; i < inputs.length; i += 200) {
    await db.from('flood_inputs').upsert(inputs.slice(i, i + 200), { onConflict, ignoreDuplicates: true }).throwOnError();
  }
  const { data: stored } = await db.from('flood_sites').select('*').throwOnError();
  function restoreSite(site) {
    const row = stored.find(r => r.site_id === site.site_id && r.revision === site.revision);
    if (!row || Date.parse(row.reviewed_at ?? 0) !== Date.parse(site.reviewed_at ?? 0) ||
        !isDeepStrictEqual(row, { ...site, location_id: null, reviewed_at: row.reviewed_at }))
      throw Error(`Local catalogue mismatch: ${site.site_id}`);
    return row;
  }
  const catalog = sites.map(restoreSite);
  for (const revision of revisions) {
    const { site_id, evidence, station_links, reviewed_at } = restoreSite(revision);
    const site = catalog.find(s => s.site_id === site_id);
    // Display metadata only. The original station_links are the sole inputs to assess().
    const station = station_links[0]?.station ?? null;
    const { waterway, shore_m, reason, routes } = evidence.review;
    site.station_review = { station, reviewed_at, waterway, shore_m };
    if (stations === 'v52') {
      site.station_review.reason = reason;
      if (station) {
        const { names, kenh_te } = routes[station];
        site.station_review.route = { names, control: kenh_te ? 'kenh_te' : 'unknown' };
      }
    }
  }
  const key = r => [r.kind, r.source_key, Date.parse(r.issued_at), r.sha256].join('|');
  const times = inputs.map(r => Date.parse(r.issued_at));
  const data = new Map();
  for (let offset = 0; times.length; offset += 500) {
    const { data: page } = await db.from('flood_inputs').select('*')
      .gte('issued_at', iso(Math.min(...times))).lte('issued_at', iso(Math.max(...times)))
      .order('id').range(offset, offset + 499).throwOnError();
    for (const row of page) data.set(key(row), row);
    if (page.length < 500) break;
  }
  function restored(input) {
    const row = data.get(key(input));
    if (!row || !isDeepStrictEqual(input.payload, row.payload) || input.source_url !== row.source_url ||
        ['valid_from', 'valid_to'].some(k => Date.parse(input[k]) !== Date.parse(row[k])) ||
        !(Date.parse(row.received_at) <= Date.parse(input.received_at))) throw Error(`Local input mismatch: ${key(input)}`);
    return { ...row, issued_at: iso(Date.parse(row.issued_at)), received_at: iso(Date.parse(row.received_at)) };
  }
  for (const rows of files.values()) for (const id of Object.keys(rows)) rows[id] = restored(rows[id]);
  const source = { storage: 'supabase-local', sites: catalog.length, inputs: inputs.length, unique: new Set(inputs.map(key)).size };
  if (stations) source.station_reviews = revisions.length;
  if (stations === 'v52') source.station_revision = 52001;
  console.log(env.API_URL, source);
  return { sites: catalog, bulletins: bulletins.map(restored), source };
}
