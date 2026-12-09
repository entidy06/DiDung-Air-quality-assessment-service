"""Publish the offline three-hour dataset for pre-merger Ho Chi Minh City."""

import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

from download_data import ROOT, digest, write_json
from hcm_old_3h_evidence import LABEL_KEY, SLOT_KEY, build_cell_labels, build_tide_slots
from hcm_old_3h_weather import (
    HISTORICAL_DATASETS, ZONE_SLOT_KEY, build_forecast_slots, build_historical_slots, make_slots,
)
from hcm_old_tide import STATIONS
from preprocess_data import DATA, DAYS, LOCAL_TZ

INTERIM = DATA / "interim"
PROCESSED = DATA / "processed"
DEFAULT_OUTPUT = PROCESSED / "hcm_old_3h_v1"
DEFAULT_ANNOTATIONS = DATA / "annotations" / "cell_label_reviews_3h.parquet"


def dated_table(frame, key, expected_rows=None):
    if frame[key].isna().any().any() or frame.duplicated(key).any():
        raise ValueError(f"Null or duplicate output key: {key}")
    if expected_rows is not None and len(frame) != expected_rows:
        raise ValueError(f"Expected {expected_rows} rows by {key}; found {len(frame)}")
    dated = frame.sort_values(key).assign(local_date=lambda table: table.local_date.dt.date)
    return pa.Table.from_pandas(dated, preserve_index=False)


def describe_file(path):
    relative = path.relative_to(ROOT) if path.is_relative_to(ROOT) else path
    return {"path": str(relative), "bytes": path.stat().st_size, "sha256": digest(path, "sha256")}


def publish(output, tables, sources, quality, *, dataset_version="hcm_old_3h_v1"):
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output.parent, prefix=".prepare-3h-") as temporary:
        staged = Path(temporary) / "dataset"
        staged.mkdir()
        for name, table in tables.items():
            path = staged / name
            pq.write_table(table, path, compression="zstd")
            if not pq.read_table(path).equals(table):
                raise ValueError(f"Parquet verification failed for {name}")
        write_json(staged / "quality_report.json", quality)
        manifest = {
            "dataset_version": dataset_version,
            "scope": {"start": str(DAYS[0].date()), "end": str(DAYS[-1].date()), "timezone": LOCAL_TZ},
            "inputs": sources,
            "outputs": {
                file.name: {"rows": tables[file.name].num_rows if file.name in tables else None,
                            "sha256": digest(file, "sha256")}
                for file in sorted(staged.iterdir())
            },
        }
        write_json(staged / "manifest.json", manifest)
        if not output.exists():
            try:
                staged.rename(output)
                return
            except OSError:
                if not output.exists():
                    raise
        previous = output / "manifest.json"
        if (previous.is_file() and json.loads(previous.read_text(encoding="utf-8")) == manifest
                and all((output / name).is_file() and digest(output / name, "sha256") == metadata["sha256"]
                        for name, metadata in manifest["outputs"].items())):
            return
        raise FileExistsError(f"{output} already contains a different dataset. Select a new --output directory.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT, help="Versioned output directory")
    parser.add_argument("--labels", type=Path, default=DEFAULT_ANNOTATIONS, help="Reviewed slot label Parquet")
    args = parser.parse_args()
    paths = {
        "forecast_hourly": INTERIM / "weather_feature_forecasts_hourly.parquet",
        "forecast_daily": PROCESSED / "unsupervised_zone_daily.parquet",
        "historical_hourly": INTERIM / "weather_historical_hourly.parquet",
        "terrain": INTERIM / "terrain_cells.parquet",
        "tide_manifest": DATA / "manifests" / "tide_hcm.json",
        "daily_reviews": INTERIM / "label_reviews.csv",
        "manual_slot_labels": args.labels.resolve(),
    }
    sources = {name: describe_file(path) for name, path in paths.items()}
    cells = pd.read_parquet(paths["terrain"], columns=["cell_id", "weather_zone_id"])
    if cells.isna().any().any() or cells.cell_id.duplicated().any():
        raise ValueError("Static cell lookup has missing or duplicate keys")
    zones = sorted(cells.weather_zone_id.unique())
    slots = make_slots()
    forecast, matched_rain = build_forecast_slots(
        pd.read_parquet(paths["forecast_hourly"]), pd.read_parquet(paths["forecast_daily"]), zones, slots,
    )
    history = build_historical_slots(pd.read_parquet(paths["historical_hourly"]), zones, slots)
    tide, tide_issues, tide_paths = build_tide_slots(slots)
    labels, reviews = build_cell_labels(paths["manual_slot_labels"], paths["daily_reviews"], cells, slots)

    slot_count = len(DAYS) * 8
    forecast_count = len(zones) * slot_count
    if tide.num_rows != len(STATIONS) * slot_count:
        raise ValueError("Tide table must contain one row per station-slot")
    tables = {
        "time_slots_3h.parquet": dated_table(slots, SLOT_KEY, slot_count),
        "forecast_zone_3h.parquet": dated_table(forecast, ZONE_SLOT_KEY, forecast_count),
        "tide_station_3h.parquet": tide,
        "weather_history_3h.parquet": dated_table(
            history, ["dataset", *ZONE_SLOT_KEY], len(HISTORICAL_DATASETS) * forecast_count,
        ),
        "cell_labels_3h.parquet": dated_table(labels, LABEL_KEY),
    }
    if {name: describe_file(path) for name, path in paths.items()} != sources:
        raise ValueError("An input changed during the build; rerun with a consistent snapshot")
    sources["tide_bulletins_used"] = [describe_file(path) for path in sorted(set(tide_paths))]
    quality = summarize(tables, cells, forecast, matched_rain, history, tide_issues, labels, reviews)
    output = args.output.resolve()
    publish(output, tables, sources, quality)
    print(output)
    print(json.dumps(quality, indent=2, ensure_ascii=False))


def summarize(tables, cells, forecast, matched_rain, history, tide_issues, labels, reviews):
    known = labels.loc[labels.target.notna()]
    unassigned = reviews.loc[reviews["_merge"].eq("left_only")]
    extrema = tables["tide_station_3h.parquet"].column("extrema_count").to_pylist()
    return {
        "output_rows": {name: table.num_rows for name, table in tables.items()},
        "static_cells_reused": len(cells),
        "forecast_rain_ready_zone_slots": int(forecast.rain_ready.sum()),
        "forecast_runoff_ready_zone_slots": int(forecast.forecast_runoff_hours.eq(3).sum()),
        "daily_rain_totals_verified": matched_rain,
        "historical_rain_ready_slots_by_dataset": history.assign(
            rain_ready=history.historical_rain_hours.eq(3)
        ).groupby("dataset").rain_ready.sum().to_dict(),
        "historical_valid_slots_by_feature": history[
            [column for column in history if column.startswith("historical_") and not column.endswith("_samples")]
        ].count().to_dict(),
        "tide_station_slots_with_extrema": sum(count > 0 for count in extrema),
        "tide_station_slots_without_extrema": extrema.count(0),
        "tide_extrema_count": sum(extrema),
        "tide_input_issues": tide_issues,
        "label_positive_slots": int(labels.target.eq(1).sum()),
        "label_negative_slots": int(labels.target.eq(0).sum()),
        "label_slots_without_target": int(labels.target.isna().sum()),
        "labeled_slots_by_event_group": known.groupby("event_group_id").size().to_dict(),
        "partial_daily_observations": int(reviews.review_status.eq("observed_partial").sum()),
        "daily_reviews_without_slot": len(unassigned),
        "confirmed_flood_reviews_without_slot": int(
            (unassigned.review_status.eq("confirmed") & unassigned.observed_state.eq("flooded")).sum()
        ),
        "unassigned_daily_reviews_by_status": unassigned.review_status.value_counts().to_dict(),
    }


if __name__ == "__main__":
    main()
