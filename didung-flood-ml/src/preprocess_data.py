"""Build reproducible cell-day features and label audit tables for the HCMC pilot."""

import argparse
import json
import re
from pathlib import Path
from tempfile import TemporaryDirectory

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
import shapely
from pyhdf.error import HDF4Error
from pyhdf.SD import SD, SDC
from rasterio.enums import Resampling
from rasterio.transform import from_bounds as grid_from_bounds
from rasterio.transform import rowcol, xy
from rasterio.warp import reproject
from rasterio.windows import Window, from_bounds, transform as window_transform

from download_data import BBOX, END, RAW, ROOT, START, TILE

DATA = ROOT / "data"
LOCAL_TZ = "Asia/Ho_Chi_Minh"
DAYS = pd.date_range(START, END)
BOUNDS = tuple(map(float, BBOX.split(",")))
TILE_TRANSFORM = grid_from_bounds(100, 10, 110, 20, 4800, 4800)
MODIS_GRID = {
    "Projection": "GCTP_GEO",
    "SphereCode": "12",
    "GridOrigin": "HDFE_GD_UL",
    "PixelRegistration": "HDFE_CORNER",
    "UpperLeftPointMtrs": "(100000000.000000,20000000.000000)",
    "LowerRightMtrs": "(110000000.000000,10000000.000000)",
}
MODIS_LAYERS = {
    "modis_code": "Flood_1Day_250m",
    "modis_shadow_masked_code": "FloodCS_1Day_250m",
}
KEY = ["cell_id", "local_date"]
FEATURES = [
    "elevation_mean_m",
    "elevation_min_m",
    "forecast_rain_sum_mm",
    "forecast_rain_max_hour_mm",
]
REVIEWS = [*KEY, "flood_label", "event_id", "source_ref", "reason"]


def read_records(source):
    """Read the download inventory without querying a remote provider."""
    path = DATA / "manifests" / f"{source}.json"
    return json.loads(path.read_text(encoding="utf-8"))["records"] if path.is_file() else []


def available_asset(record):
    """Treat absent or size-mismatched downloads as missing inputs."""
    if record["status"] != "downloaded":
        return None
    path = (ROOT / record["path"]).resolve()
    if path.is_relative_to(RAW) and path.is_file() and path.stat().st_size == record["bytes"]:
        return path
    return None


def build_cells():
    """Use the native MODIS grid so class codes never need interpolation."""
    window = from_bounds(*BOUNDS, transform=TILE_TRANSFORM)
    left, top = int(np.floor(window.col_off)), int(np.floor(window.row_off))
    right = int(np.ceil(window.col_off + window.width))
    bottom = int(np.ceil(window.row_off + window.height))
    window = Window(left, top, right - left, bottom - top)
    rows, cols = np.mgrid[top:bottom, left:right]
    lon, lat = xy(TILE_TRANSFORM, rows.ravel(), cols.ravel())
    cells = pd.DataFrame({
        "cell_id": [cell_key(r, c) for r, c in zip(rows.ravel(), cols.ravel(), strict=True)],
        "modis_row": rows.ravel(),
        "modis_col": cols.ravel(),
        "cell_lon": lon,
        "cell_lat": lat,
    })
    return cells, window


def cell_key(row, col):
    return f"{TILE}:r{row:04d}:c{col:04d}"


def terrain_features(cells, window, issues):
    """Aggregate valid HGT heights onto the analysis cells, preserving negative elevations."""
    cells = cells.copy()
    shape = (int(window.height), int(window.width))
    target = window_transform(window, TILE_TRANSFORM)
    dem = RAW / "nasadem" / "NASADEM_HGT_n10e106.zip"
    values = {key: np.full(shape, np.nan, dtype=np.float32)
              for key in FEATURES[:2]}
    if dem.is_file():
        with rasterio.open(f"zip://{dem}!n10e106.hgt") as src:
            if src.crs is None or src.crs.to_epsg() != 4326 or src.nodata is None:
                raise ValueError("Review NASADEM CRS and NoData before extracting elevation")
            for (key, destination), method in zip(
                values.items(), (Resampling.average, Resampling.min), strict=True
            ):
                reproject(
                    rasterio.band(src, 1), destination,
                    src_transform=src.transform, src_crs=src.crs, src_nodata=src.nodata,
                    dst_transform=target, dst_crs="EPSG:4326", dst_nodata=np.nan,
                    resampling=method,
                )
    else:
        issues.append({"source": "nasadem", "issue": "missing_archive"})
    for key, data in values.items():
        cells[key] = data.ravel()
    return cells


def load_rain_runs(issues):
    """Validate hourly forecast records and leave missing or invalid rainfall as NaN."""
    runs = {}
    weather_grid = None
    for record in read_records("weather"):
        params = record.get("params", {})
        if "run" not in params:
            continue
        init = pd.Timestamp(params["run"], tz="UTC")
        path = available_asset(record)
        if path is None:
            issues.append({"source": "weather", "record": str(init), "issue": "unavailable_file"})
            continue
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            if data["utc_offset_seconds"] != 0 or data["hourly_units"]["precipitation"] != "mm":
                raise ValueError("Expected UTC hourly precipitation in mm")
            grid = (params["models"], data["latitude"], data["longitude"])
            if weather_grid is not None and grid != weather_grid:
                raise ValueError("Weather grid or model differs within a single-location pilot")
            hours = pd.to_datetime(data["hourly"]["time"], utc=True)
            rain = pd.to_numeric(pd.Series(data["hourly"]["precipitation"]), errors="coerce")
            if (not len(hours) or len(hours) != len(rain) or hours.has_duplicates
                    or hours.hasnans or hours[0] != init):
                raise ValueError("Invalid or duplicate hourly time axis")
            if init in runs:
                raise ValueError("Duplicate run initialization")
            rain = rain.where(np.isfinite(rain) & rain.ge(0))
            runs[init] = (pd.Series(rain.to_numpy(), index=hours), str(path.relative_to(ROOT)))
            weather_grid = grid
        except (ValueError, KeyError, TypeError) as error:
            issues.append({"source": "weather", "record": str(init), "issue": str(error)})
    return runs, weather_grid


def daily_forecast(runs, grid, delay_hours):
    """Select one run available by local midnight under the documented delay scenario."""
    rows = []
    delay = pd.Timedelta(hours=delay_hours)
    candidates = sorted(runs, reverse=True)
    model, lat, lon = grid or (None, None, None)
    for day in DAYS:
        local_start = day.tz_localize(LOCAL_TZ)
        local_end = (day + pd.Timedelta(days=1)).tz_localize(LOCAL_TZ)
        decision = local_start.tz_convert("UTC")
        end_utc = local_end.tz_convert("UTC")
        valid_hours = pd.date_range(decision, end_utc, freq="h", inclusive="right")
        init = next((ts for ts in candidates if ts + delay <= decision
                     and valid_hours.isin(runs[ts][0].index).all()), None)
        precip = runs[init][0].reindex(valid_hours) if init is not None else pd.Series(
            np.nan, index=valid_hours
        )
        missing = int(precip.isna().sum())
        rows.append({
            "local_date": day,
            "decision_at_local": local_start,
            "forecast_end_local": local_end,
            "decision_at_utc": decision,
            "forecast_end_utc": end_utc,
            "run_init_utc": init,
            "assumed_available_at_utc": init + delay if init is not None else None,
            "availability_basis": f"assumed_run_delay_{delay_hours}h",
            "weather_model": model,
            "weather_lat": lat,
            "weather_lon": lon,
            "weather_source": runs[init][1] if init is not None else None,
            "forecast_rain_sum_mm": precip.sum(min_count=len(valid_hours)),
            "forecast_rain_max_hour_mm": precip.max() if missing == 0 else np.nan,
            "forecast_missing_hours": missing,
            "weather_status": "no_eligible_run" if init is None else (
                "missing_rain_hours" if missing else "complete"
            ),
        })
    result = pd.DataFrame(rows)
    for field in ("run_init_utc", "assumed_available_at_utc"):
        result[field] = pd.to_datetime(result[field], utc=True)
        result[field.removesuffix("_utc") + "_local"] = result[field].dt.tz_convert(LOCAL_TZ)
    return result


def read_modis_window(path, window, day, layers=MODIS_LAYERS):
    """Read native MCDWD layers, checking the grid, ending day, and fill value."""
    handle = SD(str(path), SDC.READ)
    try:
        attributes = handle.attributes()
        metadata = dict(re.findall(r"^\s*(\w+)\s*=\s*(.+)$",
                                   attributes["StructMetadata.0"], re.MULTILINE))
        if any(metadata.get(key) != value for key, value in MODIS_GRID.items()):
            raise ValueError("Unexpected MODIS grid metadata")
        interval = dict(re.findall(
            r'OBJECT\s*=\s*(RANGE\w+)\s+NUM_VAL\s*=\s*\d+\s+VALUE\s*=\s*"([^"]+)"',
            attributes["CoreMetadata.0"],
        ))
        next_day = (pd.Timestamp(day) + pd.Timedelta(days=1)).strftime("%Y-%m-%d")
        if (interval.get("RANGEBEGINNINGDATE"), interval.get("RANGEENDINGDATE"),
            interval.get("RANGEBEGINNINGTIME"), interval.get("RANGEENDINGTIME")
        ) != (day, next_day, "00:00:00", "00:00:00"):
            raise ValueError("Unexpected MODIS UTC observation window")
        result = {}
        start = (int(window.row_off), int(window.col_off))
        shape = (int(window.height), int(window.width))
        for name, layer in layers.items():
            raster = handle.select(layer)
            try:
                if raster.info()[2] != [4800, 4800] or raster.attributes()["_FillValue"] != 255:
                    raise ValueError(f"Unexpected shape or fill value for {layer}")
                result[name] = raster.get(start=start, count=shape).ravel()
            finally:
                raster.endaccess()
        return result
    finally:
        handle.end()


def modis_evidence(cells, window, issues):
    """Store UTC-day observations as audit evidence, with a separate flag for each failure."""
    frames = []
    for record in read_records("modis"):
        path = available_asset(record)
        if path is None:
            issues.append({"source": "modis", "record": record.get("day"), "issue": "unavailable_file"})
            continue
        try:
            values = read_modis_window(path, window, record["day"])
        except (HDF4Error, KeyError, ValueError) as error:
            issues.append({"source": "modis", "record": record["day"], "issue": str(error)})
            continue
        frame = cells[["cell_id"]].assign(modis_date_utc=pd.Timestamp(record["day"]),
                                         modis_source=str(path.relative_to(ROOT)), **values)
        frames.append(frame)
    cols = ["cell_id", "modis_date_utc", "modis_source", *MODIS_LAYERS]
    evidence = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame(columns=cols)
    evidence["modis_date_utc"] = pd.to_datetime(evidence["modis_date_utc"])
    for field in MODIS_LAYERS:
        evidence[field] = evidence[field].astype("UInt8")
    return evidence


def ird_observations(issues, boundary=None):
    """Keep provenance flags and assign a nominal cell for spatial triage only."""
    base = RAW / "ird" / "HCMC_floods"
    source_file = base / "Sources_floods_HCMC.tab"
    if source_file.is_file():
        references = pd.read_csv(source_file, sep="\t", dtype="string")
        references["Source_id"] = references["Source_id"].str.strip().replace("", pd.NA)
        references["URL"] = references["URL"].str.strip().replace("", pd.NA)
        references = references.dropna().drop_duplicates()
        matches = references.groupby("Source_id")["URL"]
        ref_counts = matches.size()
        ref_candidates = matches.agg("\n".join)
    else:
        ref_counts = pd.Series(dtype="int64")
        ref_candidates = pd.Series(dtype="string")
        issues.append({"source": "ird", "issue": "missing_source_register"})

    gpkg = base / "Layer_files" / "HCMC_Floods_BDD.gpkg"
    columns = ["Obs_id", "Date", "Year", "Location_name", "Spatial_precision", "Geocoding_method",
               "Cause", "Source_id"]
    if not gpkg.is_file():
        issues.append({"source": "ird", "issue": "missing_observations"})
        return pd.DataFrame(columns=[*columns, *KEY, "source_status", "in_pilot"]).astype(
            {"in_pilot": "bool", "cell_id": "string", "local_date": DAYS.dtype}
        )
    points = gpd.read_file(gpkg, layer="Flood_event_locations").to_crs("EPSG:4326")
    rows = pd.DataFrame(points[columns]).copy()
    # IRD Date is the reported calendar day, even when the container supplies a UTC tag.
    rows["local_date"] = pd.to_datetime(rows["Date"].astype("string").str[:10], errors="coerce")
    rows["id_repeated"] = rows["Obs_id"].notna() & rows["Obs_id"].duplicated(keep=False)
    rows["date_year_conflict"] = (
        rows["local_date"].notna() & rows["Year"].notna() & rows["local_date"].dt.year.ne(rows["Year"])
    )
    rows["Source_id"] = rows["Source_id"].astype("string").str.strip().replace("", pd.NA)
    rows["source_ref_count"] = rows["Source_id"].map(ref_counts).fillna(0).astype("Int64")
    rows["source_ref_candidates"] = rows["Source_id"].map(ref_candidates).astype("string")
    rows["source_status"] = np.select(
        [rows["Source_id"].isna(), rows["source_ref_count"].eq(0).to_numpy(dtype=bool),
         rows["source_ref_count"].gt(1).to_numpy(dtype=bool)],
        ["missing_id", "missing_reference", "ambiguous_reference"],
        default="reference_listed_unverified",
    )
    rows["Spatial_precision"] = rows["Spatial_precision"].astype("string").str.strip()
    rows["Geocoding_method"] = rows["Geocoding_method"].astype("string").str.strip()
    valid = points.geometry.geom_type.eq("Point") & points.geometry.is_valid & ~points.geometry.is_empty
    rows["report_lon"] = points.loc[valid].geometry.x
    rows["report_lat"] = points.loc[valid].geometry.y
    west, south, east, north = BOUNDS
    in_bbox = (rows["report_lon"].between(west, east) & rows["report_lat"].between(south, north))
    in_scope = in_bbox
    if boundary is not None:
        in_scope = valid & shapely.covers(boundary, points.geometry.array)
    r, c = rowcol(TILE_TRANSFORM, rows.loc[in_scope, "report_lon"],
                  rows.loc[in_scope, "report_lat"])
    rows["cell_id"] = pd.Series(
        [cell_key(i, j) for i, j in zip(r, c, strict=True)], index=rows.index[in_scope], dtype="string"
    )
    rows["in_pilot"] = in_scope & rows["local_date"].between(DAYS[0], DAYS[-1])
    return rows


def reviewed_labels(path, keys):
    """Only explicit reviews with traceable evidence can supply positive or negative labels."""
    if path is None:
        return keys.iloc[:0].assign(flood_label=pd.Series(dtype="Int8"),
                                    event_id=pd.Series(dtype="string"),
                                    source_ref=pd.Series(dtype="string"),
                                    reason=pd.Series(dtype="string"))
    reviews = pd.read_csv(path, dtype="string").loc[:, REVIEWS]
    reviews = reviews.apply(lambda series: series.str.strip().replace("", pd.NA))
    reviews = reviews.loc[reviews["flood_label"].notna()].copy()
    reviews["local_date"] = pd.to_datetime(reviews["local_date"], format="%Y-%m-%d", errors="raise")
    if reviews[KEY + ["source_ref", "reason"]].isna().any().any():
        raise ValueError("Every label needs its cell, local date, source reference, and review reason")
    if not reviews["flood_label"].isin(["0", "1"]).all():
        raise ValueError("Reviewed labels must be 0, 1, or blank")
    if (reviews["flood_label"].eq("1") & reviews["event_id"].isna()).any():
        raise ValueError("Every positive label needs an event_id for event-based splitting")
    if len(reviews.merge(keys, on=KEY, validate="one_to_one")) != len(reviews):
        raise ValueError("Review contains a cell/date outside the pilot")
    reviews["flood_label"] = reviews["flood_label"].astype("Int8")
    return reviews


def assemble_cell_days(cells, forecast, observations, satellite, reviews_path):
    """Join forecast features, original UTC evidence, and separately reviewed labels."""
    table = cells.merge(forecast, how="cross")
    points = observations.loc[observations["in_pilot"]].copy()
    points["ird_source_needs_review"] = points["source_status"].ne("reference_listed_unverified")
    counts = points.groupby(KEY).agg(
        ird_report_count=("source_status", "size"),
        ird_source_issue_count=("ird_source_needs_review", "sum"),
    ).reset_index()
    table = table.merge(counts, how="left", on=KEY, validate="one_to_one")
    for name in ("ird_report_count", "ird_source_issue_count"):
        table[name] = table[name].fillna(0).astype("int64")

    # A local day overlaps two UTC products. Both remain evidence, not daily ground truth.
    table["_first_utc_date"] = table["decision_at_utc"].dt.tz_localize(None).dt.normalize()
    end_exclusive = table["forecast_end_utc"] - pd.Timedelta(seconds=1)
    table["_last_utc_date"] = end_exclusive.dt.tz_localize(None).dt.normalize()
    for prefix, key in (("prev_utc", "_first_utc_date"), ("same_utc", "_last_utc_date")):
        renamed = satellite.rename(columns={name: f"{prefix}_{name}"
                                            for name in satellite if name != "cell_id"})
        table = table.merge(
            renamed, how="left", left_on=["cell_id", key],
            right_on=["cell_id", f"{prefix}_modis_date_utc"], validate="one_to_one",
        ).drop(columns=key)
        code = table[f"{prefix}_modis_code"]
        table[f"{prefix}_modis_status"] = np.select(
            [code.isna(), code.isin([0, 1, 2, 3]), code.eq(255).fillna(False).to_numpy(dtype=bool)],
            ["missing_file", "classified", "insufficient_observation"],
            default="unexpected_code",
        )

    table = table.merge(reviewed_labels(reviews_path, table[KEY]), on=KEY,
                        how="left", validate="one_to_one")
    table["label_status"] = np.select(
        [table["flood_label"].notna(), table["ird_report_count"].gt(0)],
        ["reviewed", "unreviewed_ird_report"],
        default="unknown",
    )
    table["features_complete"] = table[FEATURES].notna().all(axis=1)
    table["training_eligible"] = table["features_complete"] & table["label_status"].eq("reviewed")
    training = table.loc[table["training_eligible"],
                         [*KEY, "event_id", *FEATURES, "flood_label"]].copy()
    return table, training


def publish_tables(tables, summary):
    """Stage all outputs before replacing files, and publish the summary last."""
    with TemporaryDirectory(dir=DATA, prefix=".preprocess-") as temporary:
        staging = Path(temporary)
        for relative, frame in tables.items():
            staged = staging / relative
            staged.parent.mkdir(parents=True, exist_ok=True)
            frame.to_parquet(staged, index=False)
        summary_path = Path("processed/preprocess_summary.json")
        (staging / summary_path).write_text(
            json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        for relative in [*tables, summary_path]:
            target = DATA / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            (staging / relative).replace(target)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--delay-hours", type=int, default=6,
                        help="Assumed publication lag for archived forecast runs (default 6)")
    parser.add_argument("--reviewed-labels", type=Path, help="Optional reviewed cell-day label CSV")
    args = parser.parse_args()
    if args.delay_hours < 0:
        parser.error("--delay-hours must be nonnegative")
    summary_path = DATA / "processed" / "preprocess_summary.json"
    if summary_path.is_file() and "model_input_sets" in json.loads(summary_path.read_text(encoding="utf-8")):
        parser.error("This workspace contains the old-HCMC dataset. Run preprocess_hcm_old.py.")

    issues = []
    cells, window = build_cells()
    cells = terrain_features(cells, window, issues)
    runs, weather_grid = load_rain_runs(issues)
    forecast = daily_forecast(runs, weather_grid, args.delay_hours)
    observations = ird_observations(issues)
    satellite = modis_evidence(cells, window, issues)
    table, training = assemble_cell_days(cells, forecast, observations, satellite,
                                        args.reviewed_labels)
    class_counts = {str(label): int(training["flood_label"].eq(label).sum()) for label in (0, 1)}
    summary = {
        "bbox_wgs84": BOUNDS,
        "prediction_timezone": LOCAL_TZ,
        "prediction_hour_local": "00:00",
        "assumed_run_delay_hours": args.delay_hours,
        "cell_grid": "native MODIS h28v07, nominal 250 m",
        "prediction_days": len(DAYS),
        "cells": len(cells),
        "eda_rows": len(table),
        "feature_columns": FEATURES,
        "complete_feature_rows": int(table["features_complete"].sum()),
        "missing_rows_by_feature": table[FEATURES].isna().sum().to_dict(),
        "complete_weather_days": int(forecast["weather_status"].eq("complete").sum()),
        "ird_reports_in_pilot": int(observations["in_pilot"].sum()),
        "ird_reports_with_source_lookup_issues": int(
            observations.loc[observations["in_pilot"], "source_status"]
            .ne("reference_listed_unverified").sum()
        ),
        "modis_utc_days": satellite["modis_date_utc"].nunique(),
        "viirs_catalog_hits": sum(r.get("hits", 0) for r in read_records("viirs")),
        "tide_status": "requires_review" if (DATA / "interim/tide_reviews.csv").is_file() else "missing",
        "label_status_counts": table["label_status"].value_counts().to_dict(),
        "training_rows": len(training),
        "training_label_counts": class_counts,
        "has_both_training_classes": all(class_counts.values()),
        "input_issues": issues,
    }
    tables = {
        "interim/terrain_cells.parquet": cells,
        "interim/weather_daily.parquet": forecast,
        "interim/ird_observations.parquet": observations,
        "interim/modis_cell_day_utc.parquet": satellite,
        "processed/pilot_cell_daily.parquet": table,
        "processed/pilot_cell_training.parquet": training,
    }
    publish_tables(tables, summary)
    print(f"{len(cells):,} cells × {len(DAYS)} days → {len(table):,} EDA rows")
    print(f"Training rows: {len(training):,} (0: {class_counts['0']}, 1: {class_counts['1']})")
    print(DATA / "processed/preprocess_summary.json")


if __name__ == "__main__":
    main()
