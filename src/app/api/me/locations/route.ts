import { NextResponse } from "next/server";
import { unauthorizedResponse } from "@/lib/api/require-user";
import { readActiveLocationId, savedLocationFields, savedLocationSession, savedLocationWriteError } from "@/lib/api/saved-locations";

export async function GET() {
  const session = await savedLocationSession();
  if (!session) return unauthorizedResponse();
  const { supabase, userId } = session;

  const { data, error } = await supabase.from("user_locations").select(savedLocationFields)
    .eq("user_id", userId).order("id");
  if (error) {
    return NextResponse.json({ error: "Không tải được khu vực đã lưu." }, { status: 500 });
  }
  return NextResponse.json(data, { headers: { "Cache-Control": "private, no-store" } });
}

export async function POST(request: Request) {
  const session = await savedLocationSession();
  if (!session) return unauthorizedResponse();
  const { supabase, userId } = session;
  const location = await readActiveLocationId(request, supabase);
  if (location.response) return location.response;

  const { data, error } = await supabase.from("user_locations")
    .insert({ user_id: userId, location_id: location.locationId })
    .select(savedLocationFields).single();
  if (error) return savedLocationWriteError(error);
  return NextResponse.json(data, { status: 201 });
}
