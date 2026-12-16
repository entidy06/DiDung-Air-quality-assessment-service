// Run with Node 22.13+ --experimental-strip-types from the project root.
import { readFileSync, readdirSync } from "node:fs";
import { createClient } from "@supabase/supabase-js";
import { normalize, sha } from "../src/lib/flood/weather.ts";

export const root = "didung-flood-ml/reports/flood-watch-v4";
export const read = (path) => JSON.parse(readFileSync(path, "utf8"));
export function history() {
  return readdirSync(root + "/ifs")
    .filter((s) => s.endsWith(".json"))
    .sort()
    .map((file) => {
      const { zone, run, response } = read(root + "/ifs/" + file);
      return normalize(zone, run, response);
    });
}
function notices() {
  const catalog = new Set(read("docs/reports/flood-watch-v4/sites.json").map((s) => s.site_id));
  return read(root + "/advisory.json").map((row) => {
    const {
      source_key,
      issued_at,
      valid_from,
      valid_to,
      source_url,
      issuer,
      area,
      text,
      site_ids,
      withdrawn,
    } = row;
    if (
      ![source_key, issuer, area, text].every((s) => typeof s === "string" && s.trim()) ||
      new URL(source_url).protocol !== "https:" ||
      !(Date.parse(issued_at) <= Date.now()) ||
      !(Date.parse(valid_from) < Date.parse(valid_to)) ||
      !Array.isArray(site_ids) ||
      site_ids.some((id) => !catalog.has(id)) ||
      typeof withdrawn !== "boolean"
    )
      throw Error("Review advisory");
    const payload = { issuer, area, text, site_ids, withdrawn };
    return {
      kind: "advisory",
      source_key,
      issued_at,
      valid_from,
      valid_to,
      source_url,
      payload,
      sha256: sha(row),
    };
  });
}
export async function importInputs(kind, commit) {
  const items = kind === "ifs" ? history() : kind === "advisory" ? notices() : read(root + "/bulletin.json");
  if (!items.length || !items.every((i) => i.kind === kind && i.sha256 && i.source_key))
    throw Error("Invalid input");
  console.log(kind, items.length, "records", items[0].issued_at, items.at(-1).issued_at);
  if (kind !== "ifs") console.log(JSON.stringify(items, null, 2));
  if (!commit) return;
  const db = createClient(process.env.NEXT_PUBLIC_SUPABASE_URL, process.env.SUPABASE_SECRET_KEY, {
    auth: { persistSession: false, autoRefreshToken: false },
  });
  for (let i = 0; i < items.length; i += 50) {
    const batch = items.slice(i, i + 50).map((item) => {
      if (kind !== "ifs") return item;
      const payload = { ...item.payload, historical: true };
      return { ...item, payload, sha256: sha(payload) };
    });
    const { error } = await db.from("flood_inputs").upsert(batch, {
      onConflict: "kind,source_key,issued_at,sha256",
      ignoreDuplicates: true,
    });
    if (error) throw Error(error.message);
  }
}
