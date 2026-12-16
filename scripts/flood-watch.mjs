// Foreground only. Keep the local V5.2 pipeline and its receipt-time checks in one place.
import { spawnSync } from 'node:child_process';
import { setTimeout as delay } from 'node:timers/promises';
import { clock, dateICT, HOUR, midnight, period } from '../src/lib/flood/assessment.ts';

const minute = 60_000;
function nextRefresh(now) {
  const end = period(now, 'current').end;
  const hour = (end - midnight(now)) / HOUR;
  // Preload tomorrow's 00 UTC cycle before noon and 06 UTC cycle before the 21:00 decision.
  const preload = end - 10 * minute;
  return (hour === 12 || hour === 21) && now < preload ? preload : end;
}

for (;;) {
  let next = nextRefresh(Date.now());
  const result = spawnSync(process.execPath, [
    '--experimental-strip-types', 'scripts/flood-local.mjs', '--supabase', '--stations-v52',
  ], { stdio: 'inherit', timeout: 5 * minute });
  if (result.status === 0) {
    const ml = spawnSync('didung-flood-ml/.venv/bin/python', ['didung-flood-ml/src/flood_segments_v54.py'], {
      stdio: 'inherit', timeout: minute, env: { ...process.env, OPENBLAS_NUM_THREADS: '1' },
    });
    if (ml.status !== 0) {
      console.error('Local ML unavailable:', ml.error?.message ?? ml.signal ?? ml.status);
      next = Math.min(next, Date.now() + 5 * minute);
    }
  } else {
    console.error('Local flood refresh failed:', result.error?.message ?? result.signal ?? result.status);
    next = Math.min(next, Date.now() + 5 * minute);
  }
  console.log(`Next local flood refresh: ${dateICT(next)} ${clock(next)} UTC+7`);
  // Recheck wall time after suspend; skip missed windows rather than backdating them.
  while (Date.now() < next) await delay(Math.min(minute, next - Date.now()));
}
