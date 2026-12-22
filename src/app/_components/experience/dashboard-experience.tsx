"use client";

import { useEffect, useId } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import Image from "next/image";
import { LocationSearch } from "@/components/ui/location-search";
import { dashboardPages, legacyDashboardPath } from "@/lib/dashboard-navigation";
import { useAccountIdentity, useNotifications, useProfile, useThresholds } from "@/hooks/use-account";
import { useAirQuality, useAirTrend, useMapSnapshot, useWeather } from "@/hooks/use-environment";
import { useLocationStore } from "@/stores/location-store";
import { useMapCanvas } from "@/hooks/use-map-canvas";
import { useFloodMap } from "@/hooks/use-flood-map";
import { FloodControls, FloodPanel } from "./flood-panel";
import { SavedLocationsCard } from "./saved-locations-card";

function Status({ status, error, empty = "Chưa có dữ liệu cho khu vực này.", reload }: { status: string; error: string | null; empty?: string; reload?: () => void }) {
  if (status === "ready") return null;
  const message = status === "loading" || status === "idle" ? "Đang tải dữ liệu…" : status === "empty" ? empty : status === "unauthorized" ? "Phiên đăng nhập đã hết hạn. Hãy đăng nhập lại." : error ?? "Không tải được dữ liệu.";
  return <p className={`exp-status${status === "error" || status === "unauthorized" ? " exp-error" : ""}`} role={status === "error" || status === "unauthorized" ? "alert" : "status"}>{message}{status === "error" && reload && <>{" "}<button type="button" onClick={reload}>Thử lại</button></>}</p>;
}

function LocationSelect() {
  const { locations, selectedId, select, status, error, load } = useLocationStore();
  return <div className="exp-location-control">
    <label htmlFor="exp-location">Khu vực đang xem</label>
    <LocationSearch id="exp-location" label="Khu vực đang xem" options={locations} value={selectedId} onSelect={select}
      placeholder={status === "loading" || status === "idle" ? "Đang tải khu vực…" : locations.length ? "Tìm khu vực" : "Chưa có khu vực"}
      disabled={status !== "ready" || !locations.length} />
    {status === "error" && <p className="exp-status exp-error" role="alert">{error} <button type="button" onClick={() => void load()}>Thử lại</button></p>}
  </div>;
}

function AirCard() {
  const vm = useAirQuality();
  return <section className="exp-card exp-raised" aria-labelledby="exp-air-title">
    <h2 id="exp-air-title">Chất lượng không khí</h2>
    <Status status={vm.status} error={vm.error} reload={vm.reload} />
    {vm.status === "ready" && <><div className="exp-aqi-main"><strong data-level={vm.air.level}>{vm.air.value}</strong><div><span className="exp-aqi-pill" data-level={vm.air.level}>{vm.air.label}</span><p>US AQI · ước tính mô hình</p></div></div><p className="exp-data-label">PM2.5 {vm.pm}{vm.pm !== "—" && " µg/m³"} · {vm.source} · Dữ liệu mô hình · hiệu lực {vm.time}{vm.stale && " · Dữ liệu cũ"}</p></>}
  </section>;
}

function WeatherCard() {
  const vm = useWeather();
  return <section className="exp-card exp-raised" aria-labelledby="exp-weather-title"><h2 id="exp-weather-title">Thời tiết tại khu vực</h2>
    <Status status={vm.weather.status} error={vm.weather.error} reload={vm.weather.reload} />
    {vm.weather.status === "ready" && <><div className="exp-weather-stats">{vm.tiles.map(tile => <div className="exp-inset" key={tile.label}><span>{tile.label}</span><b>{tile.value}{tile.value !== "—" && tile.unit}</b></div>)}</div><p className="exp-data-label">{vm.weather.data?.source} · hiệu lực {vm.time}{vm.stale && " · Dữ liệu cũ"}</p></>}
  </section>;
}

function TrendCard() {
  const vm = useAirTrend();
  const id = useId();
  const { chart } = vm;
  const forecast = vm.period === "forecast";
  const color = forecast ? "var(--orange)" : "var(--olive)";
  return <section className="exp-card exp-raised exp-trend-card" aria-labelledby="exp-trend-title"><h2 id="exp-trend-title">{chart.metricLabel} theo giờ</h2>
    <div className="exp-trend-controls">
      <div className="exp-segmented" role="group" aria-label="Khoảng thời gian"><button type="button" aria-pressed={!forecast} onClick={() => vm.showHistory(vm.hours)}>Lịch sử</button><button type="button" aria-pressed={forecast} onClick={vm.showForecast}>Dự báo</button></div>
      <div className="exp-segmented" role="group" aria-label="Chỉ số"><button type="button" aria-pressed={vm.metric === "aqi"} onClick={() => vm.setMetric("aqi")}>US AQI</button><button type="button" aria-pressed={vm.metric === "pm25"} onClick={() => vm.setMetric("pm25")}>PM2.5</button></div>
      {!forecast && <div className="exp-segmented" role="group" aria-label="Khoảng lịch sử">
        {[24, 48, 168].map(hours => <button type="button" key={hours} aria-pressed={vm.hours === hours} onClick={() => vm.showHistory(hours)}>{hours === 168 ? "7 ngày" : `${hours} giờ`}</button>)}
      </div>}
    </div>
    <Status status={vm.status} error={vm.error} empty={chart.emptyText} reload={vm.reload} />
    {vm.status === "ready" && (chart.points.length ? <>
      <svg className="exp-live-chart" viewBox="0 0 600 230" role="img" aria-labelledby={`${id}-title`} aria-describedby={`${id}-desc`}>
        <title id={`${id}-title`}>Xu hướng {chart.metricLabel}</title><desc id={`${id}-desc`}>{chart.description}</desc>
        <path d="M45 35H580M45 100H580M45 165H580" fill="none" stroke="var(--sage)" />
        <path d={chart.path} fill="none" stroke={color} strokeWidth="4" strokeDasharray={forecast ? "8 7" : "none"} strokeLinecap="round" />
        {chart.points.map(point => <circle key={point.x} cx={point.x} cy={point.y} r={forecast ? 5 : 2} fill={color}><title>{point.label}</title></circle>)}
        {chart.labels.map(label => <text key={label.x} x={label.x} y="215" textAnchor="middle" fill="var(--brown)" fontSize="12">{label.text}</text>)}
      </svg>
      <p className="exp-data-label">{chart.caption} · {vm.locationName}<br />Dữ liệu mô hình, không phải số đo tại địa chỉ.</p>
      <p className="exp-data-label exp-issue-time">{chart.timeLabel}</p>
    </> : <p className="exp-status" role="status">{chart.emptyText}</p>)}
  </section>;
}

function AdviceCard() {
  const vm = useWeather();
  return <section className="exp-card exp-raised" aria-labelledby="exp-advice-title"><h2 id="exp-advice-title">Lời gợi ý</h2><Status status={vm.advice.status} error={vm.advice.error} empty="Chưa có lời gợi ý cho khu vực này." reload={vm.advice.reload} />
    {vm.advice.status === "ready" && vm.advice.data && <div className="exp-advice"><h3>{vm.advice.data.summary}</h3><p>{vm.advice.data.action}</p>{vm.advice.data.note && <p>{vm.advice.data.note}</p>}</div>}
    <p className="exp-data-label">{vm.advice.data ? `Hiệu lực ${vm.adviceTime}${vm.adviceStale ? " · Dữ liệu cũ" : ""} · AI: ${vm.advice.data.model}. ` : ""}Gợi ý tổng quát, không thay thế tư vấn y tế.</p>
  </section>;
}

function MapCard() {
  const vm = useMapSnapshot();
  const flood = useFloodMap();
  const areas = flood.active && flood.ranking;
  const hideMap = areas && !flood.ml.hasForecast;
  const { container, error, configured, ready, focus } = useMapCanvas(vm.items, vm.selectedId, vm.select, flood);
  return <section className={"exp-card exp-raised"+(flood.enabled?" flood-card":"")} id="app-map" aria-labelledby="exp-map-title">
    <div className={flood.enabled?"flood-row":undefined}><h2 id="exp-map-title">{flood.active ? "Nguy cơ ngập" : "Bản đồ khu vực"}</h2>
      {flood.enabled && <div className="flood-tabs" aria-label="Lớp bản đồ">
        <button type="button" aria-pressed={!flood.active} onClick={()=>flood.setActive(false)}>AQI</button>
        <button type="button" aria-pressed={flood.active} onClick={()=>flood.setActive(true)}>Nguy cơ ngập</button>
      </div>}
    </div>
    {flood.active ? <FloodControls vm={flood}/> : <><LocationSelect /><Status status={vm.status} error={vm.error} reload={vm.reload} /></>}
    {configured ? <div className="exp-map-canvas" hidden={hideMap} ref={container} aria-label={flood.active?"Bản đồ nguy cơ ngập":"Bản đồ AQI tại TP.HCM"} /> : !hideMap && <p className="exp-status">{areas?"Chưa cấu hình Mapbox.":flood.active?"Chưa cấu hình Mapbox. Xem danh sách đường bên dưới.":"Chưa cấu hình token Mapbox. Bạn vẫn có thể chọn khu vực bằng danh sách phía trên."}</p>}
    {!hideMap && error && <p className="exp-status exp-error" role="alert">{areas?"Không tải được bản đồ nguy cơ ngập.":error}</p>}
    {flood.active?<FloodPanel vm={flood} focus={focus} mapReady={ready && !error}/>:<p className="exp-data-label">Open-Meteo / CAMS · Dữ liệu mô hình. Nhiều khu vực có thể cùng giá trị AQI.</p>}
  </section>;
}

function ThresholdCard({ scope }: { scope: string }) {
  const vm = useThresholds(scope);
  return <section className="exp-card exp-raised" id="app-thresholds" aria-labelledby="dashboard-title"><Status status={vm.resource.status} error={vm.resource.error} empty="Bạn chưa lưu ngưỡng nào." reload={vm.resource.reload} />
    {vm.resource.status === "ready" && (!vm.items.length ? <p className="exp-status">Bạn chưa lưu ngưỡng nào.</p> : <ul className="exp-threshold-list">{vm.items.map(item => <li key={item.id}><div><strong>{item.metricLabel}</strong><span>{item.locationName} · {item.is_active ? "Đang bật" : "Đang tắt"}</span></div><b>{item.value}</b><button type="button" onClick={() => vm.edit(item)}>Sửa</button><button type="button" onClick={() => void vm.toggle(item)} disabled={vm.mutation.pending}>{item.is_active ? "Tắt" : "Bật"}</button><button type="button" onClick={() => void vm.remove(item)} disabled={vm.mutation.pending}>Xóa</button></li>)}</ul>)}
    <form className="exp-threshold-form" onSubmit={event => { event.preventDefault(); void vm.save(); }}><label>Chỉ số<select value={vm.metric} onChange={event => vm.setMetric(event.target.value as "aqi" | "pm25")} disabled={!!vm.editing || vm.mutation.pending}><option value="aqi">US AQI</option><option value="pm25">PM2.5 (µg/m³)</option></select></label><label>Ngưỡng<input type="number" min={vm.metric === "aqi" ? 1 : 0.1} max={3000} step={vm.metric === "aqi" ? 1 : 0.1} value={vm.value} onChange={event => vm.setValue(event.target.value)} disabled={vm.mutation.pending} required /></label><button className="exp-button exp-primary" type="submit" disabled={!vm.canSave || vm.mutation.pending}>{vm.editing ? "Lưu thay đổi" : "Thêm ngưỡng"}</button>{vm.editing && <button className="exp-button" type="button" onClick={vm.cancel}>Hủy</button>}</form>
    {(vm.validation || vm.mutation.error) && <p className="exp-status exp-error" role="alert">{vm.validation || vm.mutation.error}</p>}{vm.mutation.message && <p className="exp-status" role="status">{vm.mutation.message}</p>}
  </section>;
}

function NotificationsCard({ scope }: { scope: string }) {
  const vm = useNotifications(scope);
  return <section className="exp-card exp-raised exp-notifications-card" id="app-notifications" aria-labelledby="dashboard-title">
    <Status status={vm.resource.status} error={vm.resource.error} empty="Bạn chưa có thông báo nào." reload={vm.resource.reload} />
    {vm.resource.status === "ready" && <>
      <p className="exp-notifications-summary">{vm.unread} chưa đọc</p>
      {!vm.items.length ? <p className="exp-status">Bạn chưa có thông báo nào.</p> : <ul className="exp-threshold-list">{vm.items.map(notice => <li key={notice.id}><div><strong>{notice.title}</strong><span>{notice.body} · {notice.time}</span></div>{notice.is_read ? <span>Đã đọc</span> : <><span className="exp-notice-badge">Chưa đọc</span><button type="button" onClick={() => void vm.markRead(notice.id)} disabled={vm.mutation.pending}>Đánh dấu đã đọc</button></>}</li>)}</ul>}
    </>}
    {vm.mutation.error && <p className="exp-status exp-error" role="alert">{vm.mutation.error}</p>}{vm.mutation.message && <p className="exp-status" role="status">{vm.mutation.message}</p>}
  </section>;
}

export function DashboardExperience({ page }: { page: typeof dashboardPages[number] }) {
  const router = useRouter();
  const auth = useAccountIdentity();
  const profile = useProfile(auth.scope);
  const overview = page.href === "/app";
  useEffect(() => {
    if (!overview) return;
    const followLegacyLink = () => {
      const path = legacyDashboardPath(window.location.hash);
      if (path) router.replace(path + window.location.search);
    };
    followLegacyLink();
    window.addEventListener("hashchange", followLegacyLink);
    return () => window.removeEventListener("hashchange", followLegacyLink);
  }, [overview, router]);
  const location = useLocationStore(state => state.locations.find(item => item.id === state.selectedId));
  useEffect(() => { if (!auth.loading && !auth.user) router.replace("/auth"); }, [auth.loading, auth.user, router]);
  if (auth.loading || !auth.user) return <main id="main-content" className="exp-wrap"><p className="exp-status">Đang kiểm tra phiên đăng nhập…</p></main>;
  return <main id="main-content" className="exp-app-shell">
    <aside className="exp-sidebar" data-lenis-prevent="">
      <Link className="exp-brand" href="/app">DiDung</Link>
      <nav aria-label="Điều hướng khu vực riêng">
        {dashboardPages.map(({ href, label }) => <Link key={href} href={href} aria-current={page.href === href ? "page" : undefined}>{label}</Link>)}
      </nav>
      <div className="exp-sidebar-bottom">
        <span className="exp-avatar" aria-hidden="true">{profile.initial}
          {profile.avatar && <Image key={`${auth.scope}:${profile.avatar}`} src={profile.avatar} alt="" width={44} height={44}
            unoptimized referrerPolicy="no-referrer" onError={event => { event.currentTarget.hidden = true; }} />}
        </span>
        <div><b title={profile.username}>{profile.username}</b>
          <button type="button" onClick={() => void profile.signOut()} disabled={profile.signingOut}>{profile.signingOut ? "Đang đăng xuất…" : "Đăng xuất"}</button>
        </div>
      </div>
      {profile.signOutError && <p role="alert" className="exp-status exp-error">{profile.signOutError}</p>}
    </aside>
    <div className="exp-app-content">
      <div className="exp-app-top">
        <div><h1 id="dashboard-title">{overview ? "Điều kiện hôm nay" : page.label}</h1>
          {overview && <p>{location ? `Dữ liệu để tham khảo tại ${location.name}` : "Dữ liệu để tham khảo trước khi ra ngoài"}</p>}
        </div>
        {(overview || page.href === "/app/thresholds") && <LocationSelect />}
      </div>
      {overview && <>
        <div className="exp-app-grid"><AirCard /><WeatherCard /><TrendCard /><AdviceCard /></div>
        <p className="exp-app-footer">AQI và thời tiết là dữ liệu mô hình, không phải số đo tại địa chỉ cụ thể. Hãy kiểm tra nguồn và thời điểm hiệu lực trước khi quyết định.</p>
      </>}
      {page.href === "/app/map" && <MapCard />}
      {page.href === "/app/thresholds" && <ThresholdCard key={auth.scope} scope={auth.scope} />}
      {page.href === "/app/saved-locations" && <SavedLocationsCard key={auth.scope} scope={auth.scope} />}
      {page.href === "/app/notifications" && <NotificationsCard key={auth.scope} scope={auth.scope} />}
    </div>
  </main>;
}
