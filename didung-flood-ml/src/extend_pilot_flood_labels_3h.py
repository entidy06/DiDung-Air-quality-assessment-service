"""Add batch V2 evidence and keep the pilot V1 grid and calendar fixed."""

import json
from pathlib import Path
from shutil import copy2
from tempfile import TemporaryDirectory

import geopandas as gpd
import pandas as pd

from build_pilot_flood_labels_3h import (
    CRS, DATA, KEY, LOCAL_TZ, OUTPUT as PILOT_V1, REVIEWER, ROOT, SLOT, TIME_FIELDS,
    confirm_evidence, join_names, load_source_review,
)

OUTPUT = DATA / "processed/pilot_flood_labels_500m_v2"
CONFIG = ROOT / "config/pilot_500m_source_review_2025_v2.json"
SOURCE_LOG = DATA / "raw/browser_flood_evidence/pilot_500m_review_v2_2025/source_log.json"
SAMPLE_SITES = {
    "P500-R05C07/NEWS-1105-VVK-CV": "TTH 15.2",
    "P500-R08C15/PRESS-1108-DT158": None,
    "P500-R09C14/NEWS-1104-BV-DQD": None,
    "P500-R10C11/P500-PRESS-1108-3T2-163": None,
    "P500-R20C12/NEWS-1028-NTS-BV175": None,
}


def merge_review(prior, accepted):
    review = prior.assign(first_pass_batch=1).set_index(KEY).to_dict(orient="index")
    if accepted.empty:
        return prior.assign(first_pass_batch=1)
    for key, matches in accepted.groupby(KEY):
        prior_row = review.get(key, {})
        prior_label = prior_row.get("label", pd.NA)
        if pd.notna(prior_label) and prior_label != 1:
            raise ValueError(f"Conflicting wet and dry observations require explicit review: {key}")
        was_accepted = pd.notna(prior_label)
        if was_accepted and prior_row["event_id"] not in set(matches.event_id):
            raise ValueError(f"Existing key requires an explicit event group reconciliation: {key}")
        evidence_ids = set(prior_row.get("evidence_ids", [])) | set(matches.evidence_id)
        site_ids = set(prior_row.get("site_ids", []) if was_accepted else []) | set(matches.site_id)
        row = dict(prior_row, evidence_ids=sorted(evidence_ids), site_ids=sorted(site_ids),
                   label=1, review_status="accepted", reviewer=REVIEWER,
                   candidate_type="wet_evidence", second_review_status="pending_independent_review",
                   first_pass_batch=1 if was_accepted else 2, window_end_utc=key[1] + SLOT,
                   coverage_minutes=pd.NA, local_date=key[1].tz_convert(LOCAL_TZ).date().isoformat(),
                   local_start_hour=key[1].tz_convert(LOCAL_TZ).hour,
                   review_reason="Có bằng chứng hiện trường đúng ô và khung; chờ rà chéo độc lập.")
        for column, source in (("observed_scope", "observed_scope"), ("event_id", "event_id"),
                               ("source_hosts", "source_host"), ("origin", "origin")):
            prior_text = prior_row.get(column) if was_accepted else None
            values = pd.Series([*matches[source], *(str(prior_text).split(" | ") if pd.notna(prior_text) else [])])
            row[column] = join_names(values)
        review[key] = row
    review = pd.DataFrame([dict(zip(KEY, key, strict=True), **row) for key, row in review.items()])
    review["first_pass_batch"] = review.first_pass_batch.astype("Int8")
    review["label"] = review.label.astype("Int8")
    review["coverage_minutes"] = review.coverage_minutes.astype("Int16")
    return review.sort_values(KEY)


def request_sample(review, sites):
    chosen = sites.set_index("site_id").loc[list(SAMPLE_SITES)].copy()
    weather_file = DATA / "processed/hcm_old_3h_v1/weather_history_3h.parquet"
    weather = pd.read_parquet(weather_file, columns=["dataset", "weather_zone_id", "local_date", "slot_id",
                                                   "historical_rain_sum_mm", "historical_rain_hours"])
    weather = weather.loc[weather.dataset.eq("era5")].set_index(["weather_zone_id", "local_date", "slot_id"])
    tide = pd.read_parquet(weather_file.with_name("tide_station_3h.parquet"))
    tide = tide.loc[tide.station_id.eq("phu_an")].set_index(["local_date", "slot_id"]).tide_extrema
    ids = weather.index.get_level_values("weather_zone_id").unique()
    coords = [tuple(map(float, zone.split(":")[1:])) for zone in ids]
    weather_points = gpd.GeoSeries(gpd.points_from_xy([lon for lat, lon in coords], [lat for lat, lon in coords]),
                                  index=ids, crs=4326).to_crs(CRS)
    result = []
    for site in chosen.itertuples():
        selected = review.loc[review.site_ids.map(lambda ids: site.Index in ids)]
        zone = weather_points.distance(site.geometry.representative_point()).idxmin()
        geometry = gpd.GeoSeries([site.geometry], crs=CRS).to_crs(4326).iloc[0]
        longitude, latitude = geometry.representative_point().coords[0]
        for row in selected.itertuples():
            local_start = row.window_start_utc.tz_convert(LOCAL_TZ)
            local_end = row.window_end_utc.tz_convert(LOCAL_TZ)
            local_key = local_start.date(), local_start.hour // 3
            rain = weather.loc[(zone, *local_key)]
            extrema = tide.loc[local_key]
            if extrema is None:
                extrema = ()
            result.append({
                "grid_id": row.grid_id, "segment_id": site.Index, "camera_id_candidate": SAMPLE_SITES[site.Index],
                "observed_scope": site.observed_scope, "longitude_wgs84": round(longitude, 7),
                "latitude_wgs84": round(latitude, 7), "footprint_wkt_wgs84": geometry.wkt,
                "window_start_local": local_start.isoformat(), "window_end_local": local_end.isoformat(),
                "window_start_utc": row.window_start_utc.isoformat(), "window_end_utc": row.window_end_utc.isoformat(),
                "sample_purpose": "Đối chứng đủ ba giờ" if pd.isna(row.label) else "Đối chiếu góc nhìn tại điểm ngập",
                "rain_3h_mm_era5": rain.historical_rain_sum_mm if rain.historical_rain_hours == 3 else None,
                "weather_zone_id": zone,
                "tide_peak_phu_an_forecast_m": max((x["level_m"] for x in extrema if x["extreme"] == "peak"), default=None),
                "tide_trough_phu_an_forecast_m": min((x["level_m"] for x in extrema if x["extreme"] == "trough"), default=None),
            })
    return pd.DataFrame(result)


def write_audit(path, labels, review, evidence, source_log, baseline, sample, config):
    new = labels.loc[labels.first_pass_batch.eq(2)]
    wet, dry = (int(labels.label.eq(value).sum()) for value in (1, 0))
    new_wet, new_dry = (int(new.label.eq(value).sum()) for value in (1, 0))
    visits = source_log.get("visits", [])
    searches = source_log.get("queries", [])
    facebook = [query for query in searches if query["query_id"].startswith("FB-")]
    unknown = int(review.label.isna().sum())
    rainy = int(sample.rain_3h_mm_era5.ge(0.1).sum())
    known_rain = int(sample.rain_3h_mm_era5.notna().sum())
    missing = 500 - len(labels)
    wet_gap, dry_gap = max(140 - new_wet, 0), max(200 - new_dry, 0)
    elapsed = source_log.get("elapsed_hours_direct_checks_to_snapshot")
    lines = [
        "# Đợt rà bằng chứng ngập 3 giờ V2", "",
        f"Có **{wet} ngập và {dry} khô qua rà lần một**, từ {len(review)} khóa đã rà. "
        f"Lô này thêm {new_wet} ngập, {new_dry} khô. Bằng chứng chưa đủ ở {unknown} khóa ({unknown / len(review):.1%}).", "",
        f"Nếu các nhãn qua rà lần một được duyệt chéo, còn **{missing}** khóa tới 500, gồm "
        f"{wet_gap} ngập và {dry_gap} khô theo hai chỉ tiêu, cùng {max(missing - wet_gap - dry_gap, 0)} khóa chưa chốt cơ cấu. "
        f"Có {len(labels)} khóa chờ kiểm tra độc lập, gồm {len(baseline)} khóa từ V1.", "",
        "## Thu thập và xác minh", "",
        f"Dùng đúng lưới và lịch V1, nhập {len(baseline)} khóa đã gán nhãn cùng 52 hồ sơ bằng chứng. "
        f"Nhật ký V2 ghi {len(searches)} truy vấn theo cụm, gồm {len(facebook)} truy vấn Facebook qua chỉ mục web, "
        f"và {len(visits)} URL mới được kiểm tra. Sau hợp nhất có {len(evidence)} hồ sơ bằng chứng. "
        "Nhật ký kèm theo ghi URL, truy vấn, trạng thái và đường dẫn cache. "
        "Nhóm nguồn ghi chung các ảnh/clip và bản tin của cùng một nguồn gốc. "
        "Các vùng vị trí mới chỉ được dùng nếu nằm trong một ô hoặc có đoạn ngập được giới hạn rõ.", "",
        "Các bảng phân biệt giờ quan sát và giờ xuất bản. Nhãn từ đoạn phim có mốc `media_offset`. "
        "Hàng chờ rà chéo lưu các khóa và lý do cần đối chiếu. Chỉ mục ghi các trường còn thiếu của từng bằng chứng.", "",
        f"Lô xin mẫu có {sample.segment_id.nunique()} phạm vi và {len(sample)} khung. "
        f"Có {rainy}/{known_rain} khung với mưa ERA5 từ 0,1 mm trở lên tính trên số khung có thời tiết đủ 3 giờ. "
        "Mưa và đỉnh/chân triều dự báo ở Phú An dùng để mô tả mẫu. "
        "Chưa xác nhận góc nhìn/lịch sử camera 2025 hoặc nhận được bản ghi đủ ba giờ.", "",
    ]
    if elapsed and elapsed > 0:
        lines.extend([f"Trong {elapsed:.2f} giờ từ phản hồi đầu tiên đến lúc khóa nhật ký, lô này có "
                      f"{len(new) / elapsed:.1f} khóa mới qua rà lần một mỗi giờ. "
                      "Chưa có tỷ lệ qua rà chéo độc lập hoặc tỷ lệ duyệt khô từ lô archive.", ""])
    lines.extend(f"- {note}" for note in config["audit_notes"])
    lines.extend(["", "## Khóa mới qua rà lần một", ""])
    for row in new.itertuples():
        local = row.window_start_utc.tz_convert(LOCAL_TZ)
        lines.append(f"- {row.grid_id} · {local:%d/%m/%Y %H:%M}–{(local + SLOT):%H:%M} · {row.observed_scope}")
    if new.empty:
        lines.append("Chưa có khóa mới đạt tiêu chí.")
    if not new.empty:
        groups = set(new.event_id.dropna().str.split(" | ", regex=False).explode())
        lines.append(f"\n{len(new)} khóa mới thuộc {len(groups)} nhóm sự kiện; "
                     f"{len(groups - set(baseline.event_id))} nhóm chưa có trong nhãn V1.")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_operator_request(path, sample):
    lines = [
        "# Bản nháp xin trích xuất mẫu quan trắc mặt đường", "",
        "**Trạng thái** · Bản nháp, chưa gửi.", "",
        "**Kính gửi Trung tâm Quản lý hạ tầng kỹ thuật TP.HCM và đơn vị quản lý camera giao thông,**", "",
        "Nhóm sinh viên HCMUS thực hiện đồ án AQI DiDung cần kiểm chứng tình trạng mặt đường tại TP.HCM "
        "trong giai đoạn 01/09–30/11/2025. Dữ liệu mẫu dùng để đối chiếu ở phạm vi đoạn đường và ba giờ địa phương.", "",
        f"Nhóm xin đối chiếu {len(sample)} khung tại {sample.segment_id.nunique()} đoạn trong bảng `operator_sample.csv`. "
        "Bảng kèm tọa độ và hình học tham chiếu WGS84, giờ Việt Nam và UTC. Mã TTH 15.2 là đầu mối tìm camera cầu Chà Và. "
        "Xin quý đơn vị giúp xác nhận camera thực tế có nhìn thấy làn đường yêu cầu và lịch sử năm 2025 còn lưu.", "",
        "Nếu có thể chia sẻ, nhóm ưu tiên CSV trạng thái ngập/không ngập cho từng khung, có độ phủ và cờ chất lượng. "
        "Nhóm cũng có thể dùng nhật ký, đoạn video đúng giờ, chuỗi ảnh có timestamp hoặc bảng xác nhận do đơn vị đối chiếu từ bản gốc. "
        "Xin kèm mã thiết bị/điểm, góc nhìn, chu kỳ ghi, múi giờ, khoảng mất tín hiệu, cách xác định ngập và điều kiện sử dụng dữ liệu.", "",
        "Với số liệu 22 vị trí ngập do mưa và 1 vị trí ngập do triều công bố ngày 13/11/2025, nhóm xin hỏi "
        "có thể trích bảng vị trí, ngày giờ bắt đầu/kết thúc hoặc các mốc ghi nhận tại các đoạn trong mẫu không. "
        "Xin cho biết hệ thống có ghi nhận cả lúc đường không ngập hay chỉ lưu sự cố.", "",
        "Trân trọng,", "Nhóm đồ án AQI DiDung · HCMUS", "",
        "Nguồn tham chiếu của nhóm [Bản tin họp báo 13/11/2025](https://tuoitre.vn/trung-tam-tp-hcm-co-23-diem-ngap-do-mua-va-trieu-cuong-vuot-chuan-thiet-ke-20251113184433613.htm) "
        "· [Cổng thông tin giao thông](https://giaothong.hochiminhcity.gov.vn/Userguide/).", "",
    ]
    path.write_text("\n".join(lines), encoding="utf-8")


def main():
    config = json.loads(CONFIG.read_text(encoding="utf-8"))
    source_log = json.loads(SOURCE_LOG.read_text(encoding="utf-8"))
    geopackage = PILOT_V1 / "pilot_grid_500m.gpkg"
    grid = gpd.read_file(geopackage, layer="grid_500m")
    extent = gpd.read_file(geopackage, layer="pilot_extent").geometry.iloc[0]
    sites = gpd.read_file(geopackage, layer="observed_sites")
    slots = pd.read_parquet(PILOT_V1 / "time_slots_3h.parquet")
    baseline = pd.read_parquet(PILOT_V1 / "flood_labels_3h.parquet")
    prior = pd.read_csv(PILOT_V1 / "label_review.csv", dtype={"label": "Int8", "coverage_minutes": "Int16"},
                        converters={"evidence_ids": json.loads, "site_ids": json.loads})
    for field in ("window_start_utc", "window_end_utc", "matched_wet_window_start_utc"):
        prior[field] = pd.to_datetime(prior[field], utc=True, format="mixed")

    records = load_source_review(config)
    effective = grid.geometry.intersection(extent)
    accepted = confirm_evidence(records, grid, effective, set(slots.window_start_utc))
    review = merge_review(prior, accepted)
    old_evidence = pd.read_parquet(PILOT_V1 / "evidence_index.parquet")
    evidence = pd.concat([old_evidence, pd.DataFrame(records)], ignore_index=True)
    for field in TIME_FIELDS:
        evidence[field] = pd.to_datetime(evidence[field], utc=True)
    evidence["segment_ids"] = evidence.evidence_id.map(
        lambda eid: sorted(site for site in sites.site_id if site.endswith(f"/{eid}")))
    if not accepted.empty:
        new_sites = gpd.GeoDataFrame(accepted[["site_id", "grid_id", "observed_scope", "geometry"]], crs=CRS)
        new_sites = new_sites.drop_duplicates("site_id")
        new_segments = new_sites.groupby(new_sites.site_id.str.split("/", n=1).str[1]).site_id.agg(list)
        for ix in evidence.index[evidence.evidence_id.isin(new_segments.index)]:
            evidence.at[ix, "segment_ids"] = new_segments[evidence.at[ix, "evidence_id"]]
    labels = review.loc[review.label.notna(), [*baseline.columns, "first_pass_batch"]].copy()
    labels["second_review_status"] = "pending_independent_review"
    review.loc[review.label.notna(), "second_review_status"] = "pending_independent_review"
    if (len(grid) != 400 or len(slots) != 728 or review.duplicated(KEY).any() or evidence.evidence_id.duplicated().any()
            or not review.window_start_utc.isin(slots.window_start_utc).all()
            or not labels.evidence_ids.explode().isin(evidence.loc[evidence.qa_status.eq("accepted"), "evidence_id"]).all()):
        raise ValueError("Grid, calendar, label keys or evidence links failed verification")

    sample = request_sample(review, sites)
    queue = labels.copy()
    queue["review_focus"] = "Đối chiếu hình học, thời điểm quan sát và ngưỡng ngập"
    frontage = queue.evidence_ids.map(lambda ids: "P500-PRESS-1108-3T2-163" in ids)
    queue.loc[frontage, "review_focus"] = "Kiểm tra biển hiệu gần số 163 và căn cứ ảnh nằm trong khung 18–21h"
    queue["independent_reviewer"] = None
    queue["independent_decision"] = None

    OUTPUT.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=OUTPUT) as directory:
        stage = Path(directory)
        copy2(geopackage, stage / geopackage.name)
        if not accepted.empty:
            new_sites.to_file(stage / geopackage.name, layer="observed_sites", driver="GPKG", mode="a", index=False)
        copy2(PILOT_V1 / "time_slots_3h.parquet", stage / "time_slots_3h.parquet")
        copy2(SOURCE_LOG, stage / "source_log.json")
        labels.to_parquet(stage / "flood_labels_3h.parquet", index=False)
        evidence.to_parquet(stage / "evidence_index.parquet", index=False)
        for frame, name in ((review, "label_review.csv"), (queue, "second_review_queue.csv")):
            frame.assign(evidence_ids=frame.evidence_ids.map(json.dumps),
                         site_ids=frame.site_ids.map(json.dumps)).to_csv(stage / name, index=False)
        sample.to_csv(stage / "operator_sample.csv", index=False)
        write_operator_request(stage / "operator_request.md", sample)
        write_audit(stage / "label_audit.md", labels, review, evidence, source_log, baseline, sample, config)
        for file in stage.iterdir():
            file.replace(OUTPUT / file.name)
    print(f"{len(review)} reviewed, {len(labels)} with labels, {len(evidence)} evidence records, {len(sample)} request windows")


if __name__ == "__main__":
    main()
