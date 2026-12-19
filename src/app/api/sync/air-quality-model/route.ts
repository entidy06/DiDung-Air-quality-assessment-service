import { NextResponse } from "next/server";
import { createAdminClient } from "@/lib/supabase/admin";
import { CAMS_FORECAST_MODEL, fetchAirQualitySnapshot, toUtcIso } from "@/lib/open-meteo";
import { writeDataSyncLog } from "@/lib/supabase/data-sync-log";

// Trigger bởi pg_cron + pg_net (xem supabase/migrations/..._setup_cron_sync_trigger.sql),
// toàn bộ logic nghiệp vụ nằm ở đây (tầng Model, MVVM — AGENTS.md §3), không ở Postgres.
export const maxDuration = 60;

const PM25_UNITS = new Set(["μg/m³", "µg/m³"]);
const METRICS = ["pm2_5", "european_aqi", "us_aqi"] as const;

function isValidReading(value: unknown): value is number | null {
  return value === null || (typeof value === "number" && Number.isFinite(value) && value >= 0);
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
    await writeDataSyncLog(supabase, {
      source: "open-meteo-air-quality",
      started_at: startedAt,
      status: "failed",
      records_synced: 0,
      error_message: locationsError?.message ?? "Không lấy được danh sách locations",
    });
    return NextResponse.json({ error: "Không lấy được danh sách locations" }, { status: 500 });
  }

  let recordsSynced = 0;
  let errorMessage: string | null = null;
  let status: "success" | "partial" | "failed" = "success";

  try {
    const snapshot = await fetchAirQualitySnapshot(locations);
    const rejections: { location_id: string; valid_at?: string; rejection_reason: string }[] = [];
    const rows = snapshot.results.flatMap(({ locationId, hourly, hourlyUnits }) => {
      const pm25Unit = hourlyUnits?.pm2_5;
      if (typeof pm25Unit !== "string" || !PM25_UNITS.has(pm25Unit)) {
        rejections.push({ location_id: locationId, rejection_reason: "Đơn vị PM2.5 thiếu hoặc không hợp lệ" });
        return [];
      }

      if (hourly.time.length === 0 || METRICS.some(metric =>
        !Array.isArray(hourly[metric]) || hourly[metric].length !== hourly.time.length
      )) {
        rejections.push({ location_id: locationId, rejection_reason: "Thiếu chuỗi số liệu hoặc số phần tử không khớp" });
        return [];
      }

      // PA4 TC-T-02: PM2.5 null không được ghi đè số đã có. Gộp một dòng log cho mỗi khu vực.
      const missing = hourly.pm2_5.filter(value => value === null).length;
      if (missing > 0) {
        rejections.push({ location_id: locationId, rejection_reason: `pm2_5 thiếu giá trị (null) tại ${missing} mốc` });
      }

      return hourly.time.flatMap((time, idx) => {
        if (hourly.pm2_5[idx] === null) return [];
        const validAt = typeof time === "string" ? toUtcIso(time) : "";
        const parsed = new Date(validAt);
        if (!Number.isFinite(parsed.getTime()) || parsed.toISOString() !== `${time}:00.000Z`) {
          rejections.push({ location_id: locationId, rejection_reason: `Timestamp không hợp lệ tại vị trí ${idx}` });
          return [];
        }

        const invalidMetric = METRICS.find(metric => !isValidReading(hourly[metric][idx]));
        if (invalidMetric) {
          rejections.push({ location_id: locationId, valid_at: validAt, rejection_reason: `${invalidMetric} không hợp lệ` });
          return [];
        }

        return [{
          location_id: locationId,
          valid_at: validAt,
          pm2_5: hourly.pm2_5[idx],
          european_aqi: hourly.european_aqi[idx],
          us_aqi: hourly.us_aqi[idx],
          source: "open-meteo",
        }];
      });
    });

    const nowMs = Date.now();
    if (rows.length > 0) {
      const { error: upsertError } = await supabase
        .from("air_quality_model")
        .upsert(rows, { onConflict: "location_id,valid_at" });
      if (upsertError) throw upsertError;

      if (snapshot.run) {
        const issuedMs = snapshot.run.initialised * 1_000;
        const generatedAt = new Date(issuedMs).toISOString();
        const dataEndMs = snapshot.run.dataEnd * 1_000;
        const forecastRows = rows.flatMap(row => {
          const validMs = Date.parse(row.valid_at);
          // D-07: a delayed download can already be past the first forecast hours.
          if (validMs <= issuedMs || validMs > dataEndMs) return [];
          if (validMs <= nowMs && validMs > issuedMs + 6 * 3_600_000) return [];
          return [{
            location_id: row.location_id,
            generated_at: generatedAt,
            target_time: row.valid_at,
            predicted_pm25: row.pm2_5,
            predicted_aqi: row.us_aqi,
            model_name: CAMS_FORECAST_MODEL,
          }];
        });
        if (forecastRows.length > 0) {
          const { error: forecastError } = await supabase
            .from("forecasts")
            .upsert(forecastRows, { onConflict: "location_id,target_time,model_name" });
          if (forecastError) throw forecastError;
        }
      }
    }

    if (!snapshot.run && snapshot.metadataError === "metadata_run_mismatch" &&
        rows.some(row => Date.parse(row.valid_at) > nowMs)) {
      rejections.push({
        location_id: "*",
        reason_code: "metadata_run_mismatch",
        rejection_reason: "Không xác minh được lượt chạy mô hình CAMS thống nhất; giữ nguyên dự báo đã xác minh trước đó",
      } as { location_id: string; valid_at?: string; rejection_reason: string });
    }
    recordsSynced = rows.length;
    if (rejections.length > 0) {
      status = rows.length > 0 ? "partial" : "failed";
      errorMessage = JSON.stringify({ rejections });
    }
  } catch (err) {
    status = "failed";
    errorMessage = err instanceof Error ? err.message : String(err);
  }

  await writeDataSyncLog(supabase, {
    source: "open-meteo-air-quality",
    started_at: startedAt,
    status,
    records_synced: recordsSynced,
    error_message: errorMessage,
  });

  if (status === "failed") {
    return NextResponse.json({ error: errorMessage }, { status: 500 });
  }
  if (status === "partial") {
    return NextResponse.json({ ok: true, status, records_synced: recordsSynced });
  }
  return NextResponse.json({ ok: true, records_synced: recordsSynced });
}
