"use client";
import { useEffect, useMemo, useRef, useState } from "react";
import { useLocationStore } from "@/stores/location-store";
import { clock, dateICT, period } from "@/lib/flood/assessment";
import type { WindowName } from "@/lib/flood/assessment";
import type { MapFeature, StationReview } from "@/lib/flood/collection";
import type { NearbyRanking } from "@/lib/flood/segments";
import { minimumEstimate, nearbySegments, outsideNetwork, type Point } from "@/lib/flood/nearby";
import { demoCutoff, demoSegments } from "@/lib/flood/illustration";
import { localCutoff, localReplay } from "@/lib/flood/local-replay";
import { useApiResource } from "./use-api-resource";

const mode = process.env.NEXT_PUBLIC_FLOOD_MODE;
const demo = mode === "demo";
const replay = process.env.NODE_ENV === "development" && mode === "replay-20261213";
const offline = demo || replay;
const localMode = process.env.NODE_ENV === "development" && mode === "local";
const ranking = demo || mode === "live" || localMode;
const enabled = replay || ranking;
const labels: Record<string, string> = {
  NO_GEOMETRY: "Chờ định vị",
  NO_STATION_LINK: "Chưa xác minh trạm đại diện",
  NO_RAIN_LINK: "Chưa xác minh tác động mưa",
  NO_THRESHOLD: "Chưa đủ lịch sử tính ngưỡng",
  MISSING_RAIN: "Thiếu dữ liệu mưa",
  MISSING_BULLETIN: "Thiếu bản tin",
  NO_PEAK: "Không ghi đỉnh trong khung",
  NO_LIMITS: "Thiếu mốc báo động",
  INCOMPLETE_PEAKS: "Thiếu dữ liệu đỉnh",
  BELOW_I: "Đỉnh dưới báo động I",
  NO_DATA: "Chưa có dữ liệu",
  RAIN_P90: "Mưa đạt ngưỡng vùng",
  OFFICIAL_PEAK: "Đỉnh đạt mốc tại trạm",
  RIDGE_ONLY: "Triều do mô hình ước tính",
};
const text = (codes: string[]) => codes.map((c) => labels[c] ?? c).join(" · ");
const number = (value: number | null, digits: number) =>
  value === null
    ? "—"
    : value.toLocaleString("vi-VN", { maximumFractionDigits: digits, minimumFractionDigits: digits });
const short = (time: number) => dateICT(time).slice(5).split("-").reverse().join("/");
const time = (s: string) =>
  clock(Date.parse(s)) + " · " + dateICT(Date.parse(s)).split("-").reverse().join("/");
const position = (point: number[]) => point[1].toFixed(7) + "° B, " + point[0].toFixed(7) + "° Đ";
const referenceCode = (i: number) => i < 26 ? String.fromCharCode(65 + i) : `R${i + 1}`;
function stationInfo(review?: StationReview) {
  if (!review) return null;
  const name = review.station === "phu_an" ? "Phú An" : "Nhà Bè";
  if (review.status === "verified")
    return { title: `Trạm đã xác minh · ${name}`, detail: "Liên kết có hiệu lực trong khung dự báo." };
  const shore = review.waterway && review.shore_m !== null
    ? `${review.waterway} · Cách bờ ${number(review.shore_m, 0)} m. ` : "";
  if (review.status === "estimated") {
    const route = review.sensitive && review.route;
    return {
      title: `Trạm tham khảo · ${name}`, detail: shore + "Liên kết ước tính, không dùng để cảnh báo.",
      connection: route && `Kết nối trên bản đồ: ${route.names.join(" · ")}.`,
      control: route && route.control === "kenh_te" ? "Kiểm soát triều tại Kênh Tẻ." : null,
      operation: route && (route.control === "kenh_te"
        ? "Chưa có dữ liệu đóng mở cống trong khung giờ này."
        : "Chưa đủ dữ liệu về công trình trên tuyến này."),
    };
  }
  return {
    title: "Chưa xác định trạm đại diện",
    detail: shore + (!review.sensitive ? "Chưa xác minh tác động của triều tại vị trí này."
      : review.reason === "shore_over_500m" || (review.shore_m !== null && review.shore_m > 500) ? "Ngoài phạm vi rà soát 500 m."
      : "Chưa đủ căn cứ kết nối với trạm."),
  };
}
function present(f: MapFeature, index: number, daily: boolean, review?: StationReview) {
  const d = f.properties,
    g = f.geometry;
  const line = g.type === "LineString" ? g.coordinates : null;
  const linked = d.stations.find((s) => s.station === d.station_id);
  const station = linked?.station === "phu_an" ? "Phú An" : "Nhà Bè";
  const kind =
    d.result === "both"
      ? daily
        ? "Mưa và triều trong ngày"
        : "Mưa và triều"
      : d.result === "rain"
        ? "Mưa"
        : d.result === "tide"
          ? "Triều"
          : "Bản tin chính thức";
  const ridgeOnly = d.tide_basis === "ridge_only";
  const amount = daily ? d.rain_max_3h_mm : d.rain_3h_mm;
  const peaks = linked?.peaks.map((v) => number(v.level, 3) + " m lúc " + clock(Date.parse(v.at))).join(", ");
  return {
    id: f.id,
    stationInfo: stationInfo(review),
    num: index + 1,
    street: line ? d.street_name : d.display_name,
    name: d.display_name,
    kind,
    style: d.result + (ridgeOnly ? " ridge" : ""),
    segment: line ? "Từ " + d.from_name + " đến " + d.to_name : null,
    coord: (line ? "Điểm trên đoạn · " : "") + position([d.longitude, d.latitude]),
    ends: line ? position(line[0]) + " → " + position(line[line.length - 1]) : null,
    rain: amount === null ? "Thiếu dữ liệu" : number(amount, 1) + " mm / 3 giờ",
    rainInfo: [
      ...d.rain_windows,
      d.p90_mm === null ? "Chưa có ngưỡng" : "Ngưỡng " + number(d.p90_mm, 1) + " mm",
    ].join(" · "),
    tideTitle: linked ? (daily ? "Đỉnh ngày" : "Đỉnh triều") + " · " + station : "Triều tại điểm",
    tide: !linked
      ? "Chưa đủ căn cứ"
      : daily
        ? number(d.raw_daily_max_m, 3) +
          " m" +
          (d.ridge_daily_max_m === null ? "" : " → " + number(d.ridge_daily_max_m, 3) + " m")
        : peaks || labels[linked.reason],
    tideInfo: !linked
      ? "Chưa xác minh trạm đại diện"
      : !daily
        ? labels[linked.reason]
        : d.ridge_daily_max_m !== null
          ? "Bản tin gốc → Ridge V2"
          : d.model === "outside_season"
            ? "V2 ngoài mùa đã học"
            : "Bản tin gốc · V2 chưa khả dụng",
    note: [
      ridgeOnly ? "Triều do mô hình ước tính." : "",
      daily && d.result === "both" ? "Hai tín hiệu cùng ngày có thể xảy ra khác giờ." : "",
      demo && linked ? "Liên hệ trạm với đường ở đây là giả định." : "",
    ]
      .filter(Boolean)
      .join(" "),
    detail: text(d.reason_codes),
    source: d.catalog_source,
    run: d.rain_run ? time(d.rain_run) : null,
    stations: d.stations.map((s) => ({
      id: s.station,
      source: demo ? null : s.source,
      description:
        (s.station === "phu_an" ? "Phú An" : "Nhà Bè") +
        (s.linked ? "" : " (chỉ tham khảo)") +
        " · " +
        time(s.issued) +
        " · " +
        (s.peaks.map((v) => number(v.level, 3) + " m lúc " + clock(Date.parse(v.at))).join(", ") ||
          labels[s.reason]) +
        (s.grade ? " · BĐ " + ["", "I", "II", "III"][s.grade] : ""),
    })),
  };
}

const percent = new Intl.NumberFormat("vi-VN", { maximumFractionDigits: 4 });
const midpoint = (1 + minimumEstimate) / 2;
const causes = { rain: "Mưa", tide: "Triều cường", both: "Mưa, triều cường" };

function useRankedSegments(enabled: boolean, now: number, windowName: WindowName) {
  const { locations, status: catalogStatus, load } = useLocationStore();
  const [locationId, setLocationId] = useState("");
  const area = locations.find(item => item.id === locationId);
  const [device, setDevice] = useState<Point | null>(null);
  const [gps, setGps] = useState<"idle" | "loading" | "failed">("idle");
  const request = useRef(0);
  const [selected, select] = useState("");
  const p = period(now, windowName);
  function chooseArea(id: string) {
    request.current++;
    setLocationId(id);
    setDevice(null);
    setGps("idle");
    select("");
  }
  function locate() {
    if (!navigator.geolocation) return setGps("failed");
    const pending = ++request.current;
    setGps("loading");
    navigator.geolocation.getCurrentPosition(({ coords }) => {
      if (pending !== request.current) return;
      setDevice([coords.longitude, coords.latitude]);
      setLocationId("");
      setGps("idle");
      select("");
    }, () => {
      if (pending === request.current) setGps("failed");
    }, { enableHighAccuracy: true, timeout: 15000, maximumAge: 0 });
  }
  const areaParam = area ? `&locationId=${encodeURIComponent(area.id)}` : "";
  const resource = useApiResource<NearbyRanking>(enabled && !demo && (device || area) && !p.daily
    ? `/api/map/flood?ranking=1&model=trend&nearby=1&window=${windowName}${areaParam}` : null, "segments", p.decision);
  const data = resource.data?.start === p.start && resource.data.decision === p.decision ? resource.data : null;
  const demoCenter = useMemo<Point | null>(() => {
    if (!demo || !area || !area.longitude || !area.latitude) return null;
    const lon = Number(area.longitude), lat = Number(area.latitude);
    return Math.abs(lon) <= 180 && Math.abs(lat) <= 90 ? [lon, lat] : null;
  }, [area]);
  const center = device ?? demoCenter ?? data?.center ?? null;
  const nearby = useMemo(() => {
    if (!center) return [];
    const items = demo && windowName !== "tomorrow" ? demoSegments(windowName) : data?.items;
    return items ? nearbySegments(items, center) : [];
  }, [data, center, windowName]);
  const rows = useMemo(() => nearby.filter(r => r.rawEstimate >= minimumEstimate).map(r => {
    const name = r.road.replace(/(^|\s)\p{L}/gu, s => s.toUpperCase());
    const estimate = percent.format(100 * r.rawEstimate);
    const shade = (r.rawEstimate - midpoint) / (1 - midpoint);
    return {
      id: r.id, pin: r.pin,
      name: /^(\d+$|Số |[A-Z]\d)/.test(name) ? `Đường ${name}` : name,
      markerLabel: r.rawEstimate >= 0.995 && r.rawEstimate < 1 ? "<100%" : `${Math.round(100 * r.rawEstimate)}%`,
      markerColor: `color-mix(in srgb, var(--${shade < 0 ? "olive" : "crimson"}) ${Math.min(1, Math.abs(shade)) * 100}%, var(--butter))`,
      darkText: shade >= -0.76 && shade <= 0.4,
      probability: estimate === "100" && r.rawEstimate < 1 ? "<100%" : `${estimate}%`,
      cause: r.historicalCause ? causes[r.historicalCause] : "Chưa rõ nguyên nhân",
    };
  }), [nearby]);
  const chosen = rows.find(r => r.id === selected) ?? rows[0];
  const status = gps === "failed" ? "Không lấy được vị trí. Chọn khu vực hoặc kiểm tra quyền định vị rồi thử lại." :
    gps === "loading" ? "Đang lấy vị trí…" : !device && !area ? "Chọn khu vực hoặc dùng vị trí của bạn để xem nguy cơ ngập." :
    demo ? (center ? "" : "Không xác định được tọa độ khu vực.") : resource.error ??
    (resource.status === "loading" ? "Đang tải dự báo…" : !data ? "Chưa có dự báo cho khung giờ này." : "");
  return {
    thresholdLabel: `${minimumEstimate * 100}%`, midpointLabel: `${midpoint * 100}%`,
    hasForecast: (demo || !!data) && !!center,
    outside: demo ? !nearby.length : data?.covered === false || !!(center && outsideNetwork(center)),
    locations, locationId, areaName: area?.name, catalogStatus, reloadCatalog: load, chooseArea,
    rows, chosen, select, center, locate, status, reload: resource.reload, locating: gps === "loading", usingDevice: !!device,
    waiting: !demo && !!(device || area) && !data && resource.status !== "unauthorized",
  };
}

export function useFloodMap() {
  const [active, toggle] = useState(enabled);
  const [now, setNow] = useState(() =>
    replay ? localCutoff : demo ? demoCutoff : Date.now(),
  );
  function setActive(value: boolean) {
    if (value && !offline) setNow(Date.now());
    toggle(value);
  }
  const [windowName, setWindow] = useState<WindowName>(replay ? "tomorrow" : "current");
  const [selected, select] = useState("");
  const [showReferences, setShowReferences] = useState(true);
  const ml = useRankedSegments(active && ranking, now, windowName);
  const { reload, waiting } = ml;
  useEffect(() => {
    if (!active || offline) return;
    const refresh = () => {
      if (!document.hidden) {
        setNow(Date.now());
        reload();
      }
    };
    const timer = waiting ? setTimeout(refresh, 15000) : undefined;
    const boundary = setTimeout(refresh, period(Date.now(), "current").end - Date.now() + 10);
    document.addEventListener("visibilitychange", refresh);
    return () => {
      clearTimeout(boundary);
      clearTimeout(timer);
      document.removeEventListener("visibilitychange", refresh);
    };
  }, [active, reload, windowName, now, waiting]);
  const local = useMemo(() => (replay && active ? localReplay(windowName) : null), [active, windowName]);
  const data = local?.map;
  const meta = data?.meta;
  const items = useMemo(
    () => data?.features.map((f, i) => present(f, i, windowName === "tomorrow", data.meta.stationReviews?.[f.id])) ?? [],
    [data, windowName],
  );
  const references = useMemo(() => (meta?.references ?? []).map((r, i) => {
    const d = r.context;
    const info = stationInfo(meta?.stationReviews?.[r.id]);
    const detail = [text(info ? r.reasons.filter(code => code !== "NO_STATION_LINK") : r.reasons)];
    if (d && d.rain_max_3h_mm !== null) {
      detail.push(`${meta?.window === "tomorrow" ? "Mưa vùng cao nhất" : "Mưa vùng"} ${number(d.rain_max_3h_mm, 1)} mm / 3 giờ`);
      if (d.p90_mm !== null) detail.push(`Ngưỡng ${number(d.p90_mm, 1)} mm`);
    }
    for (const s of d?.stations ?? []) {
      if (s.high !== null) detail.push(`Đỉnh tại trạm ${s.station === "phu_an" ? "Phú An" : "Nhà Bè"} ${number(s.high, 2)} m`);
    }
    return { ...r, code: referenceCode(i), coord: position([r.longitude, r.latitude]),
      detail: detail.filter(Boolean).join(" · "), stationInfo: info };
  }), [meta]);
  const activeReference = showReferences && references.find((r) => r.id === selected);
  const chosen = activeReference ? undefined : items.find((v) => v.id === selected) ?? items[0];
  const reference = activeReference || (showReferences && !chosen
    ? references.find((r) => r.context?.rain_run) ?? references[0] : undefined);
  const pins = useMemo(() => [
    ...(data?.features ?? []).map((f, i) => ({
      id: f.id, geometry: f.geometry, name: f.properties.display_name, code: String(i + 1),
      longitude: f.properties.longitude, latitude: f.properties.latitude,
      style: f.properties.result, ridge: f.properties.tide_basis === "ridge_only",
    })),
    ...(showReferences ? references.map((r) => ({ ...r, style: "reference", ridge: false })) : []),
  ], [data, references, showReferences]);
  const choices = useMemo(() => {
    return (["current", "next", "tomorrow"] as const).filter(id => !ranking || id !== "tomorrow").map((id) => {
      const { start, end } = period(now, id);
      return {
        id,
        label:
          replay && id === "tomorrow"
            ? "Cả ngày · " + short(start)
            : id === "tomorrow"
              ? "Ngày mai · " + short(start)
              : clock(start) +
                " – " +
                clock(end) +
                (replay || dateICT(end) !== dateICT(now) ? " · " + short(end) : ""),
      };
    });
  }, [now]);
  const replayMetrics = local && [
    { label: windowName === "tomorrow" ? "Mưa vùng cao nhất / 3 giờ" : "Mưa vùng trong 3 giờ",
      value: local.rainMax === null ? labels.MISSING_RAIN : number(local.rainMax, 1) + " mm",
      detail: "Ngưỡng " + number(local.threshold, 1) + " mm" },
    ...local.estimates.map((s) => ({ label: (s.station === "phu_an" ? "Phú An" : "Nhà Bè") + " · V2",
      value: number(s.ridge, 3) + " m", detail: "Bản tin " + number(s.high, 3) + " m" })),
  ];
  const status =
    (meta?.status === "pending"
      ? "Dự báo ngày mai có từ 12:00."
      : meta?.status === "unavailable"
        ? "Chưa có phiên dự báo hợp lệ."
        : (!meta
            ? "Đang tải dự báo…"
            : !items.length
              ? meta.status === "partial"
                ? "Chưa đủ dữ liệu để kết luận nguy cơ ngập"
                : "Chưa ghi nhận tín hiệu theo tiêu chí đang dùng."
              : ""));
  return {
    enabled, ranking, ml,
    active,
    setActive,
    windowName,
    setWindow,
    choices,
    data,
    chosen,
    pins, references, reference, showReferences, setShowReferences, replayMetrics,
    select,
    demo,
    status: ranking ? ml.status : status,
    others: items.filter((v) => v !== chosen),
    count: items.length,
    unlocated: meta?.coverage.unlocated ?? 0,
    pending: meta?.pending.filter((v) => v.reasons.includes("NO_GEOMETRY")).map((v) => v.name) ?? [],
    notices: meta?.notices.map((a) => ({ ...a, period: time(a.from) + " – " + time(a.until) })) ?? [],
    stamp: demo ? "Chốt 12:00 · 09/11/2026" : meta?.run_id ? "Phát lại · Chốt " + time(meta.decision_at) : "Giờ Việt Nam",
  };
}
