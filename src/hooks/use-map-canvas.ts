"use client";
import { useEffect, useRef, useState } from "react";
import type { Map as MapboxMap, Marker } from "mapbox-gl";
import type { useMapSnapshot } from "./use-environment";
import type { useFloodMap } from "./use-flood-map";
import type { MapLayerMouseEvent } from "mapbox-gl";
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
  const { locations, chosen, chooseArea } = flood.ml ?? {};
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
        const button = document.createElement("button");
        button.type = "button";
        button.textContent = "Chọn khu vực";
        button.addEventListener("click", () => select(item.location_id));
        content.className = "aqi-details";
        content.append(heading, air, pm);
        if (item.stale) {
          const warning = document.createElement("small");
          warning.textContent = "Dữ liệu cũ";
          content.append(warning);
        }
        content.append(button);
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
    if (!active || !ranking || !ready || !instance || !locations?.length || !chooseArea) return;
    instance.resize();
    const pins: Marker[] = [];
    let disposed = false;
    import("mapbox-gl").then(({ default: box }) => {
      if (disposed) return;
      for (const area of locations) {
        const button = document.createElement("button");
        button.type = "button";
        button.className = area.probability ? "flood-area" : "flood-area missing";
        button.setAttribute("role", "button");
        button.setAttribute("aria-label", `${area.name} · ${area.probability ? "Có dự báo" : area.label}`);
        button.onclick = event => {
          event.stopPropagation();
          chooseArea(area.id);
        };
        pins.push(new box.Marker({ element: button, anchor: "bottom" })
          .setLngLat([area.longitude, area.latitude]).addTo(instance));
      }
    });
    return () => {
      disposed = true;
      pins.forEach(pin => pin.remove());
    };
  }, [active, ready, ranking, locations, chooseArea]);
  useEffect(() => {
    const instance = map.current;
    if (!active || !ranking || !ready || !instance || !chosen || !chooseArea) return;
    let disposed = false;
    let popup: import("mapbox-gl").Popup | undefined;
    import("mapbox-gl").then(({ default: box }) => {
      if (disposed) return;
      const content = document.createElement("div");
      content.className = "flood-details";
      const heading = document.createElement("strong");
      heading.textContent = chosen.name;
      content.append(heading, chosen.label);
      if (chosen.probability) {
        const value = document.createElement("b"), note = document.createElement("small");
        value.textContent = chosen.probability;
        note.textContent = chosen.note;
        content.append(value, note);
      }
      const center: [number, number] = [chosen.longitude, chosen.latitude];
      popup = new box.Popup({ className: "aqi-popup flood-popup", anchor: "bottom", offset: 32,
        maxWidth: "calc(100% - 64px)", focusAfterOpen: false }).setLngLat(center).setDOMContent(content).addTo(instance);
      popup.on("close", () => { if (!disposed) chooseArea(""); });
      const height = instance.getContainer().clientHeight;
      const y = Math.min(height - 8, Math.max(height * 0.67, (popup.getElement()?.offsetHeight ?? 0) + 40));
      instance.easeTo({ center, offset: [-20, y - height / 2], duration: 0 });
    });
    return () => { disposed = true; popup?.remove(); };
  }, [active, ranking, ready, chosen, chooseArea]);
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
