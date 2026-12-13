import type { useFloodMap } from "@/hooks/use-flood-map";
import "./flood.css";

type VM = ReturnType<typeof useFloodMap>;

export function FloodControls({ vm }: { vm: VM }) {
  return (
    <>
      <div className="flood-row">
        <span className="flood-tag">{vm.demo ? "Minh họa · Nguy cơ giả lập" : "Dự báo thử nghiệm"}</span>
        <span>{vm.stamp}</span>
      </div>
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

export function FloodPanel({ vm, focus }: { vm: VM; focus: (id: string) => void }) {
  const item = vm.chosen;
  return (
    <>
      <div className="flood-legend">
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
      </div>
      {vm.status && <p role="status">{vm.status}</p>}
      <div className="flood-row">
        <strong>{vm.count} vị trí cần theo dõi</strong>
        <span>{vm.unlocated} vị trí khác chờ định vị</span>
      </div>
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
      {!!vm.pending.length && (
        <details>
          <summary>Vị trí chưa đủ dữ liệu ({vm.pending.length})</summary>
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
