import { NextResponse } from "next/server";
import { createClient } from "@/lib/supabase/server";
import { rejectInactiveLocation } from "@/lib/api/saved-locations";
import { badRequest, isLocationId, isThresholdValue, readJsonObject } from "@/lib/api/validation";

export async function GET() {
  const supabase = await createClient();
  const { data: { user }, error: authError } = await supabase.auth.getUser();
  if (authError || !user) {
    return NextResponse.json({ error: "Unauthorized" }, { status: 401 });
  }

  const { data, error } = await supabase
    .from("alert_thresholds")
    .select("id, location_id, metric, threshold_value, is_active, created_at")
    .eq("user_id", user.id)
    .order("created_at", { ascending: false });

  if (error) {
    return NextResponse.json({ error: error.message }, { status: 500 });
  }
  return NextResponse.json(data);
}

export async function POST(request: Request) {
  const supabase = await createClient();
  const { data: { user }, error: authError } = await supabase.auth.getUser();
  if (authError || !user) {
    return NextResponse.json({ error: "Unauthorized" }, { status: 401 });
  }

  const body = await readJsonObject(request);
  if (!body) return badRequest("Body phải là JSON object hợp lệ");
  const { location_id, metric, threshold_value } = body;
  if (!isLocationId(location_id) || !isThresholdValue(metric, threshold_value)) {
    return badRequest("Thiếu hoặc sai location_id / metric (pm25|aqi) / threshold_value");
  }

  const unsupported = await rejectInactiveLocation(supabase, location_id);
  if (unsupported) return unsupported;

  const { data, error } = await supabase
    .from("alert_thresholds")
    .insert({ user_id: user.id, location_id, metric, threshold_value })
    .select("id, location_id, metric, threshold_value, is_active, created_at")
    .single();

  if (error) {
    return NextResponse.json({ error: error.message }, { status: 500 });
  }
  return NextResponse.json(data, { status: 201 });
}
