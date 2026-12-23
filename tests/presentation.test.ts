import { afterEach, describe, expect, it, vi } from "vitest";
import { authPathForRole } from "@/lib/auth-navigation";
import { airPresentation, isOld, timeText } from "@/lib/api/presentation";
import { assess, period, type Rain, type Site } from "@/lib/flood/assessment";
import { localCutoff, localReplay } from "@/lib/flood/local-replay";
import { areaEstimates, closestArea } from "@/lib/flood/nearby";
import snapshot from "../docs/reports/flood-watch-v4/local-2026-12-13.json";
import catalog from "../docs/reports/flood-watch-v4/sites.json";
import { T0 } from "./fixtures/supabase";

afterEach(() => vi.useRealTimers());

describe("Flood V7 area pins", () => {
  const areas = [10.78, 10.779, 10.9].map((latitude, i) => ({ id: String(i), name: `Area ${i}`, longitude: 106.7, latitude }));
  it("takes the highest estimate within 1 km, including crossings and overlapping areas", () => {
    const items = areaEstimates(areas, [
      { coordinates: [[106.7, 10.78], [106.701, 10.78]], rawEstimate: 0.005 },
      { coordinates: [[106.68, 10.78], [106.72, 10.78]], rawEstimate: 0.0117 },
      { coordinates: [[106.699, 10.7895], [106.701, 10.7895]], rawEstimate: 0.9 },
    ]);
    expect(items.map(item => item.rawEstimate)).toEqual([0.0117, 0.0117, null]);
    expect(areaEstimates(areas, [])[0].rawEstimate).toBeNull();
    expect(areaEstimates(areas, [{ coordinates: [[106.7, 10.78], [106.7, 10.78]], rawEstimate: 0 }])[0].rawEstimate).toBe(0);
  });
  it("finds the closest catalog center only within 10 km", () => {
    expect(closestArea(areas, [106.7, 10.778])).toBe(areas[1]);
    expect(closestArea(areas, [106.7, 11])).toBeUndefined();
  });
});

describe("DiDung presentation and navigation", () => {
  it.each([
    [0, "good"], [50, "good"],
    [51, "moderate"], [100, "moderate"],
    [101, "sensitive"], [150, "sensitive"],
    [151, "unhealthy"], [200, "unhealthy"], [201, "unhealthy"], [300, "unhealthy"],
    [301, "unhealthy"], [500, "unhealthy"], [501, "unhealthy"],
  ])("TC-01-03 US AQI %i keeps its value and maps to %s", (value, level) => {
    expect(airPresentation(value)).toMatchObject({ value: String(value), level });
  });

  it("TC-01-03 missing AQI displays the explicit missing state", () => {
    expect(airPresentation(null)).toEqual({ value: "—", level: "missing", label: "Chưa có dữ liệu" });
  });

  it.each([
    { window: "current", slots: Array(8).fill(null), expected: null },
    { window: "next", slots: [], expected: null },
    { window: "tomorrow", slots: [], expected: null },
    { window: "tomorrow", slots: [null, null], expected: null },
    { window: "tomorrow", slots: [-1, NaN, Infinity], expected: null },
    { window: "tomorrow", slots: [null, 0], expected: 0 },
    { window: "tomorrow", slots: [null, 1, 3], expected: 3 },
  ] as const)("replay $window rain maximum for $slots is $expected", ({ window, slots, expected }) => {
    const p = period(localCutoff, window);
    const source: Rain = p.daily ? snapshot.daily : snapshot.short;
    const original = source.slots;
    try {
      source.slots = [...slots];
      expect(localReplay(window).rainMax).toBe(expected);
      expect(assess(catalog[0] as Site, p, source, [], null).rain_max_3h_mm).toBe(expected);
    } finally {
      source.slots = original;
    }
  });

  it.each([
    ["user", "/app?origin=test", "/app?origin=test"],
    ["user", "/admin", "/app"],
    ["user", "https://example.test", "/app"],
    ["admin", "/admin", "/admin"],
  ] as const)("TC-04-06 %s requesting %s lands at %s", (role, requested, expected) => {
    expect(authPathForRole(requested, role)).toBe(expected);
  });

  it("TC-09-01 renders the two distinct fixture timestamps in Vietnam time", () => {
    expect(timeText("2026-12-03T02:00:00.000Z")).toContain("09:00");
    expect(timeText("2026-12-03T02:45:00.000Z")).toContain("09:45");
    expect(timeText("2026-12-03T02:00:00.000Z")).toContain("UTC+7");
  });

  it("TC-10-01 treats data as stale only beyond three hours", () => {
    vi.useFakeTimers({ toFake: ["Date"] });
    vi.setSystemTime(new Date(T0));
    expect(isOld("2026-12-03T00:00:00.000Z")).toBe(false);
    expect(isOld("2026-12-02T23:59:59.000Z")).toBe(true);
  });

  it.each([null, "invalid-date"])("TC-10-05 does not invent a display time for %s", validAt => {
    expect(timeText(validAt)).toBe("Chưa có thời điểm dữ liệu");
  });
});
