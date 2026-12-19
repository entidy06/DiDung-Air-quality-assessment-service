import { NextResponse } from "next/server";
import { authenticatedClient, unauthorizedResponse } from "@/lib/api/require-user";
import { CAMS_FORECAST_MODEL } from "@/lib/open-meteo";
import { badRequest, cappedPositiveInteger, isLocationId } from "@/lib/api/validation";

// D-07: only the issue-relative chart may include elapsed hours from a verified run.
export async function GET(request: Request) {
  const supabase = await authenticatedClient();
  if (!supabase) return unauthorizedResponse();
  const { searchParams } = new URL(request.url);
  const locationId = searchParams.get("locationId");
  if (!locationId) return badRequest("Thiếu locationId");
  if (!isLocationId(locationId)) return badRequest("locationId không hợp lệ");
  const hours = cappedPositiveInteger(searchParams.get("hours"), 24, 72);
  if (hours === null) return badRequest("hours phải là số nguyên dương");

  const anchor = searchParams.get("anchor");
  if (anchor !== null && anchor !== "issue_time") return badRequest("anchor không hợp lệ");
  const now = new Date().toISOString();
  let issued: string | null = null;
  if (anchor === "issue_time") {
    const { data, error } = await supabase.from("forecasts")
      .select("generated_at").eq("location_id", locationId).eq("model_name", CAMS_FORECAST_MODEL)
      .lte("generated_at", now).order("generated_at", { ascending: false }).limit(1);
    if (error) return NextResponse.json({ error: error.message }, { status: 500 });
    issued = data?.[0]?.generated_at ?? null;
  }
  const from = issued ?? now;
  const to = new Date(Date.parse(from) + hours * 3_600_000).toISOString();
  const forecasts = supabase.from("forecasts")
    .select("target_time, predicted_pm25, predicted_aqi, generated_at")
    .eq("location_id", locationId).eq("model_name", CAMS_FORECAST_MODEL)
    .gt("target_time", from).lte("target_time", to);
  if (issued) forecasts.eq("generated_at", issued);

  const [
    { data: aqData, error: aqError },
    { data: forecastData, error: forecastError },
  ] = await Promise.all([
    supabase
      .from("air_quality_model")
      .select("valid_at, pm2_5, european_aqi, us_aqi, fetched_at")
      .eq("location_id", locationId)
      .gt("valid_at", from)
      .lte("valid_at", to)
      .order("valid_at", { ascending: true }),
    forecasts.order("target_time", { ascending: true }),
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

  const issueTime = anchor === "issue_time" ? issued : (forecastData ?? []).reduce<string | null>(
    (latest, row) => (!latest || row.generated_at > latest ? row.generated_at : latest), null,
  );
  if (issueTime) {
    const aqByTime = new Map((aqData ?? []).map(row => [row.valid_at, row.european_aqi]));
    const items = (forecastData ?? [])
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
