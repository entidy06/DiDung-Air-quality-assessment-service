"""Training-only exploration, plus a full-period coverage audit without levels."""

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from tide_clean import KEY, STATIONS

NAMES = {"phu_an": "Phú An", "nha_be": "Nhà Bè"}
COLORS = {"phu_an": "#006659", "nha_be": "#95511a"}
LEVELS = (1.4, 1.5, 1.6)


def grades(values):
    # Remove floating point dust at exact bulletin thresholds.
    return np.searchsorted(LEVELS, np.round(values, 12), side="right")


def summarise(rows):
    e = rows.error_cm.to_numpy()
    heights = rows.observed_peak_m.to_numpy()
    counts = np.bincount(grades(heights), minlength=4)
    return dict(n=len(rows), mean_cm=e.mean(), median_cm=np.median(e),
                q25_cm=np.percentile(e, 25), q75_cm=np.percentile(e, 75),
                mae_cm=np.abs(e).mean(), rmse_cm=np.sqrt(np.mean(e**2)),
                min_obs_m=heights.min(), max_obs_m=heights.max(),
                corr_peak=rows.error_cm.corr(rows.forecast_peak_m),
                corr_gap=rows.error_cm.corr(rows.gap_m),
                **{f"grade_{k}": n for k, n in enumerate(counts)})


def draw(train, figures):
    figures.mkdir()
    plt.rcParams.update({"font.size": 10, "axes.spines.top": False,
                         "axes.spines.right": False, "axes.titlelocation": "left"})
    fig1, daily = plt.subplots(2, 1, figsize=(10, 5.5), layout="constrained")
    fig2, axes = plt.subplots(1, 2, figsize=(10, 4), layout="constrained", sharey=True)
    for ax, (station, name) in zip(daily, NAMES.items()):
        rows = train.loc[train.station_id == station]
        color = COLORS[station]
        series = rows.set_index(pd.to_datetime(rows.target_date).dt.day).reindex(range(1, 30))
        for col, label, style, ink in [
            ("observed_peak_m", "Thực đo", "o-", color),
            ("forecast_peak_m", "Bản tin D−1", "s--", "#546681"),
        ]:
            ax.plot(series.index, series[col], style, color=ink, label=label, ms=4, lw=1.6)
        ax.set(title=f"{name}   ·   {len(rows)} ngày", ylabel="Đỉnh ngày (m)",
               xticks=range(1, 30, 2), xlim=(0.5, 29.5))
        ax.grid(axis="y", alpha=0.18)
        ax.legend(ncols=2, frameon=False, loc="lower left")
        for panel, col in zip(axes, ["forecast_peak_m", "gap_m"]):
            panel.scatter(rows[col], rows.error_cm, label=name, color=color, alpha=0.78, s=36)
    daily[-1].set_xlabel("Ngày trong tháng 09/2025 · Khoảng trống là ngày thiếu cặp hợp lệ")
    fig1.suptitle("Đỉnh triều trên tập huấn luyện   /   01–29.09.2025", weight="bold")
    axes[0].set_ylabel("Thực đo trừ dự báo (cm)")
    for ax, label in zip(axes, ["Đỉnh dự báo (m)", "Chênh lệch hai đỉnh dự báo (m)"]):
        ax.set_xlabel(label)
        ax.axhline(0, color="#445868", linestyle="--", lw=1)
        ax.grid(alpha=0.12)
    axes[1].legend(frameon=False)
    fig2.suptitle("Sai số bản tin theo đầu vào   /   Train 01–29.09.2025", weight="bold")
    for fig, name in [(fig1, "peaks"), (fig2, "inputs")]:
        fig.savefig(figures / f"{name}.png", dpi=145, facecolor="white")
        plt.close(fig)


def explore(pairs, audit, splits, out):
    out.mkdir()
    coverage = audit.pivot(index="target_date", columns="station_id", values="status")
    coverage.to_csv(out / "coverage.csv")
    counts = coverage.eq("kept").sum(axis=1).value_counts()
    train = splits.loc[splits.split == "train", KEY].merge(pairs, on=KEY, validate="one_to_one")
    if set(train.station_id) != set(STATIONS):
        raise ValueError("Tập train cần cả hai trạm")
    train["error_cm"] = (train.observed_peak_m - train.forecast_peak_m) * 100
    train["gap_m"] = train.forecast_peak_m - train.forecast_second_m
    stats = pd.DataFrame({s: summarise(g) for s, g in train.groupby("station_id")}).T
    stats.to_csv(out / "train_summary.csv", index_label="station_id", float_format="%.6f")
    draw(train, out / "figures")
    lines = [
        "# EDA · Dự báo đỉnh ngày mai",
        "", "## 1. Độ phủ 01/09–30/11/2025",
        "", f"[Lịch theo trạm](coverage.csv) có {counts.get(2, 0)} ngày đủ hai trạm, "
        f"{counts.get(1, 0)} ngày chỉ một trạm và {counts.get(0, 0)} ngày không có cặp đạt.",
        "Chỉ giữ đủ hai đỉnh mỗi phía có thể bỏ cả ngày hợp lệ một đỉnh. "
        "Giữ lý do từng khóa trong [audit](../clean/key_audit.csv).",
        "", "## 2. Đỉnh dự báo và thực đo trên train 01–29/09/2025",
        "", f"{len(train)} khóa trên {train.target_date.nunique()} ngày. "
        f"Thực đo từ {train.observed_peak_m.min():.2f} đến {train.observed_peak_m.max():.2f} m. "
        "Hai trạm cùng ngày có thể phụ thuộc nhau. Không nội suy qua các khoảng trống.",
        "", "![Đỉnh triều](figures/peaks.png)", "", "## 3. Phân bố sai số theo cm",
        "", "| Trạm | n | Trung bình | Q1 | Trung vị | Q3 | MAE | RMSE |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for s, r in stats.iterrows():
        lines.append(f"| {NAMES[s]} | {int(r.n)} | {r.mean_cm:.2f} | {r.q25_cm:.2f} | "
                     f"{r.median_cm:.2f} | {r.q75_cm:.2f} | {r.mae_cm:.2f} | {r.rmse_cm:.2f} |")
    lines += [
        "", f"Sai số dương nghĩa là dự báo thấp. Sai số trung bình gộp {train.error_cm.mean():+.2f} cm. "
        "So sánh M1 theo trạm để kiểm tra liệu sai lệch có ổn định ngoài tháng 9.",
        "", "## 4. Đầu vào và sai số", "", "![Hai đặc trưng](figures/inputs.png)", "",
    ]
    for s, r in stats.iterrows():
        lines.append(f"- {NAMES[s]} có tương quan Pearson giữa sai số và đỉnh dự báo "
                     f"{r.corr_peak:.2f}, với chênh hai đỉnh {r.corr_gap:.2f}.")
    lines += ["", "Tương quan trên mẫu nhỏ chỉ mô tả tập train. Giữ ba biến đã chọn để chấm ngoài thời gian.",
              "", "## 5. Số ngày theo cấp tại trạm", "",
              "| Trạm | Dưới I | I | II | III |", "|---|---:|---:|---:|---:|"]
    for s, r in stats.iterrows():
        lines.append("| " + NAMES[s] + " | " + " | ".join(str(int(r[f"grade_{j}"])) for j in range(4)) + " |")
    lines += ["", f"Tổng số khóa đạt 1,60 m trở lên là {int(stats.grade_3.sum())}. "
              "Khả năng hiệu chỉnh ở mức cao cần đối chiếu riêng ngoài train. "
              "Chỉ kết luận trong kỳ quan sát, không quy đổi mực nước trạm thành độ ngập đường.",
              "", "[Bảng thống kê chi tiết](train_summary.csv)"]
    (out / "eda.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
