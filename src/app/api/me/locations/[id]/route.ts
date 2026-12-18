import { NextResponse } from "next/server";
import { unauthorizedResponse } from "@/lib/api/require-user";
import { notOwned } from "@/lib/api/validation";
import { isSavedLocationId, readActiveLocationId, savedLocationFields, savedLocationNotFound, savedLocationSession, savedLocationWriteError } from "@/lib/api/saved-locations";

type Context = { params: Promise<{ id: string }> };

export async function PATCH(request: Request, { params }: Context) {
  const session = await savedLocationSession();
  if (!session) return unauthorizedResponse();
  const { supabase, userId } = session;
  const { id } = await params;
  if (!isSavedLocationId(id)) return savedLocationNotFound();

  const location = await readActiveLocationId(request, supabase);
  if (location.response) return location.response;
  const { data, error } = await supabase.from("user_locations")
    .update({ location_id: location.locationId }).eq("id", id).eq("user_id", userId)
    .select(savedLocationFields).maybeSingle();
  if (error) return savedLocationWriteError(error);
  if (!data) return notOwned();
  return NextResponse.json(data);
}

export async function DELETE(_request: Request, { params }: Context) {
  const session = await savedLocationSession();
  if (!session) return unauthorizedResponse();
  const { supabase, userId } = session;
  const { id } = await params;
  if (!isSavedLocationId(id)) return savedLocationNotFound();

  const { data, error } = await supabase.from("user_locations").delete()
    .eq("id", id).eq("user_id", userId).select("id::text").maybeSingle();
  if (error) return savedLocationWriteError(error);
  if (!data) return notOwned();
  return new NextResponse(null, { status: 204 });
}
