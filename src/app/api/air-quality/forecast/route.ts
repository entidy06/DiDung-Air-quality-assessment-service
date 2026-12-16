import { NextResponse } from "next/server";
import { authenticatedClient, unauthorizedResponse } from "@/lib/api/require-user";
import { CAMS_FORECAST_MODEL } from "@/lib/open-meteo";
import { badRequest, cappedPositiveInteger, isLocationId } from "@/lib/api/validation";

// Phục vụ biểu đồ xu hướng (hướng C) — đọc chuỗi giờ tương lai từ air_quality_model
// kết hợp issue_time đã xác minh (generated_at) trong bảng forecasts (PA3 D-07).
export async function GET(request: Request) {
  const supabase = await authenticatedClient();
  if (!supabase) return unauthorizedResponse();
  const { searchParams } = new URL(request.url);
  const locationId = searchParams.get("locationId");
  if (!locationId) return badRequest("Thiếu locationId");
  if (!isLocationId(locationId)) return badRequest("locationId không hợp lệ");
  const hours = cappedPositiveInteger(searchParams.get("hours"), 24, 72);
  if (hours === null) return badRequest("hours phải là số nguyên dương");

  const now = new Date();
  const nowIso = now.toISOString();
  const to = new Date(now.getTime() + hours * 60 * 60 * 1000).toISOString();

  const [
    { data: aqData, error: aqError },
    { data: forecastData, error: forecastError },
  ] = await Promise.all([
    supabase
      .from("air_quality_model")
      .select("valid_at, pm2_5, european_aqi, us_aqi, fetched_at")
      .eq("location_id", locationId)
      .gt("valid_at", nowIso)
      .lte("valid_at", to)
      .order("valid_at", { ascending: true }),
    supabase
      .from("forecasts")
      .select("target_time, predicted_pm25, predicted_aqi, generated_at")
      .eq("location_id", locationId)
      .eq("model_name", CAMS_FORECAST_MODEL)
      .gt("target_time", nowIso)
      .lte("target_time", to)
      .order("target_time", { ascending: true }),
  ]);

  if (aqError) {
    return NextResponse.json({ error: aqError.message }, { status: 500 });
  }
  if (forecastError) {
    return NextResponse.json({ error: forecastError.message }, { status: 500 });
  }

  const fetchedAt = (aqData ?? []).reduce<string | null>(
    (latest, row) => (!latest || row.fetched_at > latest ? row.fetched_at : latest),
    null,
  );

  if (forecastData && forecastData.length > 0) {
    const issueTime = forecastData.reduce<string>(
      (latest, row) => (row.generated_at > latest ? row.generated_at : latest),
      forecastData[0].generated_at,
    );
    const aqByTime = new Map((aqData ?? []).map(row => [row.valid_at, row.european_aqi]));
    const items = forecastData
      .filter(row => row.generated_at === issueTime)
      .map(row => ({
        valid_at: row.target_time,
        pm2_5: row.predicted_pm25,
        european_aqi: aqByTime.get(row.target_time) ?? null,
        us_aqi: row.predicted_aqi,
      }));
    return NextResponse.json({ data_type: "modeled", items, fetched_at: fetchedAt, issue_time: issueTime });
  }

  const items = (aqData ?? []).map(({ valid_at, pm2_5, european_aqi, us_aqi }) => ({
    valid_at,
    pm2_5,
    european_aqi,
    us_aqi,
  }));
  return NextResponse.json({ data_type: "modeled", items, fetched_at: fetchedAt, issue_time: null });
}
