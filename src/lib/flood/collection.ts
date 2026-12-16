import { iso, located, verifiedLinks } from "./assessment";
import type { Advisory, Detail, Geometry, Period, Site, WindowName } from "./assessment";

export type StationReview = NonNullable<Site["station_review"]> & {
  status: "verified" | "estimated" | "unknown";
  sensitive: boolean;
};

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
  mode: "live" | "illustration" | "local" = "live",
) {
  const features: MapFeature[] = [];
  const stationReviews: Record<string, StationReview> = {};
  const pending: { site_id: string; name: string; reasons: string[] }[] = [];
  const references: {
    id: string; name: string; segment: string | null; geometry: Geometry;
    longitude: number; latitude: number; afterCutoff: boolean; reasons: string[]; context?: Detail;
  }[] = [];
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
    if (mode === "local" && site.station_review) {
      const links = verifiedLinks(site, p);
      const verified = (links.find((link) => link.station === item?.detail.station_id) ?? links[0])?.station;
      const station = verified ?? site.station_review.station;
      stationReviews[site.site_id] = {
        ...site.station_review, station, sensitive: site.tide_sensitive === true,
        status: verified ? "verified" : station ? "estimated" : "unknown",
      };
    }
    if (!item || item.detail.result === "unknown") {
      unknown++;
      const reasons = item?.detail.reason_codes ?? ["NO_DATA"];
      pending.push({ ...base, reasons });
      // Catalogue geometry is display-only, even when reviewed after the decision time.
      references.push({
        id: site.site_id, name: site.geometry!.type === "LineString" ? site.street_name : site.display_name,
        segment: site.from_name && site.to_name ? `Từ ${site.from_name} đến ${site.to_name}` : null,
        geometry: site.geometry!, longitude: site.anchor_lon!, latitude: site.anchor_lat!,
        afterCutoff: Date.parse(site.reviewed_at!) > p.decision, reasons,
        ...(mode === "local" && item ? { context: item.detail } : {}),
      });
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
      ...(Object.keys(stationReviews).length ? { stationReviews } : {}),
      references: references.sort((a, b) => b.latitude - a.latitude || a.id.localeCompare(b.id)),
      notices,
      sources: ["Open-Meteo IFS", "Bản tin thủy văn", "OpenStreetMap contributors"],
    },
  };
}
export type FloodMap = ReturnType<typeof collection>;
