"use client";
import { useEffect, useMemo, useState } from "react";
import { clock, dateICT, period } from "@/lib/flood/assessment";
import type { WindowName } from "@/lib/flood/assessment";
import type { FloodMap, MapFeature } from "@/lib/flood/collection";
import { illustration } from "@/lib/flood/illustration";
import { localCutoff, localReplay } from "@/lib/flood/local-replay";
import { useApiResource } from "./use-api-resource";

const mode = process.env.NEXT_PUBLIC_FLOOD_MODE;
const demo = mode === "demo";
const replay = process.env.NODE_ENV === "development" && mode === "replay-20261213";
const offline = demo || replay;
const enabled = offline || mode === "live";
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
function present(f: MapFeature, index: number, daily: boolean) {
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

export function useFloodMap() {
  const [active, toggle] = useState(replay);
  const [now, setNow] = useState(() =>
    replay ? localCutoff : demo ? Date.parse("2026-11-09T12:00+07:00") : Date.now(),
  );
  function setActive(value: boolean) {
    if (value && !offline) setNow(Date.now());
    toggle(value);
  }
  const [windowName, setWindow] = useState<WindowName>(offline ? "tomorrow" : "current");
  const [selected, select] = useState("");
  const resource = useApiResource<FloodMap>(
    active && !offline ? "/api/map/flood?window=" + windowName : null,
  );
  const { reload } = resource;
  useEffect(() => {
    if (!active || offline) return;
    const refresh = () => {
      if (!document.hidden) {
        setNow(Date.now());
        reload();
      }
    };
    const snapshot = resource.data?.meta;
    const waiting =
      snapshot?.status !== "pending" &&
      (!snapshot?.run_id || Date.parse(snapshot.decision_at) < period(now, windowName).decision);
    const timer = waiting ? setTimeout(refresh, 60000) : undefined;
    const boundary = setTimeout(refresh, period(Date.now(), "current").end - Date.now() + 10);
    document.addEventListener("visibilitychange", refresh);
    return () => {
      clearTimeout(boundary);
      clearTimeout(timer);
      document.removeEventListener("visibilitychange", refresh);
    };
  }, [active, reload, windowName, resource.data, now]);
  const local = useMemo(() => (replay && active ? localReplay(windowName) : null), [active, windowName]);
  const data = useMemo(
    () => local?.map ?? (demo && active ? illustration(windowName) : resource.data),
    [local, active, windowName, resource.data],
  );
  const meta = data?.meta;
  const items = useMemo(
    () => data?.features.map((f, i) => present(f, i, windowName === "tomorrow")) ?? [],
    [data, windowName],
  );
  const chosen = items.find((v) => v.id === selected) ?? items[0];
  const choices = useMemo(() => {
    return (["current", "next", "tomorrow"] as const).map((id) => {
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
  const replaySummary =
    local &&
    [
      local.estimates.length ? "Đỉnh triều ngày 13/12/2026 theo Ridge V2 (ngoài mùa huấn luyện)." : "",
      ...local.estimates.map(
        (s) =>
          (s.station === "phu_an" ? "Phú An" : "Nhà Bè") +
          " " +
          number(s.ridge, 3) +
          " m (bản tin " +
          number(s.high, 3) +
          " m).",
      ),
      "Mưa vùng tối đa " +
        number(local.rainMax, 1) +
        " mm/3 giờ, ngưỡng " +
        number(local.threshold, 1) +
        " mm.",
      "Chưa xác minh được trạm đại diện cho từng đường.",
    ]
      .filter(Boolean)
      .join(" ");
  const status =
    replaySummary ||
    (meta?.status === "pending"
      ? "Dự báo ngày mai có từ 12:00."
      : meta?.status === "unavailable"
        ? "Chưa có phiên dự báo hợp lệ."
        : (resource.error ??
          (!meta
            ? "Đang tải dự báo…"
            : !items.length
              ? meta.status === "partial"
                ? "Chưa đủ dữ liệu để đánh giá tất cả vị trí."
                : "Chưa ghi nhận tín hiệu theo tiêu chí đang dùng."
              : "")));
  return {
    enabled,
    active,
    setActive,
    windowName,
    setWindow,
    choices,
    data,
    chosen,
    select,
    demo,
    status,
    others: items.filter((v) => v !== chosen),
    count: items.length,
    unlocated: meta?.coverage.unlocated ?? 0,
    pending: meta?.pending.map((v) => v.name + " · " + text(v.reasons)) ?? [],
    notices: meta?.notices.map((a) => ({ ...a, period: time(a.from) + " – " + time(a.until) })) ?? [],
    stamp:
      meta && meta.run_id ? (replay ? "Phát lại · Chốt " : "Chốt ") + time(meta.decision_at) : "Giờ Việt Nam",
  };
}
