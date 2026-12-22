import { createClient } from "@supabase/supabase-js";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { GET as current } from "@/app/api/air-quality/current/route";
import { GET as forecast } from "@/app/api/air-quality/forecast/route";
import { GET as history } from "@/app/api/air-quality/history/route";
import { GET as snapshot } from "@/app/api/map/snapshot/route";
import { GET as profile } from "@/app/api/me/route";
import { GET as thresholds, POST as addThreshold } from "@/app/api/me/thresholds/route";
import { PATCH as editThreshold, DELETE as deleteThreshold } from "@/app/api/me/thresholds/[id]/route";
import { GET as notifications } from "@/app/api/me/notifications/route";
import { PATCH as readNotice } from "@/app/api/me/notifications/[id]/read/route";
import { POST as evaluate } from "@/app/api/jobs/evaluate-alerts/route";
import { POST as syncAir } from "@/app/api/sync/air-quality-model/route";
import { POST as syncWeather } from "@/app/api/sync/weather/route";
import { fetchAirQualityForLocations } from "@/lib/open-meteo";
import {
  ADMIN_KEY, CRON_SECRET, L1, L2, L3, L4, PASSWORD, SUPABASE_KEY, SUPABASE_URL, T0,
  createSupabaseFixture, locations, reading, users,
} from "./fixtures/supabase";

const clients = vi.hoisted(() => ({ server: vi.fn(), admin: vi.fn() }));
vi.mock("@/lib/supabase/server", () => ({ createClient: clients.server }));
vi.mock("@/lib/supabase/admin", () => ({ createAdminClient: clients.admin }));

let db: ReturnType<typeof createSupabaseFixture>;

function client(key = SUPABASE_KEY) {
  return createClient(SUPABASE_URL, key, {
    global: { fetch: db.fetch },
    auth: { autoRefreshToken: false, persistSession: false, detectSessionInUrl: false },
  });
}

async function signIn(persona: keyof typeof users | null) {
  const userClient = client();
  if (persona) {
    const result = await userClient.auth.signInWithPassword({ email: users[persona].email, password: PASSWORD });
    expect(result.error).toBeNull();
  }
  clients.server.mockResolvedValue(userClient);
}

function request(path: string, method = "GET", body?: object) {
  return new Request(new URL(path, "http://application.test"), {
    method,
    headers: body ? { "Content-Type": "application/json" } : undefined,
    body: body ? JSON.stringify(body) : undefined,
  });
}

function routeId(id: string) {
  return { params: Promise.resolve({ id }) };
}

function job(secret?: string) {
  return new Request("http://application.test/job", {
    method: "POST", headers: secret === undefined ? {} : { "x-cron-secret": secret },
  });
}

function threshold(user = users.A, location = L1) {
  return { id: "TA1", user_id: user.id, location_id: location, metric: "aqi", threshold_value: 100, is_active: true };
}

function notice(id: string, user = users.A, is_read = false) {
  return { id, user_id: user.id, is_read, title: `Fixture ${id}`, body: `Private fixture ${id}`, created_at: T0 };
}

beforeEach(async () => {
  vi.useFakeTimers({ toFake: ["Date"] });
  vi.setSystemTime(new Date(T0));
  vi.stubEnv("CRON_SECRET", CRON_SECRET);
  db = createSupabaseFixture();
  clients.admin.mockReset().mockImplementation(() => client(ADMIN_KEY));
  clients.server.mockReset();
  await signIn("A");
});

afterEach(() => vi.useRealTimers());

describe("Read APIs for the environmental dashboard", () => {
  it("TC-01-01 selects the latest non-future reading for the requested location", async () => {
    const response = await current(request("/api/air-quality/current?locationId=" + L1));
    expect(response.status).toBe(200);
    expect(await response.json()).toMatchObject({
      us_aqi: 62, pm2_5: 18.4, valid_at: "2026-12-03T02:00:00.000Z",
      fetched_at: "2026-12-03T02:45:00.000Z", source: "open-meteo", data_type: "modeled",
    });
  });

  it("TC-03-01 associates each active location with its latest reading", async () => {
    db.tables.air_quality_model.push(reading(L4, 153));
    const response = await snapshot();
    expect(response.status).toBe(200);
    const body = await response.json();
    expect(body.data_type).toBe("modeled");
    expect(body.items).toEqual([
      expect.objectContaining({ location_id: L1, latitude: locations[0].latitude, longitude: locations[0].longitude, us_aqi: 62, valid_at: "2026-12-03T02:00:00.000Z" }),
      expect.objectContaining({ location_id: L2, latitude: locations[1].latitude, longitude: locations[1].longitude, us_aqi: 122 }),
      expect.objectContaining({ location_id: L3, us_aqi: null, valid_at: null }),
    ]);
  });

  it.each([24, 48, 168])("TC-T-08 / TC-03-02 isolates the location and includes both ends of %i hours", async hours => {
    const from = new Date(Date.parse(T0) - hours * 3_600_000).toISOString();
    db.tables.air_quality_model = [
      reading(L1, 110, 0), reading(L1, 89, 2), reading(L1, 90, hours),
      reading(L1, 88, hours + 1 / 3600), reading(L2, 99, 1), reading(L1, 97, -1 / 3600),
    ];
    const query = new URLSearchParams({ locationId: L1, from, to: T0 });
    const response = await history(request("/api/air-quality/history?" + query));
    expect(response.status).toBe(200);
    expect(await response.json()).toEqual({ data_type: "modeled", items: [
      { us_aqi: 90, pm2_5: 18.4, valid_at: from },
      { us_aqi: 89, pm2_5: 18.4, valid_at: "2026-12-03T01:00:00.000Z" },
      { us_aqi: 110, pm2_5: 18.4, valid_at: T0 },
    ] });
    for (const to of [reading(L1, 0, hours + 1).valid_at, reading(L1, 0, -1).valid_at]) {
      query.set("to", to);
      expect((await history(request("/api/air-quality/history?" + query))).status).toBe(400);
    }
  });

  it("TC-10-02 distinguishes missing current data from an empty history series", async () => {
    const noCurrent = await current(request("/api/air-quality/current?locationId=" + L3));
    const noHistory = await history(request("/api/air-quality/history?locationId=" + L3));
    expect(noCurrent.status).toBe(404);
    expect(noHistory.status).toBe(200);
    expect(await noHistory.json()).toEqual({ data_type: "modeled", items: [] });
  });

  it.each([
    ["TC-01-04", () => current(request("/api/air-quality/current?locationId=" + L1))],
    ["TC-02-04", () => forecast(request("/api/air-quality/forecast?locationId=" + L1))],
    ["TC-03-05 snapshot", snapshot],
    ["TC-03-05 history", () => history(request("/api/air-quality/history?locationId=" + L1))],
  ] as const)("%s denies environmental data without a session", async (_id, run) => {
    await signIn(null);
    const response = await run();
    expect(response.status).toBe(401);
    expect(await response.json()).toEqual({ error: expect.any(String) });
    expect(db.requests.filter(call => call.pathname.startsWith("/rest/v1/"))).toEqual([]);
  });
});

describe("Account API workflows", () => {
  it("TC-06-01 creates the two metrics and lists them only for the owner", async () => {
    for (const [location_id, metric, threshold_value] of [[L1, "aqi", 100], [L2, "pm25", 35.5]] as const) {
      const response = await addThreshold(request("/api/me/thresholds", "POST", { location_id, metric, threshold_value }));
      expect(response.status).toBe(201);
      expect(await response.json()).toMatchObject({ location_id, metric, threshold_value });
    }
    expect(db.tables.alert_thresholds.map(row => row.user_id)).toEqual([users.A.id, users.A.id]);
    expect(await (await thresholds()).json()).toHaveLength(2);
    await signIn("B");
    expect(await (await thresholds()).json()).toEqual([]);
  });

  it("TC-06-02 edits, toggles and deletes only the selected threshold", async () => {
    const id = "101";
    db.tables.alert_thresholds = [
      { ...threshold(), id },
      { ...threshold(), id: "102", location_id: L2 },
      { ...threshold(users.B, L2), id: "201" },
    ];
    for (const change of [{ threshold_value: 120 }, { is_active: false }, { is_active: true }]) {
      const response = await editThreshold(request(`/api/me/thresholds/${id}`, "PATCH", change), routeId(id));
      expect(response.status).toBe(200);
      expect(await response.json()).toMatchObject(change);
      const ownerRows = await (await thresholds()).json();
      expect(ownerRows.find((row: { id: string }) => row.id === id)).toMatchObject(change);
    }
    const result = await deleteThreshold(request(`/api/me/thresholds/${id}`, "DELETE"), routeId(id));
    expect(result.status).toBe(204);
    expect(db.tables.alert_thresholds.map(row => row.id)).toEqual(["102", "201"]);
  });

  it.each([
    [{ metric: "aqi", threshold_value: 100 }],
    [{ location_id: L1, metric: "other", threshold_value: 100 }],
    [{ location_id: L1, metric: "aqi", threshold_value: "100" }],
  ])("TC-06-03 rejects invalid create payload %j", async body => {
    expect((await addThreshold(request("/api/me/thresholds", "POST", body))).status).toBe(400);
    expect(db.tables.alert_thresholds).toEqual([]);
  });

  it("TC-06-03 rejects updates without supported fields", async () => {
    db.tables.alert_thresholds = [threshold()];
    const response = await editThreshold(request("/api/me/thresholds/TA1", "PATCH", { location_id: L2 }), routeId("TA1"));
    expect(response.status).toBe(400);
    expect(db.tables.alert_thresholds).toEqual([threshold()]);
  });

  it("TC-06-05 leaves the threshold intact after another user's request and after a storage failure", async () => {
    const id = "101";
    const path = `/api/me/thresholds/${id}`;
    db.tables.alert_thresholds = [{ ...threshold(), id }];
    await signIn("B");
    const attempt = await editThreshold(request(path, "PATCH", { threshold_value: 125 }), routeId(id));
    expect(attempt.status).toBe(401);
    expect(await attempt.json()).toEqual({ error: expect.any(String), code: "ITEM_UNAVAILABLE" });
    expect((await deleteThreshold(request(path, "DELETE"), routeId(id))).status).toBe(401);
    await signIn("A");
    expect(await (await thresholds()).json()).toEqual([expect.objectContaining({ id, threshold_value: 100 })]);
    db.failures.set("PATCH alert_thresholds", 500);
    expect((await editThreshold(request(path, "PATCH", { threshold_value: 125 }), routeId(id))).status).toBe(500);
    expect(db.tables.alert_thresholds).toEqual([{ ...threshold(), id }]);
  });

  it.each([
    { persona: "A", ids: ["N2", "N1"], unread: 1 },
    { persona: "B", ids: ["N3"], unread: 1 },
    { persona: "C", ids: [], unread: 0 },
  ] as const)("TC-07-01 lists notices and unread count for $persona", async ({ persona, ids, unread }) => {
    db.tables.notifications = [notice("N1"), notice("N2", users.A, true), notice("N3", users.B)];
    await signIn(persona);
    const response = await notifications(request("/api/me/notifications"));
    expect(response.status).toBe(200);
    const body = await response.json();
    expect(body.items.map((row: { id: string }) => row.id)).toEqual(ids);
    expect(body.unread_count).toBe(unread);
    if (persona === "A") expect(body.items[0].is_read).toBe(true);
  });

  it("paginates tied timestamps while a new notification arrives, retaining the account count", async () => {
    db.tables.notifications = [...Array.from({ length: 101 }, (_, i) => notice(String(i + 1))), notice("102", users.B)];
    const get = async (id?: string) => (await notifications(request("/api/me/notifications" + (id ? `?before=${T0}&beforeId=${id}` : "")))).json();
    const first = await get();
    expect(first.unread_count).toBe(101);
    db.tables.notifications.push(notice("103"));
    const second = await get(first.items.at(-1).id);
    const third = await get(second.items.at(-1).id);
    expect(third.unread_count).toBe(102);
    expect([...first.items, ...second.items, ...third.items].map(row => row.id)).toEqual(Array.from({ length: 101 }, (_, i) => String(101 - i)));
    for (const query of ["beforeId=1", `before=${T0}`, `before=${T0}&beforeId=3,or`, "before=invalid&beforeId=1"]) {
      expect((await notifications(request(`/api/me/notifications?${query}`))).status).toBe(400);
    }
  });

  it("TC-07-02 marks only the selected notice and returns the saved state to a new session", async () => {
    db.tables.notifications = [notice("301"), notice("304")];
    expect((await (await notifications(request("/api/me/notifications"))).json()).unread_count).toBe(2);
    const response = await readNotice(request("/api/me/notifications/301/read", "PATCH"), routeId("301"));
    expect(response.status).toBe(200);
    expect(await response.json()).toEqual({ id: "301", is_read: true });
    await signIn("A");
    expect(await (await notifications(request("/api/me/notifications"))).json()).toEqual({
      items: [expect.objectContaining({ id: "304", is_read: false }), expect.objectContaining({ id: "301", is_read: true })],
      unread_count: 1,
    });
  });

  it("TC-07-04 withholds notice content from B and keeps A's unread state", async () => {
    db.tables.notifications = [notice("301")];
    await signIn("B");
    const bodies = [];
    for (const id of ["301", "399"]) {
      const response = await readNotice(request(`/api/me/notifications/${id}/read`, "PATCH"), routeId(id));
      expect(response.status).toBe(401);
      const body = await response.json();
      expect(body).toEqual({ error: expect.any(String), code: "ITEM_UNAVAILABLE" });
      expect(body.error).not.toContain("fixture 301");
      bodies.push(body);
    }
    expect(bodies[0]).toEqual(bodies[1]);
    await signIn("A");
    const result = await (await notifications(request("/api/me/notifications"))).json();
    expect(result.unread_count).toBe(1);
    expect(result.items).toEqual([expect.objectContaining({ id: "301", is_read: false })]);
  });

  it.each(["missing", "invalid"] as const)("TC-04-07 / TC-07-03 rejects %s account sessions without a database request", async session => {
    db.tables.notifications = [notice("N1")];
    await signIn(session === "missing" ? null : "A");
    if (session === "invalid") db.failures.set("GET /auth/v1/user", 401);
    const responses = await Promise.all([
      profile(), thresholds(),
      addThreshold(request("/api/me/thresholds", "POST", { location_id: L1, metric: "aqi", threshold_value: 100 })),
      notifications(request("/api/me/notifications")),
      readNotice(request("/api/me/notifications/N1/read", "PATCH"), routeId("N1")),
    ]);
    for (const response of responses) {
      expect(response.status).toBe(401);
      expect(await response.json()).toEqual({ error: expect.any(String) });
    }
    expect(db.requests.filter(call => call.pathname.startsWith("/rest/v1/"))).toEqual([]);
    expect(db.tables.notifications).toEqual([notice("N1")]);
  });
});

const camsMeta = {
  last_run_initialisation_time: Math.floor(Date.parse("2026-12-03T01:00:00Z") / 1_000),
  last_run_availability_time: Math.floor(Date.parse("2026-12-03T01:15:00Z") / 1_000),
  data_end_time: Math.floor(Date.parse("2026-12-04T00:00:00Z") / 1_000),
};

function provider(payload: object, status = 200) {
  let current = payload;
  let currentStatus = status;
  const fetch = vi.fn<typeof globalThis.fetch>(async input => {
    const url = new URL(String(input));
    if (!["api.open-meteo.com", "air-quality-api.open-meteo.com"].includes(url.hostname)) {
      throw new Error("Unexpected outbound request: " + url.hostname);
    }
    if (url.pathname.endsWith("meta.json") && currentStatus === 200) {
      return Response.json(camsMeta);
    }
    return Response.json(current, { status: currentStatus });
  });
  vi.stubGlobal("fetch", fetch);
  return Object.assign(fetch, {
    setPayload(nextPayload: object, nextStatus = 200) {
      current = nextPayload;
      currentStatus = nextStatus;
    },
  });
}

const hourlyTime = ["2026-12-03T02:00"];
const hourlyAir = {
  hourly_units: { pm2_5: "μg/m³" },
  hourly: { time: hourlyTime, pm2_5: [23.4], us_aqi: [77], european_aqi: [29] },
};

describe("Scheduled ingestion and threshold evaluation", () => {
  it("TC-08-01 / TC-08-02 persists modeled AQ and weather, and merges repeated readings by key", async () => {
    db.tables.locations = locations.slice(0, 2);
    db.tables.air_quality_model = [];
    const fetch = provider([hourlyAir, { ...hourlyAir, hourly: { ...hourlyAir.hourly, pm2_5: [44], us_aqi: [122] } }]);
    expect((await syncAir(job(CRON_SECRET))).status).toBe(200);
    expect(db.tables.air_quality_model).toEqual([
      expect.objectContaining({ location_id: L1, pm2_5: 23.4, us_aqi: 77, valid_at: "2026-12-03T02:00:00Z", source: "open-meteo" }),
      expect.objectContaining({ location_id: L2, pm2_5: 44, us_aqi: 122, source: "open-meteo" }),
    ]);
    fetch.setPayload([{ ...hourlyAir, hourly: { ...hourlyAir.hourly, pm2_5: [26] } }, hourlyAir]);
    expect((await syncAir(job(CRON_SECRET))).status).toBe(200);
    expect(db.tables.air_quality_model).toHaveLength(2);
    expect(db.tables.air_quality_model[0].pm2_5).toBe(26);

    fetch.setPayload([
      { hourly: { time: hourlyTime, precipitation: [3.2] } },
      { hourly: { time: hourlyTime, precipitation: [null] } },
    ]);
    expect((await syncWeather(job(CRON_SECRET))).status).toBe(200);
    expect(db.tables.weather_data).toEqual([
      expect.objectContaining({ location_id: L1, precipitation: 3.2, source: "open-meteo", is_forecast: true }),
      expect.objectContaining({ location_id: L2, precipitation: null, source: "open-meteo", valid_at: "2026-12-03T02:00:00Z" }),
    ]);
    expect(db.tables.data_sync_log.map(row => [row.source, row.status, row.records_synced])).toEqual([
      ["open-meteo-air-quality", "success", 2], ["open-meteo-air-quality", "success", 2], ["open-meteo-weather", "success", 2],
    ]);
  });

  it("TC-08-02 batches 51 coordinates as 50 plus 1 and keeps provider order", async () => {
    const coords = Array.from({ length: 51 }, (_, index) => ({
      id: String(index + 1), latitude: 10 + index / 100, longitude: 106 + index / 100,
    }));
    const fetch = provider(hourlyAir);
    fetch.mockResolvedValueOnce(Response.json(coords.slice(0, 50).map((_, index) => ({
      ...hourlyAir, hourly: { ...hourlyAir.hourly, us_aqi: [index + 1] },
    }))));
    const output = await fetchAirQualityForLocations(coords);
    expect(fetch).toHaveBeenCalledTimes(2);
    expect(fetch.mock.calls.map(([url]) => new URL(String(url)).searchParams.get("latitude")?.split(",").length)).toEqual([50, 1]);
    expect(output.map(item => item.locationId)).toEqual(coords.map(item => item.id));
    expect(output.map(item => item.hourly.us_aqi[0])).toEqual([...coords.slice(0, 50).map((_, index) => index + 1), 77]);
  });

  it("TC-08-02 makes no provider request when no location is active", async () => {
    db.tables.locations = [locations[3]];
    const rows = structuredClone(db.tables.air_quality_model);
    const fetch = provider(hourlyAir);
    expect((await syncAir(job(CRON_SECRET))).status).toBe(200);
    expect((await syncWeather(job(CRON_SECRET))).status).toBe(200);
    expect(fetch).not.toHaveBeenCalled();
    expect(db.tables.air_quality_model).toEqual(rows);
    expect(db.tables.weather_data).toEqual([]);
  });

  it.each([400, 429, 503, "timeout", "malformed", "database"] as const)(
    "TC-08-05 records %s errors without replacing existing data",
    async failure => {
      const fetch = provider({ reason: "Fixture upstream failure" }, typeof failure === "number" ? failure : 200);
      if (failure === "timeout") fetch.mockRejectedValue(new DOMException("Fixture timeout", "TimeoutError"));
      if (failure === "malformed") {
        fetch.mockImplementation(async input => {
          const url = new URL(String(input));
          return url.pathname.endsWith("meta.json") ? Response.json(camsMeta) : new Response("{");
        });
      }
      if (failure === "database") {
        db.tables.locations = [locations[0]];
        fetch.setPayload(hourlyAir);
        db.failures.set("POST air_quality_model", 500);
      }
      const previous = structuredClone(db.tables.air_quality_model);
      expect((await syncAir(job(CRON_SECRET))).status).toBe(500);
      expect(db.tables.air_quality_model).toEqual(previous);
      expect(db.tables.data_sync_log).toEqual([expect.objectContaining({
        source: "open-meteo-air-quality", status: "failed", started_at: T0, records_synced: 0,
      })]);
    },
  );

  it.each([undefined, "wrong"])("TC-08-06 / TC-11-06 rejects CRON token %s before accessing services", async secret => {
    const fetch = provider(hourlyAir);
    expect((await syncAir(job(secret))).status).toBe(401);
    expect((await syncWeather(job(secret))).status).toBe(401);
    expect((await evaluate(job(secret))).status).toBe(401);
    expect(clients.admin).not.toHaveBeenCalled();
    expect(fetch).not.toHaveBeenCalled();
  });

  it.each([
    ["aqi", 99, 0], ["aqi", 100, 1], ["aqi", 101, 1],
    ["pm25", 35.4, 0], ["pm25", 35.5, 1], ["pm25", 35.6, 1],
  ] as const)("TC-11-01 evaluates %s value %d and stores %i notification(s)", async (metric, value, count) => {
    db.tables.alert_thresholds = [{ ...threshold(), metric, threshold_value: metric === "aqi" ? 100 : 35.5 }];
    db.tables.air_quality_model = [reading(L1, value, 1, value)];
    expect((await evaluate(job(CRON_SECRET))).status).toBe(200);
    expect(db.tables.notifications).toHaveLength(count);
    if (count) expect(db.tables.notifications[0]).toMatchObject({
      user_id: users.A.id, location_id: L1, threshold_id: "TA1", metric, metric_value: value, is_read: false, created_at: T0,
    });
  });

  it.each([
    ["on cutoff", [reading(L1, 100, 3)], 1],
    ["older than cutoff", [reading(L1, 100, 3 + 1 / 3600)], 0],
    ["future", [reading(L1, 100, -1 / 3600)], 0],
    ["no reading", [], 0],
    ["null metric", [reading(L1, null)], 0],
  ] as const)("TC-11-02 evaluates fixture %s", async (_label, rows, count) => {
    db.tables.alert_thresholds = [threshold()];
    db.tables.air_quality_model = [...rows];
    expect((await evaluate(job(CRON_SECRET))).status).toBe(200);
    expect(db.tables.notifications).toHaveLength(count);
  });

  it("TC-11-03 keeps one notice per threshold during replay and concurrent job calls", async () => {
    db.tables.alert_thresholds = [threshold(), { ...threshold(users.B, L2), id: "TB1" }];
    db.tables.air_quality_model = [reading(L1, 101), reading(L2, 110)];
    const responses = await Promise.all([evaluate(job(CRON_SECRET)), evaluate(job(CRON_SECRET))]);
    expect(responses.map(response => response.status)).toEqual([200, 200]);
    const first = structuredClone(db.tables.notifications);
    expect(first).toEqual([
      expect.objectContaining({ threshold_id: "TA1", user_id: users.A.id }),
      expect.objectContaining({ threshold_id: "TB1", user_id: users.B.id }),
    ]);
    for (const value of [99, 101]) {
      db.tables.air_quality_model = [reading(L1, value), reading(L2, 110)];
      expect((await evaluate(job(CRON_SECRET))).status).toBe(200);
      expect(db.tables.notifications).toEqual(first);
    }
  });

  it.each([[], [{ ...threshold(), is_active: false }]])(
    "TC-11-05 completes without notices when there are no active thresholds",
    async (...thresholds) => {
      db.tables.alert_thresholds = thresholds;
      db.tables.air_quality_model = [reading(L1, 200)];
      expect((await evaluate(job(CRON_SECRET))).status).toBe(200);
      expect(db.tables.notifications).toEqual([]);
    },
  );

  it.each(["GET alert_thresholds", "GET air_quality_model", "POST notifications"])(
    "TC-11-06 reports %s failures and attempts to log them",
    async operation => {
      db.tables.alert_thresholds = [threshold()];
      db.tables.air_quality_model = [reading(L1, 101)];
      db.failures.set(operation, 500);
      expect((await evaluate(job(CRON_SECRET))).status).toBe(500);
      expect(db.tables.notifications).toEqual([]);
      expect(db.tables.data_sync_log).toEqual([expect.objectContaining({ source: "evaluate-alerts", status: "failed" })]);
    },
  );

  it("TC-11-06 keeps deduplication when the notice persists but logging fails", async () => {
    db.tables.alert_thresholds = [threshold()];
    db.tables.air_quality_model = [reading(L1, 101)];
    db.failures.set("POST data_sync_log", 500);
    await evaluate(job(CRON_SECRET));
    expect(db.tables.notifications).toHaveLength(1);
    expect(db.requests).toContainEqual(expect.objectContaining({ method: "POST", pathname: "/rest/v1/data_sync_log" }));
    db.failures.clear();
    await evaluate(job(CRON_SECRET));
    expect(db.tables.notifications).toHaveLength(1);
    expect(db.tables.data_sync_log).toHaveLength(1);
  });
});
