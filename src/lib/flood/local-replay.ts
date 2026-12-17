import snapshot from "../../../docs/reports/flood-watch-v4/local-2026-12-13.json";
import catalog from "../../../docs/reports/flood-watch-v4/sites.json";
import { assess, period, SLOT, midnight, rainSummary } from "./assessment";
import type { Forecast, Site, WindowName } from "./assessment";
import { collection } from "./collection";

export const localCutoff = snapshot.decision;

// Keep station extrapolation separate from all road assessments, even in the replay.
export function localReplay(window: WindowName) {
  const p = period(localCutoff, window);
  const source = p.daily ? snapshot.daily : snapshot.short;
  const rain = {
    ...source,
    slots: p.daily ? source.slots : [source.slots[(p.start - midnight(p.start)) / SLOT] ?? null],
  };
  const forecasts = snapshot.forecasts as Forecast[];
  const sites = catalog as Site[];
  const rows = sites
    .filter((site) => site.active)
    .map((site) => ({
      site_id: site.site_id,
      revision: site.revision,
      detail: assess(site, p, site.zone_id === source.zone ? rain : { ...rain, slots: [] }, forecasts, null),
    }));
  return {
    map: collection(window, p, sites, rows, "ready", "local-20261213", [], "illustration"),
    estimates: p.daily ? snapshot.estimates : [],
    rainMax: rainSummary(rain.slots).max,
    threshold: rain.threshold.mm,
  };
}
