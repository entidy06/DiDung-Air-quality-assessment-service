import { NextResponse } from "next/server";
import { createClient } from "@/lib/supabase/server";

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

  const body = await request.json();
  const update: { threshold_value?: number; is_active?: boolean } = {};
  if (body.threshold_value !== undefined) {
    const val = body.threshold_value;
    if (
      typeof val !== "number" ||
      !Number.isFinite(val) ||
      val <= 0 ||
      val > 3000 ||
      Math.abs(val * 10 - Math.round(val * 10)) > 1e-7
    ) {
      return NextResponse.json(
        { error: "Giá trị ngưỡng không hợp lệ (0 < ngưỡng <= 3.000, bước 0,1)." },
        { status: 400 },
      );
    }
    if (!Number.isInteger(val)) {
      const { data: existing, error: existingError } = await supabase
        .from("alert_thresholds")
        .select("metric")
        .eq("id", id)
        .eq("user_id", user.id)
        .maybeSingle();
      if (existingError) {
        return NextResponse.json({ error: existingError.message }, { status: 500 });
      }
      if (!existing) {
        return NextResponse.json({ error: "Không tìm thấy ngưỡng này" }, { status: 404 });
      }
      if (existing.metric === "aqi") {
        return NextResponse.json({ error: "Ngưỡng US AQI phải là số nguyên." }, { status: 400 });
      }
    }
    update.threshold_value = val;
  }
  if (typeof body.is_active === "boolean") update.is_active = body.is_active;
  if (Object.keys(update).length === 0) {
    return NextResponse.json({ error: "Không có trường nào để cập nhật" }, { status: 400 });
  }

  const { data, error } = await supabase
    .from("alert_thresholds")
    .update(update)
    .eq("id", id)
    .eq("user_id", user.id)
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
