// Client cho Open-Meteo — nguồn PM2.5/AQI + thời tiết duy nhất của MVP (xem docs/specs/2026-10-22-backend-schema.md).
// Free tier, không cần API key. Hỗ trợ nhiều tọa độ/lần gọi (comma-separated) — dùng để giảm số request
// khi đồng bộ hàng loạt location, thay vì gọi riêng từng location.

import { setTimeout as wait } from "node:timers/promises";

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
  hourlyUnits?: Record<string, unknown>;
};

const WEATHER_URL = "https://api.open-meteo.com/v1/forecast";
const AIR_QUALITY_URL = "https://air-quality-api.open-meteo.com/v1/air-quality";
const CAMS_METADATA_URL = "https://air-quality-api.open-meteo.com/data/cams_global/static/meta.json";
export const CAMS_FORECAST_MODEL = "open-meteo-cams-global";

// An toàn cho độ dài URL khi gọi nhiều tọa độ cùng lúc (đã verify: response trả về
// dạng object khi 1 tọa độ, dạng array khi >=2 tọa độ — xử lý cả 2 trường hợp dưới đây).
const BATCH_SIZE = 50;
const REQUEST_TIMEOUT_MS = 10_000;
const BATCH_DEADLINE_MS = 45_000;
const RETRY_DELAYS_MS = [500, 1_000];
const MAX_RETRY_DELAY_MS = 1_500;

function chunk<T>(items: T[], size: number): T[][] {
  const out: T[][] = [];
  for (let i = 0; i < items.length; i += size) out.push(items.slice(i, i + size));
  return out;
}

function retryAfterMs(value: string | null): number {
  if (value === null) return 0;
  if (/^\d+$/.test(value)) return Number(value) * 1_000;
  const time = Date.parse(value);
  return Number.isFinite(time) ? Math.max(0, time - Date.now()) : 0;
}

async function fetchJson(
  url: string,
  deadline: AbortSignal,
  cache?: RequestCache,
  retryDelays: readonly number[] = RETRY_DELAYS_MS,
): Promise<unknown> {
  for (const backoff of [...retryDelays, null]) {
    deadline.throwIfAborted();
    const timeout = AbortSignal.timeout(REQUEST_TIMEOUT_MS);
    const signal = AbortSignal.any([deadline, timeout]);
    let delay: number;

    try {
      const response = await fetch(url, { signal, cache });
      if (response.ok) return await response.json();

      const temporary = response.status === 429 || response.status >= 500;
      delay = Math.max(backoff ?? 0, retryAfterMs(response.headers.get("retry-after")));
      if (!temporary || backoff === null || delay > MAX_RETRY_DELAY_MS) {
        throw new Error(`Open-Meteo lỗi ${response.status}: ${await response.text()}`);
      }
      await response.body?.cancel();
    } catch (error) {
      if (backoff === null || deadline.aborted || !(error instanceof Error) || error.name !== "TimeoutError") {
        throw error;
      }
      delay = backoff;
    }

    await wait(delay, undefined, { signal: deadline });
  }

  throw new Error("Đã hết lượt thử Open-Meteo");
}

async function fetchBatched<T extends { time: string[] }>(
  baseUrl: string,
  hourlyParams: string,
  locations: LocationCoord[],
  forecastDays: number,
  { deadline = AbortSignal.timeout(BATCH_DEADLINE_MS), domain, yesterday }: { deadline?: AbortSignal; domain?: string; yesterday?: boolean } = {},
): Promise<{ locationId: string; hourly: T; hourlyUnits?: Record<string, unknown> }[]> {
  const out: { locationId: string; hourly: T; hourlyUnits?: Record<string, unknown> }[] = [];

  for (const batch of chunk(locations, BATCH_SIZE)) {
    const lat = batch.map((l) => l.latitude).join(",");
    const lon = batch.map((l) => l.longitude).join(",");
    const url = `${baseUrl}?latitude=${lat}&longitude=${lon}&hourly=${hourlyParams}&forecast_days=${forecastDays}` +
      (domain ? `&domains=${domain}` : "") + (yesterday ? "&past_days=1" : "");

    const data = await fetchJson(url, deadline);
    const items = (Array.isArray(data) ? data : [data]) as ({
      hourly?: T;
      hourly_units?: Record<string, unknown>;
    } | null)[];
    if (items.length !== batch.length) {
      throw new Error("Open-Meteo trả sai số lượng khu vực trong lô");
    }

    items.forEach((item, idx) => {
      if (!Array.isArray(item?.hourly?.time) || !item.hourly.time.every((time: unknown) => typeof time === "string")) {
        throw new Error(`Open-Meteo thiếu mảng hourly.time cho khu vực ${batch[idx].id}`);
      }
      out.push({
        locationId: batch[idx].id,
        hourly: item.hourly,
        hourlyUnits: item.hourly_units,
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
  deadline?: AbortSignal,
  yesterday = false,
): Promise<AirQualityResult[]> {
  return fetchBatched<AirQualityHourly>(
    AIR_QUALITY_URL,
    "pm2_5,european_aqi,us_aqi",
    locations,
    forecastDays,
    { deadline, domain: "cams_global", yesterday },
  );
}

type ModelRun = { initialised: number; available: number; dataEnd: number };

function isEpochSeconds(value: unknown): value is number {
  return typeof value === "number" && Number.isSafeInteger(value) && value > 0;
}

async function fetchModelRun(deadline: AbortSignal): Promise<ModelRun | null> {
  try {
    const payload = await fetchJson(CAMS_METADATA_URL, deadline, "no-store", [500]) as Record<string, unknown> | null;
    const initialised = payload?.last_run_initialisation_time;
    const available = payload?.last_run_availability_time;
    const dataEnd = payload?.data_end_time;
    if (isEpochSeconds(initialised) && isEpochSeconds(available) && isEpochSeconds(dataEnd) &&
        initialised <= available && available <= dataEnd) {
      return { initialised, available, dataEnd };
    }
  } catch {
    // Dữ liệu AQ vẫn dùng được nếu không xác minh được thời điểm phát hành.
  }
  return null;
}

type AirQualitySnapshot =
  | { results: AirQualityResult[]; run: ModelRun; metadataError: null }
  | { results: AirQualityResult[]; run: null; metadataError: "metadata_unavailable" | "metadata_run_mismatch" | null };

export async function fetchAirQualitySnapshot(locations: LocationCoord[]): Promise<AirQualitySnapshot> {
  if (locations.length === 0) return { results: [], run: null, metadataError: null };

  const deadline = AbortSignal.timeout(BATCH_DEADLINE_MS);
  const fetchCycle = async (): Promise<AirQualitySnapshot> => {
    const before = await fetchModelRun(deadline);
    const started = Date.now();
    // Open-Meteo starts at midnight UTC; the latest CAMS run may still be yesterday's.
    const midnight = Math.floor(started / 86_400_000) * 86_400;
    const yesterday = !!before && before.initialised + 3600 < midnight;
    const results = await fetchAirQualityForLocations(locations, 2, deadline, yesterday);
    const after = await fetchModelRun(deadline);
    if (!before || !after) return { results, run: null, metadataError: "metadata_unavailable" };
    if (before.initialised !== after.initialised || before.available !== after.available ||
        before.dataEnd !== after.dataEnd || started < (before.available + 60) * 1_000) {
      return { results, run: null, metadataError: "metadata_run_mismatch" };
    }
    return { results, run: before, metadataError: null };
  };

  const first = await fetchCycle();
  if (first.metadataError !== "metadata_run_mismatch" || deadline.aborted) return first;
  try {
    return await fetchCycle();
  } catch {
    return first;
  }
}

// Open-Meteo trả "time" dạng "2026-10-22T00:00" không có timezone khi không truyền
// tham số `timezone` — mặc định là GMT (đã verify thực nghiệm), tương đương UTC.
export function toUtcIso(openMeteoTime: string): string {
  return `${openMeteoTime}:00Z`;
}
