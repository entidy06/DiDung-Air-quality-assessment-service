"use client";
import { useEffect, useRef, useState } from "react";
import type { Map as MapboxMap, Marker } from "mapbox-gl";
import type { useMapSnapshot } from "./use-environment";
import type { useFloodMap } from "./use-flood-map";
import type { MapLayerMouseEvent } from "mapbox-gl";
import { nearbyRadius } from "@/lib/flood/nearby";
type Items = ReturnType<typeof useMapSnapshot>["items"];
type Layer = Pick<ReturnType<typeof useFloodMap>, "active" | "pins" | "reference" | "ranking" | "windowName"> & {
  select: (id: string) => void; ml?: ReturnType<typeof useFloodMap>["ml"];
};
const emptyPins: Layer["pins"] = [];
export function useMapCanvas(
  items: Items,
  selectedId: string,
  select: (id: string) => void,
  flood: Layer = { active: false, pins: emptyPins, reference: undefined, ranking: false, windowName: "current", select },
) {
  const { active, pins: sites, select: choose, ranking, windowName } = flood;
  const { rows, center, areaName, chosen, select: selectRoad } = flood.ml ?? {};
  const selectedArea = useRef(chosen?.id);
  const areas = useRef(new Map<string, Marker>());
  const referenceId = flood.reference?.id;
  const selectedReference = useRef(referenceId);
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
      const instance = map.current;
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
        const air = document.createElement("div");
        const value = document.createElement("b");
        value.textContent = item.air.value;
        const label = document.createElement("span");
        label.className = item.air.level;
        label.textContent = item.air.level === "sensitive" ? "Nhạy cảm" : item.air.label;
        const index = document.createElement("span");
        index.append("US AQI ", value);
        air.append(index, label);
        const pm = document.createElement("div");
        const amount = document.createElement("b");
        amount.textContent = item.pm === "—" ? item.pm : `${item.pm} µg/m³`;
        pm.append("PM2.5", amount);
        const time = document.createElement("small");
        time.textContent = item.time + (item.stale ? " · Dữ liệu cũ" : "");
        const button = document.createElement("button");
        button.type = "button";
        button.textContent = "Chọn khu vực";
        button.addEventListener("click", () => select(item.location_id));
        content.className = "aqi-details";
        content.append(heading, air, pm, time, button);
        const popup = new mapbox.Popup({
          className: "aqi-popup", anchor: "bottom", maxWidth: "calc(100% - 64px)", focusAfterOpen: false,
        }).setDOMContent(content);
        const position = (pan: boolean) => {
          const element = popup.getElement();
          if (!element) return;
          const { clientWidth, clientHeight } = instance.getContainer();
          const { x, y } = instance.project(popup.getLngLat()).round();
          const half = element.offsetWidth / 2;
          // Reserve 12px at the edges, another 40px for controls and 38px for the marker.
          const dx = Math.max(half + 12, Math.min(x, clientWidth - half - 52)) - x;
          const dy = Math.min(clientHeight - 8, Math.max(y, element.offsetHeight + 38 + 12)) - y;
          if (pan && (dx || dy)) {
            instance.panBy([-dx, -dy], { duration: 0 });
            return;
          }
          element.style.visibility = x < 0 || x > clientWidth || y < 0 || y > clientHeight ? "hidden" : "";
          element.style.translate = `${dx}px ${dy}px`;
          element.toggleAttribute("data-shifted", !!(dx || dy));
        };
        const reposition = () => position(false);
        let restoring = item.location_id === selectedId;
        popup.on("open", () => {
          instance.on("move", reposition);
          instance.on("resize", reposition);
          position(!restoring);
          if (!restoring) button.focus({ preventScroll: true });
        });
        popup.on("close", () => {
          instance.off("move", reposition);
          instance.off("resize", reposition);
        });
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
          .setPopup(popup)
          .addTo(instance);
        if (restoring) {
          marker.togglePopup();
          restoring = false;
        }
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
    if (!active || !ready) return;
    map.current?.resize();
    fitted.current = false;
  }, [active, ready, ranking, windowName]);
  useEffect(() => {
    const instance = map.current;
    if (!active || !ranking || !ready || !instance || !center || !rows || !selectRoad || !flood.ml?.hasForecast) return;
    instance.resize();
    const pins = areas.current;
    let disposed = false;
    let user: Marker | undefined;
    let update: (() => void) | undefined;
    import("mapbox-gl").then(({ default: box }) => {
      if (disposed) return;
      const label = document.createElement("span");
      label.className = areaName ? "flood-user flood-center" : "flood-user";
      label.textContent = areaName ?? "Bạn";
      label.setAttribute("aria-label", areaName ? `Tâm khu vực ${areaName}` : "Vị trí của bạn");
      user = new box.Marker({ element: label, offset: [0, areaName ? 34 : 0] }).setLngLat(center).addTo(instance);
      instance.fitBounds(new box.LngLat(...center).toBounds(nearbyRadius), { padding: 38, maxZoom: 16, duration: 0 });
      if (!rows.length) return;
      update = () => {
        const { clientWidth, clientHeight } = instance.getContainer();
        const origin = instance.project(center);
        const labelRadius = label.offsetWidth / 2 + 26;
        const visible = new Map<string, { point: ReturnType<MapboxMap["project"]>; offset: number }>();
        let representative: string | undefined;
        // Trend returns highest first. Anchor each screen cluster at its highest estimate.
        for (const row of rows) {
          const point = instance.project(row.pin);
          if (point.x < 0 || point.y < 0 || point.x > clientWidth || point.y > clientHeight) continue;
          const nearLabel = areaName && Math.abs(point.x - origin.x) < labelRadius &&
            point.y > origin.y - 42 && point.y < origin.y + 74;
          const offset = nearLabel ? origin.y - point.y + (origin.y < 70 ? 78 : -45)
            : point.dist(origin) < 45 ? (point.y < 80 ? 52 : -52) : 0;
          let match: string | undefined;
          for (const [id, other] of visible) {
            if (point.dist(other.point) < 68 || Math.hypot(point.x - other.point.x, point.y + offset - other.point.y - other.offset) < 60) {
              match = id;
              break;
            }
          }
          if (match) {
            if (row.id === selectedArea.current) representative = match;
            continue;
          }
          visible.set(row.id, { point, offset });
          const pin = pins.get(row.id);
          if (pin) {
            pin.setOffset([0, offset]);
            pin.getElement().style.setProperty("--pin-offset", `${offset}px`);
            continue;
          }
          const button = document.createElement("button");
          button.type = "button";
          button.className = "flood-area";
          button.setAttribute("role", "button");
          button.setAttribute("aria-label", `${row.name} · ${row.probability} · Cao nhất trong cụm, chưa hiệu chỉnh`);
          button.setAttribute("aria-pressed", String(row.id === selectedArea.current));
          button.textContent = row.markerLabel;
          button.style.setProperty("--area-color", row.markerColor);
          button.style.setProperty("--pin-offset", `${offset}px`);
          button.style.color = row.darkText ? "var(--brown)" : "var(--cream)";
          button.onclick = () => selectRoad(row.id);
          pins.set(row.id, new box.Marker({ element: button, offset: [0, offset] }).setLngLat(row.pin).addTo(instance));
        }
        pins.forEach((pin, id) => {
          if (!visible.has(id)) {
            pin.remove();
            pins.delete(id);
          }
        });
        if (representative) selectRoad(representative);
      };
      instance.on("moveend", update);
      instance.on("resize", update);
      update();
    });
    return () => {
      disposed = true;
      if (update) {
        instance.off("moveend", update);
        instance.off("resize", update);
      }
      user?.remove();
      pins.forEach(pin => pin.remove());
      pins.clear();
    };
  }, [active, ready, ranking, center, areaName, rows, selectRoad, flood.ml?.hasForecast]);
  useEffect(() => {
    selectedArea.current = chosen?.id;
    areas.current.forEach((pin, id) => pin.getElement().setAttribute("aria-pressed", String(id === chosen?.id)));
  }, [chosen]);
  useEffect(() => {
    selectedReference.current = referenceId;
    container.current?.querySelectorAll<HTMLButtonElement>(".flood-pin.reference").forEach((pin) => {
      pin.setAttribute("aria-pressed", String(pin.dataset.site === referenceId));
    });
  }, [referenceId]);
  useEffect(() => {
    const instance = map.current;
    if (!ready || !instance || !active || !sites.length) return;
    const palette = getComputedStyle(document.documentElement);
    const features = sites.map((f) => ({
      type: "Feature" as const,
      geometry: f.geometry,
      properties: {
        site: f.id,
        stroke: f.style === "reference" ? "reference" : f.ridge ? "ridge" : "solid",
        color: palette
          .getPropertyValue(
            f.style === "both"
              ? "--crimson"
              : f.style === "tide"
                ? "--forest"
                : f.style === "rain"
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
    const strokes = ["reference", "solid", "ridge"];
    const layers = strokes.map((stroke) => `flood-${stroke}`);
    layers.forEach((id, i) => {
      instance.addLayer({
        id,
        type: "line",
        source: "flood-streets",
        filter: ["all", ["==", ["geometry-type"], "LineString"], ["==", ["get", "stroke"], strokes[i]]],
        layout: { "line-cap": "round", "line-join": "round" },
        paint: {
          "line-color": ["get", "color"],
          "line-width": strokes[i] === "reference" ? 4 : 8,
          ...(strokes[i] !== "solid" ? { "line-dasharray": [2, 2] } : {}),
        },
      });
      instance.on("click", id, onLine);
    });
    let disposed = false;
    const pins: Marker[] = [];
    import("mapbox-gl").then(({ default: box }) => {
      if (disposed) return;
      const bounds = new box.LngLatBounds();
      const centerLon = (Math.min(...sites.map((f) => f.longitude)) + Math.max(...sites.map((f) => f.longitude))) / 2;
      sites.forEach((f) => {
        const el = document.createElement("button");
        el.type = "button";
        el.className = "flood-pin " + f.style + (f.ridge ? " ridge" : "");
        el.textContent = f.code;
        el.setAttribute("aria-label", f.code + " · " + f.name);
        if (f.style === "reference") {
          el.dataset.site = f.id;
          el.dataset.side = f.longitude > centerLon ? "left" : "right";
          el.setAttribute("aria-pressed", String(f.id === selectedReference.current));
          const name = document.createElement("span");
          name.className = "flood-pin-label";
          name.textContent = f.name;
          el.append(name);
        }
        el.onclick = () => choose(f.id);
        pins.push(new box.Marker({ element: el }).setLngLat([f.longitude, f.latitude]).addTo(instance));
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
  }, [active, ready, sites, choose]);
  function focus(id: string) {
    choose(id);
    const g = sites.find((f) => f.id === id)?.geometry;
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
  return { container, error, configured: !!token, ready, focus };
}
