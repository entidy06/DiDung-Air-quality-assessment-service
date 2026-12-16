import type { useFloodMap } from "@/hooks/use-flood-map";
import { LocationSearch } from "@/components/ui/location-search";
import "./flood.css";

type VM = ReturnType<typeof useFloodMap>;

function StationInfo({ info }: { info: VM["references"][number]["stationInfo"] }) {
  return info && <>
    <p><b>{info.title}</b></p><p>{info.detail}</p>
    {info.connection && <p>{info.connection}</p>}
    {info.operation && <p>{info.control && <b>{info.control} </b>}{info.operation}</p>}
  </>;
}

export function FloodControls({ vm }: { vm: VM }) {
  return (
    <>
      {(!vm.ranking || vm.demo) && <div className="flood-row">
        <span className="flood-tag">{vm.demo ? "Minh họa · Nguy cơ giả lập" : "Dự báo thử nghiệm"}</span>
        <span>{vm.stamp}</span>
      </div>}
      <div className="flood-tabs" aria-label="Thời hạn dự báo">
        {vm.choices.map((w) => (
          <button
            type="button"
            key={w.id}
            aria-pressed={vm.windowName === w.id}
            onClick={() => vm.setWindow(w.id)}
          >
            {w.label}
          </button>
        ))}
      </div>
      {vm.ranking ? <>
        <div className="flood-row">
          <LocationSearch id="flood-location" label="Tìm khu vực xem nguy cơ ngập"
            placeholder={vm.ml.usingDevice ? "Vị trí của tôi" : vm.ml.catalogStatus === "loading" ? "Đang tải khu vực…" : "Tìm khu vực"}
            value={vm.ml.locationId} options={vm.ml.locations} onSelect={vm.ml.chooseArea} disabled={vm.ml.catalogStatus !== "ready"} />
          <button className="flood-locate" type="button" onClick={vm.ml.locate} disabled={vm.ml.locating}>
            {vm.ml.usingDevice ? "Cập nhật vị trí" : "Dùng vị trí của tôi"}
          </button>
        </div>
        {vm.ml.catalogStatus === "error" && <p className="exp-status exp-error" role="alert">
          Không tải được danh sách khu vực. <button type="button" onClick={vm.ml.reloadCatalog}>Thử lại</button>
        </p>}
        <div className="flood-row"><b>Từ {vm.ml.thresholdLabel} trong bán kính 10 km{vm.ml.areaName && ` quanh ${vm.ml.areaName}`}</b></div>
        {vm.status && <p className="flood-row" role="status">{vm.status}</p>}
      </> : vm.status && <div className="flood-call" role="status">
        <span aria-hidden="true">i</span><div><strong>{vm.status}</strong>
          {!!vm.references.length && <p>{vm.references.length} vị trí có tọa độ chỉ dùng để tham khảo. {vm.unlocated} vị trí khác đang chờ định vị.</p>}
        </div>
      </div>}
      {vm.notices.map((a) => (
        <div className="flood-box" key={a.source + a.area}>
          <b>Bản tin chính thức · {a.area}</b>
          <p>
            {a.period} · {a.text}
          </p>
          <a href={a.source}>{a.issuer}</a>
        </div>
      ))}
    </>
  );
}

function AreaPanel({ ml, demo }: Pick<VM, "ml" | "demo">) {
  const item = ml.chosen;
  if (!ml.hasForecast) return null;
  if (ml.outside) return <p className="flood-ml" role="status">{demo ? "Chưa có dữ liệu minh họa trong bán kính 10 km tại đây." : "Chưa có dữ liệu dự báo cho các đoạn đường trong bán kính 10 km tại đây."}</p>;
  if (!item) return <p className="flood-ml" role="status">Không có đoạn đường nào có xác suất ngập ước tính từ {ml.thresholdLabel} trở lên trong khung giờ này. Khu vực vẫn có thể ngập.</p>;
  return <section className="flood-ml">
    <p>Mức ước tính cao nhất trong mỗi cụm · Chưa hiệu chỉnh</p>
    <div className="flood-scale"><span>{ml.thresholdLabel}</span><span>{ml.midpointLabel}</span><span>100%</span></div>
    <div aria-live="polite" aria-atomic="true">
      <h3>{item.name}</h3>
      <div className="flood-ml-detail">
        <div>Xác suất ngập ước tính trong 3 giờ<strong>{item.probability}</strong><small>Chưa hiệu chỉnh</small></div>
        <div>Nguyên nhân từng ghi nhận trên đường này<b>{item.cause}</b></div>
      </div>
    </div>
  </section>;
}

export function FloodPanel({ vm, focus, mapReady }: { vm: VM; focus: (id: string) => void; mapReady: boolean }) {
  if (vm.ranking) return <AreaPanel ml={vm.ml} demo={vm.demo} />;
  const item = vm.chosen;
  return (
    <>
      {!!vm.references.length && <div className="flood-reference-bar">
        <span>○ {vm.references[0].code}{vm.references.length > 1 && `–${vm.references[vm.references.length - 1].code}`} · Vị trí tham khảo</span>
        <button type="button" aria-pressed={vm.showReferences} onClick={() => vm.setShowReferences(!vm.showReferences)}>
          {vm.showReferences ? "Ẩn" : "Hiện"} vị trí tham khảo
        </button>
      </div>}
      {!!vm.count && <div className="flood-legend">
        <span>
          <i className="rain" />
          Mưa
        </span>
        <span>
          <i className="tide" />
          Triều
        </span>
        <span>
          <i className="both" />
          Mưa và triều
        </span>
      </div>}
      {!!vm.count && <div className="flood-row">
        <strong>{vm.count} vị trí cần theo dõi</strong>
      </div>}
      {vm.showReferences && !!vm.references.length && <section className="flood-box">
        {!mapReady && <div className="flood-reference-list" aria-label="Chọn vị trí tham khảo">
          {vm.references.map((r) => <button key={r.id} type="button" aria-pressed={vm.reference?.id === r.id}
            aria-label={`${r.code} · ${r.name}`} title={r.name} onClick={() => focus(r.id)}>{r.code}</button>)}
        </div>}
        {vm.reference && <div aria-live="polite">
          <strong>{vm.reference.code} · {vm.reference.name}</strong>
          {vm.reference.segment && <p>{vm.reference.segment}</p>}
          <small>{vm.reference.coord}</small>
          <p>{vm.reference.afterCutoff && "Vị trí được xác minh sau thời điểm chốt dự báo. "}{vm.reference.detail && `${vm.reference.detail}.`}</p>
          <StationInfo info={vm.reference.stationInfo} />
        </div>}
      </section>}
      {item && (
        <article className="flood-box">
          <div className="flood-row">
            <button type="button" className="flood-name" onClick={() => focus(item.id)}>
              <span className={"flood-index " + item.style}>{item.num}</span>
              {item.street}
            </button>
            <span className="flood-tag">{item.kind}</span>
          </div>
          {item.segment && <p>{item.segment}</p>}
          <p>{item.coord}</p>
          <div className="flood-metrics">
            <div>
              Mưa vùng · Open-Meteo<b>{item.rain}</b>
              {item.rainInfo}
            </div>
            <div>
              {item.tideTitle}
              <b>{item.tide}</b>
              {item.tideInfo}
            </div>
          </div>
          <StationInfo info={item.stationInfo} />
          {item.note && <p>{item.note}</p>}
          <details>
            <summary>Nguồn và cách đánh giá</summary>
            <p>{item.detail}</p>
            {item.ends && <p>Hai đầu đoạn · {item.ends}</p>}
            <p>
              <a href={item.source}>Danh mục CSGT</a> ·{" "}
              <a href="https://open-meteo.com/en/docs/single-runs-api">Open-Meteo IFS</a> {item.run}
            </p>
            {item.stations.map((s) => (
              <p key={s.id}>{s.source ? <a href={s.source}>{s.description}</a> : s.description}</p>
            ))}
          </details>
        </article>
      )}
      {vm.others.map((v) => (
        <button key={v.id} type="button" className="flood-name flood-other" onClick={() => focus(v.id)}>
          <span className={"flood-index " + v.style}>{v.num}</span>
          {v.name}
          <span className="flood-tag">{v.kind}</span>
          <span aria-hidden>⌄</span>
        </button>
      ))}
      {vm.replayMetrics && <section>
        <div className="flood-stats">
          {vm.replayMetrics.map((m) => <div key={m.label}><span>{m.label}</span><b>{m.value}</b><small>{m.detail}</small></div>)}
        </div>
        <p className="exp-data-label">{vm.windowName === "tomorrow"
          ? "Ridge V2 ước tính đỉnh triều tại trạm ngoài mùa huấn luyện. Các số liệu này không cho biết độ sâu ngập trên đường."
          : "Bản tin không ghi nhận đỉnh triều trong khung này. Ridge V2 chỉ ước tính đỉnh theo ngày."}</p>
      </section>}
      {!!vm.pending.length && (
        <details>
          <summary>{vm.pending.length} vị trí chờ định vị</summary>
          {vm.pending.map((line) => (
            <p key={line}>{line}</p>
          ))}
        </details>
      )}
      <p className="exp-data-label">
        Dự báo thử nghiệm chỉ bao phủ các vị trí đã rà. Nơi không đánh dấu vẫn có thể ngập.{" "}
        <a href="https://www.openstreetmap.org/copyright">© OpenStreetMap contributors</a>
      </p>
    </>
  );
}
