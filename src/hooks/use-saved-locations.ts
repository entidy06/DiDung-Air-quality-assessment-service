"use client";

import { useState } from "react";
import { apiRequest, ApiError } from "@/lib/api/client";
import { useLocationStore } from "@/stores/location-store";
import { useAccountMutation } from "./use-account";
import { useApiResource } from "./use-api-resource";
import { filterLocations } from "./use-location-search";

type SavedLocation = {
  id: string;
  location_id: string;
  location: { name: string; is_active: boolean } | null;
};

const path = "/api/me/locations";

async function writeSavedLocation(url: string, options: RequestInit) {
  try {
    await apiRequest(url, options);
  } catch (error) {
    if (!(error instanceof ApiError)) throw error;
    if (error.status === 409) throw new ApiError(409, "Bạn đã lưu khu vực này.");
    if (error.status === 404) throw new ApiError(404, "Không tìm thấy khu vực đã lưu.");
    if (error.status >= 500) throw new ApiError(error.status, "Không lưu được thay đổi. Hãy thử lại.");
    throw error;
  }
}

export function useSavedLocations(scope: string) {
  const locations = useLocationStore(state => state.locations);
  const catalogStatus = useLocationStore(state => state.status);
  const reloadCatalog = useLocationStore(state => state.load);
  const mutation = useAccountMutation(scope);
  const resource = useApiResource<SavedLocation[]>(path, scope, mutation.revision);
  const [editingId, setEditingId] = useState<string | null>(null);
  const [draftLocationId, setDraftLocationId] = useState("");
  const [expandedId, setExpandedId] = useState<string | null>(null);
  const [filter, setFilter] = useState("");
  const items = (resource.data ?? []).map(row => ({
    id: row.id,
    locationId: row.location_id,
    name: row.location?.name ?? "Khu vực",
    active: row.location?.is_active ?? false,
  }));

  const editing = items.find(item => item.id === editingId);
  const occupied = new Set(items.filter(item => item.id !== editingId).map(item => item.locationId));
  const options = locations.filter(location => !occupied.has(location.id));
  const locationId = options.some(location => location.id === draftLocationId) ? draftLocationId : "";
  const savingEnabled = resource.status === "ready" && catalogStatus === "ready" && !!locationId
    && locationId !== editing?.locationId;

  function cancel() {
    setEditingId(null);
    setDraftLocationId("");
  }

  function edit(id: string, locationId: string) {
    setEditingId(id);
    setDraftLocationId(locationId);
  }

  async function save() {
    if (!savingEnabled) return;
    const saved = await mutation.run(() => writeSavedLocation(editing ? `${path}/${editing.id}` : path, {
      method: editing ? "PATCH" : "POST",
      body: JSON.stringify({ location_id: locationId }),
    }), "Đã lưu khu vực.");
    if (saved) {
      cancel();
      setFilter("");
    }
  }

  async function remove(id: string) {
    const removed = await mutation.run(() => writeSavedLocation(`${path}/${id}`, { method: "DELETE" }), "Đã xóa khu vực.");
    if (removed && editingId === id) cancel();
    if (removed) setExpandedId(current => current === id ? null : current);
  }

  function toggleWeather(id: string) {
    setExpandedId(current => current === id ? null : id);
  }

  return { resource, mutation, items: filterLocations(items, filter), hasSaved: !!items.length, filter, setFilter,
    options, editing, locationId, setDraftLocationId, expandedId, toggleWeather,
    edit, cancel, save, remove, savingEnabled, catalogStatus, reloadCatalog };
}
