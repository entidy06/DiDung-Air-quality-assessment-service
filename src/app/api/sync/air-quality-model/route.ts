import { NextResponse } from "next/server";
import { createAdminClient } from "@/lib/supabase/admin";
import { BATCH_SIZE, fetchAirQualityForLocations, fetchCamsGlobalMeta, toUtcIso } from "@/lib/open-meteo";

// Trigger bởi pg_cron + pg_net (xem supabase/migrations/..._setup_cron_sync_trigger.sql),
// toàn bộ logic nghiệp vụ nằm ở đây (tầng Model, MVVM — AGENTS.md §3), không ở Postgres.
export const maxDuration = 60;

// Đơn vị PM2.5 hợp lệ duy nhất là µg/m³. Open-Meteo trả ký tự Hy Lạp "μ" (U+03BC) còn tài
// liệu nội bộ dùng "µ" (micro sign, U+00B5) — NFKC coi 2 ký tự này tương đương.
const EXPECTED_PM25_UNIT = "μg/m³".normalize("NFKC");

function isFiniteNonNegative(value: unknown): value is number {
  return typeof value === "number" && Number.isFinite(value) && value >= 0;
}

export async function POST(request: Request) {
  const secret = request.headers.get("x-cron-secret");
  if (!secret || secret !== process.env.CRON_SECRET) {
    return NextResponse.json({ error: "Unauthorized" }, { status: 401 });
  }

  const supabase = createAdminClient();
  const startedAt = new Date().toISOString();

  const { data: locations, error: locationsError } = await supabase
    .from("locations")
    .select("id, latitude, longitude")
    .eq("is_active", true);

  if (locationsError || !locations) {
    await supabase.from("data_sync_log").insert({
      source: "open-meteo-air-quality",
      started_at: startedAt,
      finished_at: new Date().toISOString(),
      status: "failed",
      records_synced: 0,
      error_message: locationsError?.message ?? "Không lấy được danh sách locations",
    });
    return NextResponse.json({ error: "Không lấy được danh sách locations" }, { status: 500 });
  }

  let recordsSynced = 0;
  let errorMessage: string | null = null;
  const rejections: { location_id: string; valid_at?: string; reason: string }[] = [];

  // Chỉ cần đối chiếu metadata khi lượt đồng bộ phải chia nhiều lô (D-07) — 1 lô thì không có
  // gì để so lệch giữa các lô, tránh gọi meta.json thừa mỗi lần sync.
  const needsMetaCheck = locations.length > BATCH_SIZE;

  try {
    const metaBefore = needsMetaCheck ? await fetchCamsGlobalMeta() : null;
    const results = await fetchAirQualityForLocations(locations);
    const metaAfter = needsMetaCheck ? await fetchCamsGlobalMeta() : null;

    if (
      metaBefore &&
      metaAfter &&
      metaBefore.last_run_initialisation_time !== metaAfter.last_run_initialisation_time
    ) {
      rejections.push({
        location_id: "*",
        reason: `Model CAMS global đổi lần chạy giữa lúc đồng bộ (last_run_initialisation_time ${metaBefore.last_run_initialisation_time} -> ${metaAfter.last_run_initialisation_time})`,
      });
    }

    const rows = results.flatMap(({ locationId, hourly, hourlyUnits }) => {
      const pm25Unit = hourlyUnits.pm2_5;
      const unitValid = typeof pm25Unit !== "string" || pm25Unit.normalize("NFKC") === EXPECTED_PM25_UNIT;
      if (!unitValid) {
        rejections.push({ location_id: locationId, reason: `Sai đơn vị pm2_5: "${pm25Unit}" (cần µg/m³)` });
        return [];
      }

      return hourly.time.flatMap((time, idx) => {
        const valid_at = toUtcIso(time);
        const pm2_5Raw = hourly.pm2_5?.[idx] ?? null;
        const european_aqiRaw = hourly.european_aqi?.[idx] ?? null;
        const us_aqiRaw = hourly.us_aqi?.[idx] ?? null;

        // Chỉ loại giá trị âm/không hữu hạn — KHÔNG loại us_aqi > 500 (AQI cực đoan vẫn hợp lệ).
        for (const [label, raw] of [["pm2_5", pm2_5Raw], ["european_aqi", european_aqiRaw], ["us_aqi", us_aqiRaw]] as const) {
          if (raw !== null && !isFiniteNonNegative(raw)) {
            rejections.push({ location_id: locationId, valid_at, reason: `Giá trị ${label} không hợp lệ: ${raw}` });
            return [];
          }
        }

        return [{
          location_id: locationId,
          valid_at,
          pm2_5: pm2_5Raw,
          european_aqi: european_aqiRaw,
          us_aqi: us_aqiRaw,
          source: "open-meteo",
        }];
      });
    });

    if (rows.length > 0) {
      const { error: upsertError } = await supabase
        .from("air_quality_model")
        .upsert(rows, { onConflict: "location_id,valid_at" });
      if (upsertError) throw upsertError;
    }
    recordsSynced = rows.length;
  } catch (err) {
    errorMessage = err instanceof Error ? err.message : String(err);
  }

  const rejectionMessage = rejections.length > 0 ? JSON.stringify(rejections) : null;

  await supabase.from("data_sync_log").insert({
    source: "open-meteo-air-quality",
    started_at: startedAt,
    finished_at: new Date().toISOString(),
    status: errorMessage ? "failed" : rejectionMessage ? "partial" : "success",
    records_synced: recordsSynced,
    error_message: errorMessage ?? rejectionMessage,
  });

  if (errorMessage) {
    return NextResponse.json({ error: errorMessage }, { status: 500 });
  }
  return NextResponse.json({ ok: true, records_synced: recordsSynced, rejected: rejections.length });
}
