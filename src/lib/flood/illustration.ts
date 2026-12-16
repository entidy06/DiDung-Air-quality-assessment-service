/** Deliberately isolated from both HTTP routes and benchmark data. */
import artifact from "../../../docs/reports/tide-d1-v2/final/model.json";
import catalog from "../../../docs/reports/flood-watch-v4/sites.json";
import { assess, period } from "./assessment";
import type { Forecast, Site, WindowName } from "./assessment";
import { collection } from "./collection";
import type { NearbyRanking } from "./segments";

export const demoCutoff = Date.parse("2026-11-09T12:00:00+07:00");

// V7 geometry and matched IRD history. Only the two sets of estimates are fictional.
const samples: (Omit<NearbyRanking["items"][number], "rawEstimate"> & { current: number; next: number })[] = [
  { id: "11c21eae6b8b1844a01a", road: "điện biên phủ", historicalCause: "both", current: 0.96, next: 0.50,
    coordinates: [[106.7134918, 10.8012672], [106.7136588, 10.801235], [106.713904, 10.8011582]] },
  { id: "0acde927d2583f99d5eb", road: "châu văn liêm", historicalCause: "rain", current: 0.75, next: 0.88,
    coordinates: [[106.6588462, 10.7520833], [106.6588612, 10.752014]] },
  { id: "233d08ee26e803b2444e", road: "nguyễn lương bằng", historicalCause: "tide", current: 0.54, next: 0.71,
    coordinates: [[106.7304902, 10.7146585], [106.7303291, 10.7149373], [106.7303029, 10.7149827]] },
  { id: "62b3a5d8f72effd1e744", road: "trương văn ngư", historicalCause: "rain", current: 0.62, next: 0.83,
    coordinates: [[106.7531431, 10.85054], [106.7533898, 10.8503356], [106.7538088, 10.8499886]] },
];

export function demoSegments(window: "current" | "next") {
  return samples.map(item => ({ ...item, rawEstimate: item[window] }))
    .sort((a, b) => b.rawEstimate - a.rawEstimate);
}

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
