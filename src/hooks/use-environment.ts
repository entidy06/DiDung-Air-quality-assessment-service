"use client";
import { useRouter } from "next/navigation";
import { useCallback, useMemo, useState } from "react";
import { useLocationStore } from "@/stores/location-store";
import { useApiResource } from "./use-api-resource";
import { airPresentation, chartPresentation, isOld, numberText, timeText } from "@/lib/api/presentation";
import type { AirReading, WeatherReading, Advisory, Metric, Series, Snapshot } from "@/lib/api/types";

export function useSelectedLocation() {
  const id = useLocationStore(state => state.selectedId);
  const locations = useLocationStore(state => state.locations);
  return { id, location: locations.find(item => item.id === id) };
}
export function useAirQuality() {
  const { id, location } = useSelectedLocation();
  const resource = useApiResource<AirReading>(id ? `/api/air-quality/current?locationId=${encodeURIComponent(id)}` : null);
  return { ...resource, locationName: location?.name ?? "Chưa chọn khu vực", air: airPresentation(resource.data?.us_aqi), pm: numberText(resource.data?.pm2_5), time: timeText(resource.data?.valid_at), stale: isOld(resource.data?.valid_at), source: resource.data?.source ?? "Open-Meteo / CAMS" };
}
export function useWeatherAtLocation(id: string, scope = "public") {
  const weather = useApiResource<WeatherReading>(id ? `/api/weather/current?locationId=${encodeURIComponent(id)}` : null, scope);
  const tiles = [
    { label: "Khả năng mưa", icon: "☂", value: numberText(weather.data?.precipitation_probability), unit: "%" },
    { label: "Độ ẩm", icon: "♧", value: numberText(weather.data?.relative_humidity), unit: "%" },
    { label: "Gió", icon: "≋", value: numberText(weather.data?.wind_speed), unit: " km/h" },
    { label: "Lượng mưa", icon: "☂", value: numberText(weather.data?.precipitation), unit: " mm" },
  ];
  return { weather, tiles, time: timeText(weather.data?.valid_at), stale: isOld(weather.data?.valid_at) };
}
export function useWeather() {
  const { id } = useSelectedLocation();
  const current = useWeatherAtLocation(id);
  const advice = useApiResource<Advisory>(id ? `/api/advisories/current?locationId=${encodeURIComponent(id)}` : null);
  return { ...current, advice, adviceTime: timeText(advice.data?.valid_at), adviceStale: isOld(advice.data?.valid_at) };
}
export function useAirTrend() {
  const { id, location } = useSelectedLocation();
  const [range, setRange] = useState<{ hours: number; from: string; to: string } | null>(null);
  const [metric, setMetric] = useState<Metric>("pm25");
  const period = range ? "history" : "forecast";
  function showHistory(hours = 24) {
    const end = Date.now();
    setRange({ hours, from: new Date(end - hours * 3_600_000).toISOString(), to: new Date(end).toISOString() });
  }
  const query = new URLSearchParams(range ? { from: range.from, to: range.to } : { anchor: "issue_time", hours: "6" });
  if (id) query.set("locationId", id);
  const resource = useApiResource<Series>(id ? `/api/air-quality/${period}?${query}` : null);
  return {
    ...resource, period, showHistory, showForecast: () => setRange(null), hours: range?.hours, metric, setMetric,
    locationName: location?.name,
    chart: chartPresentation(resource.data?.items ?? [], range, metric, resource.data?.issue_time),
  };
}
export function useMapSnapshot() {
  const router = useRouter();
  const resource = useApiResource<Snapshot>("/api/map/snapshot");
  const selectedId = useLocationStore(state => state.selectedId);
  const selectLocation = useLocationStore(state => state.select);
  const select = useCallback((id: string) => {
    selectLocation(id);
    router.push("/app");
  }, [selectLocation, router]);
  const items = useMemo(() => (resource.data?.items ?? []).map(item => ({ ...item, air: airPresentation(item.us_aqi), pm: numberText(item.pm2_5), time: timeText(item.valid_at), stale: isOld(item.valid_at) })), [resource.data]);
  return { ...resource, items, selectedId, select };
}
