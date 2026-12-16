import { NextResponse } from "next/server";
import { createClient } from "@/lib/supabase/server";
import { badRequest, readJsonObject } from "@/lib/api/validation";
import { accountName } from "@/lib/api/account";

export async function GET() {
  const supabase = await createClient();
  const { data: { user }, error: authError } = await supabase.auth.getUser();
  if (authError || !user) {
    return NextResponse.json({ error: "Unauthorized" }, { status: 401 });
  }

  const { data, error } = await supabase
    .from("profiles")
    .select("id, display_name, created_at")
    .eq("id", user.id)
    .single();

  if (error) {
    return NextResponse.json({ error: error.message }, { status: 500 });
  }
  return NextResponse.json(data);
}

export async function PATCH(request: Request) {
  const supabase = await createClient();
  const { data: { user }, error: authError } = await supabase.auth.getUser();
  if (authError || !user) {
    return NextResponse.json({ error: "Unauthorized" }, { status: 401 });
  }

  const body = await readJsonObject(request);
  if (!body) return badRequest("Body phải là JSON object hợp lệ");
  if ("initializeFor" in body) {
    if (body.initializeFor !== user.id) return badRequest("Tài khoản không khớp");
    const name = accountName(user);
    if (!name) return badRequest("Thiếu tên tài khoản");
    const { error } = await supabase.from("profiles").update({ display_name: name })
      .eq("id", user.id).is("display_name", null);
    if (error) return NextResponse.json({ error: error.message }, { status: 500 });
    return new Response(null, { status: 204 });
  }
  const displayName = typeof body.display_name === "string" ? body.display_name.trim() : undefined;
  if (displayName === undefined) {
    return badRequest("Thiếu display_name");
  }

  const { data, error } = await supabase
    .from("profiles")
    .update({ display_name: displayName })
    .eq("id", user.id)
    .select("id, display_name, created_at")
    .single();

  if (error) {
    return NextResponse.json({ error: error.message }, { status: 500 });
  }
  return NextResponse.json(data);
}
