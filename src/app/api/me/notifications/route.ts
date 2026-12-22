import { NextResponse } from "next/server";
import { createClient } from "@/lib/supabase/server";
import { badRequest, cappedPositiveInteger, isRowId, utcTimestamp } from "@/lib/api/validation";

export async function GET(request: Request) {
  const supabase = await createClient();
  const { data: { user }, error: authError } = await supabase.auth.getUser();
  if (authError || !user) {
    return NextResponse.json({ error: "Unauthorized" }, { status: 401 });
  }
  const { searchParams } = new URL(request.url);
  const limit = cappedPositiveInteger(searchParams.get("limit"), 50, 100);
  if (limit === null) return badRequest("limit phải là số nguyên dương");

  const list = supabase.from("notifications")
    .select("id, location_id, metric, metric_value, title, body, is_read, created_at")
    .eq("user_id", user.id)
    .order("created_at", { ascending: false })
    .order("id", { ascending: false });
  if (searchParams.has("before") || searchParams.has("beforeId")) {
    const time = utcTimestamp(searchParams.get("before") ?? "");
    const id = searchParams.get("beforeId") ?? "";
    if (!time || !isRowId(id)) return badRequest("Mốc thông báo không hợp lệ");
    list.or(`created_at.lt.${time},and(created_at.eq.${time},id.lt.${id})`);
  }

  const [{ data, error }, { count: unreadCount, error: countError }] = await Promise.all([
    list.limit(limit),
    supabase
      .from("notifications")
      .select("id", { count: "exact", head: true })
      .eq("user_id", user.id)
      .eq("is_read", false),
  ]);

  if (error) {
    return NextResponse.json({ error: error.message }, { status: 500 });
  }
  if (countError) {
    return NextResponse.json({ error: countError.message }, { status: 500 });
  }
  return NextResponse.json({ items: data, unread_count: unreadCount ?? 0 });
}
