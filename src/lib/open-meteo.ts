// Client cho Open-Meteo — nguồn PM2.5/AQI + thời tiết duy nhất của MVP (xem docs/specs/2026-10-22-backend-schema.md).
// Free tier, không cần API key. Hỗ trợ nhiều tọa độ/lần gọi (comma-separated) — dùng để giảm số request
// khi đồng bộ hàng loạt location, thay vì gọi riêng từng location.

export type LocationCoord = {
  id: string;
  latitude: number;
  longitude: number;
};

type WeatherHourly = {
  time: string[];
  precipitation: (number | null)[];
  precipitation_probability: (number | null)[];
  relative_humidity_2m: (number | null)[];
  wind_speed_10m: (number | null)[];
  wind_direction_10m: (number | null)[];
  uv_index: (number | null)[];
  sunshine_duration: (number | null)[];
};

type AirQualityHourly = {
  time: string[];
  pm2_5: (number | null)[];
  european_aqi: (number | null)[];
  us_aqi: (number | null)[];
};

export type WeatherResult = { locationId: string; hourly: WeatherHourly };
export type AirQualityResult = {
  locationId: string;
  hourly: AirQualityHourly;
  hourlyUnits: Record<string, string>;
};

// CAMS global meta.json (verified qua curl — ./docs chính thức chỉ nói "available via the
// model updates docs" không có URL cụ thể): https://air-quality-api.open-meteo.com/data/cams_global/static/meta.json
export type CamsGlobalMeta = {
  last_run_initialisation_time: number;
  last_run_availability_time: number;
  data_end_time: number;
};

const WEATHER_URL = "https://api.open-meteo.com/v1/forecast";
const AIR_QUALITY_URL = "https://air-quality-api.open-meteo.com/v1/air-quality";
const CAMS_GLOBAL_META_URL = "https://air-quality-api.open-meteo.com/data/cams_global/static/meta.json";

// An toàn cho độ dài URL khi gọi nhiều tọa độ cùng lúc (đã verify: response trả về
// dạng object khi 1 tọa độ, dạng array khi >=2 tọa độ — xử lý cả 2 trường hợp dưới đây).
export const BATCH_SIZE = 50;

// D-07/D-09: bounded retry/backoff cho lỗi tạm thời (429/5xx/timeout) — tối đa 2 lần thử lại,
// backoff lũy tiến 500-1500ms, timeout 10s mỗi lần gọi.
const MAX_RETRIES = 2;
const RETRY_BASE_MS = 500;
const RETRY_MAX_MS = 1500;
const REQUEST_TIMEOUT_MS = 10_000;

function sleep(ms: number) {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

async function fetchWithRetry(url: string): Promise<Response> {
  for (let attempt = 0; ; attempt++) {
    const controller = new AbortController();
    const timeout = setTimeout(() => controller.abort(), REQUEST_TIMEOUT_MS);
    try {
      const res = await fetch(url, { signal: controller.signal });
      if ((res.status === 429 || res.status >= 500) && attempt < MAX_RETRIES) {
        await sleep(Math.min(RETRY_BASE_MS * 2 ** attempt, RETRY_MAX_MS));
        continue;
      }
      return res;
    } catch (err) {
      if (attempt < MAX_RETRIES) {
        await sleep(Math.min(RETRY_BASE_MS * 2 ** attempt, RETRY_MAX_MS));
        continue;
      }
      throw err;
    } finally {
      clearTimeout(timeout);
    }
  }
}

function chunk<T>(items: T[], size: number): T[][] {
  const out: T[][] = [];
  for (let i = 0; i < items.length; i += size) out.push(items.slice(i, i + size));
  return out;
}

async function fetchBatched<T extends { time: string[] }>(
  baseUrl: string,
  hourlyParams: string,
  locations: LocationCoord[],
  forecastDays: number,
  extraParams = "",
): Promise<{ locationId: string; hourly: T; hourlyUnits: Record<string, string> }[]> {
  const out: { locationId: string; hourly: T; hourlyUnits: Record<string, string> }[] = [];

  for (const batch of chunk(locations, BATCH_SIZE)) {
    const lat = batch.map((l) => l.latitude).join(",");
    const lon = batch.map((l) => l.longitude).join(",");
    const url = `${baseUrl}?latitude=${lat}&longitude=${lon}&hourly=${hourlyParams}&forecast_days=${forecastDays}${extraParams}`;

    const res = await fetchWithRetry(url);
    if (!res.ok) {
      throw new Error(`Open-Meteo lỗi ${res.status}: ${await res.text()}`);
    }
    const data = (await res.json()) as Record<string, unknown> | Record<string, unknown>[];
    const items = Array.isArray(data) ? data : [data];

    items.forEach((item, idx) => {
      out.push({
        locationId: batch[idx].id,
        hourly: (item as { hourly: T }).hourly,
        hourlyUnits: (item as { hourly_units?: Record<string, string> }).hourly_units ?? {},
      });
    });
  }

  return out;
}

export function fetchWeatherForLocations(
  locations: LocationCoord[],
  forecastDays = 2,
): Promise<WeatherResult[]> {
  return fetchBatched<WeatherHourly>(
    WEATHER_URL,
    "precipitation,precipitation_probability,relative_humidity_2m,wind_speed_10m,wind_direction_10m,uv_index,sunshine_duration",
    locations,
    forecastDays,
  );
}

export function fetchAirQualityForLocations(
  locations: LocationCoord[],
  forecastDays = 2,
): Promise<AirQualityResult[]> {
  // D-07: pin domain = cams_global (45km grid toàn cầu) cho cả mọi lô, tránh Open-Meteo
  // tự chọn domain khác nhau giữa các lô trong cùng 1 lượt đồng bộ.
  return fetchBatched<AirQualityHourly>(
    AIR_QUALITY_URL,
    "pm2_5,european_aqi,us_aqi",
    locations,
    forecastDays,
    "&domains=cams_global",
  );
}

// D-07: đọc metadata lần chạy model CAMS global trước/sau lượt đồng bộ, để xác minh cả lượt
// sync dùng cùng 1 lần chạy model (last_run_initialisation_time không đổi giữa 2 lô).
export async function fetchCamsGlobalMeta(): Promise<CamsGlobalMeta | null> {
  try {
    const res = await fetchWithRetry(CAMS_GLOBAL_META_URL);
    if (!res.ok) return null;
    const data = (await res.json()) as Partial<CamsGlobalMeta>;
    if (
      typeof data.last_run_initialisation_time !== "number" ||
      typeof data.last_run_availability_time !== "number" ||
      typeof data.data_end_time !== "number"
    ) {
      return null;
    }
    return {
      last_run_initialisation_time: data.last_run_initialisation_time,
      last_run_availability_time: data.last_run_availability_time,
      data_end_time: data.data_end_time,
    };
  } catch {
    return null;
  }
}

// Open-Meteo trả "time" dạng "2026-10-22T00:00" không có timezone khi không truyền
// tham số `timezone` — mặc định là GMT (đã verify thực nghiệm), tương đương UTC.
export function toUtcIso(openMeteoTime: string): string {
  return `${openMeteoTime}:00Z`;
}
