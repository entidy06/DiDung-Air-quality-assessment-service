import { NextResponse } from "next/server";
import { createClient } from "@/lib/supabase/server";
import { badRequest, isRowId, isThresholdValue, readJsonObject } from "@/lib/api/validation";

export async function PATCH(
  request: Request,
  { params }: { params: Promise<{ id: string }> },
) {
  const { id } = await params;
  const supabase = await createClient();
  const { data: { user }, error: authError } = await supabase.auth.getUser();
  if (authError || !user) {
    return NextResponse.json({ error: "Unauthorized" }, { status: 401 });
  }
  if (!isRowId(id)) return badRequest("ID ngưỡng không hợp lệ");

  const body = await readJsonObject(request);
  if (!body) return badRequest("Body phải là JSON object hợp lệ");
  const update: { threshold_value?: number; is_active?: boolean } = {};
  const hasValue = "threshold_value" in body;
  const hasActive = "is_active" in body;
  if (!hasValue && !hasActive) return badRequest("Không có trường nào để cập nhật");
  if (hasActive) {
    if (typeof body.is_active !== "boolean") return badRequest("is_active phải là boolean");
    update.is_active = body.is_active;
  }

  if (hasValue) {
    if (!isThresholdValue("pm25", body.threshold_value)) return badRequest("threshold_value không hợp lệ");
    update.threshold_value = body.threshold_value;
  }

  // Positive integers are valid for both metrics. Only fractional edits need a metric lookup.
  const isFractional = update.threshold_value !== undefined && !Number.isInteger(update.threshold_value);
  if (isFractional) {
    const { data: threshold, error } = await supabase
      .from("alert_thresholds")
      .select("metric")
      .eq("id", id)
      .eq("user_id", user.id)
      .maybeSingle();
    if (error) return NextResponse.json({ error: error.message }, { status: 500 });
    if (!threshold) return NextResponse.json({ error: "Không tìm thấy ngưỡng này" }, { status: 404 });
    if (threshold.metric !== "pm25") return badRequest("threshold_value không hợp lệ");
  }

  const query = supabase
    .from("alert_thresholds")
    .update(update)
    .eq("id", id)
    .eq("user_id", user.id);
  if (isFractional) query.eq("metric", "pm25");
  const { data, error } = await query
    .select("id, location_id, metric, threshold_value, is_active, created_at")
    .maybeSingle();

  if (error) {
    return NextResponse.json({ error: error.message }, { status: 500 });
  }
  if (!data) {
    return NextResponse.json({ error: "Không tìm thấy ngưỡng này" }, { status: 404 });
  }
  return NextResponse.json(data);
}

export async function DELETE(
  request: Request,
  { params }: { params: Promise<{ id: string }> },
) {
  const { id } = await params;
  const supabase = await createClient();
  const { data: { user }, error: authError } = await supabase.auth.getUser();
  if (authError || !user) {
    return NextResponse.json({ error: "Unauthorized" }, { status: 401 });
  }
  if (!isRowId(id)) return badRequest("ID ngưỡng không hợp lệ");

  const { error } = await supabase
    .from("alert_thresholds")
    .delete()
    .eq("id", id)
    .eq("user_id", user.id);

  if (error) {
    return NextResponse.json({ error: error.message }, { status: 500 });
  }
  return new NextResponse(null, { status: 204 });
}
