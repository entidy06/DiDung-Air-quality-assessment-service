"""Attach retrospective rain evidence to the reviewed HCMC cell-slot labels."""

import argparse
import json
from pathlib import Path

import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

from build_hcm_old_3h import PROCESSED, dated_table, describe_file, publish
from hcm_old_3h_evidence import LABEL_KEY, SLOT_KEY
from hcm_old_3h_weather import ZONE_SLOT_KEY
from hcm_old_pilot_gauges import RAIN_STATIONS
from hcm_old_zone_priority import local_dates

BASE = PROCESSED / "hcm_old_zone_review_v5"
VERSION = "hcm_old_zone_review_v6"
WINDOW = ["start_local", "end_local"]
SLOT_TIME = ["slot_start_local", "slot_end_local"]
MINUTES = "station_zero_rain_minutes"
BULLETINS = "station_zero_rain_source_refs"
MODEL_RAIN = {
    "era5": "era5_rain_mm",
    "ifs_historical_forecast": "ifs_historical_rain_mm",
}


def station_rain_context(rain, slots):
    """Retain traceable 0 mm windows and measure each slot's covered minutes."""
    rain = rain.loc[
        rain.start_local.lt(slots.slot_end_local.max())
        & rain.end_local.gt(slots.slot_start_local.min())
        & rain.station_id.isin(RAIN_STATIONS.values())
    ]
    by_window = rain.pivot(index=WINDOW, columns="station_id", values="rain_mm")
    all_zero = by_window.reindex(columns=list(RAIN_STATIONS.values())).eq(0).all(axis=1)
    evidence = rain.merge(
        by_window.loc[all_zero].reset_index()[WINDOW], on=WINDOW, validate="many_to_one"
    ).sort_values([*WINDOW, "station_id"])
    if evidence.source_ref.isna().any() or not evidence.end_local.sub(evidence.start_local).eq(pd.Timedelta(days=1)).all():
        raise ValueError("Invalid time range or missing bulletin for a zero-rain window")

    windows = evidence[[*WINDOW, "source_ref"]].drop_duplicates()
    if windows.start_local.lt(windows.end_local.shift()).any():
        raise ValueError("Overlapping zero-rain windows would double-count slot coverage")
    overlap = slots.merge(windows, how="cross")
    start = overlap.slot_start_local.where(overlap.slot_start_local.ge(overlap.start_local), overlap.start_local)
    end = overlap.slot_end_local.where(overlap.slot_end_local.le(overlap.end_local), overlap.end_local)
    overlap[MINUTES] = (end - start).dt.total_seconds().div(60)
    covered = overlap.loc[overlap[MINUTES].gt(0)].groupby(SLOT_KEY).agg(
        **{MINUTES: (MINUTES, "sum"), BULLETINS: ("source_ref", list)}
    ).reset_index()
    context = slots.merge(covered, on=SLOT_KEY, how="left", validate="one_to_one")
    context[MINUTES] = context[MINUTES].fillna(0).astype("Int16")
    return evidence, context


def model_rain_context(history):
    """Use rain totals only when all three hourly values are present."""
    history = history.loc[history.dataset.isin(MODEL_RAIN)].copy()
    history["historical_rain_sum_mm"] = history.historical_rain_sum_mm.where(history.historical_rain_hours.eq(3))
    context = history.pivot(index=ZONE_SLOT_KEY, columns="dataset", values="historical_rain_sum_mm")
    context = context.reindex(columns=list(MODEL_RAIN)).rename(columns=MODEL_RAIN).reset_index()
    rain = context[list(MODEL_RAIN.values())]
    context["both_models_zero_rain"] = rain.eq(0).all(axis=1).astype("boolean").where(rain.notna().all(axis=1))
    return context


def join_label_context(queue, labels, slots, weather):
    """Include candidates and verified outcomes, including outcomes outside the queue."""
    fields = ["weather_zone_id", "address_hint", "review_group"]
    label_fields = ["target", "source_refs", "event_groups", "evidence_status"]
    review = queue[LABEL_KEY + fields].merge(
        labels[LABEL_KEY + fields + label_fields], on=LABEL_KEY, how="outer",
        suffixes=("", "_verified"), validate="one_to_one",
    )
    verified_zone = review["weather_zone_id_verified"]
    both = review.weather_zone_id.notna() & verified_zone.notna()
    if not review.loc[both, "weather_zone_id"].eq(verified_zone[both]).all():
        raise ValueError("The review queue and verified labels disagree on a cell's IFS zone")
    for field in fields:
        review[field] = review[field].fillna(review.pop(f"{field}_verified"))
    review = review.rename(columns={"source_refs": "flood_source_refs"})
    return (
        review.merge(slots, on=SLOT_KEY, validate="many_to_one", how="left")
        .merge(weather, on=ZONE_SLOT_KEY, validate="many_to_one", how="left")
    )


def run(output):
    inputs = {
        "queue": BASE / "cell_review_queue_3h.parquet",
        "verified_labels": BASE / "verified_cell_flood_3h.parquet",
        "observation_log": BASE / "flood_observation_log.parquet",
        "training_labels": BASE / "labeled_cell_examples_3h.parquet",
        "base_quality": BASE / "quality_report.json",
        "slots": PROCESSED / "hcm_old_3h_v1/time_slots_3h.parquet",
        "weather_history": PROCESSED / "hcm_old_3h_v1/weather_history_3h.parquet",
        "rain_bulletins": PROCESSED / "thanh_da_pilot_v2/station_rain_24h.parquet",
    }
    sources = {name: describe_file(path) for name, path in inputs.items()}
    slots = local_dates(pd.read_parquet(inputs["slots"], columns=SLOT_KEY + SLOT_TIME))
    evidence, station = station_rain_context(pd.read_parquet(inputs["rain_bulletins"]), slots)
    weather = model_rain_context(local_dates(pd.read_parquet(inputs["weather_history"])))
    queue = local_dates(pd.read_parquet(inputs["queue"]))
    labels = local_dates(pd.read_parquet(inputs["verified_labels"]))
    review = join_label_context(queue, labels, station, weather)
    if review[SLOT_TIME + ["weather_zone_id"]].isna().any().any():
        raise ValueError("A candidate or label lacks a time slot or IFS zone")

    observations = local_dates(pd.read_parquet(inputs["observation_log"]))
    dry_observations = observations.loc[observations.observed_state.eq("dry_at_observation")]
    training = pq.read_table(inputs["training_labels"])
    summary = {
        "review_rows": len(review),
        "verified_wet": int(review.target.eq(1).sum()),
        "verified_dry": int(review.target.eq(0).sum()),
        "unknown_target": int(review.target.isna().sum()),
        "dry_at_observation_rows": len(dry_observations),
        "all_three_stations_zero_rain_windows": len(evidence[WINDOW].drop_duplicates()),
        "review_rows_with_full_slot_station_zero_rain": int(review[MINUTES].eq(180).sum()),
        "review_rows_with_partial_slot_station_zero_rain": int(review[MINUTES].between(1, 179).sum()),
        "verified_wet_with_full_slot_station_zero_rain": int((review.target.eq(1) & review[MINUTES].eq(180)).sum()),
    }
    previous_quality = json.loads(inputs["base_quality"].read_text(encoding="utf-8"))
    quality = {"base_version": BASE.name, "collection_progress": previous_quality["collection_progress"]} | summary
    tables = {
        "cell_label_review_3h.parquet": dated_table(review, LABEL_KEY),
        "station_zero_rain_evidence_24h.parquet": pa.Table.from_pandas(evidence, preserve_index=False),
        "dry_surface_observations.parquet": dated_table(dry_observations, ["evidence_id", "evidence_row"]),
        "labeled_cell_examples_3h.parquet": training,
    }
    if sources != {name: describe_file(path) for name, path in inputs.items()}:
        raise ValueError("An input changed while the label review was being built")
    publish(output, tables, sources, quality, dataset_version=VERSION)
    print(output)
    print(json.dumps(quality, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=PROCESSED / VERSION)
    run(parser.parse_args().output.resolve())
