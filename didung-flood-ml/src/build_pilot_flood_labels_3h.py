"""Rebuild the 500 m pilot labels from reviewed street-level evidence."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import urlsplit

import geopandas as gpd
import pandas as pd
import shapely

from hcm_old_3h_weather import make_slots
from preprocess_data import BOUNDS, DATA, LOCAL_TZ, ROOT

CRS = 32648
CELL_SIZE = 500
GRID_WIDTH = 20
ORIGIN_X, ORIGIN_Y = 678145.965749, 1186602.325635
KEY = ["grid_id", "window_start_utc"]
SLOT = pd.Timedelta(hours=3)
REVIEW_SIZE = 36
REVIEWER = "Codex"
BASELINE = DATA / "processed/hcm_old_zone_review_v15"
SOURCE_CHECKS = DATA / "raw/browser_flood_evidence/pilot_500m_review_2025/checks.json"
CONFIG = ROOT / "config/pilot_500m_source_review_2025.json"
OUTPUT = DATA / "processed/pilot_flood_labels_500m_v1"
TIME_FIELDS = ["observed_start_utc", "observed_end_utc", "published_at_utc"]
SOURCE_GROUP_OVERRIDES = {
    "SLOT-HCM-20251108-01-h28v07:r4432:c3213-20251108-6": "event-20251108-de-tham-158",
    "PRESS-1108-DT158": "event-20251108-de-tham-158",
}


def build_grid():
    bbox_wgs84 = shapely.segmentize(shapely.box(*BOUNDS), 0.001)
    bbox = gpd.GeoSeries([bbox_wgs84], crs=4326).to_crs(CRS).iloc[0]
    rows = []
    for row in range(GRID_WIDTH):
        for col in range(GRID_WIDTH):
            x = ORIGIN_X + col * CELL_SIZE
            y = ORIGIN_Y + row * CELL_SIZE
            geometry = shapely.box(x, y, x + CELL_SIZE, y + CELL_SIZE)
            rows.append({"grid_id": f"P500-R{row + 1:02d}C{col + 1:02d}", "row": row + 1,
                         "column": col + 1, "geometry": geometry})
    grid = gpd.GeoDataFrame(rows, crs=CRS)
    effective = grid.geometry.intersection(bbox)
    grid["pilot_area_m2"] = effective.area
    return grid, effective, bbox


def utc(value):
    timestamp = pd.Timestamp(value)
    if pd.isna(timestamp):
        return pd.NaT
    if timestamp.tzinfo is None:
        timestamp = timestamp.tz_localize(LOCAL_TZ)
    return timestamp.tz_convert("UTC")


def baseline_evidence(bbox):
    raw = pd.read_parquet(BASELINE / "flood_observation_log.parquet")
    geometry = gpd.GeoSeries.from_wkt(raw.location_wkt_wgs84.replace("", None), crs=4326)
    in_extent = geometry.to_crs(CRS).intersects(bbox)
    # Keep one instance of a reported footprint when it was copied to multiple MODIS cells.
    selected = raw.loc[in_extent].drop_duplicates(["evidence_id", "location_wkt_wgs84"])
    rows = []
    for row in selected.itertuples(index=False):
        source_refs = row.source_ref.split(" | ") if pd.notna(row.source_ref) else []
        is_ird = row.evidence_type == "ird_historical_lead"
        publication = row.published_as_reported if pd.notna(row.published_as_reported) else ""
        source_url = next(iter(source_refs), None)
        qualified = pd.notna(row.target) and row.target == 1
        rows.append({
            "evidence_id": row.evidence_id, "source_url": source_url, "source_urls": source_refs,
            "source_group_id": SOURCE_GROUP_OVERRIDES.get(row.evidence_id, source_url),
            "source_type": row.evidence_type, "origin": "v15_local_cache",
            "provider_source_id": row.provider_source_id if pd.notna(row.provider_source_id) else None,
            "provider_reference_hint": row.provider_reference_hint if pd.notna(row.provider_reference_hint) else None,
            "observed_scope": row.place_reported if pd.notna(row.place_reported) else row.evidence_note,
            "geometry_wkt_wgs84": row.location_wkt_wgs84, "location_method": row.location_method,
            "location_reference": row.location_ref if pd.notna(row.location_ref) else None,
            "observed_local_date": str(row.local_date), "observed_start_utc": utc(row.observed_start_local),
            "observed_end_utc": utc(row.observed_end_local), "published_as_reported": publication,
            "published_at_utc": utc(publication) if len(publication) > 10 else pd.NaT,
            "time_precision": ("bounded_interval" if pd.notna(row.observed_end_local)
                               else "incomplete_time_bound" if pd.notna(row.observed_start_local) else "day"),
            "observed_state": row.observed_state, "event_id": row.event_group_id,
            "source_review_note": row.evidence_note, "qualifies_for_wet_review": qualified,
            "continuous_spatial_extent": qualified and row.location_method == "bounded_reported_segment",
            "continuous_window_coverage_minutes": None,
            "license": "CC BY-NC 4.0" if is_ird else "Giữ liên kết và thông tin dẫn nguồn",
            "qa_status": "pending", "qa_reason": None,
        })
    return rows, int(in_extent.sum())


def load_source_review(config):
    records = []
    for item in config["evidence"]:
        record = dict(item, license="Giữ liên kết và thông tin dẫn nguồn", origin="public_source_review",
                      provider_source_id=None, provider_reference_hint=None,
                      continuous_window_coverage_minutes=None)
        record["source_urls"] = item.get("source_urls", [item["source_url"]])
        record["continuous_spatial_extent"] = item.get("continuous_spatial_extent", False)
        record["qualifies_for_wet_review"] = item.get("qualifies_for_wet_review", False)
        for field in TIME_FIELDS:
            record[field] = utc(item.get(field))
        records.append(record)
    return records


def confirm_evidence(records, grid, effective, eligible_slots):
    evidence_geometries = gpd.GeoSeries.from_wkt([r.get("geometry_wkt_wgs84") for r in records], crs=4326)
    tree = shapely.STRtree(effective)
    accepted = []
    for record, geometry in zip(records, evidence_geometries.to_crs(CRS), strict=True):
        if record["qa_status"] != "pending":
            continue
        if not record["qualifies_for_wet_review"]:
            reason = "Hồ sơ cũ ghi nhận theo ngày hoặc thiếu vị trí, giờ hay mức độ ngập tin cậy."
            if record["source_type"] == "ird_historical_lead":
                reason = "Danh mục IRD ghi ngày và tọa độ danh nghĩa, chưa có giờ tại điểm."
            elif record["observed_state"] == "dry_at_observation":
                reason = "Ảnh hoặc ghi nhận tức thời, thiếu độ phủ cả ba giờ."
            record.update(qa_status="unknown", qa_reason=reason)
            continue
        start, end = (record[field] for field in TIME_FIELDS[:2])
        window = start.tz_convert(LOCAL_TZ).floor("3h").tz_convert("UTC") if pd.notna(start) else pd.NaT
        if window not in eligible_slots or pd.isna(end) or not start <= end < window + SLOT:
            record.update(qa_status="unknown", qa_reason="Khoảng bất định về giờ chưa nằm trọn trong một khung.")
            continue

        if geometry is None or geometry.is_empty:
            record.update(qa_status="unknown", qa_reason="Chưa định vị được phạm vi mặt đường.")
            continue
        candidates = sorted(tree.query(geometry, predicate="intersects"))
        if record["continuous_spatial_extent"] and geometry.geom_type in ("LineString", "MultiLineString"):
            # Keep only visible road reaches with a nonzero length inside each cell.
            parts = [(idx, geometry.intersection(effective.iloc[idx])) for idx in candidates]
            parts = [(idx, part) for idx, part in parts if part.length > 1]
        else:
            # Footprints encode positional uncertainty. A point on a shared edge is ambiguous.
            parts = [(idx, geometry) for idx in candidates if effective.iloc[idx].covers(geometry)]
            if len(parts) != 1:
                parts = []
        if not parts:
            record.update(qa_status="unknown", qa_reason="Sai số vị trí qua ranh giới ô hoặc vùng pilot.")
            continue

        record.update(qa_status="accepted", qa_reason="Đoạn hoặc điểm ngập định vị được trong khung địa phương.")
        for idx, part in parts:
            grid_id = grid.iloc[idx].grid_id
            accepted.append({"grid_id": grid_id, "window_start_utc": window, "evidence_id": record["evidence_id"],
                             "site_id": f"{grid_id}/{record['evidence_id']}",
                             "observed_scope": record["observed_scope"], "geometry": part,
                             "event_id": record["event_id"], "origin": record["origin"],
                             "source_host": urlsplit(record["source_url"] or "").netloc})
    return pd.DataFrame(accepted)


def join_names(values):
    return " | ".join(sorted(set(values.dropna()) - {""}))


def build_labels_and_review(accepted, eligible_slots):
    labels = accepted.groupby(KEY, as_index=False).agg(
        observed_scope=("observed_scope", join_names),
        evidence_ids=("evidence_id", lambda ids: sorted(set(ids))),
        site_ids=("site_id", lambda ids: sorted(set(ids))),
        event_id=("event_id", join_names),
        origin=("origin", join_names),
        source_hosts=("source_host", join_names),
    )
    labels["window_end_utc"] = labels.window_start_utc + SLOT
    labels["label"] = pd.Series(1, index=labels.index, dtype="Int8")
    labels["review_status"] = "accepted"
    labels["reviewer"] = REVIEWER
    labels["second_review_status"] = "pending_sample_review"

    review = labels.assign(candidate_type="wet_evidence", coverage_minutes=pd.NA,
                           matched_wet_window_start_utc=pd.NaT,
                           review_reason="Nguồn trực tiếp xác nhận ngập trong giờ và đoạn đường đã khóa.")
    occupied = set(labels[KEY].itertuples(index=False, name=None))
    comparisons = []
    for delta in (-7, 7, -14, 14, -21, 21, -28, 28):
        if len(review) + len(comparisons) >= REVIEW_SIZE:
            break
        for wet in labels.sort_values(["window_start_utc", "grid_id"]).itertuples(index=False):
            start = wet.window_start_utc + pd.Timedelta(days=delta)
            key = wet.grid_id, start
            if start not in eligible_slots or key in occupied:
                continue
            occupied.add(key)
            comparisons.append({
                "grid_id": wet.grid_id, "window_start_utc": start, "window_end_utc": start + SLOT,
                "observed_scope": wet.observed_scope, "site_ids": wet.site_ids, "evidence_ids": [],
                "event_id": None, "origin": None, "source_hosts": None, "label": pd.NA,
                "review_status": "unknown", "reviewer": REVIEWER,
                "second_review_status": "awaiting_observation", "candidate_type": "dry_control",
                "coverage_minutes": 0, "matched_wet_window_start_utc": wet.window_start_utc,
                "review_reason": "Chưa có log/camera/cảm biến mặt đường phủ đủ 180 phút tại cùng vị trí.",
            })
            if len(review) + len(comparisons) >= REVIEW_SIZE:
                break
    if comparisons:
        review = pd.concat([review, pd.DataFrame(comparisons)], ignore_index=True)
    review["label"] = review.label.astype("Int8")
    review["coverage_minutes"] = review.coverage_minutes.astype("Int16")
    review["local_date"] = review.window_start_utc.dt.tz_convert(LOCAL_TZ).dt.date
    review["local_start_hour"] = review.window_start_utc.dt.tz_convert(LOCAL_TZ).dt.hour
    return labels.sort_values(KEY), review.sort_values(KEY)


def write_audit(path, labels, review, records, grid, bbox, raw_count, slots, config):
    controls = review.review_status.eq("unknown").sum()
    new_wet = int(labels.origin.eq("public_source_review").sum())
    dry = int(labels.label.eq(0).sum())
    wet = int(labels.label.eq(1).sum())
    events = set(labels.event_id.str.split(" | ", regex=False).explode()) - {"", None}
    archives = sorted((ROOT / ".data-archive").glob("**/pilot_cell_training.parquet"))
    archived_counts = [str(len(pd.read_parquet(file))) for file in archives]
    archive_note = ", ".join(archived_counts) if archives else "chưa tìm thấy bản lưu"
    onsets = labels.window_start_utc.dt.tz_convert(LOCAL_TZ)
    ird_count = sum(record["source_type"] == "ird_historical_lead" for record in records)
    summary = [
        "# Rà nhãn ngập 3 giờ trong pilot 500 m", "",
        f"Bộ dữ liệu có **{wet} nhãn ngập, {dry} nhãn khô**, còn thiếu **{500 - len(labels)}** khóa để đủ 500. "
        f"Tái kiểm kê được {wet - new_wet} nhãn ngập từ nguồn cũ và thêm {new_wet} nhãn ngập từ nguồn mới. "
        f"Còn {max(141 - new_wet, 0)}/141 ngập và {max(200 - dry, 0)}/200 khô so với chỉ tiêu bổ sung ban đầu. "
        "Mốc 159 trong plan là số suy ra. Tổng đích riêng cho mỗi lớp cần quota gốc của nhóm.", "",
        "## Phạm vi và kiểm kê", "",
        f"Lưới pilot được dựng lại từ bbox WGS84 `{BOUNDS}`. Lưới khóa tại EPSG:{CRS}, "
        f"gốc tây nam `({ORIGIN_X:.6f}, {ORIGIN_Y:.6f})`, đánh số hàng từ nam lên bắc và cột từ tây sang đông. "
        f"Có {len(grid)} ô 500 × 500 m và {len(slots)} khung 3 giờ, tương ứng {len(grid) * len(slots):,} khóa có thể kiểm tra. "
        "`grid_500m` lưu đủ hình vuông, `pilot_extent` là miền thực sự dùng khi ghép. "
        f"Phần bbox ở rìa ngoài lưới còn {bbox.area - grid.pilot_area_m2.sum():,.2f} m². "
        "Bảng `observed_sites` lưu hình học điểm/đoạn được ghép, hoặc vùng sai số của vị trí quan sát.", "",
        f"Bản pilot lưu trữ có số dòng theo ngày là {archive_note}. Tệp v15 có "
        f"{len(pd.read_parquet(BASELINE / 'labeled_cell_examples_3h.parquet'))} nhãn trên lưới thành phố cũ. "
        f"Từ v15 có {raw_count} dòng bằng chứng giao vùng, được đối chiếu lại theo hình học quan sát trên lưới 500 m. "
        f"Có {ird_count} đầu mối IRD có ngày trong kỳ và tọa độ danh nghĩa trong bbox. "
        "IRD được dùng để truy nguồn theo điểm và ngày, với giấy phép CC BY-NC 4.0. "
        "Tệp bằng chứng lưu tham chiếu báo chí và metadata. [IRD DataSuds](https://doi.org/10.23708/8Y16HU)", "",
        "## Độ phủ và chất lượng", "",
        f"Đã rà {len(review)} khóa ô × khung. {controls} khóa chưa đủ bằng chứng ({controls / len(review):.1%}). "
        f"{wet} khóa có ít nhất một quan sát ngập tại chỗ, trên {labels.grid_id.nunique()} ô và "
        f"{labels.window_start_utc.nunique()} khung khác nhau, thuộc {len(events)} đợt theo nhóm nguồn. "
        "Các khung đối chứng lấy cùng phạm vi đường và cùng giờ ở ngày khác. "
        "Tổng độ phủ thực tế của nguồn đủ điều kiện nhãn khô là 0 phút. "
        "Tỷ lệ duyệt khô 0% nên chưa ước lượng được số ứng viên khô cần thu bằng công thức trong plan.", "",
        "Ngập được duyệt khi bằng chứng cho thấy nước đọng ngập phần mặt đường; với khoảng giờ bất định, "
        "toàn bộ khoảng phải nằm trong một khung nửa mở. Các đoạn được mô tả ngập có hai đầu được cắt theo ranh ô. "
        "Khô cần chuỗi quan sát theo phạm vi đường phủ đủ 180 phút và QA mất tín hiệu của nguồn. "
        "Các ảnh khô đơn lẻ, đầu mối thiếu giờ hoặc tọa độ và bản tổng hợp ngày được lưu trong bảng bằng chứng. "
        "Rà soát độc lập bởi người thứ hai và ngưỡng QA cho dữ liệu camera/cảm biến vẫn đang chờ.", "",
    ]
    if SOURCE_CHECKS.is_file():
        checks = json.loads(SOURCE_CHECKS.read_text(encoding="utf-8"))
        cached = sum(bool(check["cache_file"]) for check in checks)
        summary.extend([f"Lượt tìm nguồn này kiểm tra {len(checks)} URL mới và lưu {cached} phản hồi cục bộ. "
                        "Nhật ký URL được cập nhật để tránh tải lại. Các nguồn cũ được đối chiếu từ bản lưu.", ""])
    for line in config["audit_notes"]:
        summary.append(f"- {line}")
    summary += ["", "## Phân bố nhãn đã duyệt", "", "| Chiều | Giá trị | Số khóa |", "| --- | --- | ---: |"]
    distributions = {
        "Tháng địa phương": onsets.dt.month.value_counts().reindex([9, 10, 11], fill_value=0),
        "Giờ bắt đầu địa phương": onsets.dt.hour.value_counts().reindex(range(0, 24, 3), fill_value=0),
        "Ô lưới": labels.grid_id.value_counts().sort_index(),
        "Nguồn báo (có thể cùng khóa)": labels.source_hosts.str.split(" | ", regex=False).explode().value_counts(),
        "Trạng thái bằng chứng": pd.Series([record["qa_status"] for record in records]).value_counts(),
    }
    for dimension, counts in distributions.items():
        summary.extend(f"| {dimension} | {value} | {count} |" for value, count in counts.items())
    summary += ["", "Tài liệu phương pháp [GeoPandas đổi CRS](https://geopandas.org/en/stable/docs/reference/api/geopandas.GeoSeries.to_crs.html), "
                "[Shapely giao hình học](https://shapely.readthedocs.io/en/stable/reference/shapely.intersection.html) "
                "và [Pandas Parquet](https://pandas.pydata.org/docs/reference/api/pandas.DataFrame.to_parquet.html).", ""]
    path.write_text("\n".join(summary), encoding="utf-8")


def main():
    grid, effective, bbox = build_grid()
    slots = make_slots().rename(columns={"slot_start_utc": "window_start_utc", "slot_end_utc": "window_end_utc"})
    config = json.loads(CONFIG.read_text(encoding="utf-8"))
    records, raw_count = baseline_evidence(bbox)
    records.extend(load_source_review(config))
    eligible_slots = set(slots.window_start_utc)
    accepted = confirm_evidence(records, grid, effective, eligible_slots)
    labels, review = build_labels_and_review(accepted, eligible_slots)
    evidence = pd.DataFrame(records)
    for field in TIME_FIELDS:
        evidence[field] = pd.to_datetime(evidence[field], utc=True)
    evidence["continuous_window_coverage_minutes"] = evidence.continuous_window_coverage_minutes.astype("Int16")
    if evidence.evidence_id.duplicated().any() or labels.duplicated(KEY).any() or review.duplicated(KEY).any():
        raise ValueError("The evidence index or a grid-window table contains a duplicate key")
    if len(slots) != 728 or len(grid) != 400 or not review.window_start_utc.isin(eligible_slots).all():
        raise ValueError("The pilot grid or calendar differs from the fixed study definition")

    sites = gpd.GeoDataFrame(accepted.drop_duplicates("site_id"), geometry="geometry", crs=CRS)
    sites = sites[["site_id", "grid_id", "observed_scope", "geometry"]]
    OUTPUT.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=OUTPUT) as temp:
        stage = Path(temp)
        geopackage = stage / "pilot_grid_500m.gpkg"
        grid.to_file(geopackage, layer="grid_500m", driver="GPKG", index=False)
        extent = gpd.GeoDataFrame({"geometry": [effective.union_all()]}, crs=CRS)
        extent.to_file(geopackage, layer="pilot_extent", driver="GPKG", index=False)
        sites.to_file(geopackage, layer="observed_sites", driver="GPKG", index=False)
        slots.to_parquet(stage / "time_slots_3h.parquet", index=False)
        evidence.sort_values("evidence_id").to_parquet(stage / "evidence_index.parquet", index=False)
        labels.to_parquet(stage / "flood_labels_3h.parquet", index=False)
        review.assign(
            evidence_ids=review.evidence_ids.map(json.dumps), site_ids=review.site_ids.map(json.dumps),
        ).to_csv(stage / "label_review.csv", index=False)
        write_audit(stage / "label_audit.md", labels, review, records, grid, bbox, raw_count, slots, config)
        for file in stage.iterdir():
            file.replace(OUTPUT / file.name)
    print(f"{OUTPUT}: {len(labels)} accepted grid-windows, {len(review)} reviewed, {len(evidence)} evidence records")


if __name__ == "__main__":
    main()
