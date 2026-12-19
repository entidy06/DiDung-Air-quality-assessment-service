import { NextResponse } from "next/server";
import { createClient } from "@/lib/supabase/server";

const uuid = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
const maxSavedLocationId = BigInt("9223372036854775807");

// Keep the bigint identifier exact when it crosses the JSON boundary.
export const savedLocationFields = "id::text, location_id, created_at, location:locations(name, is_active)";

export async function savedLocationSession() {
  const supabase = await createClient();
  const { data: { user }, error } = await supabase.auth.getUser();
  return error || !user ? null : { supabase, userId: user.id };
}

export function isSavedLocationId(id: string) {
  return /^[1-9]\d{0,18}$/.test(id) && BigInt(id) <= maxSavedLocationId;
}

export async function readActiveLocationId(request: Request, supabase: Awaited<ReturnType<typeof createClient>>) {
  const input: unknown = await request.json().catch(() => null);
  if (!input || typeof input !== "object" || !("location_id" in input)
    || typeof input.location_id !== "string" || !uuid.test(input.location_id)) {
    return { response: NextResponse.json({ error: "Khu vực được chọn không hợp lệ." }, { status: 400 }) };
  }

  const locationId = input.location_id.toLowerCase();
  const response = await rejectInactiveLocation(supabase, locationId);
  return response ? { response } : { locationId };
}

export async function rejectInactiveLocation(supabase: Awaited<ReturnType<typeof createClient>>, locationId: string) {
  const { data, error } = await supabase.from("locations").select("id")
    .eq("id", locationId).eq("is_active", true).maybeSingle();
  if (error) return savedLocationWriteError(error);
  return data ? null : unsupportedLocation();
}

function unsupportedLocation() {
  return NextResponse.json({ error: "Khu vực được chọn không được hỗ trợ." }, { status: 400 });
}

export function savedLocationNotFound() {
  return NextResponse.json({ error: "Không tìm thấy khu vực đã lưu." }, { status: 404 });
}

export function savedLocationWriteError(error: { code: string }) {
  if (error.code === "23505") {
    return NextResponse.json({ error: "Bạn đã lưu khu vực này." }, { status: 409 });
  }
  if (error.code === "23503") return unsupportedLocation();

  return NextResponse.json({ error: "Không lưu được thay đổi. Hãy thử lại." }, { status: 500 });
}
