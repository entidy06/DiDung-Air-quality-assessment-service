import { createHash } from 'node:crypto';

export const trendBucket = 'didung-flood-v7';
export const trendModel = 'e3d75c2b28cc8b1dcf1f1400abc7e760678cc7c5ae98ecb70dc7b1dfd782a89d';
export const roadHash = '83eb3a97a56e438dac9960f62c53be62995e6f0d575d291fb8a24338cf682c58';
const networkHash = '544aa0d64ec6fac31ab789e05729ea88f426d4b635386499d08d3be77ddb7807';
export const sha256 = (raw: Buffer) => createHash('sha256').update(raw).digest('hex');

export function trendManifest(day: string, manifest: Buffer, freeze: Buffer) {
  const info = JSON.parse(manifest.toString());
  const ready = Date.parse(info.ready_ict);
  const slots: Record<string, string> = info.slots;
  const start = Date.parse(day + 'T00:00+07:00');
  if (info.day !== day || info.model !== trendModel || info.roads !== roadHash || info.network !== networkHash ||
      sha256(freeze) !== info.freeze || JSON.parse(freeze.toString()).ready_ict !== info.ready_ict ||
      !(ready <= Date.now()) || !slots || Array.isArray(slots) || !Object.keys(slots).length ||
      !Object.entries(slots).every(([slot, hash]) => /^[0-7]$/.test(slot) && /^[a-f0-9]{64}$/.test(hash) &&
        ready < start + Number(slot) * 10_800_000)) return null;
  return { slots, ready_ict: info.ready_ict as string };
}
