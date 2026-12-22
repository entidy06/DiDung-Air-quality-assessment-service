export const APP_URL = "http://localhost:4331";
export const SUPABASE_URL = "http://127.0.0.1:4332";
export const SUPABASE_KEY = "fixture-publishable";
export const ADMIN_KEY = "fixture-admin";
export const CRON_SECRET = "fixture-cron";
export const PASSWORD = "fixture-password";
export const T0 = "2026-12-03T03:00:00.000Z";

export const users = {
  A: { id: "00000000-0000-4000-8000-000000000001", email: "alice@example.test", role: "user" },
  B: { id: "00000000-0000-4000-8000-000000000002", email: "bob@example.test", role: "user" },
  C: { id: "00000000-0000-4000-8000-000000000003", email: "charlie@example.test", role: "user" },
  ADM: { id: "00000000-0000-4000-8000-000000000004", email: "admin@example.test", role: "admin" },
  NEW: { id: "00000000-0000-4000-8000-000000000005", email: "new@example.test", role: "user" },
};

export const locations = [
  { id: "10000000-0000-4000-8000-000000000001", name: "Bến Nghé", slug: "ben-nghe", latitude: 10.78, longitude: 106.7, is_active: true },
  { id: "10000000-0000-4000-8000-000000000002", name: "Thủ Đức", slug: "thu-duc", latitude: 10.85, longitude: 106.76, is_active: true },
  { id: "10000000-0000-4000-8000-000000000003", name: "Khu chưa có dữ liệu", slug: "missing", latitude: 10.79, longitude: 106.71, is_active: true },
  { id: "10000000-0000-4000-8000-000000000004", name: "Khu đã tắt", slug: "inactive", latitude: 10.8, longitude: 106.72, is_active: false },
];
export const [L1, L2, L3, L4] = locations.map(location => location.id);

export function reading(location_id = L1, us_aqi: number | null = 62, hoursAgo = 1, pm2_5: number | null = 18.4, now = T0) {
  return {
    location_id,
    us_aqi,
    pm2_5,
    valid_at: new Date(Date.parse(now) - hoursAgo * 3_600_000).toISOString(),
    fetched_at: new Date(Date.parse(now) - 15 * 60_000).toISOString(),
    source: "open-meteo",
  };
}

export type Row = Record<string, string | number | boolean | null>;

function initialTables(now: string) {
  return {
    locations: structuredClone(locations),
    air_quality_model: [reading(L1, 49, 2, 13.2, now), reading(L1, 62, 1, 18.4, now), reading(L2, 122, 1, 31, now), reading(L1, 95, -1, 25, now)],
    weather_data: [],
    forecasts: [],
    advisories: [],
    profiles: Object.values(users).map(user => ({ id: user.id, created_at: now,
      display_name: user === users.C ? null : user === users.B ? "Bình Nguyễn Văn Hoàng Minh Khánh" : user.email })),
    user_locations: [],
    alert_thresholds: [],
    notifications: [],
    data_sync_log: [],
  } satisfies Record<string, Row[]>;
}

type Table = keyof ReturnType<typeof initialTables>;
type Persona = (typeof users)[keyof typeof users];

function authUser(user: Persona) {
  const google = user === users.B;
  return { id: user.id, email: user.email, aud: "authenticated", role: "authenticated",
    app_metadata: { app_role: user.role, provider: google ? "google" : "email" },
    user_metadata: google ? { full_name: "Bob", picture: "https://lh3.googleusercontent.com/avatar" } : {}, created_at: T0 };
}

function token(user: Persona) {
  const encode = (part: object) => Buffer.from(JSON.stringify(part)).toString("base64url");
  return [
    encode({ alg: "HS256", typ: "JWT" }),
    encode({ sub: user.id, exp: 4_102_444_800, role: "authenticated" }),
    "fixture",
  ].join(".");
}

function session(user: Persona) {
  return {
    access_token: token(user), refresh_token: "fixture-refresh-" + user.id,
    expires_in: 3_600, token_type: "bearer", user: authUser(user),
  };
}

function authError(status: number, code: string, msg: string) {
  return Response.json({ code, msg }, { status, headers: { "X-Supabase-Api-Version": "2024-01-01" } });
}

// PostgreSQL compares instants. Keep all six digits when the API sends microseconds.
function comparable(key: string, value: string) {
  if (!["valid_at", "target_time", "generated_at", "created_at"].includes(key)) return value;
  return value.replace(/(?:\.(\d{1,6}))?Z$/, (_, fraction = "") => "." + fraction.padEnd(6, "0") + "Z");
}

function matches(row: Row, key: string, query: string) {
  if (key === "or") {
    const cursor = /^\(created_at\.lt\.([^,]+),and\(created_at\.eq\.\1,id\.lt\.(\d+)\)\)$/.exec(query);
    if (!cursor) throw new Error("Unsupported fixture filter: " + query);
    const time = comparable("created_at", String(row.created_at));
    return time < cursor[1] || (time === cursor[1] && Number(row.id) < Number(cursor[2]));
  }
  const [op, ...parts] = query.split(".");
  const value = comparable(key, parts.join("."));
  const actual = comparable(key, String(row[key]));
  switch (op) {
    case "eq": return actual === value;
    case "is": return value === "null" && row[key] === null;
    case "in": return value.slice(1, -1).split(",").includes(actual);
    case "gt": return actual > value;
    case "gte": return actual >= value;
    case "lte": return actual <= value;
    default: throw new Error("Unsupported fixture filter: " + query);
  }
}

function savedLocationConstraint(tables: Record<Table, Row[]>, row: Row, previous?: Row) {
  if (!tables.locations.some(location => location.id === row.location_id)) {
    return Response.json({ code: "23503", message: "Unknown location" }, { status: 409 });
  }
  if (tables.user_locations.some(saved => saved !== previous && saved.user_id === row.user_id
    && saved.location_id === row.location_id)) {
    return Response.json({ code: "23505", message: "Duplicate saved location" }, { status: 409 });
  }
}

function projectRow(row: Row, select: string, tables: Record<Table, Row[]>) {
  const locationEmbed = ",location:locations(name,is_active)";
  const fields = select.replace(locationEmbed, "").split(",");
  const projection: Record<string, unknown> = Object.fromEntries(fields.flatMap(field => {
    const [column, cast] = field.split("::");
    if (!(column in row)) return [];
    const value = row[column];
    return [[column, cast === "text" && value !== null ? String(value) : value]];
  }));
  if (select.includes(locationEmbed)) {
    const location = tables.locations.find(item => item.id === row.location_id);
    projection.location = location ? { name: location.name, is_active: location.is_active } : null;
  }
  return projection;
}

// Models the small HTTP surface used by these tests. Ownership must be enforced by
// the application's queries here. Supabase Cloud tests verify the RLS layer separately.
export function createSupabaseFixture(now = T0) {
  const tables: Record<Table, Row[]> = initialTables(now);
  const requests: { method: string; pathname: string; search: string }[] = [];
  const failures = new Map<string, number>();
  let nextId = 1;

  async function fetchFixture(input: RequestInfo | URL, init?: RequestInit): Promise<Response> {
    const request = new Request(input, init);
    const url = new URL(request.url);
    const { pathname, search, searchParams } = url;
    const { method, headers } = request;
    requests.push({ method, pathname, search });
    if (url.origin !== SUPABASE_URL) throw new Error("Unexpected fixture origin: " + url.origin);
    if (method === "OPTIONS" || pathname === "/health") return new Response(null, { status: 204 });

    if (pathname === "/auth/v1/token" && method === "POST") {
      if (searchParams.get("grant_type") === "refresh_token") {
        return authError(400, "refresh_token_not_found", "Session expired");
      }
      const body = await request.json();
      if (searchParams.get("grant_type") === "pkce") {
        if (body.auth_code === "fixture-oauth-code" && body.code_verifier) return Response.json(session(users.A));
        return authError(400, "flow_state_expired", "Code expired");
      }
      const user = Object.values(users).find(item => item.email === body.email && item !== users.NEW);
      return user && body.password === PASSWORD ? Response.json(session(user)) : authError(400, "invalid_credentials", "Thông tin đăng nhập không hợp lệ");
    }
    if (pathname === "/auth/v1/logout" && method === "POST") return new Response(null, { status: 204 });
    if (pathname === "/auth/v1/signup" && method === "POST") {
      const body = await request.json();
      if (body.email !== users.NEW.email) return authError(422, "user_already_exists", "Không thể đăng ký");
      return Response.json(authUser(users.NEW));
    }
    if (pathname === "/auth/v1/authorize" && method === "GET") {
      const callback = new URL(searchParams.get("redirect_to") ?? APP_URL);
      if (callback.origin !== APP_URL) return new Response(null, { status: 400 });
      callback.searchParams.set("code", "fixture-oauth-code");
      return Response.redirect(callback);
    }
    if (pathname === "/auth/v1/user" && method === "GET") {
      if (failures.has("GET /auth/v1/user")) {
        return authError(401, "session_not_found", "Session expired");
      }
      const user = Object.values(users).find(item => headers.get("authorization") === "Bearer " + token(item));
      return user ? Response.json(authUser(user)) : authError(401, "bad_jwt", "Invalid session");
    }

    const table = pathname.replace(/^\/rest\/v1\//, "") as Table;
    if (!Object.hasOwn(tables, table)) return Response.json({ message: "Unknown fixture route" }, { status: 404 });
    const failure = failures.get(method + " " + table);
    if (failure) return Response.json({ message: "Fixture database error" }, { status: failure });
    const prefer = headers.get("prefer") ?? "";
    const filters = [...searchParams].filter(([key]) => !["select", "order", "limit", "on_conflict", "columns"].includes(key));
    const rows = tables[table];
    let result = rows.filter(row => filters.every(([key, value]) => matches(row, key, value)));

    if (method === "POST") {
      const body = await request.json();
      const conflictKey = searchParams.get("on_conflict")?.split(",");
      result = [];
      for (const values of Array.isArray(body) ? body : [body]) {
        if (table === "user_locations") {
          const failure = savedLocationConstraint(tables, values);
          if (failure) return failure;
        }
        const existing = conflictKey && rows.find(row => conflictKey.every(key => row[key] === values[key]));
        if (existing && prefer.includes("resolution=ignore-duplicates")) continue;
        if (existing) {
          Object.assign(existing, values);
          result.push(existing);
        } else {
          const inserted = { id: String(nextId++), created_at: now, fetched_at: now, is_read: false, is_active: true, ...values };
          rows.push(inserted);
          result.push(inserted);
        }
      }
    }
    if (method === "PATCH") {
      const values = await request.json();
      if (table === "user_locations") {
        for (const row of result) {
          const failure = savedLocationConstraint(tables, { ...row, ...values }, row);
          if (failure) return failure;
        }
      }
      result.forEach(row => Object.assign(row, values));
    }
    if (method === "DELETE") {
      tables[table] = rows.filter(row => !result.includes(row));
    }
    if (["POST", "PATCH", "DELETE"].includes(method) && !prefer.includes("return=representation")) {
      return new Response(null, { status: method === "POST" ? 201 : 204 });
    }

    const order = searchParams.get("order");
    if (order) {
      for (const field of order.split(",").reverse()) {
        const [key, direction] = field.split(".");
        result.sort((a, b) => String(a[key]).localeCompare(String(b[key]), "en", { numeric: key === "id" }) * (direction === "desc" ? -1 : 1));
      }
    }
    const count = result.length;
    if (searchParams.has("limit")) result = result.slice(0, Number(searchParams.get("limit")));
    const select = searchParams.get("select");
    const representation = select && select !== "*" ? result.map(row => projectRow(row, select, tables)) : result;
    if (method === "HEAD") {
      const range = count ? `0-${count - 1}/${count}` : "*/0";
      return new Response(null, { headers: { "Content-Range": range } });
    }
    if (headers.get("accept")?.includes("application/vnd.pgrst.object+json")) {
      if (representation.length !== 1) {
        return Response.json({ code: "PGRST116", details: `The result contains ${representation.length} rows`, message: "Expected one row" }, { status: 406 });
      }
      return Response.json(representation[0]);
    }
    return Response.json(representation);
  }

  return { tables, fetch: fetchFixture, failures, requests };
}
