import { readFile } from 'node:fs/promises';
import { createClient } from '@supabase/supabase-js';
import { createAdminClient } from '../src/lib/supabase/admin.ts';
import { DAY, dateICT } from '../src/lib/flood/assessment.ts';
import { roadHash, sha256, trendBucket, trendManifest } from '../src/lib/flood/trend-files.ts';

const requested = process.argv.slice(2);
const { FLOOD_STORAGE_BUCKET: bucket, NEXT_PUBLIC_SUPABASE_URL: url, NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY: key } = process.env;
if (!bucket && !requested.length) process.exit(0); // Optional systemd post-step.
if (bucket !== trendBucket || !/^https:\/\/[a-z0-9]+\.supabase\.co\/?$/.test(url) || !key?.startsWith('sb_publishable_'))
  throw Error('Invalid FloodNet Storage configuration');

const now = Date.now();
const days = requested.length ? requested : [dateICT(now), dateICT(now + DAY)];
for (const day of days) {
  if (!/^\d{4}-\d{2}-\d{2}$/.test(day) || dateICT(Date.parse(day)) !== day) throw Error('Invalid forecast date');
}
const storage = createAdminClient().storage;
const files = storage.from(bucket);
const anon = createClient(url, key).storage.from(bucket);
const { data: config, error: bucketError } = await storage.getBucket(bucket);
if (bucketError) throw Error(`Cannot check FloodNet bucket: ${bucketError.statusCode ?? bucketError.name}`);
if (config?.public !== false) throw Error('Private FloodNet bucket required');

async function checkPrivate(path) {
  const { error } = await anon.download(path);
  if (!['403', '404'].includes(String(error?.statusCode))) throw Error(`Cannot confirm access restrictions: ${path}`);
}

async function remote(path) {
  const { data, error } = await files.download(path);
  if (String(error?.statusCode) === '404') return null;
  if (error) throw Error(`Cannot read ${path}: ${error.statusCode ?? error.name}`);
  return Buffer.from(await data.arrayBuffer());
}

const local = path => readFile('didung-flood-ml/reports/flood-watch-v5/' + path);
async function publish(path, bytes, hash) {
  if (sha256(bytes) !== hash) throw Error(`Local SHA-256 mismatch: ${path}`);
  let saved = await remote(path);
  if (!saved) {
    const { error } = await files.upload(path, bytes, { contentType: 'application/json', upsert: false });
    if (error) throw Error(`Cannot upload ${path}: ${error.statusCode ?? error.name}`);
    saved = await remote(path);
  }
  if (!saved || sha256(saved) !== hash) throw Error(`Storage SHA-256 mismatch: ${path}`);
}

const roads = 'v70/roads.json';
await checkPrivate(roads);
let roadsVerified = false;
for (const day of days) {
  const folder = `v70/${day}/`;
  const path = folder + 'manifest.json';
  const manifest = await local(path).catch(error => {
    if (requested.length || error.code !== 'ENOENT') throw error;
  });
  if (!manifest) continue;
  const freezePath = `v62/forecasts/${day}/freeze.json`;
  const freeze = await local(freezePath);
  const info = trendManifest(day, manifest, freeze);
  if (!info) throw Error(`Invalid V7 manifest: ${day}`);
  const saved = await remote(path);
  if (saved && !saved.equals(manifest)) throw Error(`Conflicting V7 manifest: ${day}`);
  // Scheduled runs only recheck commit markers. Explicit dates verify every object.
  if (saved && !requested.length) {
    console.log(`V7 ${day}: manifest unchanged; skipping upload`);
    continue;
  }
  if (!roadsVerified) {
    await publish(roads, await local(roads), roadHash);
    await checkPrivate(roads);
    roadsVerified = true;
  }
  await publish(freezePath, freeze, sha256(freeze));
  await checkPrivate(freezePath);
  for (const [slot, hash] of Object.entries(info.slots)) {
    const file = folder + slot + '.json';
    await publish(file, await local(file), hash);
  }
  await checkPrivate(folder + Object.keys(info.slots)[0] + '.json');
  if (!saved) await publish(path, manifest, sha256(manifest));
  console.log(`V7 ${day}: ${Object.keys(info.slots).length} slots verified (${saved ? 'unchanged' : 'published'})`);
}
