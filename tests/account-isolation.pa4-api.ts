import { createClient } from "@supabase/supabase-js";
import { expect, it } from "vitest";

it("TC-NFR-05 verifies account RLS with ordinary users on the designated Supabase staging project", async ({ skip }) => {
  const url = process.env.PA4_STAGING_SUPABASE_URL;
  const publishableKey = process.env.PA4_STAGING_SUPABASE_PUBLISHABLE_KEY;
  const accounts = [
    { email: process.env.PA4_STAGING_USER_A_EMAIL, password: process.env.PA4_STAGING_USER_A_PASSWORD },
    { email: process.env.PA4_STAGING_USER_B_EMAIL, password: process.env.PA4_STAGING_USER_B_PASSWORD },
  ];
  skip(!url || !publishableKey || accounts.some(account => !account.email || !account.password),
    "Staging Supabase URL, publishable key and seeded A/B sessions are unavailable");
  expect(url).toMatch(/^https:\/\/[a-z0-9]+\.supabase\.co\/?$/);
  expect(publishableKey).toMatch(/^sb_publishable_/);
  expect(accounts[0].email).not.toBe(accounts[1].email);

  const clients = await Promise.all(accounts.map(async credentials => {
    const client = createClient(url!, publishableKey!, {
      auth: { autoRefreshToken: false, persistSession: false, detectSessionInUrl: false },
    });
    const { data, error } = await client.auth.signInWithPassword({
      email: credentials.email!, password: credentials.password!,
    });
    expect(error).toBeNull();
    expect(data.user).not.toBeNull();
    return { client, id: data.user!.id };
  }));
  const [a, b] = clients;
  expect(a.id).not.toBe(b.id);

  for (const [table, ownerColumn] of [
    ["profiles", "id"], ["user_locations", "user_id"], ["alert_thresholds", "user_id"], ["notifications", "user_id"],
  ] as const) {
    const get = (actor: typeof a, ownerId: string) =>
      actor.client.from(table).select("id").eq(ownerColumn, ownerId);
    const [ownA, ownB, crossA, crossB] = await Promise.all([
      get(a, a.id), get(b, b.id), get(a, b.id), get(b, a.id),
    ]);
    expect(ownA.error, `A must have access to its own ${table}`).toBeNull();
    expect(ownB.error, `B must have access to its own ${table}`).toBeNull();
    expect((ownA.data ?? []).length, `Seed ${table} rows for A before testing isolation`).toBeGreaterThan(0);
    expect((ownB.data ?? []).length, `Seed ${table} rows for B before testing isolation`).toBeGreaterThan(0);
    expect(crossA.error).toBeNull();
    expect(crossB.error).toBeNull();
    expect(crossA.data, `A must not read B's ${table}`).toEqual([]);
    expect(crossB.data, `B must not read A's ${table}`).toEqual([]);
  }

  const sample = await a.client.from("alert_thresholds").select("location_id").eq("user_id", a.id).limit(1).single();
  expect(sample.error).toBeNull();
  expect(sample.data).not.toBeNull();
  const inserted = await a.client.from("alert_thresholds").insert({
    user_id: a.id, location_id: sample.data!.location_id, metric: "aqi", threshold_value: 187, is_active: false,
  }).select("id, threshold_value").single();
  expect(inserted.error).toBeNull();
  expect(inserted.data).not.toBeNull();
  const disposable = inserted.data!;
  try {
    const write = await b.client.from("alert_thresholds").update({ threshold_value: 197 }).eq("id", disposable.id).select("id");
    expect(write.error).toBeNull();
    expect(write.data, "B must not update A's disposable fixture").toEqual([]);
    const remove = await b.client.from("alert_thresholds").delete().eq("id", disposable.id).select("id");
    expect(remove.error).toBeNull();
    expect(remove.data, "B must not delete A's disposable fixture").toEqual([]);

    const check = await a.client.from("alert_thresholds").select("id, threshold_value").eq("id", disposable.id).single();
    expect(check.error).toBeNull();
    expect(check.data).toEqual(disposable);
  } finally {
    const cleanup = await a.client.from("alert_thresholds").delete().eq("id", disposable.id);
    expect(cleanup.error).toBeNull();
  }
}, 30_000);
