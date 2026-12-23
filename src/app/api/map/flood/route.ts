import { authenticatedClient, unauthorizedResponse } from "@/lib/api/require-user";
import { isLocationId } from "@/lib/api/validation";
import type { Point } from "@/lib/flood/nearby";
import { createAdminClient } from "@/lib/supabase/admin";
import { iso, period, SLOT } from "@/lib/flood/assessment";
import type { Site, Advisory } from "@/lib/flood/assessment";
import { collection, type AssessmentRow } from "@/lib/flood/collection";
import { readFile } from "node:fs/promises";
import { sha } from "@/lib/flood/weather";
import { modelHash } from "@/lib/flood/model";
import { segmentRanking, trendRanking } from "@/lib/flood/segments";

const headers = { "Cache-Control": "private, no-store" };
export async function GET(request: Request) {
  const client = await authenticatedClient();
  if (!client) return unauthorizedResponse();
  const params = new URL(request.url).searchParams;
  const window = params.get("window") ?? "current";
  const ranking = params.has("ranking");
  const local = process.env.NODE_ENV === "development" && process.env.NEXT_PUBLIC_FLOOD_MODE === "local";
  if (params.has("areas")) {
    if ((!local && process.env.NEXT_PUBLIC_FLOOD_MODE !== "live") || params.size !== 2 ||
        params.get("areas") !== "1" || !params.has("window") || (window !== "current" && window !== "next"))
      return Response.json({ error: "Truy vấn khu vực không hợp lệ." }, { status: 400, headers });
    const now = Date.now(), p = period(now, window);
    if (now < p.decision) return Response.json(null, { headers });
    const { data, error } = await client.from("locations").select("id, name, latitude, longitude").eq("is_active", true);
    if (error) return Response.json({ error: "Không tải được khu vực." }, { status: 503, headers });
    const areas = data.flatMap(({ id, name, latitude, longitude }) => {
      const lat = Number(latitude), lon = Number(longitude);
      if (!String(latitude ?? "").trim() || !String(longitude ?? "").trim() ||
          !(Math.abs(lat) <= 90 && Math.abs(lon) <= 180)) return [];
      return [{ id, name, latitude: lat, longitude: lon }];
    });
    try {
      return Response.json(await trendRanking(p, "", areas), { headers });
    } catch {
      return Response.json({ error: "Không tải được dự báo ngập." }, { status: 503, headers });
    }
  }
  const query = params.get("q") ?? "";
  const model = params.get("model");
  const nearby = params.has("nearby");
  const locationId = params.get("locationId");
  const liveNearby = process.env.NEXT_PUBLIC_FLOOD_MODE === "live" && nearby && params.has("window") &&
    Array.from(params.keys()).every(key => ["ranking", "model", "nearby", "window", "locationId"].includes(key));
  if (locationId !== null && (!nearby || !isLocationId(locationId) || params.getAll("locationId").length !== 1))
    return Response.json({ error: "Khu vực không hợp lệ." }, { status: 400, headers });
  if (nearby && (model !== "trend" || params.get("ranking") !== "1" || params.get("nearby") !== "1" || query ||
      ["ranking", "nearby", "window", "q"].some(key => params.getAll(key).length > 1)))
    return Response.json({ error: "Truy vấn khu vực không hợp lệ." }, { status: 400, headers });
  if (model !== null && (!ranking || model !== "trend" || params.getAll("model").length !== 1))
    return Response.json({ error: "Mô hình không hợp lệ." }, { status: 400, headers });
  if (ranking && ((!local && !liveNearby) || window === "tomorrow" || query.length > 100))
    return Response.json({ error: "Không hỗ trợ truy vấn xếp hạng này." }, { status: 400, headers });
  if (window !== "current" && window !== "next" && window !== "tomorrow")
    return Response.json({ error: "Khung giờ không hợp lệ." }, { status: 400, headers });
  const now = Date.now(),
    p = period(now, window);
  if (now < p.decision) return Response.json(collection(window, p, [], [], "pending", null), { headers });
  if (local || liveNearby) {
    let center: Point | undefined;
    if (locationId) {
      const { data, error } = await client.from("locations").select("longitude, latitude")
        .eq("id", locationId).eq("is_active", true).maybeSingle();
      if (error) return Response.json({ error: "Không tải được khu vực." }, { status: 503, headers });
      if (!data || data.longitude == null || data.latitude == null ||
          !(Math.abs(Number(data.longitude)) <= 180 && Math.abs(Number(data.latitude)) <= 90))
        return Response.json({ error: "Không xác định được tọa độ khu vực." }, { status: 400, headers });
      center = [Number(data.longitude), Number(data.latitude)];
    }
    try {
      if (model === "trend") return Response.json(await trendRanking(p, query, nearby, center), { headers });
      const file = await readFile("didung-flood-ml/reports/flood-watch-v5/local.json", "utf8");
      const { sites, windows, generated_at } = JSON.parse(file) as {
        sites: Site[];
        windows: Partial<Record<typeof window, typeof p & { id: string; rows: AssessmentRow[] }>>;
        generated_at: string;
      };
      const run = windows[window];
      if (run && run.start === p.start && run.end === p.end && run.decision === p.decision &&
          Date.parse(generated_at) >= p.decision && Date.parse(generated_at) <= now &&
          run.id === sha({ p, rows: run.rows, sites, modelHash })) {
        if (ranking && window !== "tomorrow")
          return Response.json(await segmentRanking(window, p, run.id, query), { headers });
        return Response.json(collection(window, p, sites, run.rows, "ready", run.id, [], "local"), { headers });
      }
    } catch (error) {
      console.warn("Flood snapshot unavailable", error);
    }
    return Response.json(ranking ? null : collection(window, p, [], [], "unavailable", null, [], "local"), { headers });
  }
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
