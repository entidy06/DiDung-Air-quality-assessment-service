import { NextResponse } from "next/server";
import { ITEM_UNAVAILABLE } from "./client";

const UUID = /^[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}$/i;
const ZONED_TIMESTAMP = /^(\d{4}-\d{2}-\d{2})T((?:[01]\d|2[0-3]):[0-5]\d)(?::([0-5]\d)(?:\.(\d{1,6}))?)?(Z|[+-]\d{2}:[0-5]\d)$/;

export function badRequest(error: string) {
  return NextResponse.json({ error }, { status: 400 });
}

// PA4 TC-T-04: 401 cho mục không thuộc phiên hiện tại. Không phân biệt "của người khác"
// với "không tồn tại" để không lộ ID nào đang có thật. Mã lỗi giúp client tách khỏi 401 do hết phiên.
export function notOwned() {
  return NextResponse.json({
    error: "Mục này không còn tồn tại hoặc không thuộc tài khoản của bạn.",
    code: ITEM_UNAVAILABLE,
  }, { status: 401 });
}

export function isLocationId(value: unknown): value is string {
  return typeof value === "string" && UUID.test(value);
}

export function isRowId(value: string) {
  const digits = value.replace(/^0+/, "");
  return /^[1-9]\d{0,18}$/.test(digits)
    && (digits.length < 19 || digits <= "9223372036854775807");
}

export function cappedPositiveInteger(value: string | null, fallback: number, max: number) {
  if (value === null) return fallback;
  if (!/^\d+$/.test(value)) return null;
  const number = Number(value);
  return number > 0 ? Math.min(number, max) : null;
}

export function utcTimestamp(value: string) {
  const parts = ZONED_TIMESTAMP.exec(value);
  if (!parts) return null;

  const [, date, time, second = "00", fraction = "", zone] = parts;
  const calendarDay = new Date(`${date}T00:00:00Z`);
  const instant = new Date(`${date}T${time}:${second}${zone}`);
  if (!Number.isFinite(calendarDay.getTime()) || !Number.isFinite(instant.getTime())
    || calendarDay.toISOString().slice(0, 10) !== date || date.startsWith("0000-")) {
    return null;
  }

  // Fixed-width UTC strings retain PostgreSQL's microseconds and sort chronologically.
  const utc = instant.toISOString();
  if (utc.length !== 24 || utc.startsWith("0000-")) return null;
  return `${utc.slice(0, 19)}.${fraction.padEnd(6, "0")}Z`;
}

export async function readJsonObject(request: Request): Promise<Record<string, unknown> | null> {
  try {
    const body: unknown = await request.json();
    if (typeof body !== "object" || body === null || Array.isArray(body)) return null;
    return body as Record<string, unknown>;
  } catch {
    return null;
  }
}

export function isThresholdValue(metric: unknown, value: unknown): value is number {
  if (typeof value !== "number" || !Number.isFinite(value) || value <= 0 || value > 3000) return false;
  if (metric === "aqi") return Number.isInteger(value);
  if (metric !== "pm25" || value < 0.1) return false;
  if (Number.isInteger(value)) return true;
  const tenths = value * 10;
  return Math.abs(tenths - Math.round(tenths)) <= 1e-7;
}
