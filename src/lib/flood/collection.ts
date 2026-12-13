import { iso, located } from "./assessment";
import type { Advisory, Detail, Geometry, Period, Site, WindowName } from "./assessment";

export type MapFeature = {
  type: "Feature";
  id: string;
  geometry: Geometry;
  properties: Detail &
    Pick<Site, "display_name" | "street_name" | "from_name" | "to_name" | "revision"> & {
      longitude: number;
      latitude: number;
      catalog_source: string;
    };
};
type Status = "pending" | "unavailable" | "ready" | "partial";
export type AssessmentRow = { site_id: string; revision: number; detail: Detail };

export function collection(
  window: WindowName,
  p: Period,
  sites: Site[],
  rows: AssessmentRow[],
  status: Status,
  runId: string | null,
  notices: Advisory[] = [],
  mode: "live" | "illustration" = "live",
) {
  const features: MapFeature[] = [];
  const pending: { site_id: string; name: string; reasons: string[] }[] = [];
  let unknown = 0,
    below = 0,
    unlocated = 0,
    incomplete = false;
  for (const site of sites) {
    const item = rows.find((r) => r.site_id === site.site_id && r.revision === site.revision);
    const base = { site_id: site.site_id, name: site.display_name };
    if (!located(site)) {
      unlocated++;
      pending.push({ ...base, reasons: ["NO_GEOMETRY"] });
      continue;
    }
    if (!item || item.detail.result === "unknown") {
      unknown++;
      pending.push({ ...base, reasons: item?.detail.reason_codes ?? ["NO_DATA"] });
      continue;
    }
    const d = item.detail;
    if (d.result === "below") {
      below++;
      continue;
    }
    if (d.rain_flag === null || d.tide_flag === null) incomplete = true;
    features.push({
      type: "Feature",
      id: site.site_id,
      geometry: site.geometry!,
      properties: {
        ...d,
        display_name: site.display_name,
        street_name: site.street_name,
        from_name: site.from_name,
        to_name: site.to_name,
        revision: site.revision,
        longitude: site.anchor_lon!,
        latitude: site.anchor_lat!,
        catalog_source: site.evidence.source,
      },
    });
  }
  features.sort(
    (a, b) =>
      Number(b.properties.result === "both") - Number(a.properties.result === "both") ||
      a.id.localeCompare(b.id),
  );
  return {
    type: "FeatureCollection" as const,
    features,
    meta: {
      mode,
      window,
      run_id: runId,
      decision_at: iso(p.decision),
      valid_from: iso(p.start),
      valid_to: iso(p.end),
      rules_version: "4.1",
      status: status === "ready" && (unlocated || unknown || incomplete) ? ("partial" as const) : status,
      coverage: {
        catalog: sites.length,
        mapped: sites.length - unlocated,
        flagged: features.length,
        unknown,
        unlocated,
        below,
      },
      pending,
      notices,
      sources: ["Open-Meteo IFS", "Bản tin thủy văn", "OpenStreetMap contributors"],
    },
  };
}
export type FloodMap = ReturnType<typeof collection>;
