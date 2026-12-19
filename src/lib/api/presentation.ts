import { aqiToLevel, AIR_QUALITY_LEVEL_LABEL } from "@/lib/air-quality";
import type { Metric, Numeric, Reading } from "./types";

export function numeric(value: Numeric | undefined): number | null {
  if (value === null || value === undefined || value === "") return null;
  const parsed = Number(value);
  return Number.isFinite(parsed) && parsed >= 0 ? parsed : null;
}
export function numberText(value: Numeric | undefined, digits = 1) {
  const parsed = numeric(value);
  return parsed === null ? "—" : new Intl.NumberFormat("vi-VN", { maximumFractionDigits: digits }).format(parsed);
}
export function timeText(value: string | null | undefined) {
  if (!value || !Number.isFinite(Date.parse(value))) return "Chưa có thời điểm dữ liệu";
  return new Intl.DateTimeFormat("vi-VN", { timeZone: "Asia/Ho_Chi_Minh", hour: "2-digit", minute: "2-digit", day: "2-digit", month: "2-digit", year: "numeric", hour12: false }).format(new Date(value)) + " · UTC+7";
}
export function airPresentation(value: Numeric | undefined) {
  const aqi = numeric(value);
  if (aqi === null) return { level: "missing", label: "Chưa có dữ liệu", value: "—" };
  const level = aqiToLevel(aqi);
  return { level, label: AIR_QUALITY_LEVEL_LABEL[level], value: numberText(aqi, 0) };
}
export function isOld(value: string | null | undefined) {
  return !!value && Number.isFinite(Date.parse(value)) && Date.now() - Date.parse(value) > 3 * 60 * 60 * 1000;
}
const hour = 3_600_000;
const clock = new Intl.DateTimeFormat("vi-VN", { timeZone: "Asia/Ho_Chi_Minh", hour: "2-digit", minute: "2-digit", hour12: false });
const day = new Intl.DateTimeFormat("vi-VN", { timeZone: "Asia/Ho_Chi_Minh", day: "2-digit", month: "2-digit" });
const date = new Intl.DateTimeFormat("vi-VN", { timeZone: "Asia/Ho_Chi_Minh", day: "2-digit", month: "2-digit", year: "numeric" });

export function chartPresentation(items: Reading[], range: { from: string; to: string } | null, metric: Metric, issueTime?: string | null) {
  const issued = Date.parse(issueTime ?? "");
  const first = range ? Date.parse(range.from) : issued + hour;
  const last = range ? Date.parse(range.to) : issued + 6 * hour;
  const sorted = items.filter(item => {
    const time = Date.parse(item.valid_at);
    return time >= first && time <= last && (range || (time - issued) % hour === 0);
  }).toSorted((a, b) => Date.parse(a.valid_at) - Date.parse(b.valid_at));
  const field = metric === "pm25" ? "pm2_5" : "us_aqi";
  const metricLabel = metric === "pm25" ? "PM2.5" : "US AQI";
  const unit = metric === "pm25" ? "µg/m³" : "";
  const step = metric === "pm25" ? 25 : 50;
  const values = sorted.map(item => numeric(item[field]));
  const max = Math.max(step, Math.ceil(Math.max(...values.filter((v): v is number => v !== null), 0) / step) * step);
  const xAt = (time: number) => 45 + (time - first) / (last - first) * 530;
  let previous = NaN;
  const points: { x: number; y: number; label: string }[] = [];
  const path = sorted.map((item, index) => {
    const value = values[index];
    if (value === null) return "";
    const time = Date.parse(item.valid_at);
    const x = xAt(time);
    const y = 165 - (value / max) * 130;
    points.push({ x, y, label: `${day.format(time)} ${clock.format(time)}: ${numberText(value)}${unit ? ` ${unit}` : ""}` });
    const segment = `${time - previous === hour ? "L" : "M"}${x.toFixed(1)} ${y.toFixed(1)}`;
    previous = time;
    return segment;
  }).join(" ");
  const intervals = range ? 4 : 5;
  const labels = points.length ? Array.from({ length: intervals + 1 }, (_, index) => {
    const time = first + (last - first) * index / intervals;
    return { x: range && index === intervals ? 565 : xAt(time), text: range ? `${day.format(time)} ${clock.format(time)}` : clock.format(time) };
  }) : [];
  const stamp = (time: number) => `${clock.format(time)} ${date.format(time)}`;
  return {
    path, points, labels, metricLabel,
    emptyText: !range && items.length && !Number.isFinite(issued)
      ? "Thời điểm phát hành không khả dụng. Không thể xác định khung dự báo +1 đến +6 giờ."
      : `Chưa có mốc ${metricLabel} trong khoảng thời gian này.`,
    description: `${range ? "Lịch sử" : "Dự báo"} ${metricLabel}, ${points.length} mốc có dữ liệu. Thời gian UTC+7. ${points.map(p => p.label).join("; ")}`,
    caption: `${metricLabel}${unit ? ` (${unit})` : ""} · Open-Meteo / CAMS`,
    timeLabel: range ? `Từ ${stamp(first)} đến ${stamp(last)} · UTC+7`
      : Number.isFinite(issued) ? `Phát hành lúc ${stamp(issued)} · UTC+7 · Dự báo +1 đến +6 giờ` : null,
  };
}
