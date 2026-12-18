import { createClient } from "@supabase/supabase-js";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { GET as getAdvisory } from "@/app/api/advisories/current/route";
import { GET as getAir } from "@/app/api/air-quality/current/route";
import { GET as getForecast } from "@/app/api/air-quality/forecast/route";
import { GET as getHistory } from "@/app/api/air-quality/history/route";
import { POST as evaluateAlerts } from "@/app/api/jobs/evaluate-alerts/route";
import { PATCH as updateProfile } from "@/app/api/me/route";
import { PATCH as markRead } from "@/app/api/me/notifications/[id]/read/route";
import { GET as getNotifications } from "@/app/api/me/notifications/route";
import { DELETE as deleteThreshold, PATCH as updateThreshold } from "@/app/api/me/thresholds/[id]/route";
import { POST as addThreshold } from "@/app/api/me/thresholds/route";
import { POST as syncAdvisories } from "@/app/api/sync/advisories/route";
import { POST as syncAir } from "@/app/api/sync/air-quality-model/route";
import { POST as syncWeather } from "@/app/api/sync/weather/route";
import { GET as getWeather } from "@/app/api/weather/current/route";
import { createAdminClient } from "@/lib/supabase/admin";
import { createClient as createServerClient } from "@/lib/supabase/server";

vi.mock("@/lib/supabase/server", () => ({ createClient: vi.fn() }));
vi.mock("@/lib/supabase/admin", () => ({ createAdminClient: vi.fn() }));

const appOrigin = "https://didung.test";
const dbOrigin = "https://supabase.test";
const routerOrigin = "https://ninerouter.test";
const cronSecret = "fixture-cron-secret";
const now = "2026-11-30T18:00:00.000Z";
const userId = "6b69836a-9554-4165-abf4-975333ffcc87";
const locationId = "68d3bea5-310b-43a4-b30c-4de8b1ab15d6";

type HttpCall = { url: URL; method: string; headers: Headers; body: unknown };
const calls: HttpCall[] = [];
const respond = vi.fn<(call: HttpCall) => Response>();

function dbCalls(table: string) {
  return calls.filter(call => call.url.origin === dbOrigin && call.url.pathname === `/rest/v1/${table}`);
}

function request(path: string, method = "GET", body?: string) {
  return new Request(new URL(path, appOrigin), {
    method,
    ...(body === undefined ? {} : { body, headers: { "Content-Type": "application/json" } }),
  });
}

function jobRequest() {
  return new Request(appOrigin, { method: "POST", headers: { "x-cron-secret": cronSecret } });
}

function rowParams(id: string) {
  return { params: Promise.resolve({ id }) };
}

function dbError(message: string) {
  return Response.json({ code: "42501", message }, { status: 403 });
}

async function expectBadRequest(response: Response) {
  expect(response.status).toBe(400);
  expect(await response.json()).toEqual({ error: expect.any(String) });
}

beforeEach(() => {
  vi.useFakeTimers({ toFake: ["Date"] });
  vi.setSystemTime(new Date(now));
  vi.stubEnv("CRON_SECRET", cronSecret);
  vi.stubEnv("NINEROUTER_BASE_URL", routerOrigin);
  vi.stubEnv("NINEROUTER_API_KEY", "fixture-api-key");
  calls.length = 0;
  respond.mockReset().mockImplementation(() => { throw new Error("Request không có fixture"); });

  const fetchFixture: typeof fetch = async (input, init) => {
    const outgoing = new Request(input, init);
    const call = {
      url: new URL(outgoing.url),
      method: outgoing.method,
      headers: outgoing.headers,
      body: outgoing.body ? await outgoing.json() : null,
    };
    calls.push(call);
    return respond(call);
  };
  vi.stubGlobal("fetch", fetchFixture);
  const supabase = createClient(dbOrigin, "fixture-supabase-key", {
    auth: { persistSession: false, autoRefreshToken: false, detectSessionInUrl: false },
    global: { fetch: fetchFixture },
  });
  vi.spyOn(supabase.auth, "getUser").mockResolvedValue({
    data: { user: { id: userId, aud: "authenticated", app_metadata: {}, user_metadata: {}, created_at: now } },
    error: null,
  });
  vi.mocked(createServerClient).mockResolvedValue(supabase);
  vi.mocked(createAdminClient).mockReturnValue(supabase);
});

afterEach(() => {
  vi.useRealTimers();
  vi.restoreAllMocks();
  vi.unstubAllGlobals();
  vi.unstubAllEnvs();
});

describe("API-09 · Hợp đồng đầu vào", () => {
  it.each([
    { name: "AQI hiện tại", handler: getAir },
    { name: "lịch sử AQI", handler: getHistory },
    { name: "dự báo AQI", handler: getForecast },
    { name: "thời tiết", handler: getWeather },
    { name: "lời gợi ý", handler: getAdvisory },
  ])("từ chối locationId sai ở $name", async ({ handler }) => {
    await expectBadRequest(await handler(request("/?locationId=invalid-id")));
    expect(calls).toHaveLength(0);
  });

  it.each(["", "abc", "-1", "0", "1.5"])("từ chối hours và limit sai (%j)", async value => {
    await expectBadRequest(await getForecast(request(`/?locationId=${locationId}&hours=${value}`)));
    await expectBadRequest(await getNotifications(request(`/?limit=${value}`)));
    expect(calls).toHaveLength(0);
  });

  it.each([
    { params: "", expectedHours: "2026-12-01T18:00:00.000Z", expectedLimit: "50" },
    { params: "&hours=73&limit=101", expectedHours: "2026-12-03T18:00:00.000Z", expectedLimit: "100" },
  ])("giữ mặc định và giới hạn trên cho hours/limit ($params)", async ({ params, expectedHours, expectedLimit }) => {
    respond.mockImplementation(call => call.method === "HEAD"
      ? new Response(null, { headers: { "Content-Range": "*/0" } })
      : Response.json([]));
    const query = `/?locationId=${locationId}${params}`;
    expect((await getForecast(request(query))).status).toBe(200);
    expect((await getNotifications(request(query))).status).toBe(200);
    expect(dbCalls("air_quality_model")[0].url.searchParams.getAll("valid_at"))
      .toEqual([`gt.${now}`, `lte.${expectedHours}`]);
    expect(dbCalls("notifications").find(call => call.method === "GET")?.url.searchParams.get("limit"))
      .toBe(expectedLimit);
  });

  it.each([
    { from: "2026-11-29T17:00:00", to: now },
    { from: "2026-02-30T00:00:00Z", to: now },
    { from: "2026-11-30T17:00:00Z", to: "2026-11-30T16:59:59Z" },
    { from: "2026-11-30T17:00:00Z", to: "2026-11-30T18:00:00.000001Z" },
    { from: "2026-11-30T17:00:00.123457Z", to: "2026-11-30T17:00:00.123456Z" },
  ])("từ chối khoảng lịch sử sai ($from → $to)", async ({ from, to }) => {
    const params = new URLSearchParams({ locationId, from, to });
    await expectBadRequest(await getHistory(request(`/?${params}`)));
    expect(calls).toHaveLength(0);
  });

  it("giữ biên lịch sử mặc định và so sánh giờ có offset tại độ chính xác micro giây", async () => {
    respond.mockImplementation(() => Response.json([]));
    expect((await getHistory(request(`/?locationId=${locationId}`))).status).toBe(200);
    const params = new URLSearchParams({
      locationId, from: "2026-12-01T00:00:00.123456+07:00", to: now,
    });
    expect((await getHistory(request(`/?${params}`))).status).toBe(200);
    expect(dbCalls("air_quality_model").map(call => call.url.searchParams.getAll("valid_at"))).toEqual([
      ["gte.2026-11-29T18:00:00.000000Z", "lte.2026-11-30T18:00:00.000000Z"],
      ["gte.2026-11-30T17:00:00.123456Z", "lte.2026-11-30T18:00:00.000000Z"],
    ]);
  });

  it.each(["", "{", "null", "[]", "4"])("từ chối body không phải JSON object (%j)", async body => {
    await expectBadRequest(await updateProfile(request("/", "PATCH", body)));
    await expectBadRequest(await addThreshold(request("/", "POST", body)));
    await expectBadRequest(await updateThreshold(request("/", "PATCH", body), rowParams("1")));
    expect(calls).toHaveLength(0);
  });

  it.each(["invalid-id", "0", "-1", "1.5", "9223372036854775808"])("từ chối ID bigint sai (%j)", async id => {
    await expectBadRequest(await updateThreshold(request("/", "PATCH", '{"is_active":false}'), rowParams(id)));
    await expectBadRequest(await deleteThreshold(request("/", "DELETE"), rowParams(id)));
    await expectBadRequest(await markRead(request("/", "PATCH"), rowParams(id)));
    expect(calls).toHaveLength(0);
  });

  it("cho phép xóa tên hiển thị bằng chuỗi rỗng sau trim", async () => {
    respond.mockReturnValueOnce(Response.json({ id: userId, display_name: "", created_at: now }));
    const response = await updateProfile(request("/", "PATCH", '{"display_name":"  "}'));
    expect(response.status).toBe(200);
    expect(dbCalls("profiles")[0].body).toEqual({ display_name: "" });
  });

  it.each([
    { metric: "aqi", threshold_value: 100.5 },
    { metric: "aqi", threshold_value: -1 },
    { metric: "aqi", threshold_value: 0 },
    { metric: "pm25", threshold_value: 25.11 },
    { metric: "pm25", threshold_value: 0.01 },
    { metric: "pm25", threshold_value: "25.1" },
    { metric: "other", threshold_value: 100 },
    { location_id: "invalid-id", metric: "aqi", threshold_value: 100 },
  ])("từ chối payload tạo ngưỡng sai (%j)", async payload => {
    await expectBadRequest(await addThreshold(request("/", "POST", JSON.stringify({ location_id: locationId, ...payload }))));
    expect(calls).toHaveLength(0);
  });

  it.each([
    { metric: "aqi", threshold_value: 100 },
    { metric: "pm25", threshold_value: 25.1 },
  ])("tạo ngưỡng hợp lệ ($metric)", async payload => {
    respond.mockReturnValueOnce(Response.json([{ id: locationId }]));
    respond.mockReturnValueOnce(Response.json({ id: 1, ...payload }));
    const response = await addThreshold(request("/", "POST", JSON.stringify({ location_id: locationId, ...payload })));
    expect(response.status).toBe(201);
    expect(dbCalls("alert_thresholds")[0].body).toEqual({ user_id: userId, location_id: locationId, ...payload });
  });

  it("kiểm giá trị PATCH theo metric đã lưu và scope cả đọc lẫn ghi", async () => {
    const payload = '{"threshold_value":25.1,"is_active":false}';
    respond.mockImplementationOnce(() => Response.json([{ metric: "aqi" }]));
    await expectBadRequest(await updateThreshold(request("/", "PATCH", payload), rowParams("1")));
    expect(dbCalls("alert_thresholds").map(call => call.method)).toEqual(["GET"]);

    respond.mockImplementationOnce(() => Response.json([{ metric: "pm25" }]));
    respond.mockImplementationOnce(() => Response.json([{ id: 1, metric: "pm25", threshold_value: 25.1, is_active: false }]));
    expect((await updateThreshold(request("/", "PATCH", payload), rowParams("1"))).status).toBe(200);
    const queries = dbCalls("alert_thresholds");
    for (const query of queries) {
      expect(query.url.searchParams.get("id")).toBe("eq.1");
      expect(query.url.searchParams.get("user_id")).toBe(`eq.${userId}`);
    }
    expect(queries[2].url.searchParams.get("metric")).toBe("eq.pm25");
    expect(queries[2].body).toEqual({ threshold_value: 25.1, is_active: false });
  });

  it("chặn giá trị sai trong PATCH kể cả khi có một trường hợp lệ", async () => {
    await expectBadRequest(await updateThreshold(request("/", "PATCH", '{"threshold_value":0,"is_active":false}'), rowParams("1")));
    await expectBadRequest(await updateThreshold(request("/", "PATCH", '{"threshold_value":25,"is_active":"false"}'), rowParams("1")));
    expect(calls).toHaveLength(0);
  });

  it("lưu giá trị nguyên và thao tác bật/tắt bằng một lượt ghi cho mỗi thao tác", async () => {
    respond.mockImplementation(() => Response.json([{ id: 1, metric: "aqi", threshold_value: 100, is_active: false }]));
    expect((await updateThreshold(request("/", "PATCH", '{"threshold_value":100}'), rowParams("1"))).status).toBe(200);
    expect((await updateThreshold(request("/", "PATCH", '{"is_active":false}'), rowParams("1"))).status).toBe(200);
    const queries = dbCalls("alert_thresholds");
    expect(queries.map(call => call.method)).toEqual(["PATCH", "PATCH"]);
    expect(queries.map(call => call.body)).toEqual([{ threshold_value: 100 }, { is_active: false }]);
  });
});

const site = { id: locationId, latitude: 10.78, longitude: 106.7 };
const reading = { location_id: locationId, valid_at: now, pm2_5: 25, us_aqi: 100 };
const hourly = { hourly: { time: ["2026-11-30T18:00"], pm2_5: [25], us_aqi: [100] } };
const airReading = {
  hourly_units: { pm2_5: "μg/m³" },
  hourly: { ...hourly.hourly, european_aqi: [50] },
};
const camsMetadata = {
  last_run_initialisation_time: Date.parse("2026-11-30T12:00:00Z") / 1_000,
  last_run_availability_time: Date.parse("2026-11-30T17:00:00Z") / 1_000,
  data_end_time: Date.parse("2026-12-01T18:00:00Z") / 1_000,
};
const metadataPath = "/data/cams_global/static/meta.json";

describe("JOB-08 · Đồng bộ, log và số kết quả", () => {
  it.each([
    { name: "thiếu kết quả", payload: [] },
    { name: "thừa kết quả", payload: [hourly, hourly] },
    { name: "thiếu hourly.time", payload: { hourly: { pm2_5: [25] } } },
    { name: "hourly.time không phải mảng", payload: { hourly: { time: "2026-11-30T18:00" } } },
  ])("weather và AQI từ chối batch $name", async ({ payload }) => {
    respond.mockImplementation(call => {
      if (call.url.pathname === "/rest/v1/locations") return Response.json([site]);
      if (call.url.pathname.startsWith("/v1/")) return Response.json(payload);
      if (call.url.pathname === "/rest/v1/data_sync_log") return new Response(null, { status: 201 });
      throw new Error("Request không có fixture");
    });
    expect((await syncAir(jobRequest())).status).toBe(500);
    expect((await syncWeather(jobRequest())).status).toBe(500);
    expect(dbCalls("air_quality_model")).toHaveLength(0);
    expect(dbCalls("weather_data")).toHaveLength(0);
    expect(dbCalls("data_sync_log").map(call => call.body)).toEqual([
      expect.objectContaining({ source: "open-meteo-air-quality", status: "failed", records_synced: 0 }),
      expect.objectContaining({ source: "open-meteo-weather", status: "failed", records_synced: 0 }),
    ]);
  });

  it("không upsert dữ liệu khi batch sau lỗi dù batch đầu đã đủ 50 kết quả", async () => {
    const sites = Array.from({ length: 51 }, (_, index) => ({ ...site, id: String(index + 1) }));
    respond.mockImplementation(({ url }) => {
      if (url.pathname === "/rest/v1/locations") return Response.json(sites);
      if (url.pathname === metadataPath) return Response.json(camsMetadata);
      if (url.pathname === "/v1/air-quality") {
        const size = url.searchParams.get("latitude")?.split(",").length;
        return Response.json(size === 50 ? Array(50).fill(airReading) : []);
      }
      if (url.pathname === "/rest/v1/data_sync_log") return new Response(null, { status: 201 });
      throw new Error("Request không có fixture");
    });
    expect((await syncAir(jobRequest())).status).toBe(500);
    const batches = calls.filter(call => call.url.pathname === "/v1/air-quality");
    expect(batches.map(call => call.url.searchParams.get("latitude")?.split(",").length)).toEqual([50, 1]);
    expect(dbCalls("air_quality_model")).toHaveLength(0);
    expect(dbCalls("data_sync_log")[0].body).toMatchObject({ status: "failed", records_synced: 0 });
  });

  it.each(["summary", "action"])("từ chối advisory có %s chỉ chứa khoảng trắng", async field => {
    const text = { summary: "Không khí trung bình.", action: "Theo dõi lại sau.", [field]: " \t " };
    respond.mockImplementation(call => {
      if (call.url.pathname === "/rest/v1/air_quality_model") return Response.json([reading]);
      if (call.url.pathname === "/rest/v1/weather_data") return Response.json([]);
      if (call.url.origin === routerOrigin) return Response.json({ choices: [{ message: { content: JSON.stringify(text) } }] });
      if (call.url.pathname === "/rest/v1/data_sync_log") return new Response(null, { status: 201 });
      throw new Error("Request không có fixture");
    });
    expect((await syncAdvisories(jobRequest())).status).toBe(500);
    expect(dbCalls("advisories")).toHaveLength(0);
    expect(dbCalls("data_sync_log")[0].body).toMatchObject({ status: "failed", records_synced: 0 });
  });

  it("giữ thành công khi đã ghi dữ liệu nhưng không ghi được sync log", async () => {
    const log = vi.spyOn(console, "error").mockImplementation(() => {});
    respond.mockImplementation(({ url }) => {
      if (url.pathname === "/rest/v1/locations") return Response.json([site]);
      if (url.pathname === metadataPath) return Response.json(camsMetadata);
      if (url.pathname === "/v1/air-quality") return Response.json(airReading);
      if (url.pathname === "/rest/v1/air_quality_model") return new Response(null, { status: 201 });
      if (url.pathname === "/rest/v1/forecasts") return new Response(null, { status: 201 });
      if (url.pathname === "/rest/v1/data_sync_log") return dbError("QA log rejected");
      throw new Error("Request không có fixture");
    });
    const response = await syncAir(jobRequest());
    expect(response.status).toBe(200);
    expect(await response.json()).toEqual({ ok: true, records_synced: 1 });
    expect(calls.filter(call => call.url.pathname === metadataPath)).toHaveLength(2);
    expect(dbCalls("air_quality_model")).toHaveLength(1);
    expect(dbCalls("forecasts")[0].body).toMatchObject([{
      generated_at: "2026-11-30T12:00:00.000Z", target_time: "2026-11-30T18:00:00Z",
    }]);
    expect(dbCalls("air_quality_model")[0].body).toEqual([{
      ...reading, valid_at: "2026-11-30T18:00:00Z", european_aqi: 50, source: "open-meteo",
    }]);
    expect(dbCalls("data_sync_log")[0].body).toMatchObject({ status: "success", records_synced: 1 });
    expect(log).toHaveBeenCalledWith(expect.stringContaining("data_sync_log"), {
      source: "open-meteo-air-quality", code: "42501",
    });
  });

  it("giữ lỗi xử lý ban đầu khi ghi log của nhánh đọc danh mục cũng thất bại", async () => {
    const log = vi.spyOn(console, "error").mockImplementation(() => {});
    respond.mockImplementationOnce(() => dbError("QA location query rejected"));
    respond.mockImplementationOnce(() => dbError("QA log rejected"));
    const response = await syncWeather(jobRequest());
    expect(response.status).toBe(500);
    expect(await response.json()).toEqual({ error: "Không lấy được danh sách locations" });
    expect(dbCalls("data_sync_log")[0].body).toMatchObject({ status: "failed", records_synced: 0 });
    expect(log).toHaveBeenCalledOnce();
  });

  it("đếm số hàng ghi thực tế, kể cả lô ghi một phần và chạy lại cùng ngày Việt Nam", async () => {
    const insertedRows = [[{ id: 101 }], []];
    respond.mockImplementation(call => {
      switch (call.url.pathname) {
        case "/rest/v1/alert_thresholds":
          return Response.json([
            { id: 1, user_id: userId, location_id: locationId, metric: "pm25", threshold_value: 25 },
            { id: 2, user_id: userId, location_id: locationId, metric: "aqi", threshold_value: 100 },
          ]);
        case "/rest/v1/air_quality_model":
          return Response.json([reading]);
        case "/rest/v1/notifications": {
          if (call.method === "GET") return Response.json([]);
          if (call.method !== "POST") throw new Error("Phương thức không có fixture");
          return Response.json(insertedRows.shift(), { status: 201 });
        }
        case "/rest/v1/data_sync_log":
          return new Response(null, { status: 201 });
        default:
          throw new Error("Request không có fixture");
      }
    });
    for (const count of [1, 0]) {
      const result = await evaluateAlerts(jobRequest());
      expect(result.status).toBe(200);
      expect(await result.json()).toEqual({ ok: true, records_synced: count });
    }
    const upserts = dbCalls("notifications").filter(call => call.method === "POST");
    expect(upserts).toHaveLength(2);
    for (const upsert of upserts) {
      expect(upsert.url.searchParams.get("on_conflict")).toBe("dedup_key");
      expect(upsert.headers.get("prefer")).toContain("resolution=ignore-duplicates");
      expect(upsert.headers.get("prefer")).toContain("return=representation");
      expect(upsert.url.searchParams.get("select")).toBe("id");
      expect(upsert.body).toEqual([
        expect.objectContaining({ dedup_key: "1:2026-12-01" }),
        expect.objectContaining({ dedup_key: "2:2026-12-01" }),
      ]);
    }
    expect(dbCalls("data_sync_log").map(call => call.body)).toEqual([
      expect.objectContaining({ status: "success", records_synced: 1 }),
      expect.objectContaining({ status: "success", records_synced: 0 }),
    ]);
  });
});
