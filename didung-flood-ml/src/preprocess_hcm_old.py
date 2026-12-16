"""Build old-HCMC unsupervised features and independent flood evidence."""

import argparse
from collections import Counter
import csv
import json
from pathlib import Path
from tempfile import TemporaryDirectory, mkdtemp

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq
from pyhdf.error import HDF4Error

from download_data import digest, write_json
from hcm_old_forcing import RAIN, TIDE, assign_weather_zones, combine_forcing, tide_forcing, weather_forcing
from hcm_old_geography import BOUNDARY_ARCHIVE, METRIC_CRS, TERRAIN, geography, terrain, water_cover
from preprocess_data import (
    DATA, DAYS, LOCAL_TZ, MODIS_LAYERS, REVIEWS, available_asset, ird_observations, read_modis_window,
    read_records,
)
from update_modis_label_reviews import manual_review_mask

ZONE_KEY = ["weather_zone_id", "local_date"]
PAIR_KEY = ["cell_id", "local_date"]


def write_modis(path, cells, window, indices, issues):
    """Use original UTC day and keep code 255 as explicit insufficient observation."""
    schema = pa.schema([
        ("cell_id", pa.string()), ("modis_date_utc", pa.date32()), ("modis_source", pa.string()),
        *((name, pa.uint8()) for name in MODIS_LAYERS),
    ])
    codes = {name: Counter() for name in MODIS_LAYERS}
    no_observation_days = Counter({name: 0 for name in MODIS_LAYERS})
    rows_by_day = []
    with pq.ParquetWriter(path, schema) as writer:
        for record in read_records("modis"):
            source = available_asset(record)
            day = record["day"]
            if source is None:
                issues.append({"source": "modis", "day": day, "issue": "missing_archive"})
                continue
            try:
                layers = read_modis_window(source, window, day)
            except (HDF4Error, KeyError, ValueError) as error:
                issues.append({"source": "modis", "day": day, "issue": str(error)})
                continue
            piece = {
                "cell_id": cells.cell_id,
                "modis_date_utc": np.repeat(pd.Timestamp(day).date(), len(cells)),
                "modis_source": np.repeat(record["path"], len(cells)),
            }
            counts = {"modis_date_utc": day, "cells_in_scope": len(cells)}
            for name, data in layers.items():
                values = data[indices]
                unique, totals = np.unique(values, return_counts=True)
                codes[name].update(dict(zip(map(int, unique), map(int, totals), strict=True)))
                no_observation_days[name] += int((values == 255).all())
                counts[f"{name}_valid_cells"] = int((values != 255).sum())
                counts[f"{name}_code3_cells"] = int((values == 3).sum())
                piece[name] = values
            writer.write_table(pa.Table.from_pydict(piece, schema=schema))
            rows_by_day.append(counts)
    return pd.DataFrame(rows_by_day), codes, no_observation_days


def load_reviews(path, cells):
    if path is None or not path.is_file():
        return pd.DataFrame(columns=REVIEWS)
    reviews = pd.read_csv(path, dtype="string", keep_default_na=False)
    reviews = reviews.loc[reviews[REVIEWS[2:]].ne("").any(axis=1)].copy()
    in_scope = reviews.cell_id.isin(cells.cell_id)
    in_period = reviews.local_date.isin(DAYS.strftime("%Y-%m-%d"))
    reviews = reviews.loc[in_scope & in_period]
    if reviews.duplicated(PAIR_KEY).any():
        raise ValueError("Repeated key in reviewed evidence")
    return reviews


def cell_days(cells, forcing):
    attrs = ["cell_id", "weather_zone_id", "weather_grid_distance_m", "city_fraction",
             "surface_status", "dem_valid_fraction", *TERRAIN]
    dates = pd.DataFrame({"local_date": DAYS})
    panel = cells[attrs].merge(dates, how="cross")
    panel = panel.merge(
        forcing[[*ZONE_KEY, *RAIN, *TIDE, "rain_ready", "rain_tide_ready"]],
        on=ZONE_KEY, how="left", validate="many_to_one",
    )
    panel["terrain_ready"] = panel[TERRAIN].notna().all(axis=1) & panel.dem_valid_fraction.ge(0.5)
    panel["land_candidate"] = panel.surface_status.eq("land_candidate")
    panel["ready_for_rain_ranking"] = panel.rain_ready & panel.terrain_ready & panel.land_candidate
    panel["ready_for_rain_tide_ranking"] = panel.rain_tide_ready & panel.ready_for_rain_ranking
    return panel


def require_integrity(cells, weather, tide, panel):
    if not cells.cell_id.is_unique or panel.duplicated(PAIR_KEY).any():
        raise ValueError("Duplicate grid cells or cell-day keys")
    if (len(panel) != len(cells) * len(DAYS) or weather.duplicated(ZONE_KEY).any()
            or panel.rain_ready.isna().any()):
        raise ValueError("Incomplete panel or inconsistent weather zone keys")
    later_rain = weather.assumed_available_at_utc.gt(weather.decision_at_utc)
    later_tide = tide.issued_at_local.gt(tide.local_date.dt.tz_localize(LOCAL_TZ))
    if later_rain.any() or later_tide.any():
        raise ValueError("Found a forecast that would not be available at decision time")
    if (weather[RAIN].lt(0).any().any() or
            weather[RAIN[1]].gt(weather[RAIN[0]]).any() or
            cells.elevation_min_m.gt(cells.elevation_mean_m).any()):
        raise ValueError("Rain/terrain feature outside its valid domain")


def publish(staged):
    """Replace both datasets, with same-filesystem backup and rollback on rename failure."""
    history = DATA / "backups"
    history.mkdir(exist_ok=True)
    backup = Path(mkdtemp(prefix="before-hcm-old-", dir=history))
    moved = []
    published = []
    try:
        for name in ("interim", "processed"):
            current = DATA / name
            if current.exists():
                current.rename(backup / name)
                moved.append(name)
            (staged / name).rename(current)
            published.append(name)
    except OSError:
        for name in reversed(published):
            (DATA / name).rename(staged / name)
        for name in reversed(moved):
            (backup / name).rename(DATA / name)
        raise
    return backup


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--replace", action="store_true", help="Archive and replace interim/processed")
    parser.add_argument("--delay-hours", type=int, default=6,
                        help="Publication lag assumption; cached IFS cycles are prior-day 06 UTC")
    parser.add_argument("--reviews", type=Path, default=DATA / "interim" / "label_reviews.csv")
    args = parser.parse_args()
    if args.delay_hours < 0:
        parser.error("--delay-hours must be nonnegative")
    if not args.replace and any((DATA / name).exists() for name in ("interim", "processed")):
        parser.error("Use --replace to stage outputs and archive the existing folders")

    issues = []
    boundary, cells, window, indices = geography()
    terrain(cells, window, indices)
    water_cover(cells, window, indices)
    weather = weather_forcing(args.delay_hours, issues)
    assign_weather_zones(cells, weather)
    tide = tide_forcing(issues)
    forcing = combine_forcing(weather, tide)
    panel = cell_days(cells, forcing)
    require_integrity(cells, weather, tide, panel)
    observations = ird_observations(issues, boundary.geometry.item()).rename(
        columns={"in_pilot": "in_scope_period"}
    )
    observations = observations.loc[observations.cell_id.isin(cells.cell_id)]
    reviews = load_reviews(args.reviews, cells)

    with TemporaryDirectory(prefix=".hcm-old-", dir=DATA) as stage:
        staged = Path(stage)
        interim = staged / "interim"
        processed = staged / "processed"
        for folder in (interim, processed):
            folder.mkdir()
            (folder / ".gitkeep").touch()
        gpkg = interim / "cell_lookup.gpkg"
        boundary.to_file(gpkg, layer="historical_boundary", driver="GPKG", index=False)
        cells.to_file(gpkg, layer="city_cells", driver="GPKG", mode="a", index=False)
        pd.DataFrame(cells.drop(columns="geometry")).to_parquet(interim / "terrain_cells.parquet", index=False)
        weather.to_parquet(interim / "weather_daily.parquet", index=False)
        tide.to_parquet(interim / "tide_daily.parquet", index=False)
        observations.to_parquet(interim / "ird_observations.parquet", index=False)
        reviews.to_csv(interim / "label_reviews.csv", index=False, quoting=csv.QUOTE_ALL)
        modis, codes, modis_blank = write_modis(
            interim / "modis_cell_day_utc.parquet", cells, window, indices, issues
        )
        modis.to_parquet(processed / "modis_daily_coverage.parquet", index=False)
        forcing.to_parquet(processed / "unsupervised_zone_daily.parquet", index=False)
        panel.to_parquet(processed / "unsupervised_cell_daily.parquet", index=False)
        summary = {
            "scope": "Ho Chi Minh City before the July 2025 merger",
            "boundary_source": "GADM 4.1 VNM ADM1 VNM.25_1 (academic local research)",
            "boundary_sha256": digest(BOUNDARY_ARCHIVE, "sha256"),
            "boundary_area_sqkm_utm48n": round(boundary.to_crs(METRIC_CRS).area.item() / 1e6, 2),
            "local_timezone": LOCAL_TZ,
            "first_local_date": DAYS[0].date().isoformat(),
            "last_local_date": DAYS[-1].date().isoformat(),
            "local_days": len(DAYS),
            "cells": len(cells),
            "cell_days": len(panel),
            "surface_status_counts": cells.surface_status.value_counts().to_dict(),
            "terrain_complete_cells": int(cells[TERRAIN].notna().all(axis=1).sum()),
            "weather_zones": weather.weather_zone_id.nunique(),
            "max_weather_grid_distance_m": round(float(cells.weather_grid_distance_m.max()), 1),
            "assumed_rain_publication_lag_h": args.delay_hours,
            "zone_days": len(forcing),
            "zone_days_rain_ready": int(forcing.rain_ready.sum()),
            "zone_days_rain_tide_ready": int(forcing.rain_tide_ready.sum()),
            "tide_days_by_station": tide.groupby("station_id").tide_forecast_peak_m.count().to_dict(),
            "cell_days_rain_ranking_ready": int(panel.ready_for_rain_ranking.sum()),
            "cell_days_rain_tide_ranking_ready": int(panel.ready_for_rain_tide_ranking.sum()),
            "model_input_sets": {"rain": RAIN, "rain_tide_context": [*RAIN, *TIDE]},
            "terrain_ranking_inputs": TERRAIN,
            "modis_utc_days": len(modis),
            "modis_counts_by_code": codes,
            "modis_utc_days_without_observation": modis_blank,
            "ird_points_in_scope_period": int(observations.in_scope_period.sum()),
            "review_rows_with_source": int((manual_review_mask(reviews) & reviews.source_ref.ne("")).sum()),
            "modis_evidence_rows_in_reviews": int(
                reviews["modis_evidence_status"].ne("").sum()
            ) if "modis_evidence_status" in reviews else 0,
            "review_labels": reviews.loc[reviews.flood_label.ne(""), "flood_label"]
            .value_counts().to_dict(),
            "input_issues": issues,
        }
        write_json(processed / "preprocess_summary.json", summary)
        backup = publish(staged)
    print(f"{len(cells):,} cells × {len(DAYS)} days = {len(panel):,} rows")
    print(f"{int(forcing.rain_tide_ready.sum()):,} regional rows with rain and tide")
    print(f"Previous datasets archived at {backup}")


if __name__ == "__main__":
    main()
