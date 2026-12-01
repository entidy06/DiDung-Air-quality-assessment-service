import { NextResponse } from "next/server";
import { authenticatedClient, unauthorizedResponse } from "@/lib/api/require-user";
import { badRequest, isLocationId, utcTimestamp } from "@/lib/api/validation";

// Phục vụ biểu đồ xu hướng (hướng C) — chỉ trả các mốc valid_at trong quá khứ.
// Mặc định 24h gần nhất nếu không truyền from/to.
export async function GET(request: Request) {
  const supabase = await authenticatedClient();
  if (!supabase) return unauthorizedResponse();
  const { searchParams } = new URL(request.url);
  const locationId = searchParams.get("locationId");
  if (!locationId) return badRequest("Thiếu locationId");
  if (!isLocationId(locationId)) return badRequest("locationId không hợp lệ");

  const now = Date.now();
  const currentTime = new Date(now).toISOString().replace("Z", "000Z");
  const from = utcTimestamp(searchParams.get("from") ?? new Date(now - 24 * 60 * 60 * 1000).toISOString());
  const to = utcTimestamp(searchParams.get("to") ?? currentTime);
  if (!from || !to || from > to || to > currentTime) {
    return badRequest("from và to phải là thời điểm ISO có múi giờ, với from ≤ to ≤ thời điểm hiện tại");
  }

  const { data, error } = await supabase
    .from("air_quality_model")
    .select("valid_at, pm2_5, european_aqi, us_aqi")
    .eq("location_id", locationId)
    .gte("valid_at", from)
    .lte("valid_at", to)
    .order("valid_at", { ascending: true });

  if (error) {
    return NextResponse.json({ error: error.message }, { status: 500 });
  }
  return NextResponse.json({ data_type: "modeled", items: data });
}
