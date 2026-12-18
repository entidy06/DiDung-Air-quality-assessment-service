import { createClient } from "@supabase/supabase-js";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { GET as forecast } from "@/app/api/air-quality/forecast/route";
import { GET as history } from "@/app/api/air-quality/history/route";
import { GET as snapshot } from "@/app/api/map/snapshot/route";
import { POST as evaluate } from "@/app/api/jobs/evaluate-alerts/route";
import { GET as getSavedLocations, POST as addSavedLocation } from "@/app/api/me/locations/route";
import { PATCH as editSavedLocation, DELETE as deleteSavedLocation } from "@/app/api/me/locations/[id]/route";
import { POST as addThreshold } from "@/app/api/me/thresholds/route";
import { POST as sync } from "@/app/api/sync/air-quality-model/route";
import { isOld } from "@/lib/api/presentation";
import {
  ADMIN_KEY, CRON_SECRET, L1, L2, L3, L4, PASSWORD, SUPABASE_KEY, SUPABASE_URL, T0,
  createSupabaseFixture, locations, reading, users,
} from "./fixtures/supabase";

const boundary = vi.hoisted(() => ({ admin: vi.fn(), user: vi.fn() }));
vi.mock("@/lib/supabase/admin", () => ({ createAdminClient: boundary.admin }));
vi.mock("@/lib/supabase/server", () => ({ createClient: boundary.user }));

let fixture: ReturnType<typeof createSupabaseFixture>;

function client(key: string) {
  return createClient(SUPABASE_URL, key, {
    global: { fetch: fixture.fetch },
    auth: { autoRefreshToken: false, persistSession: false, detectSessionInUrl: false },
  });
}

async function signIn(user: typeof users.A | typeof users.B) {
  const session = client(SUPABASE_KEY);
  expect((await session.auth.signInWithPassword({ email: user.email, password: PASSWORD })).error).toBeNull();
  boundary.user.mockResolvedValue(session);
}

beforeEach(async () => {
  fixture = createSupabaseFixture();
  fixture.tables.locations = [locations[0]];
  vi.useFakeTimers({ toFake: ["Date"] });
  vi.setSystemTime(new Date(T0));
  vi.stubEnv("CRON_SECRET", CRON_SECRET);
  boundary.admin.mockImplementation(() => client(ADMIN_KEY));
  await signIn(users.A);
});

afterEach(() => vi.useRealTimers());

function request(path: string, method = "GET", body?: object) {
  return new Request(new URL(path, "http://application.test"), {
    method,
    headers: body ? { "content-type": "application/json" } : { "x-cron-secret": CRON_SECRET },
    body: body ? JSON.stringify(body) : undefined,
  });
}

function provider(impl: (url: URL) => Response) {
  const fetch = vi.fn<typeof globalThis.fetch>(async input => {
    const url = new URL(String(input));
    expect(url.hostname).toBe("air-quality-api.open-meteo.com");
    return impl(url);
  });
  vi.stubGlobal("fetch", fetch);
  return fetch;
}

function hourly(time = "2026-12-03T02:00") {
  return {
    hourly_units: { pm2_5: "μg/m³" },
    hourly: { time: [time], pm2_5: [19], european_aqi: [29], us_aqi: [62] },
  };
}

it("TC-02-01 API covers the required PM2.5 forecast hours 1–6 with additional hours allowed", async () => {
  const required = [19, 20, 21, 23, 24, 25].map((value, index) => reading(L1, 62, -(index + 1), value));
  fixture.tables.air_quality_model = [reading(L1, 61, 0, 17), ...required,
    reading(L1, 65, -7, 32), reading(L2, 66, -1, 40)];
  const response = await forecast(request("/api/air-quality/forecast?locationId=" + L1));
  expect(response.status).toBe(200);
  const { items, data_type } = await response.json();
  expect(data_type).toBe("modeled");
  expect(items).toEqual(expect.arrayContaining(required.map(({ valid_at, pm2_5 }) =>
    expect.objectContaining({ valid_at, pm2_5 }))));
  expect(items).not.toContainEqual(expect.objectContaining({ pm2_5: 40 }));
  expect(items).not.toContainEqual(expect.objectContaining({ valid_at: T0 }));
});

it.each(["stable", "yesterday", "changed", "missing"])("TC-T-05 reads only the verified CAMS run (%s metadata)", async mode => {
  const issued = mode === "yesterday" ? "2026-12-02T12:00:00.000Z" : "2026-12-03T01:00:00.000Z";
  const start = Date.parse(issued) / 1000;
  const times = [0, 1, 2, 3, 4, 5, 6, 7, 12].map(h => new Date((start + h * 3600) * 1000).toISOString().slice(0, 16));
  let reads = 0;
  provider(url => {
    if (url.pathname.endsWith("meta.json")) {
      if (mode === "missing") return Response.json({});
      return Response.json({ last_run_initialisation_time: start + (mode === "changed" ? reads++ : 0),
        last_run_availability_time: start + 900, data_end_time: start + 86400 });
    }
    expect(url.searchParams.get("past_days")).toBe(mode === "yesterday" ? "1" : null);
    return Response.json({ hourly_units: { pm2_5: "µg/m³" }, hourly: {
      time: times, pm2_5: [15, 18, 19, 20, 22, 24, 26, 30, 40], us_aqi: times.map(() => 63), european_aqi: times.map(() => 30),
    } });
  });
  await sync(request("/api/sync/air-quality-model", "POST"));
  const read = async () => (await forecast(request(`/api/air-quality/forecast?locationId=${L1}&anchor=issue_time&hours=6`))).json();
  if (mode === "missing" || mode === "changed") {
    expect(fixture.tables.forecasts).toHaveLength(0);
    expect((await read()).issue_time).toBeNull();
    return;
  }
  expect(fixture.tables.forecasts).toHaveLength(mode === "yesterday" ? 6 : 8);
  const older = { ...fixture.tables.forecasts[0], generated_at: new Date((start - 43200) * 1000).toISOString(), predicted_pm25: 99 };
  fixture.tables.forecasts.push({ ...older, target_time: new Date((start + 5400) * 1000).toISOString() }, { ...older, location_id: L2, generated_at: T0 });
  for (const now of [T0, issued]) {
    vi.setSystemTime(new Date(now));
    const data = await read();
    expect(data.issue_time).toBe(issued);
    expect(data.fetched_at).not.toBe(issued);
    expect(data.items.map((row: { pm2_5: number }) => row.pm2_5)).toEqual([18, 19, 20, 22, 24, 26]);
  }
});

it("TC-03-03 API returns history from the last 24 hours for the selected location", async () => {
  const newest = reading(L1, 62, 1);
  const boundary = reading(L1, 57, 24);
  fixture.tables.air_quality_model = [
    newest, boundary, reading(L1, 50, 25), reading(L1, 73, -1), reading(L2, 89, 1),
  ];
  const response = await history(request("/api/air-quality/history?locationId=" + L1));
  expect(response.status).toBe(200);
  const data = await response.json();
  expect(data.data_type).toBe("modeled");
  expect(data.items).toEqual([boundary, newest].map(({ valid_at, us_aqi }) =>
    expect.objectContaining({ valid_at, us_aqi })));
});

describe("UC-05 saved locations", () => {
  const path = "/api/me/locations";
  const aliceSaved = { id: "101", user_id: users.A.id, location_id: L1, created_at: T0 };
  const aliceSecond = { ...aliceSaved, id: "102", location_id: L2 };
  const bobSaved = { id: "103", user_id: users.B.id, location_id: L3, created_at: T0 };
  const context = (id: string) => ({ params: Promise.resolve({ id }) });
  const add = (location_id: string) => addSavedLocation(request(path, "POST", { location_id }));
  const edit = (id: string, location_id: string) => editSavedLocation(request(`${path}/${id}`, "PATCH", { location_id }), context(id));
  const remove = (id: string) => deleteSavedLocation(request(`${path}/${id}`, "DELETE"), context(id));

  async function expectLocations(...ids: string[]) {
    const response = await getSavedLocations();
    expect(response.status).toBe(200);
    const saved = await response.json();
    expect(saved.map((row: { location_id: string }) => row.location_id).sort()).toEqual(ids.sort());
    return saved;
  }

  beforeEach(() => {
    fixture.tables.locations = structuredClone(locations);
    fixture.tables.user_locations = structuredClone([aliceSaved, bobSaved]);
  });

  it("TC-05-01 persists a new saved location under the session owner across sign-ins", async () => {
    await expectLocations(L1);
    const response = await addSavedLocation(request(path, "POST", { location_id: L2, user_id: users.B.id }));
    expect(response.status).toBe(201);
    const created = await response.json();
    expect(created).toMatchObject({ id: expect.any(String), location_id: L2, location: { name: "Thủ Đức", is_active: true } });
    expect(fixture.tables.user_locations).toContainEqual(expect.objectContaining({ id: created.id, user_id: users.A.id, location_id: L2 }));
    await signIn(users.A);
    await expectLocations(L1, L2);
    await signIn(users.B);
    await expectLocations(L3);
  });

  it("TC-05-02 replaces then deletes one of Alice's rows, preserving Bob's matching area", async () => {
    fixture.tables.user_locations.push({ ...aliceSecond });
    fixture.tables.user_locations[1].location_id = L1;
    const response = await edit(aliceSaved.id, L3);
    expect(response.status).toBe(200);
    expect(await response.json()).toMatchObject({ id: aliceSaved.id, location_id: L3, created_at: T0 });
    await expectLocations(L2, L3);
    expect((await remove(aliceSaved.id)).status).toBe(204);
    await signIn(users.A);
    await expectLocations(L2);
    await signIn(users.B);
    await expectLocations(L1);
  });

  it("TC-05-03 rejects unsupported areas, invalid requests, and duplicate saves", async () => {
    fixture.tables.user_locations.push({ ...aliceSecond });
    const missing = "10000000-0000-4000-8000-000000000005";
    for (const locationId of [L4, missing]) {
      for (const response of [await add(locationId), await edit(aliceSecond.id, locationId)]) {
        expect(response.status).toBe(400);
        expect(await response.json()).toEqual({ error: "Khu vực được chọn không được hỗ trợ." });
      }
      const threshold = await addThreshold(request("/api/me/thresholds", "POST",
        { location_id: locationId, metric: "aqi", threshold_value: 100 }));
      expect(threshold.status).toBe(400);
      expect(await threshold.json()).toEqual({ error: "Khu vực được chọn không được hỗ trợ." });
    }
    expect(fixture.tables.alert_thresholds).toEqual([]);
    for (const response of [await add(L1), await edit(aliceSecond.id, L1)]) {
      expect(response.status).toBe(409);
      expect(await response.json()).toEqual({ error: "Bạn đã lưu khu vực này." });
    }
    const malformed = new Request(new URL(path, "http://application.test"), { method: "POST", body: "{" });
    expect((await addSavedLocation(malformed)).status).toBe(400);
    expect((await edit("9223372036854775808", L1)).status).toBe(404);
    await expectLocations(L1, L2);
  });

  it("TC-05-04 scopes every saved-location operation to the signed-in account", async () => {
    await signIn(users.B);
    await expectLocations(L3);
    for (const response of [await edit(aliceSaved.id, L2), await remove(aliceSaved.id)]) {
      expect(response.status).toBe(401);
      expect(await response.json()).toEqual({
        error: "Mục này không còn tồn tại hoặc không thuộc tài khoản của bạn.", code: "ITEM_UNAVAILABLE",
      });
    }
    boundary.user.mockResolvedValue(client(SUPABASE_KEY));
    const guestResponses = [await getSavedLocations(), await add(L2), await edit(aliceSaved.id, L2), await remove(aliceSaved.id)];
    expect(guestResponses.map(response => response.status)).toEqual([401, 401, 401, 401]);
    await signIn(users.A);
    expect(await expectLocations(L1)).toMatchObject([{ id: aliceSaved.id, location_id: L1 }]);
  });

  it("TC-05-05 preserves the list when Supabase rejects a write", async () => {
    const before = await expectLocations(L1);
    for (const [verb, operation] of [["POST", () => add(L2)], ["PATCH", () => edit(aliceSaved.id, L2)],
      ["DELETE", () => remove(aliceSaved.id)]] as const) {
      fixture.failures.set(`${verb} user_locations`, 500);
      const response = await operation();
      expect(response.status).toBe(500);
      expect(await response.json()).toEqual({ error: "Không lưu được thay đổi. Hãy thử lại." });
      expect(await expectLocations(L1)).toEqual(before);
    }
  });
});

it("TC-08-03 rejects an unrecognized PM2.5 unit at ingestion without overwriting an accepted row", async () => {
  const previous = { ...reading(L1, 62, 1), valid_at: "2026-12-03T02:00:00Z" };
  fixture.tables.air_quality_model = [previous];
  const before = structuredClone(previous);
  provider(() => Response.json({ ...hourly(), hourly_units: { pm2_5: "unsupported" } }));
  await sync(request("/api/sync/air-quality-model", "POST"));
  expect.soft(fixture.tables.air_quality_model).toEqual([before]);
  expect.soft(fixture.tables.data_sync_log).toContainEqual(expect.objectContaining({ error_message: expect.any(String) }));
});

it("TC-08-04 retains timestamps and distinguishes the stale boundary after ingestion", async () => {
  fixture.tables.air_quality_model = [];
  provider(() => Response.json({ ...hourly(), hourly: { time: ["2026-12-03T00:00", "2026-12-02T23:59"],
    pm2_5: [20, 19], european_aqi: [30, 29], us_aqi: [62, 61] } }));
  expect((await sync(request("/api/sync/air-quality-model", "POST"))).status).toBe(200);
  const rows = fixture.tables.air_quality_model;
  expect(rows.map(row => row.valid_at)).toEqual(["2026-12-03T00:00:00Z", "2026-12-02T23:59:00Z"]);
  expect(rows.map(row => row.source)).toEqual(["open-meteo", "open-meteo"]);
  expect(rows.map(row => isOld(String(row.valid_at)))).toEqual([false, true]);
});

it("TC-08-07 brackets model data with metadata reads and pins the source domain", async () => {
  fixture.tables.locations = Array.from({ length: 51 }, (_, i) => ({
    ...locations[0], id: String(i + 1), latitude: 10 + i / 100,
  }));
  const requests: string[] = [];
  const metaPayload = {
    last_run_initialisation_time: Math.floor(Date.parse("2026-12-03T01:00:00Z") / 1_000),
    last_run_availability_time: Math.floor(Date.parse("2026-12-03T01:15:00Z") / 1_000),
    data_end_time: Math.floor(Date.parse("2026-12-04T00:00:00Z") / 1_000),
  };
  provider(url => {
    if (url.pathname.endsWith("meta.json")) {
      requests.push("metadata");
      return Response.json(metaPayload);
    }
    requests.push("forecast:" + url.searchParams.get("domains"));
    const count = url.searchParams.get("latitude")?.split(",").length ?? 0;
    return Response.json(count > 1 ? Array.from({ length: count }, () => hourly("2026-12-03T04:00")) : hourly("2026-12-03T04:00"));
  });
  await sync(request("/api/sync/air-quality-model", "POST"));
  expect(requests).toEqual(["metadata", "forecast:cams_global", "forecast:cams_global", "metadata"]);
  expect(fixture.tables.forecasts.length).toBe(51);
  expect(fixture.tables.forecasts[0]).toMatchObject({
    generated_at: "2026-12-03T01:00:00.000Z",
    target_time: "2026-12-03T04:00:00Z",
  });
});

it("TC-08-09 retries a temporary upstream 429 and persists one row on recovery", async () => {
  fixture.tables.air_quality_model = [];
  let airQualityRequests = 0;
  provider(url => {
    if (url.pathname.endsWith("meta.json")) {
      return Response.json({
        last_run_initialisation_time: Math.floor(Date.parse("2026-12-03T01:00:00Z") / 1_000),
        last_run_availability_time: Math.floor(Date.parse("2026-12-03T01:15:00Z") / 1_000),
        data_end_time: Math.floor(Date.parse("2026-12-04T00:00:00Z") / 1_000),
      });
    }
    airQualityRequests++;
    if (airQualityRequests === 1) return Response.json({ reason: "Rate limited" }, { status: 429 });
    return Response.json(hourly());
  });
  const response = await sync(request("/api/sync/air-quality-model", "POST"));
  expect.soft(response.status).toBe(200);
  expect.soft(airQualityRequests).toBe(2);
  expect.soft(fixture.tables.air_quality_model).toHaveLength(1);
});

it("TC-09-02 API preserves location-specific times for history and snapshot", async () => {
  const historical = await (await history(request("/api/air-quality/history?locationId=" + L1))).json();
  expect(historical.data_type).toBe("modeled");
  expect(historical.items.map((row: { valid_at: string }) => row.valid_at)).toEqual([
    "2026-12-03T01:00:00.000Z", "2026-12-03T02:00:00.000Z",
  ]);
  const map = await (await snapshot()).json();
  expect(map.data_type).toBe("modeled");
  expect(map.items).toEqual([expect.objectContaining({ location_id: L1, valid_at: "2026-12-03T02:00:00.000Z", us_aqi: 62 })]);
});

it("TC-11-04 starts the next deduplication day at midnight in Vietnam", async () => {
  fixture.tables.alert_thresholds = [{ id: "TA1", user_id: users.A.id, location_id: L1,
    metric: "aqi", threshold_value: 100, is_active: true }];
  const counts = [];
  for (const now of ["2026-12-03T16:59:59.000Z", "2026-12-03T17:00:00.000Z", "2026-12-04T00:00:00.000Z"]) {
    vi.setSystemTime(new Date(now));
    fixture.tables.air_quality_model = [reading(L1, 101, 1, 20.5, now)];
    expect((await evaluate(request("/api/jobs/evaluate-alerts", "POST"))).status).toBe(200);
    counts.push(fixture.tables.notifications.length);
  }
  expect(counts).toEqual([1, 2, 2]);
});
