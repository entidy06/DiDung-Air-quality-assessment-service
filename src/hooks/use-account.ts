"use client";
import { useCallback, useEffect, useRef, useState } from "react";
import { useRouter } from "next/navigation";
import { useAuthStore } from "@/stores/auth-store";
import { useLocationStore } from "@/stores/location-store";
import { useApiResource } from "./use-api-resource";
import { ApiError, apiRequest, errorMessage } from "@/lib/api/client";
import { accountAvatar, accountName } from "@/lib/api/account";
import { numberText, timeText } from "@/lib/api/presentation";
import type { Metric, Notice, Notifications, Profile, Threshold } from "@/lib/api/types";

export function useAccountIdentity() {
  const { user, loading, generation, error } = useAuthStore();
  return { user, loading, error, scope: `${user?.id ?? "anonymous"}:${generation}` };
}
/** Scope-guard every mutation completion; old accounts cannot repopulate UI state. */
export function useAccountMutation(scope: string) {
  const [state, setState] = useState({ scope, pending: false, error: "", message: "", revision: 0 });
  const lock = useRef(false);
  const current = state.scope === scope ? state : { scope, pending: false, error: "", message: "", revision: 0 };
  const run = async (action: () => Promise<unknown>, success: string) => {
    if (lock.current) return false;
    lock.current = true;
    const auth = useAuthStore.getState();
    const captured = `${auth.user?.id ?? "anonymous"}:${auth.generation}`;
    if (captured !== scope || !auth.user) { lock.current = false; return false; }
    const stillCurrent = () => { const latest = useAuthStore.getState(); return `${latest.user?.id ?? "anonymous"}:${latest.generation}` === captured; };
    setState({ scope, pending: true, error: "", message: "", revision: current.revision });
    try {
      await action();
      if (!stillCurrent()) return false;
      setState({ scope, pending: false, error: "", message: success, revision: current.revision + 1 });
      return true;
    } catch (error) {
      if (stillCurrent()) setState({ scope, pending: false, error: errorMessage(error), message: "", revision: current.revision });
      return false;
    } finally { lock.current = false; }
  };
  return { ...current, run };
}

export function useThresholds(scope: string) {
  const user = useAuthStore(state => state.user);
  const locationId = useLocationStore(state => state.selectedId);
  const locations = useLocationStore(state => state.locations);
  const mutation = useAccountMutation(scope);
  const resource = useApiResource<Threshold[]>(user ? "/api/me/thresholds" : null, scope, mutation.revision);
  const [metric, setMetric] = useState<Metric>("aqi");
  const [value, setValue] = useState("100");
  const [editing, setEditing] = useState<Threshold | null>(null);
  const [validation, setValidation] = useState("");
  const cancel = () => { setEditing(null); setValue("100"); setMetric("aqi"); setValidation(""); };
  const edit = (row: Threshold) => { setEditing(row); setMetric(row.metric); setValue(String(row.threshold_value ?? "")); setValidation(""); };
  const save = async () => {
    const parsed = Number(value);
    if (!value.trim() || !Number.isFinite(parsed) || parsed <= 0 || parsed > 3000 || (metric === "aqi" && !Number.isInteger(parsed)) || (metric === "pm25" && Math.abs(parsed * 10 - Math.round(parsed * 10)) > 1e-7)) { setValidation("Nhập số dương hợp lệ (tối đa 3.000): AQI là số nguyên, PM2.5 theo bước 0,1."); return; }
    if (!editing && !locationId) { setValidation("Chọn khu vực trước khi lưu."); return; }
    setValidation("");
    const saved = await mutation.run(() => apiRequest(editing ? `/api/me/thresholds/${encodeURIComponent(editing.id)}` : "/api/me/thresholds", { method: editing ? "PATCH" : "POST", body: JSON.stringify(editing ? { threshold_value: parsed } : { location_id: locationId, metric, threshold_value: parsed }) }), "Đã lưu ngưỡng.");
    if (saved) cancel();
  };
  const toggle = (row: Threshold) => mutation.run(() => apiRequest(`/api/me/thresholds/${encodeURIComponent(row.id)}`, { method: "PATCH", body: JSON.stringify({ is_active: !row.is_active }) }), "Đã cập nhật trạng thái ngưỡng.");
  const remove = (row: Threshold) => mutation.run(() => apiRequest(`/api/me/thresholds/${encodeURIComponent(row.id)}`, { method: "DELETE" }), "Đã xóa ngưỡng.");
  const items = (resource.data ?? []).map(row => ({ ...row, locationName: locations.find(location => location.id === row.location_id)?.name ?? "Khu vực", metricLabel: row.metric === "aqi" ? "US AQI" : "PM2.5 (µg/m³)", value: numberText(row.threshold_value) }));
  return { resource, mutation, items, metric, setMetric, value, setValue, editing, validation, edit, cancel, save, toggle, remove, canSave: !!locationId || !!editing };
}
type Inbox = Notifications & { scope: string; more: boolean; toast?: Notice };

export function useNotifications(scope: string) {
  const signedIn = useAuthStore(state => !!state.user);
  const mutation = useAccountMutation(scope);
  const [feed, setFeed] = useState<Inbox>();
  const [failure, setFailure] = useState<{ scope: string; message: string; cursor?: Notice }>();
  const [loadingMore, setLoadingMore] = useState(false);
  const request = useRef<AbortController | null>(null);
  const current = feed?.scope === scope && signedIn ? feed : undefined;
  const load = useCallback(async (cursor?: Notice) => {
    if (!signedIn || request.current) return;
    const controller = new AbortController();
    request.current = controller;
    if (cursor) setLoadingMore(true);
    const query = cursor ? `?${new URLSearchParams({ before: cursor.created_at, beforeId: String(cursor.id) })}` : "";
    try {
      const page = await apiRequest<Notifications>(`/api/me/notifications${query}`, { signal: controller.signal });
      if (controller.signal.aborted) return;
      setFailure(undefined);
      setFeed(previous => {
        const old = previous?.scope === scope ? previous : undefined;
        const more = page.items.length === 50;
        if (!old) return { ...page, scope, more };
        if (cursor) return { ...old, items: [...old.items, ...page.items], more };
        // Only retain older pages when the refreshed page overlaps the loaded list.
        const last = old.items.findIndex(item => item.id === page.items.at(-1)?.id);
        const keep = more && last >= 0;
        const newest = page.items[0];
        const fresh = newest && !newest.is_read && !old.items.some(item => item.id === newest.id);
        return { ...page, scope, toast: fresh ? newest : old.toast,
          items: keep ? [...page.items, ...old.items.slice(last + 1)] : page.items,
          more: keep ? old.more : more };
      });
    } catch (error) {
      if (controller.signal.aborted) return;
      const unauthorized = error instanceof ApiError && error.status === 401;
      if (unauthorized) setFeed(undefined);
      setFailure({ scope, message: errorMessage(error), cursor: unauthorized ? undefined : cursor });
    } finally {
      if (request.current === controller) {
        request.current = null;
        setLoadingMore(false);
      }
    }
  }, [scope, signedIn]);

  useEffect(() => {
    if (!signedIn) return;
    const refresh = () => { if (!document.hidden) void load(); };
    refresh();
    const timer = window.setInterval(refresh, 30_000);
    document.addEventListener("visibilitychange", refresh);
    return () => {
      window.clearInterval(timer);
      document.removeEventListener("visibilitychange", refresh);
      request.current?.abort();
      request.current = null;
    };
  }, [load, signedIn]);

  const dismiss = useCallback(() => setFeed(old => old && { ...old, toast: undefined }), []);
  const toast = current?.toast;
  useEffect(() => {
    if (!toast) return;
    const timer = window.setTimeout(dismiss, 7000);
    return () => window.clearTimeout(timer);
  }, [toast, dismiss]);

  const markRead = async (id: string) => {
    const saved = await mutation.run(() => apiRequest(`/api/me/notifications/${encodeURIComponent(id)}/read`, { method: "PATCH" }), "Đã đánh dấu đã đọc.");
    if (!saved) return;
    request.current?.abort();
    setFeed(old => old?.scope === scope && old.items.some(item => item.id === id && !item.is_read)
      ? { ...old, unread_count: Math.max(0, old.unread_count - 1), toast: old.toast?.id === id ? undefined : old.toast,
          items: old.items.map(item => item.id === id ? { ...item, is_read: true } : item) }
      : old);
  };
  const error = failure?.scope === scope ? failure.message : null;
  const resource = { status: error ? "error" : current ? "ready" : "loading", error, reload: () => load(failure?.cursor) };
  const items = (current?.items ?? []).map(row => ({ ...row, time: timeText(row.created_at) }));
  return { resource, mutation, items, unread: current?.unread_count ?? 0, markRead, toast, dismiss,
    more: current?.more, loadingMore, loadMore: () => load(current?.items.at(-1)) };
}
export function useProfile(scope: string) {
  const router = useRouter();
  const user = useAuthStore(state => state.user);
  const mutation = useAccountMutation(scope);
  const resource = useApiResource<Profile>(user ? "/api/me" : null, scope, mutation.revision);
  const profile = resource.data?.id === user?.id ? resource.data : null;
  const name = user ? accountName(user, profile?.display_name) : "";
  const initializeFor = name && profile?.display_name === null ? profile.id : null;
  useEffect(() => {
    if (!initializeFor) return;
    // Keep the derived name on failure; a later visit can retry the NULL-only update.
    void apiRequest("/api/me", { method: "PATCH", body: JSON.stringify({ initializeFor }) }).catch(() => {});
  }, [initializeFor]);
  const username = name || "Tài khoản";
  const [draft, setDraft] = useState<string | null>(null);
  const [signOutError, setSignOutError] = useState("");
  const [signingOut, setSigningOut] = useState(false);
  const save = () => mutation.run(() => apiRequest("/api/me", { method: "PATCH", body: JSON.stringify({ display_name: (draft ?? resource.data?.display_name ?? "").trim() }) }), "Đã lưu tên hiển thị.");
  const signOut = async () => { setSigningOut(true); setSignOutError(""); const result = await useAuthStore.getState().signOut(); if (result.error) { setSignOutError(result.error); setSigningOut(false); return; } router.replace("/"); router.refresh(); };
  return { resource, mutation, displayName: draft ?? profile?.display_name ?? name, setDraft, save, signOut, signOutError, signingOut, email: user?.email ?? "",
    username, initial: Array.from(username)[0].toUpperCase(), avatar: user && accountAvatar(user) };
}
