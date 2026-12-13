"use client";
import { useEffect, useRef, useState } from "react";
import type { Map as MapboxMap, Marker } from "mapbox-gl";
import type { useMapSnapshot } from "./use-environment";
import type { FloodMap } from "@/lib/flood/collection";
import type { MapLayerMouseEvent } from "mapbox-gl";
type Items = ReturnType<typeof useMapSnapshot>["items"];
type Layer = { active: boolean; data: FloodMap | null; select: (id: string) => void };
export function useMapCanvas(
  items: Items,
  selectedId: string,
  select: (id: string) => void,
  flood: Layer = { active: false, data: null, select },
) {
  const { active, data, select: choose } = flood;
  const fitted = useRef(false);
  const previous = useRef<{ center: [number, number]; zoom: number } | null>(null);
  const container = useRef<HTMLDivElement>(null);
  const map = useRef<MapboxMap | null>(null);
  const markers = useRef<Marker[]>([]);
  const [error, setError] = useState("");
  const [ready, setReady] = useState(false);
  const token = process.env.NEXT_PUBLIC_MAPBOX_TOKEN;
  useEffect(() => {
    if (!token || !container.current) return;
    let cancelled = false;
    import("mapbox-gl")
      .then(({ default: mapbox }) => {
        if (cancelled || !container.current) return;
        const instance = new mapbox.Map({
          container: container.current,
          accessToken: token,
          style: "mapbox://styles/mapbox/light-v11",
          center: [106.7, 10.78],
          zoom: 9,
        });
        map.current = instance;
        instance.addControl(new mapbox.NavigationControl());
        instance.on("load", () => {
          if (!cancelled) setReady(true);
        });
        instance.on("error", () => {
          if (!cancelled) setError("Không tải được bản đồ. Bạn vẫn có thể dùng danh sách khu vực bên dưới.");
        });
      })
      .catch(() => {
        if (!cancelled) setError("Trình duyệt không khởi tạo được bản đồ. Hãy dùng danh sách khu vực.");
      });
    return () => {
      cancelled = true;
      map.current?.remove();
      map.current = null;
    };
  }, [token]);
  useEffect(() => {
    if (!ready || !map.current || active) return;
    let cancelled = false;
    import("mapbox-gl").then(({ default: mapbox }) => {
      if (cancelled || !map.current) return;
      markers.current.forEach((marker) => marker.remove());
      markers.current = [];
      const palette = getComputedStyle(document.documentElement);
      for (const item of items) {
        const longitude = Number(item.longitude),
          latitude = Number(item.latitude);
        if (!Number.isFinite(longitude) || !Number.isFinite(latitude)) continue;
        const content = document.createElement("div");
        const heading = document.createElement("strong");
        heading.textContent = item.name;
        const text = document.createElement("p");
        text.textContent = `US AQI ${item.air.value} · ${item.air.label}. PM2.5 ${item.pm} µg/m³. ${item.time}${item.stale ? " · Dữ liệu cũ" : ""}`;
        const button = document.createElement("button");
        button.type = "button";
        button.className = "button small";
        button.textContent = "Chọn khu vực";
        button.addEventListener("click", () => select(item.location_id));
        content.append(heading, text, button);
        const colorToken =
          item.air.level === "unhealthy"
            ? "--crimson"
            : item.air.level === "sensitive"
              ? "--orange"
              : item.air.level === "moderate"
                ? "--butter"
                : item.air.level === "missing"
                  ? "--brown"
                  : "--olive";
        const marker = new mapbox.Marker({ color: palette.getPropertyValue(colorToken).trim() })
          .setLngLat([longitude, latitude])
          .setPopup(new mapbox.Popup().setDOMContent(content))
          .addTo(map.current);
        if (item.location_id === selectedId) marker.togglePopup();
        markers.current.push(marker);
      }
    });
    return () => {
      cancelled = true;
      markers.current.forEach((marker) => marker.remove());
      markers.current = [];
    };
  }, [items, ready, selectedId, select, active]);

  useEffect(() => {
    const instance = map.current;
    if (!instance || !ready) return;
    instance.resize();
    if (active) {
      previous.current = { center: instance.getCenter().toArray(), zoom: instance.getZoom() };
    } else {
      fitted.current = false;
      if (previous.current) instance.jumpTo(previous.current);
    }
  }, [active, ready]);
  useEffect(() => {
    const instance = map.current;
    if (!ready || !instance || !active || !data?.features.length) return;
    const palette = getComputedStyle(document.documentElement);
    const features = data.features.map((f) => ({
      type: f.type,
      geometry: f.geometry,
      properties: {
        site: f.id,
        ridge: f.properties.tide_basis === "ridge_only",
        color: palette
          .getPropertyValue(
            f.properties.result === "both"
              ? "--crimson"
              : f.properties.result === "tide"
                ? "--forest"
                : f.properties.result === "rain"
                  ? "--orange"
                  : "--brown",
          )
          .trim(),
      },
    }));
    instance.addSource("flood-streets", { type: "geojson", data: { type: "FeatureCollection", features } });
    const onLine = (event: MapLayerMouseEvent) => {
      const id = event.features?.[0]?.toJSON().properties?.site;
      if (id) choose(id);
    };
    const layers = ["flood-solid", "flood-ridge"];
    layers.forEach((id, i) => {
      instance.addLayer({
        id,
        type: "line",
        source: "flood-streets",
        filter: ["all", ["==", ["geometry-type"], "LineString"], ["==", ["get", "ridge"], i === 1]],
        layout: { "line-cap": "round", "line-join": "round" },
        paint: {
          "line-color": ["get", "color"],
          "line-width": 8,
          ...(i ? { "line-dasharray": [2, 2] } : {}),
        },
      });
      instance.on("click", id, onLine);
    });
    let disposed = false;
    const pins: Marker[] = [];
    import("mapbox-gl").then(({ default: box }) => {
      if (disposed) return;
      const bounds = new box.LngLatBounds();
      data.features.forEach((f, i) => {
        const d = f.properties;
        const el = document.createElement("button");
        el.type = "button";
        el.className = "flood-pin " + d.result + (d.tide_basis === "ridge_only" ? " ridge" : "");
        el.textContent = String(i + 1);
        el.setAttribute("aria-label", d.display_name);
        el.onclick = () => choose(f.id);
        pins.push(new box.Marker({ element: el }).setLngLat([d.longitude, d.latitude]).addTo(instance));
        const pts = f.geometry.type === "Point" ? [f.geometry.coordinates] : f.geometry.coordinates;
        pts.forEach(([lon, lat]) => bounds.extend([lon, lat]));
      });
      if (!fitted.current) {
        instance.fitBounds(bounds, { padding: 48, maxZoom: 15, duration: 0 });
        fitted.current = true;
      }
    });
    return () => {
      disposed = true;
      pins.forEach((pin) => pin.remove());
      if (!map.current) return;
      layers.forEach((id) => {
        instance.off("click", id, onLine);
        if (instance.getLayer(id)) instance.removeLayer(id);
      });
      if (instance.getSource("flood-streets")) instance.removeSource("flood-streets");
    };
  }, [active, ready, data, choose]);
  function focus(id: string) {
    choose(id);
    const g = data?.features.find((f) => f.id === id)?.geometry;
    if (!map.current || !g) return;
    if (g.type === "Point") map.current.jumpTo({ center: [g.coordinates[0], g.coordinates[1]], zoom: 15 });
    else {
      const xs = g.coordinates.map((v) => v[0]),
        ys = g.coordinates.map((v) => v[1]);
      map.current.fitBounds([Math.min(...xs), Math.min(...ys), Math.max(...xs), Math.max(...ys)], {
        padding: 48,
        maxZoom: 16,
        duration: 0,
      });
    }
  }
  return { container, error, configured: !!token, focus };
}
