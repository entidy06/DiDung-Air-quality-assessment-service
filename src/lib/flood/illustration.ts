/** Deliberately isolated from both HTTP routes and benchmark data. */
import artifact from "../../../docs/reports/tide-d1-v2/final/model.json";
import catalog from "../../../docs/reports/flood-watch-v4/sites.json";
import { assess, period } from "./assessment";
import type { Forecast, Site, WindowName } from "./assessment";
import { collection } from "./collection";

export const demoCutoff = Date.parse("2026-11-09T12:00:00+07:00");

export const demoAreas: Record<string, { current: number; next: number }> = {
  "sai-gon": { current: 0.96, next: 0.50 },
  "ben-nghe": { current: 0.96, next: 0.50 },
  "ben-thanh": { current: 0.75, next: 0.88 },
  "thu-duc": { current: 0.12, next: 0.71 },
};

export function illustration(window: WindowName) {
  const p = period(demoCutoff, window);
  const sites = (catalog as Site[]).map((s) => ({
    ...s,
    reviewed_at: s.active ? "2026-11-01T00:00+07:00" : null,
    rain_sensitive: s.site_id === "T2" ? true : s.rain_sensitive,
    station_links: s.tide_sensitive
      ? [
          {
            station: "nha_be" as const,
            verified: true,
            source: "illustration",
            from: "2026-11-01T00:00+07:00",
            until: "2026-12-01T00:00+07:00",
          },
        ]
      : [],
  }));
  const forecasts: Forecast[] = [
    {
      station: "nha_be",
      source: "illustration",
      issued: "2026-11-09T09:06+07:00",
      data: {
        limits: [1.4, 1.5, 1.6],
        incomplete: [],
        peaks: [
          { at: "2026-11-09T13:15+07:00", level: 1.52 },
          { at: "2026-11-10T03:00+07:00", level: 1.5 },
          { at: "2026-11-10T17:00+07:00", level: 1.57 },
        ],
      },
    },
  ];
  const rows = sites
    .filter((s) => s.active)
    .map((site) => {
      const detail = assess(
        site,
        p,
        {
          run: null,
          slots: p.daily ? [0, 0, 1, 2, 3, 18, 0, 0] : [window === "current" ? 3 : 18],
          threshold: { mm: 14, days: 40, wet: 80, q: 0.9 },
        },
        forecasts,
        artifact.model,
      );
      return { site_id: site.site_id, revision: site.revision, detail };
    });
  return collection(window, p, sites, rows, "ready", "illustration", [], "illustration");
}
