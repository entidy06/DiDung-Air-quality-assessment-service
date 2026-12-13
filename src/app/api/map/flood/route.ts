import { authenticatedClient, unauthorizedResponse } from "@/lib/api/require-user";
import { createAdminClient } from "@/lib/supabase/admin";
import { iso, period, SLOT } from "@/lib/flood/assessment";
import type { Site, Advisory } from "@/lib/flood/assessment";
import { collection } from "@/lib/flood/collection";

const headers = { "Cache-Control": "private, no-store" };
export async function GET(request: Request) {
  if (!(await authenticatedClient())) return unauthorizedResponse();
  const window = new URL(request.url).searchParams.get("window") ?? "current";
  if (window !== "current" && window !== "next" && window !== "tomorrow")
    return Response.json({ error: "Khung giờ không hợp lệ." }, { status: 400, headers });
  const now = Date.now(),
    p = period(now, window);
  if (now < p.decision) return Response.json(collection(window, p, [], [], "pending", null), { headers });
  try {
    const db = createAdminClient();
    const { data: run } = await db
      .from("flood_runs")
      .select("id,decision_at,site_manifest")
      .match({
        horizon: p.daily ? "day" : "3h",
        valid_from: iso(p.start),
        valid_to: iso(p.end),
        rules_version: "4.1",
        state: "published",
      })
      .lte("decision_at", iso(p.decision))
      .gte("decision_at", iso(p.decision - (window === "current" ? SLOT : 0)))
      .order("decision_at", { ascending: false })
      .limit(1)
      .maybeSingle()
      .throwOnError();
    if (!run) return Response.json(collection(window, p, [], [], "unavailable", null), { headers });
    const [{ data: all }, { data: rows }, { data: refs }] = await Promise.all([
      db.from("flood_sites").select("*").order("revision", { ascending: false }).throwOnError(),
      db.from("flood_assessments").select("site_id,revision,detail").eq("run_id", run.id).throwOnError(),
      db.from("flood_assessment_inputs").select("input_id").eq("run_id", run.id).throwOnError(),
    ]);
    const sites = new Map<string, Site>();
    for (const site of all as Site[]) {
      const key = site.site_id;
      const ref = rows.find((r) => r.site_id === key);
      if (ref ? site.revision === ref.revision : !sites.has(key)) sites.set(key, site);
    }
    if (
      rows.length !== run.site_manifest.length ||
      rows.some((r) => sites.get(r.site_id)?.revision !== r.revision)
    )
      throw Error("Incomplete flood snapshot");
    const notices: Advisory[] = [];
    if (refs.length) {
      const { data } = await db
        .from("flood_inputs")
        .select("payload,source_url,valid_from,valid_to")
        .eq("kind", "advisory")
        .in("id", [...new Set(refs.map((r) => r.input_id))])
        .throwOnError();
      for (const row of data) {
        const { area, issuer, text, site_ids } = row.payload;
        notices.push({
          area,
          issuer,
          text,
          site_ids,
          source: row.source_url,
          from: row.valid_from,
          until: row.valid_to,
        });
      }
    }
    return Response.json(
      collection(
        window,
        { ...p, decision: Date.parse(run.decision_at) },
        [...sites.values()],
        rows,
        "ready",
        run.id,
        notices,
      ),
      { headers },
    );
  } catch {
    return Response.json({ error: "Chưa thể đọc bản đồ nguy cơ ngập." }, { status: 503, headers });
  }
}
