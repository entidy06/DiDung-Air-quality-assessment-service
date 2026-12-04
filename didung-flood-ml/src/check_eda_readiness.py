"""Chạy sau preprocess_data.py để kiểm tra các bảng phục vụ EDA của vùng thí điểm."""

import sys

import numpy as np
import pandas as pd

from preprocess_data import DATA, DAYS, FEATURES, KEY, build_cells


def require(condition, message):
    if not condition:
        raise ValueError(message)


def check_source(daily, source, key, columns):
    """Đối chiếu từng giá trị sau ghép, kể cả vị trí thiếu."""
    joined = daily[[key, *columns]].merge(
        source[[key, *columns]], on=key, how="left", validate="many_to_one",
        indicator=True, suffixes=("", "_interim"),
    )
    require(joined["_merge"].eq("both").all(), f"Thiếu khóa {key} trong bảng interim")
    for col in columns:
        actual, expected = joined[col], joined[col + "_interim"]
        match = actual.eq(expected).fillna(False) | (actual.isna() & expected.isna())
        require(match.all(), f"{col} lệch bảng interim ở {(~match).sum()} dòng")


def main():
    daily = pd.read_parquet(DATA / "processed/pilot_cell_daily.parquet")
    terrain = pd.read_parquet(DATA / "interim/terrain_cells.parquet")
    weather = pd.read_parquet(DATA / "interim/weather_daily.parquet")
    cells, _ = build_cells()
    require(not daily.duplicated(KEY).any(), "Trùng khóa ô × ngày")
    require(daily["cell_id"].isin(cells["cell_id"]).all()
            and daily["local_date"].isin(DAYS).all()
            and len(daily) == len(cells) * len(DAYS), "Sai phạm vi hoặc thiếu ô × ngày")
    require(set(terrain["cell_id"]) == set(cells["cell_id"])
            and set(weather["local_date"]) == set(DAYS), "Sai phạm vi bảng interim")

    check_source(daily, terrain, "cell_id", FEATURES[:2])
    check_source(daily, weather, "local_date", [*FEATURES[2:], "weather_status"])
    require(not np.isinf(daily[FEATURES]).any().any(), "Feature chứa giá trị vô hạn")
    require(not terrain.elevation_min_m.gt(terrain.elevation_mean_m).any(),
            "Cao độ nhỏ nhất lớn hơn trung bình")
    rain = weather[FEATURES[2:]]
    complete = rain.notna().all(axis=1)
    require((rain.notna().any(axis=1) == complete).all()
            and complete.equals(weather.weather_status.eq("complete"))
            and complete.equals(weather.forecast_missing_hours.eq(0)),
            "Độ đầy đủ của hai feature mưa không khớp trạng thái dự báo")
    require(not rain.lt(0).any().any()
            and not weather.forecast_rain_max_hour_mm.gt(weather.forecast_rain_sum_mm).any(),
            "Giá trị mưa ngoài miền hợp lệ")
    available = weather.loc[complete, "assumed_available_at_utc"]
    require(available.le(weather.loc[complete, "decision_at_utc"]).all(),
            "Sai thời điểm khả dụng giả định của dự báo")

    full = daily[FEATURES].notna().all(axis=1)
    label = daily["flood_label"]
    reviewed = daily["label_status"].eq("reviewed")
    require(daily.features_complete.equals(full), "Cờ đủ feature sai")
    require(reviewed.equals(label.notna()) and label.dropna().isin([0, 1]).all(),
            "Nhãn hoặc trạng thái rà không hợp lệ")
    for field in ("source_ref", "reason"):
        require(daily.loc[reviewed, field].fillna("").str.strip().ne("").all(),
                f"Nhãn đã rà thiếu {field}")

    print(f"ĐẠT kiểm tra khóa, phép ghép và miền giá trị trên {len(daily):,} dòng.")
    print(f"Đủ bốn feature: {full.sum():,}/{len(full):,} ô × ngày.")
    terrain_count = terrain[FEATURES[:2]].notna().all(axis=1).sum()
    print(f"EDA phân bố cao độ: {terrain_count}/{len(cells)} ô đủ cả hai giá trị.")
    print(f"EDA mưa dự báo: {complete.sum()}/{len(DAYS)} ngày đủ 24 giờ.")
    missing_days = weather.loc[~complete, "local_date"].dt.strftime("%Y-%m-%d")
    if len(missing_days):
        print("Ngày thiếu mưa:", ", ".join(missing_days))
    print("Số vị trí lưới mưa:", len(weather[["weather_lat", "weather_lon"]].dropna().drop_duplicates()))
    print("Độ phủ MODIS theo ngày UTC cùng ngày lịch:", daily.same_utc_modis_status.value_counts().to_dict())
    print("Ô × ngày có báo cáo IRD:", int(daily.ird_report_count.gt(0).sum()))
    counts = label[full].value_counts()
    print(f"Nhãn đã rà trên dòng đủ feature: ngập={counts.get(1, 0)}, không ngập={counts.get(0, 0)}.")
    if len(counts) < 2:
        print("CHƯA ĐỦ hai lớp để so sánh đặc trưng giữa ô ngập và ô không ngập.")
    else:
        print("Có thể mô tả hai lớp đã rà. Cần xét số đợt độc lập và độ đại diện trước khi suy rộng.")
    require(terrain_count and complete.any() and full.any(),
            "Thiếu dữ liệu cho EDA kết hợp mưa và địa hình")
    print("ĐẠT cho EDA mô tả mưa và địa hình trong phần dữ liệu có quan sát.")


if __name__ == "__main__":
    try:
        main()
    except (OSError, KeyError, ValueError, TypeError) as error:
        sys.exit(f"CHƯA ĐẠT kiểm tra dữ liệu EDA — {error}")
