"""Select IFS zones first, shortlist their land cells and then join flood evidence."""

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow as pa

from build_hcm_old_3h import describe_file, dated_table, publish
from build_hcm_old_label_context import join_label_context, model_rain_context, station_rain_context
from download_data import RAW, ROOT
from hcm_old_3h_evidence import LABEL_KEY, SLOT_KEY
from hcm_old_3h_weather import ZONE_DAY_KEY, ZONE_SLOT_KEY
from hcm_old_cell_lookup import CELL_FEATURES, address_rows, rank_cells, read_grid, read_roads
from hcm_old_flood_history import EvidenceLocator, build_evidence, compile_targets, review_ird_catalogue
from hcm_old_zone_priority import TOP_ZONES, local_dates, rank_zones
from preprocess_data import DATA, DAYS

VERSION = "hcm_old_zone_review_v1"
PROCESSED = DATA / "processed"
INTERIM = DATA / "interim"
TOP_CELLS = 5
CONTROL_CELLS = 2
CONTROL_SEED = 20251206
HOTSPOT_VERSION = "hcm_old_zone_review_v2"
HOTSPOT_CATALOG = ROOT / "config/hcm_old_tidal_hotspots_public_2025.json"
PUBLIC_COLLECTION_VERSION = "hcm_old_zone_review_v3"
PUBLIC_COLLECTION_CATALOG = ROOT / "config/hcm_old_public_label_collection_2025.json"
IRD_REVIEW_VERSION = "hcm_old_zone_review_v4"
IRD_REVIEW_CATALOG = ROOT / "config/hcm_old_ird_review_2025.json"
MAP_FOLLOWUP_VERSION = "hcm_old_zone_review_v5"
MAP_FOLLOWUP_CATALOG = ROOT / "config/hcm_old_flood_map_followup_2025.json"
PRESS_FOLLOWUP_VERSION = "hcm_old_zone_review_v7"
PRESS_FOLLOWUP_CATALOG = ROOT / "config/hcm_old_press_followup_2025.json"
PHOTO_FOLLOWUP_VERSION = "hcm_old_zone_review_v8"
PHOTO_FOLLOWUP_CATALOG = ROOT / "config/hcm_old_photo_followup_2025.json"
NEW_SOURCE_VERSION = "hcm_old_zone_review_v9"
NEW_SOURCE_CATALOG = ROOT / "config/hcm_old_new_sources_2025.json"
NEXT_SOURCE_VERSION = "hcm_old_zone_review_v10"
NEXT_SOURCE_CATALOG = ROOT / "config/hcm_old_new_sources_followup_2025.json"
TARGETED_SOURCE_VERSION = "hcm_old_zone_review_v11"
TARGETED_SOURCE_CATALOG = ROOT / "config/hcm_old_targeted_sources_2025.json"
FIELD_REVIEW_VERSION = "hcm_old_zone_review_v12"
FIELD_REVIEW_CATALOG = ROOT / "config/hcm_old_field_review_2025.json"
FOOTAGE_REVIEW_VERSION = "hcm_old_zone_review_v13"
FOOTAGE_REVIEW_CATALOG = ROOT / "config/hcm_old_footage_review_2025.json"
STREET_PHOTO_REVIEW_VERSION = "hcm_old_zone_review_v14"
STREET_PHOTO_REVIEW_CATALOG = ROOT / "config/hcm_old_street_photo_review_2025.json"
LANDMARK_REVIEW_VERSION = "hcm_old_zone_review_v15"
LANDMARK_REVIEW_CATALOG = ROOT / "config/hcm_old_landmark_review_2025.json"
TRAINING_WEATHER = [
    "forecast_rain_sum_mm", "forecast_rain_max_hour_mm", "forecast_wet_hours",
    "antecedent_rain_72h_mm", "forecast_runoff_sum_mm", "tide_phu_an_level_m", "tide_slot_proximity",
]

MAP_SOURCES = {
    "osm_roads": {"url": "https://overpass.private.coffee/api/interpreter",
                  "query": '[out:json][timeout:100];way["highway"]["name"](10.35,106.34,11.17,107.04);out geom;',
                  "attribution": "© OpenStreetMap contributors, ODbL"},
    "ward_boundaries": {"url": "https://www.tinhthanhpho.com/data/wards-79.geojson",
                        "version": "168 ward/commune polygons for the post-July-2025 administration"},
    "worldcover": {"url": "https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/map/"
                          "ESA_WorldCover_10m_2021_v200_N09E105_Map.tif",
                   "attribution": "© ESA WorldCover project, contains modified Copernicus Sentinel data (2021)",
                   "version": "2021 v200 N09E105, CC BY 4.0"},
    "waterways": {"url": "https://doi.org/10.23708/8Y16HU", "version": "IRD DataSuds V1, CC BY-NC 4.0"},
}


def make_review_queue(zones, cells, addresses):
    """Only take cell candidates after the zone-slot selection is frozen."""
    visible = addresses.loc[addresses.address_order.eq(1),
                            ["cell_id", "address_hint", "address_match", "address_lat", "address_lon", "osm_way_ref"]]
    ranked = cells.loc[cells.cell_quality.eq("ready")].merge(visible, on="cell_id", validate="one_to_one")
    ranked = ranked.sort_values(["weather_zone_id", "cell_rank"])
    top = {zone: group.head(TOP_CELLS) for zone, group in ranked.groupby("weather_zone_id")}
    lower = ranked.loc[ranked.cell_rank.gt(ranked.ranked_cells_in_zone / 2)
                       & ranked.address_match.ne("coordinates_only") & ranked.cell_rank.gt(TOP_CELLS)]
    controls = {zone: group for zone, group in lower.groupby("weather_zone_id")}
    generator = np.random.default_rng(CONTROL_SEED)
    fields = [*ZONE_SLOT_KEY, "zone_rank", "zone_score", "zone_tie_count", "zone_score_tie_count", "rain_signal",
              "tide_signal", "forecast_rain_sum_mm", "tide_phu_an_level_m", "tide_peak_at_local", "priority_mode"]
    selected = zones.loc[zones.zone_selected, fields].sort_values([*SLOT_KEY, "zone_rank", "weather_zone_id"])
    keys = []
    for row in selected.itertuples(index=False):
        zone = row.weather_zone_id
        chosen = top.get(zone, ranked.iloc[:0])
        pool = controls.get(zone, ranked.iloc[:0])
        sample = generator.choice(len(pool), size=min(CONTROL_CELLS, len(pool)), replace=False)
        for subset, label in ((chosen, "priority_cell"), (pool.iloc[sample], "comparison_cell")):
            keys.extend((cell_id, row.local_date, row.slot_id, label) for cell_id in subset.cell_id)
    picks = pd.DataFrame(keys, columns=[*LABEL_KEY, "review_group"])
    cell_fields = ["cell_id", "weather_zone_id", "cell_rank", "cell_rank_with_ties", "cell_tie_count", "cell_score",
                   *CELL_FEATURES, "address_hint", "address_match", "address_lat", "address_lon", "osm_way_ref"]
    return (picks.merge(ranked[cell_fields], on="cell_id", validate="many_to_one")
            .merge(selected, on=ZONE_SLOT_KEY, validate="many_to_one"))


def summarize_history(zones, daily, queue, evidence, targets):
    slots = zones.copy()
    positives = targets.loc[targets.target.eq(1)]
    day_cells = evidence.loc[evidence.verified_cell_day_flood.eq(True)].dropna(subset=["cell_id", "weather_zone_id"])
    zone_reports = evidence.loc[evidence.observed_state.eq("flooded")].dropna(subset="weather_zone_id")
    slot_reports = zone_reports.dropna(subset="slot_id")
    slots = slots.assign(
        verified_flood_cells=slots.set_index(ZONE_SLOT_KEY).index.map(positives.groupby(ZONE_SLOT_KEY).cell_id.nunique()),
        observed_reports=slots.set_index(ZONE_SLOT_KEY).index.map(slot_reports.groupby(ZONE_SLOT_KEY).evidence_id.nunique()),
        shortlisted_cells=slots.set_index(ZONE_SLOT_KEY).index.map(queue.groupby(ZONE_SLOT_KEY).cell_id.nunique()),
    )
    counts = ["verified_flood_cells", "observed_reports", "shortlisted_cells"]
    slots[counts] = slots[counts].fillna(0).astype("int32")
    slots["review_coverage"] = np.select(
        [slots.verified_flood_cells.gt(0), slots.observed_reports.gt(0)],
        ["located_cell_evidence", "zone_report_without_verified_cell"], default="no_observation_in_reviewed_sources",
    )

    grouped = slots.groupby(ZONE_DAY_KEY)
    days = grouped.agg(rain_sum_mm=("forecast_rain_sum_mm", "sum"), rain_valid_slots=("rain_ready", "sum"),
                       max_zone_score=("zone_score", "max"), priority_slots=("zone_selected", "sum"),
                       verified_flood_cell_slots=("verified_flood_cells", "sum")).reset_index()
    days["rain_sum_mm"] = days.rain_sum_mm.where(days.rain_valid_slots.eq(8))
    observed_cells = day_cells.groupby(ZONE_DAY_KEY).cell_id.nunique().rename("verified_flood_cells_in_day")
    observed_sources = zone_reports.groupby(ZONE_DAY_KEY).evidence_id.nunique().rename("flood_report_count")
    day_only = day_cells.loc[day_cells.slot_id.isna()].groupby(ZONE_DAY_KEY).cell_id.nunique().rename("day_only_cells")
    days = (days.merge(daily, on=ZONE_DAY_KEY, validate="one_to_one")
            .merge(observed_cells, on=ZONE_DAY_KEY, how="left", validate="one_to_one")
            .merge(observed_sources, on=ZONE_DAY_KEY, how="left", validate="one_to_one")
            .merge(day_only, on=ZONE_DAY_KEY, how="left", validate="one_to_one"))
    counts = ["verified_flood_cells_in_day", "flood_report_count", "day_only_cells"]
    days[counts] = days[counts].fillna(0).astype("int32")
    days["review_coverage"] = np.select(
        [days.verified_flood_cells_in_day.gt(0), days.flood_report_count.gt(0)],
        ["located_cell_evidence", "zone_report_without_verified_cell"], default="no_observation_in_reviewed_sources",
    )
    return slots, days


def summarize_quality(zones, days, cells, addresses, queue, evidence, targets, sources, water_count, osm_snapshot):
    known = targets.loc[targets.target.eq(1)].merge(cells[["cell_id", "ranked_cells_in_zone"]],
                                                   on="cell_id", validate="many_to_one")
    observed_zones = known[ZONE_SLOT_KEY].drop_duplicates().merge(
        zones[ZONE_SLOT_KEY + ["zone_selected", "rain_only_zone_selected", "zone_score_tie_count"]],
        on=ZONE_SLOT_KEY, validate="one_to_one",
    )
    events = known.explode("event_groups")
    stats_by_event = events.assign(
        in_priority_cells=events.review_group.eq("priority_cell"),
        in_top_5pct_of_selected_zone=events.zone_selected & events.cell_rank.le(
            np.ceil(events.ranked_cells_in_zone * 0.05)
        ),
    ).groupby("event_groups").agg(cell_slots=("cell_id", "size"), zone_selected=("zone_selected", "sum"),
                                in_priority_cells=("in_priority_cells", "sum"),
                                in_top_5pct_of_selected_zone=("in_top_5pct_of_selected_zone", "sum"))
    primary = addresses.loc[addresses.address_order.eq(1)]
    located = evidence.loc[evidence.verified_cell_day_flood.eq(True)]
    public = evidence.loc[evidence.evidence_type.eq("reviewed_public_report")]
    coverage = {
        "zone_days": len(days), "zone_slots": len(zones), "selected_zone_slots": int(zones.zone_selected.sum()),
        "slots_with_selected_zones": int(zones.loc[zones.zone_selected, SLOT_KEY].drop_duplicates().shape[0]),
        "slots_selected_above_zone_budget_due_to_ties": int(zones.groupby(SLOT_KEY).zone_selected.sum().gt(TOP_ZONES).sum()),
        "zone_slots_with_forecast_rank": int(zones.zone_rank.notna().sum()),
        "zone_slots_using_short_history_fallback": int(zones.rain_basis.eq("same_slot_zones_warmup").sum()),
        "zone_slots_without_eligible_tide_peak": int(zones.tide_signal.isna().sum()),
        "cells": len(cells), "ranked_cells": int(cells.cell_rank.notna().sum()),
        "cell_quality": cells.cell_quality.value_counts().to_dict(), "named_waterway_polygons": water_count,
        "address_rows": len(addresses), "cells_by_primary_address_match": primary.address_match.value_counts().to_dict(),
        "cells_with_ward": int(primary.ward_name.notna().sum()), "osm_snapshot_utc": osm_snapshot,
        "queue_rows_by_group": queue.review_group.value_counts().to_dict(),
        "selected_zone_slots_without_ranked_cells": int(zones.loc[zones.zone_selected, "shortlisted_cells"].eq(0).sum()),
        "evidence_rows": len(evidence), "evidence_dates": int(evidence.local_date.nunique()),
        "reviewed_web_observations": int(public.evidence_id.nunique()),
        "reviewed_web_urls": int(public.source_ref.nunique()),
        "web_observations_located_to_cells": int(public.loc[public.cell_id.notna(), "evidence_id"].nunique()),
        "verified_flood_cell_days": int(located[["cell_id", "local_date"]].drop_duplicates().shape[0]),
        "verified_flood_days": int(located.local_date.nunique()),
        "verified_flood_cell_slots": len(known),
        "verified_flood_time_slots": int(known[SLOT_KEY].drop_duplicates().shape[0]),
        "verified_flood_zone_slots": len(observed_zones),
        "verified_flood_zone_slots_selected": int(observed_zones.zone_selected.sum()),
        "verified_flood_zone_slots_selected_by_rain_baseline": int(observed_zones.rain_only_zone_selected.sum()),
        "verified_flood_zone_slots_with_equal_scores_in_all_zones": int(observed_zones.zone_score_tie_count.eq(
            cells.weather_zone_id.nunique()
        ).sum()),
        "verified_dry_cell_slots": int(targets.target.eq(0).sum()),
        "verified_flood_cell_slots_in_selected_zones": int(known.zone_selected.sum()),
        "verified_flood_cell_slots_on_priority_list": int(known.review_group.eq("priority_cell").sum()),
        "found_groups": stats_by_event.to_dict("index"), "source_catalogues": sources,
    }
    return coverage


def additional_labels(labels, baseline_path):
    key = LABEL_KEY + ["target"]
    baseline = local_dates(pd.read_parquet(baseline_path, columns=key))
    changes = labels.merge(baseline, on=key, how="outer", indicator=True, validate="one_to_one")
    if changes["_merge"].eq("right_only").any():
        raise ValueError(f"Previously verified labels were lost from {baseline_path}")
    return changes.loc[changes["_merge"].eq("left_only"), labels.columns]


def run(output, *, hotspot_supplement=False, public_collection=False, ird_review=False, map_followup=False,
        press_followup=False, photo_followup=False, new_sources=False, next_sources=False, targeted_sources=False,
        field_review=False, footage_review=False, street_photo_review=False, landmark_review=False):
    street_photo_review = street_photo_review or landmark_review
    footage_review = footage_review or street_photo_review
    field_review = field_review or footage_review
    targeted_sources = targeted_sources or field_review
    next_sources = next_sources or targeted_sources
    new_sources = new_sources or next_sources
    photo_followup = photo_followup or new_sources
    press_followup = press_followup or photo_followup
    map_followup = map_followup or press_followup
    ird_review = ird_review or map_followup
    public_collection = public_collection or ird_review
    inputs = {
        "grid": INTERIM / "cell_lookup.gpkg",
        "waterways": RAW / "ird/HCMC_floods/Layer_files/HCMC_water.gpkg",
        "osm_roads": RAW / "osm/hcm_old_roads.overpass.json",
        "ward_boundaries": RAW / "boundaries/hcm_wards_2025.geojson",
        "worldcover": RAW / "worldcover/ESA_WorldCover_10m_2021_v200_N09E105_Map.tif",
        "forecast_daily": PROCESSED / "unsupervised_zone_daily.parquet",
        "forecast_slots": PROCESSED / "hcm_old_3h_v1/forecast_zone_3h.parquet",
        "tide_slots": PROCESSED / "hcm_old_3h_v1/tide_station_3h.parquet",
        "time_slots": PROCESSED / "hcm_old_3h_v1/time_slots_3h.parquet",
        "review_slots": PROCESSED / "hcm_old_3h_v1/cell_labels_3h.parquet",
        "review_daily": INTERIM / "label_reviews.csv",
        "ird_leads": INTERIM / "ird_observations.parquet",
        "curated": ROOT / "config/hcm_old_flood_sources_2025.json",
    }
    supplements = []
    landmarks = []
    landmark_way_ids = {}
    if hotspot_supplement or public_collection:
        inputs["hotspots"] = HOTSPOT_CATALOG
        supplements.append(HOTSPOT_CATALOG)
    if public_collection:
        inputs["public_collection"] = PUBLIC_COLLECTION_CATALOG
        inputs["collection_baseline"] = PROCESSED / HOTSPOT_VERSION / "labeled_cell_examples_3h.parquet"
        for name in ("thong_tay_hoi_office_way_1184882598.json", "quoc_huong_university_way_1023330892.json"):
            path = RAW / "osm" / name
            inputs[name] = path
            landmarks.append(path)
        supplements.append(PUBLIC_COLLECTION_CATALOG)
    if ird_review:
        ird_raw = RAW / "ird/HCMC_floods"
        inputs.update({
            "ird_review": IRD_REVIEW_CATALOG,
            "ird_event_locations": ird_raw / "Flood_event_locations.tab",
            "ird_source_register": ird_raw / "Sources_floods_HCMC.tab",
            "ird_flood_geopackage": ird_raw / "Layer_files/HCMC_Floods_BDD.gpkg",
            "ird_review_baseline": PROCESSED / PUBLIC_COLLECTION_VERSION / "labeled_cell_examples_3h.parquet",
        })
        supplements.append(IRD_REVIEW_CATALOG)
    if map_followup:
        inputs["map_followup"] = MAP_FOLLOWUP_CATALOG
        inputs["map_followup_baseline"] = PROCESSED / IRD_REVIEW_VERSION / "labeled_cell_examples_3h.parquet"
        supplements.append(MAP_FOLLOWUP_CATALOG)
    if press_followup:
        inputs["press_followup"] = PRESS_FOLLOWUP_CATALOG
        inputs["press_followup_baseline"] = PROCESSED / "hcm_old_zone_review_v6/labeled_cell_examples_3h.parquet"
        inputs["weather_history"] = PROCESSED / "hcm_old_3h_v1/weather_history_3h.parquet"
        inputs["rain_bulletins"] = PROCESSED / "thanh_da_pilot_v2/station_rain_24h.parquet"
        supplements.append(PRESS_FOLLOWUP_CATALOG)
    if photo_followup:
        inputs["photo_followup"] = PHOTO_FOLLOWUP_CATALOG
        inputs["photo_followup_baseline"] = PROCESSED / PRESS_FOLLOWUP_VERSION / "labeled_cell_examples_3h.parquet"
        inputs["thanh_da_landmarks"] = RAW / "osm/thanh_da_landmarks.osm.json"
        landmarks.append(inputs["thanh_da_landmarks"])
        landmark_way_ids[inputs["thanh_da_landmarks"]] = {907749708, 1342714940}
        supplements.append(PHOTO_FOLLOWUP_CATALOG)
    if new_sources:
        inputs["new_sources"] = NEW_SOURCE_CATALOG
        inputs["new_sources_baseline"] = PROCESSED / PHOTO_FOLLOWUP_VERSION / "labeled_cell_examples_3h.parquet"
        supplements.append(NEW_SOURCE_CATALOG)
    if next_sources:
        inputs["next_sources"] = NEXT_SOURCE_CATALOG
        inputs["next_sources_baseline"] = PROCESSED / NEW_SOURCE_VERSION / "labeled_cell_examples_3h.parquet"
        supplements.append(NEXT_SOURCE_CATALOG)
    if targeted_sources:
        inputs["targeted_sources"] = TARGETED_SOURCE_CATALOG
        inputs["targeted_sources_baseline"] = PROCESSED / NEXT_SOURCE_VERSION / "labeled_cell_examples_3h.parquet"
        supplements.append(TARGETED_SOURCE_CATALOG)
    if field_review:
        inputs["field_review"] = FIELD_REVIEW_CATALOG
        inputs["field_review_baseline"] = PROCESSED / TARGETED_SOURCE_VERSION / "labeled_cell_examples_3h.parquet"
        supplements.append(FIELD_REVIEW_CATALOG)
    if footage_review:
        inputs["footage_review"] = FOOTAGE_REVIEW_CATALOG
        inputs["footage_review_baseline"] = PROCESSED / FIELD_REVIEW_VERSION / "labeled_cell_examples_3h.parquet"
        supplements.append(FOOTAGE_REVIEW_CATALOG)
    if street_photo_review:
        inputs["street_photo_review"] = STREET_PHOTO_REVIEW_CATALOG
        inputs["street_photo_review_baseline"] = PROCESSED / FOOTAGE_REVIEW_VERSION / "labeled_cell_examples_3h.parquet"
        supplements.append(STREET_PHOTO_REVIEW_CATALOG)
    if landmark_review:
        inputs["landmark_review"] = LANDMARK_REVIEW_CATALOG
        inputs["landmark_review_baseline"] = PROCESSED / STREET_PHOTO_REVIEW_VERSION / "labeled_cell_examples_3h.parquet"
        supplements.append(LANDMARK_REVIEW_CATALOG)
    source_files = {key: describe_file(path) for key, path in inputs.items()}
    zones, daily = rank_zones(inputs["forecast_slots"], inputs["tide_slots"], inputs["time_slots"], inputs["forecast_daily"])
    print(f"Ranked {len(zones):,} zone-slots and selected {zones.zone_selected.sum():,}", flush=True)

    grid, city, clipped = read_grid(inputs["grid"])
    cells, water_count = rank_cells(grid, set(zones.loc[zones.zone_selected, "weather_zone_id"]),
                                     inputs["worldcover"], inputs["waterways"], city, clipped)
    roads, snapshot = read_roads(inputs["osm_roads"])
    addresses = address_rows(grid, clipped, roads, inputs["ward_boundaries"], snapshot)
    primary = addresses.loc[addresses.address_order.eq(1)].dropna(subset="ward_name")
    wards = primary.groupby(["weather_zone_id", "ward_name"]).size().rename("cell_count").reset_index()
    wards = wards.sort_values(["cell_count", "ward_name"], ascending=[False, True])
    areas = wards.groupby("weather_zone_id").ward_name.agg(lambda values: ", ".join(values.iloc[:4]))
    zones["search_area_hint"] = zones.weather_zone_id.map(areas)
    queue = make_review_queue(zones, cells, addresses)
    print(f"Built {len(addresses):,} address rows and {len(queue):,} candidates in selected zones", flush=True)

    locator = EvidenceLocator(grid, clipped, roads, inputs["ward_boundaries"], landmarks=landmarks,
                              landmark_way_ids=landmark_way_ids)
    evidence, sources = build_evidence(addresses, zones, inputs["curated"], locator, inputs["review_slots"],
                                       inputs["review_daily"], inputs["ird_leads"], supplements=supplements)
    targets = compile_targets(evidence, cells, queue)
    zones, days = summarize_history(zones, daily, queue, evidence, targets)
    quality = summarize_quality(zones, days, cells, addresses, queue, evidence, targets, sources, water_count, snapshot)

    if set(cells.cell_id) != set(addresses.cell_id) or cells.cell_id.duplicated().any():
        raise ValueError("Cell feature or address coverage does not match the grid")
    if addresses.duplicated(["cell_id", "address_order"]).any():
        raise ValueError("Duplicate cell address order")
    zone_count = cells.weather_zone_id.nunique()
    tables = {
        "zone_priority_3h.parquet": dated_table(zones, ZONE_SLOT_KEY, zone_count * len(DAYS) * 8),
        "zone_history_daily.parquet": dated_table(days, ZONE_DAY_KEY, zone_count * len(DAYS)),
        "cell_features.parquet": pa.Table.from_pandas(cells, preserve_index=False),
        "cell_addresses.parquet": pa.Table.from_pandas(addresses, preserve_index=False),
        "cell_review_queue_3h.parquet": dated_table(queue, LABEL_KEY),
        "flood_observation_log.parquet": dated_table(evidence, ["evidence_id", "evidence_row"]),
        "verified_cell_flood_3h.parquet": dated_table(targets, LABEL_KEY),
    }
    if supplements:
        labeled = targets.dropna(subset="target")[
            LABEL_KEY + ["weather_zone_id", "target", "event_groups", "source_refs"]
        ]
        labels = (labeled
                  .merge(zones[ZONE_SLOT_KEY + TRAINING_WEATHER + ["decision_at_utc"]],
                         on=ZONE_SLOT_KEY, how="left", validate="many_to_one")
                  .merge(cells[["cell_id", *CELL_FEATURES, "cell_quality"]],
                         on="cell_id", how="left", validate="many_to_one"))
        if labels[["decision_at_utc", "cell_quality"]].isna().any().any():
            raise ValueError("Verified outcomes lack a matching feature row")
        quality["example_features"] = TRAINING_WEATHER + CELL_FEATURES
        tables["labeled_cell_examples_3h.parquet"] = dated_table(labels, LABEL_KEY)
    version = HOTSPOT_VERSION if hotspot_supplement else VERSION
    if public_collection:
        version = PUBLIC_COLLECTION_VERSION
        additions = additional_labels(labels, inputs["collection_baseline"])
        wet = int(additions.target.eq(1).sum())
        dry = int(additions.target.eq(0).sum())
        quality["collection_progress"] = {
            "baseline": HOTSPOT_VERSION, "goal_new_labels": 570, "goal_new_wet": 170, "goal_new_dry": 400,
            "new_wet": wet, "new_dry": dry, "remaining_wet": max(0, 170 - wet), "remaining_dry": max(0, 400 - dry),
        }
        tables["new_verified_examples_3h.parquet"] = dated_table(additions, LABEL_KEY)
    if ird_review:
        version = IRD_REVIEW_VERSION
        audit, ird_summary = review_ird_catalogue(
            inputs["ird_event_locations"], inputs["ird_source_register"], inputs["ird_leads"],
            inputs["ird_review"], evidence,
        )
        ird_labels = local_dates(pd.read_parquet(inputs["map_followup_baseline"])) if map_followup else labels
        additions = additional_labels(ird_labels, inputs["ird_review_baseline"])
        quality["ird_review"] = ird_summary | {
            "baseline": PUBLIC_COLLECTION_VERSION,
            "new_wet": int(additions.target.eq(1).sum()),
            "new_dry": int(additions.target.eq(0).sum()),
        }
        tables["ird_source_review.parquet"] = dated_table(audit, ["obs_id"])
        tables["ird_new_verified_examples_3h.parquet"] = dated_table(additions, LABEL_KEY)
    if map_followup:
        version = MAP_FOLLOWUP_VERSION
        map_labels = local_dates(pd.read_parquet(inputs["press_followup_baseline"])) if press_followup else labels
        additions = additional_labels(map_labels, inputs["map_followup_baseline"])
        quality["map_followup"] = {
            "baseline": IRD_REVIEW_VERSION,
            "new_wet": int(additions.target.eq(1).sum()),
            "new_dry": int(additions.target.eq(0).sum()),
        }
        tables["map_new_verified_examples_3h.parquet"] = dated_table(additions, LABEL_KEY)
    if press_followup:
        version = PRESS_FOLLOWUP_VERSION
        press_labels = local_dates(pd.read_parquet(inputs["photo_followup_baseline"])) if photo_followup else labels
        additions = additional_labels(press_labels, inputs["press_followup_baseline"])
        quality["press_followup"] = {
            "baseline": "hcm_old_zone_review_v6",
            "new_wet": int(additions.target.eq(1).sum()),
            "new_dry": int(additions.target.eq(0).sum()),
        }
        tables["press_new_verified_examples_3h.parquet"] = dated_table(additions, LABEL_KEY)
        slot_columns = SLOT_KEY + ["slot_start_local", "slot_end_local"]
        slots = local_dates(pd.read_parquet(inputs["time_slots"], columns=slot_columns))
        rain_evidence, station = station_rain_context(pd.read_parquet(inputs["rain_bulletins"]), slots)
        weather = model_rain_context(local_dates(pd.read_parquet(inputs["weather_history"])))
        tables["cell_label_review_3h.parquet"] = dated_table(join_label_context(queue, targets, station, weather), LABEL_KEY)
        tables["station_zero_rain_evidence_24h.parquet"] = pa.Table.from_pandas(rain_evidence, preserve_index=False)
        dry = evidence.loc[evidence.observed_state.eq("dry_at_observation")]
        tables["dry_surface_observations.parquet"] = dated_table(dry, ["evidence_id", "evidence_row"])
    if photo_followup:
        version = PHOTO_FOLLOWUP_VERSION
        photo_labels = local_dates(pd.read_parquet(inputs["new_sources_baseline"])) if new_sources else labels
        additions = additional_labels(photo_labels, inputs["photo_followup_baseline"])
        quality["photo_followup"] = {
            "baseline": PRESS_FOLLOWUP_VERSION,
            "new_wet": int(additions.target.eq(1).sum()),
            "new_dry": int(additions.target.eq(0).sum()),
        }
        tables["photo_new_verified_examples_3h.parquet"] = dated_table(additions, LABEL_KEY)
    if new_sources:
        version = NEW_SOURCE_VERSION
        new_source_labels = local_dates(pd.read_parquet(inputs["next_sources_baseline"])) if next_sources else labels
        additions = additional_labels(new_source_labels, inputs["new_sources_baseline"])
        quality["new_sources"] = {
            "baseline": PHOTO_FOLLOWUP_VERSION,
            "new_wet": int(additions.target.eq(1).sum()),
            "new_dry": int(additions.target.eq(0).sum()),
        }
        tables["new_source_verified_examples_3h.parquet"] = dated_table(additions, LABEL_KEY)
    if next_sources:
        version = NEXT_SOURCE_VERSION
        next_source_labels = (
            local_dates(pd.read_parquet(inputs["targeted_sources_baseline"])) if targeted_sources else labels
        )
        additions = additional_labels(next_source_labels, inputs["next_sources_baseline"])
        quality["next_sources"] = {
            "baseline": NEW_SOURCE_VERSION,
            "new_wet": int(additions.target.eq(1).sum()),
            "new_dry": int(additions.target.eq(0).sum()),
        }
        tables["next_source_verified_examples_3h.parquet"] = dated_table(additions, LABEL_KEY)
    if targeted_sources:
        version = TARGETED_SOURCE_VERSION
        targeted_labels = local_dates(pd.read_parquet(inputs["field_review_baseline"])) if field_review else labels
        additions = additional_labels(targeted_labels, inputs["targeted_sources_baseline"])
        quality["targeted_sources"] = {
            "baseline": NEXT_SOURCE_VERSION,
            "new_wet": int(additions.target.eq(1).sum()),
            "new_dry": int(additions.target.eq(0).sum()),
        }
        tables["targeted_source_verified_examples_3h.parquet"] = dated_table(additions, LABEL_KEY)
    if field_review:
        version = FIELD_REVIEW_VERSION
        field_labels = local_dates(pd.read_parquet(inputs["footage_review_baseline"])) if footage_review else labels
        save_field_review_progress("field_review", field_labels, inputs, quality, tables)
    if footage_review:
        version = FOOTAGE_REVIEW_VERSION
        footage_labels = (local_dates(pd.read_parquet(inputs["street_photo_review_baseline"]))
                          if street_photo_review else labels)
        save_field_review_progress("footage_review", footage_labels, inputs, quality, tables)
    if street_photo_review:
        version = STREET_PHOTO_REVIEW_VERSION
        street_photo_labels = (local_dates(pd.read_parquet(inputs["landmark_review_baseline"]))
                               if landmark_review else labels)
        save_field_review_progress("street_photo_review", street_photo_labels, inputs, quality, tables)
    if landmark_review:
        version = LANDMARK_REVIEW_VERSION
        save_field_review_progress("landmark_review", labels, inputs, quality, tables)
    if {name: describe_file(path) for name, path in inputs.items()} != source_files:
        raise ValueError("An input changed while the review dataset was being built")
    source_files.update({name: source_files[name] | metadata for name, metadata in MAP_SOURCES.items()})
    publish(output, tables, source_files, quality, dataset_version=version)
    print(output)
    print(json.dumps({key: value for key, value in quality.items() if key != "source_catalogues"}, indent=2))


def save_field_review_progress(stage, labels, inputs, quality, tables):
    baseline = inputs[f"{stage}_baseline"]
    additions = additional_labels(labels, baseline)
    wet, dry = (int(labels.target.eq(target).sum()) for target in (1, 0))
    quality[stage] = {
        "baseline": baseline.parent.name,
        "new_wet": int(additions.target.eq(1).sum()),
        "new_dry": int(additions.target.eq(0).sum()),
        "goal_total_labels": 500,
        "goal_total_wet": 200,
        "remaining_total_labels": max(0, 500 - wet - dry),
        "remaining_wet": max(0, 200 - wet),
    }
    tables[f"{stage}_verified_examples_3h.parquet"] = dated_table(additions, LABEL_KEY)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--hotspot-supplement", action="store_true")
    parser.add_argument("--public-collection", action="store_true")
    parser.add_argument("--ird-review", action="store_true", help="Include reviewed IRD source articles and audit")
    parser.add_argument("--map-followup", action="store_true", help="Include observations found through hotspot leads")
    parser.add_argument("--press-followup", action="store_true", help="Include further reviewed press and drainage sources")
    parser.add_argument("--photo-followup", action="store_true", help="Include geolocated photos and reviewed road observations")
    parser.add_argument("--new-sources", action="store_true", help="Include the new-source review after v8")
    parser.add_argument("--next-sources", action="store_true", help="Include the new-source review after v9")
    parser.add_argument("--targeted-sources", action="store_true", help="Include the targeted search after v10")
    parser.add_argument("--field-review", action="store_true", help="Include the field evidence reviewed after v11")
    parser.add_argument("--footage-review", action="store_true", help="Include the video evidence reviewed after v12")
    parser.add_argument("--street-photo-review", action="store_true", help="Include the street photos reviewed after v13")
    parser.add_argument("--landmark-review", action="store_true", help="Include the street landmarks reviewed after v14")
    args = parser.parse_args()
    version = VERSION
    if args.hotspot_supplement:
        version = HOTSPOT_VERSION
    if args.public_collection:
        version = PUBLIC_COLLECTION_VERSION
    if args.ird_review:
        version = IRD_REVIEW_VERSION
    if args.map_followup:
        version = MAP_FOLLOWUP_VERSION
    if args.press_followup:
        version = PRESS_FOLLOWUP_VERSION
    if args.photo_followup:
        version = PHOTO_FOLLOWUP_VERSION
    if args.new_sources:
        version = NEW_SOURCE_VERSION
    if args.next_sources:
        version = NEXT_SOURCE_VERSION
    if args.targeted_sources:
        version = TARGETED_SOURCE_VERSION
    if args.field_review:
        version = FIELD_REVIEW_VERSION
    if args.footage_review:
        version = FOOTAGE_REVIEW_VERSION
    if args.street_photo_review:
        version = STREET_PHOTO_REVIEW_VERSION
    if args.landmark_review:
        version = LANDMARK_REVIEW_VERSION
    run((args.output or PROCESSED / version).resolve(), hotspot_supplement=args.hotspot_supplement,
        public_collection=args.public_collection, ird_review=args.ird_review, map_followup=args.map_followup,
        press_followup=args.press_followup, photo_followup=args.photo_followup, new_sources=args.new_sources,
        next_sources=args.next_sources, targeted_sources=args.targeted_sources, field_review=args.field_review,
        footage_review=args.footage_review, street_photo_review=args.street_photo_review,
        landmark_review=args.landmark_review)


if __name__ == "__main__":
    main()
