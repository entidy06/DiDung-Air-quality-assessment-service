"use client";

import { useRef } from "react";
import { Search } from "lucide-react";
import { LocationSearch } from "@/components/ui/location-search";
import { useWeatherAtLocation } from "@/hooks/use-environment";
import { useSavedLocations } from "@/hooks/use-saved-locations";

function SavedLocationWeather({ locationId, name, scope }: { locationId: string; name: string; scope: string }) {
  const { weather, tiles, time, stale } = useWeatherAtLocation(locationId, scope);
  return <>
    <h3>Thời tiết tại {name}</h3>
    {weather.status === "loading" && <p className="exp-saved-status" role="status">Đang tải thời tiết…</p>}
    {weather.status === "empty" && <p className="exp-saved-status">Chưa có dữ liệu thời tiết cho khu vực này.</p>}
    {weather.status === "error" && <p className="exp-saved-status exp-error" role="alert">Không tải được thời tiết. <button className="exp-saved-link" type="button" onClick={weather.reload}>Thử lại</button></p>}
    {weather.status === "unauthorized" && <p className="exp-saved-status exp-error" role="alert">Phiên đăng nhập đã hết hạn. Hãy đăng nhập lại.</p>}
    {weather.status === "ready" && <>
      <dl>{tiles.map(tile => <div key={tile.label}><dt>{tile.label}</dt><dd>{tile.value}{tile.value !== "—" && tile.unit}</dd></div>)}</dl>
      <p className="exp-saved-status">{weather.data?.source} · Hiệu lực {time}{stale && " · Dữ liệu cũ"}</p>
    </>}
  </>;
}

export function SavedLocationsCard({ scope }: { scope: string }) {
  const vm = useSavedLocations(scope);
  const locationSelect = useRef<HTMLInputElement>(null);
  const editorLabel = vm.editing ? `Sửa ${vm.editing.name}` : "Khu vực";

  return <section className="exp-card exp-raised exp-saved-card" id="app-saved-locations" aria-labelledby="exp-saved-title">
    <h2 id="exp-saved-title">Khu vực đã lưu</h2>
    {vm.resource.status === "loading" && <p className="exp-saved-status" role="status">Đang tải khu vực đã lưu…</p>}
    {vm.resource.status === "unauthorized" && <p className="exp-saved-status exp-error" role="alert">Phiên đăng nhập đã hết hạn. Hãy đăng nhập lại.</p>}
    {(vm.resource.status === "error" || vm.resource.status === "empty") && <p className="exp-saved-status exp-error" role="alert">
      Không tải được khu vực đã lưu. <button className="exp-saved-link" type="button" onClick={vm.resource.reload}>Thử lại</button>
    </p>}
    {vm.resource.status === "ready" && <>
      <div className="location-field exp-saved-filter">
        <Search size={18} aria-hidden="true" />
        <input type="search" aria-label="Tìm trong khu vực đã lưu" placeholder="Tìm trong khu vực đã lưu"
          value={vm.filter} onChange={event => vm.setFilter(event.target.value)} />
      </div>
      {vm.items.length ? <ul className="exp-saved-list">{vm.items.map(item => {
        const expanded = item.active && vm.expandedId === item.id;
        const weatherId = `exp-saved-weather-${item.id}`;
        return <li key={item.id}>
          {item.active ? <button className="exp-saved-place" type="button" aria-expanded={expanded} aria-controls={weatherId} onClick={() => vm.toggleWeather(item.id)}>
            {item.name}<span aria-hidden="true">{expanded ? "▴" : "▾"}</span>
          </button> : <div><strong>{item.name}</strong><span className="exp-saved-note">Không còn hỗ trợ</span></div>}
          <div className="exp-saved-actions">
            <button className="exp-saved-link" type="button" aria-label={`Sửa ${item.name}`} disabled={vm.mutation.pending || vm.catalogStatus !== "ready"} onClick={() => { vm.edit(item.id, item.locationId); locationSelect.current?.focus(); }}>Sửa</button>
            <button className="exp-saved-link exp-error" type="button" aria-label={`Xóa ${item.name}`} disabled={vm.mutation.pending} onClick={() => void vm.remove(item.id)}>Xóa</button>
          </div>
          {item.active && <div className="exp-saved-weather" id={weatherId} hidden={!expanded}>
            {expanded && <SavedLocationWeather locationId={item.locationId} name={item.name} scope={scope} />}
          </div>}
        </li>;
      })}</ul> : <p className="exp-saved-status" role="status">{vm.hasSaved ? "Không tìm thấy khu vực phù hợp." : "Bạn chưa lưu khu vực nào."}</p>}
      {vm.catalogStatus === "error" && <p className="exp-saved-status exp-error exp-saved-feedback" role="alert">
        Không tải được danh sách khu vực hỗ trợ. <button className="exp-saved-link" type="button" onClick={() => void vm.reloadCatalog()}>Thử lại</button>
      </p>}
      <form className="exp-saved-editor" onSubmit={event => { event.preventDefault(); void vm.save(); }}>
        <div className="exp-saved-picker">
          <label htmlFor="exp-saved-location">{editorLabel}</label>
          <LocationSearch id="exp-saved-location" inputRef={locationSelect} label={editorLabel} options={vm.options}
            placeholder={vm.catalogStatus === "loading" || vm.catalogStatus === "idle" ? "Đang tải khu vực…" : vm.editing ? "Tìm khu vực thay thế" : "Tìm khu vực để thêm"}
            onSearch={() => vm.setDraftLocationId("")}
            value={vm.locationId} onSelect={vm.setDraftLocationId} disabled={vm.mutation.pending || vm.catalogStatus !== "ready"} />
        </div>
        <button className="exp-button exp-primary exp-saved-action" type="submit" disabled={!vm.savingEnabled || vm.mutation.pending}>{vm.editing ? "Lưu thay đổi" : "Thêm khu vực"}</button>
        {vm.editing && <button className="exp-button exp-saved-action" type="button" disabled={vm.mutation.pending} onClick={vm.cancel}>Hủy</button>}
      </form>
    </>}
    {vm.mutation.pending && <p className="exp-saved-status exp-saved-feedback" role="status">Đang lưu thay đổi…</p>}
    {vm.mutation.error && <p className="exp-saved-status exp-error exp-saved-feedback" role="alert">{vm.mutation.error}</p>}
    {vm.mutation.message && <p className="exp-saved-status exp-saved-feedback" role="status">{vm.mutation.message}</p>}
  </section>;
}
