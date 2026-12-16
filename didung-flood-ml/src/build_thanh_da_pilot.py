"""Build the Thanh Da pilot panel, independent evidence and equal-budget gate replay."""

import argparse
import json
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import pyarrow as pa
import shapely
from shapely.geometry import LineString, Polygon

from build_hcm_old_3h import describe_file, publish
from build_hcm_old_flood_review import PROCESSED, TOP_CELLS
from download_data import RAW, ROOT
from hcm_old_3h_evidence import LABEL_KEY, SLOT_KEY
from hcm_old_3h_weather import ZONE_SLOT_KEY
from hcm_old_cell_lookup import CELL_FEATURES
from hcm_old_geography import METRIC_CRS
from hcm_old_pilot_gauges import extract_gauges
from preprocess_data import DAYS, LOCAL_TZ

VERSION = "thanh_da_pilot_v1"
ZONE = "weather_zone_id"
SOURCE = PROCESSED / "hcm_old_zone_review_v1"
WEATHER = ["forecast_rain_sum_mm", "forecast_rain_max_hour_mm", "forecast_wet_hours",
           "antecedent_rain_72h_mm", "forecast_runoff_sum_mm", "tide_phu_an_level_m", "tide_slot_proximity"]
GAUGES = ["prior_mac_dinh_chi_mm", "prior_tan_son_hoa_mm", "prior_phu_an_peak_m"]
FEATURES = WEATHER + GAUGES + CELL_FEATURES


def pilot_cells(cells, ward_path):
    wards = gpd.read_file(ward_path, columns=["name"]).to_crs(4326)
    ward = wards.loc[wards.name.eq("Phường Bình Quới"), "geometry"]
    if len(ward) != 1:
        raise ValueError("Expected one Bình Quới polygon")
    inside = shapely.covers(ward.iat[0], shapely.points(cells.cell_lon, cells.cell_lat))
    pilot = cells.loc[inside].copy()
    if pilot[ZONE].nunique() != 1 or pilot.empty:
        raise ValueError("Verify zone mapping for this pilot before replay")
    return pilot


def select_zones(zones, pilot_zone):
    budget = zones.groupby(SLOT_KEY).zone_selected.transform("sum")
    watch = (zones[ZONE].eq(pilot_zone) & zones.tide_alert_grade.ge(1)
             & zones.tide_slot_proximity.gt(0) & budget.gt(0))
    rainy = zones.rain_signal.gt(0) & zones.rain_ready
    ordered = zones.assign(budget=budget, tide_watch=watch, rainy=rainy).sort_values(
        SLOT_KEY + ["tide_watch", "rainy", "rain_signal", "forecast_rain_sum_mm", "zone_rank", ZONE],
        ascending=[True, True, False, False, False, False, True, True])
    chosen = ordered.groupby(SLOT_KEY).cumcount().lt(ordered.budget)
    ordered["branch"] = np.select([~chosen, ordered.tide_watch, ordered.rainy],
                                  ["outside_budget", "tide_watch", "rain"], default="budget_fallback")
    ordered["two_branch_selected"] = chosen
    if not ordered.groupby(SLOT_KEY).two_branch_selected.sum().eq(zones.groupby(SLOT_KEY).zone_selected.sum()).all():
        raise ValueError("Zone budgets differ between runs")
    return ordered


def new_evidence(catalog, osm_path, grid_path, pilot_zone):
    elements = json.loads(osm_path.read_bytes())["elements"]
    nodes = {e["id"]: (e["lon"], e["lat"]) for e in elements if e["type"] == "node"}
    ways = {e["id"]: e for e in elements if e["type"] == "way"}

    def geometry(way, constructor):
        shape = constructor([nodes[n] for n in way["nodes"]])
        return gpd.GeoSeries([shape], crs=4326).to_crs(METRIC_CRS).iat[0]

    road = shapely.union_all([geometry(w, LineString) for w in ways.values()
                              if w.get("tags", {}).get("name") == "Bình Quới" and "highway" in w["tags"]])
    if road.is_empty:
        raise ValueError("Missing Bình Quới centreline")
    grid = gpd.read_file(grid_path, layer="city_cells", columns=["cell_id", ZONE]).to_crs(METRIC_CRS)
    records = []
    for item in catalog["observations"]:
        way = ways[item["way"]] if "way" in item else None
        candidates = []
        if way:
            if item["geometry"] == "frontage":
                footprint = geometry(way, Polygon)
                gap = footprint.distance(road)
                if gap > 50:
                    raise ValueError("Frontage landmark too far from road")
                section = road.intersection(footprint.buffer(gap + 20))
            else:
                section = geometry(way, LineString)
            matches = grid.loc[grid.intersects(section.buffer(6))]
            if set(matches[ZONE]) != {pilot_zone}:
                raise ValueError("Landmark outside pilot zone")
            candidates = sorted(matches.cell_id)
        exact = len(candidates) == 1 and not item.get("uncertain_name") and item["state"] == "flooded"
        for slot in item["slots"]:
            records.append({"local_date": pd.Timestamp(item["date"]), "slot_id": slot, ZONE: pilot_zone,
                            "cell_id": candidates[0] if exact else None, "possible_cells": candidates,
                            "event_group": item["event"], "location": item["location"], "state": item["state"],
                            "source_ref": item["url"], "note": item["note"],
                            "map_ref": f"https://www.openstreetmap.org/way/{way['id']}" if way else None,
                            "map_revision": way["timestamp"] if way else None})
    return pd.DataFrame(records)


def verified_labels(prior, evidence):
    entries = []
    for row in prior.dropna(subset=["target"]).itertuples():
        entries.append({**{k: getattr(row, k) for k in LABEL_KEY + [ZONE]}, "target": int(row.target),
                        "groups": list(row.event_groups), "refs": list(row.source_refs)})
    for row in evidence.dropna(subset=["cell_id"]).itertuples():
        if row.state == "flooded":
            entries.append({**{k: getattr(row, k) for k in LABEL_KEY + [ZONE]}, "target": 1,
                            "groups": [row.event_group], "refs": [row.source_ref]})
    result = []
    for key, rows in pd.DataFrame(entries).groupby(LABEL_KEY + [ZONE], sort=True):
        groups = sorted({g for group in rows.groups for g in group})
        if rows.target.nunique() != 1 or len(groups) != 1:
            raise ValueError(f"Conflicting outcome or event assignment {key}")
        result.append(dict(zip(LABEL_KEY + [ZONE], key), target=rows.target.iat[0], event_group=groups[0],
                           source_refs=sorted({r for refs in rows.refs for r in refs})))
    return pd.DataFrame(result)


def gauge_predictors(rain, tide):
    # Require yesterday's issue. A missing bulletin cannot extend an old reading indefinitely.
    rain = rain[rain.station_id.isin(["mac_dinh_chi", "tan_son_hoa"])].copy()
    tide = tide[tide.station_id.eq("phu_an") & tide.extreme.eq("peak")].copy()
    if (rain.end_local.gt(rain.issued_at_local).any() or tide.observed_at_local.gt(tide.issued_at_local).any()):
        raise ValueError("Invalid publication / observation order")
    rain["prior_issue_local"] = rain.issued_at_local
    wide = rain.pivot(index="prior_issue_local", columns="station_id", values="rain_mm")
    wide.columns = [f"prior_{station}_mm" for station in wide.columns]
    peaks = tide.groupby("issued_at_local").level_m.max().rename("prior_phu_an_peak_m")
    frame = wide.join(peaks, how="outer").rename_axis("prior_issue_local").reset_index()
    frame["local_date"] = frame.prior_issue_local.dt.tz_localize(None).dt.normalize() + pd.Timedelta(days=1)
    return frame


def replay_targets(targets, ranked, cells, pilot):
    static = cells[["cell_id", "cell_rank"]]
    pilot_ranks = (pilot[pilot.cell_quality.eq("ready")].sort_values(["cell_rank", "cell_id"])
                   .reset_index(drop=True))
    ranks = dict(zip(pilot_ranks.cell_id, range(1, len(pilot_ranks) + 1)))
    joined = (targets.merge(ranked[ZONE_SLOT_KEY + ["zone_selected", "two_branch_selected", "branch"]],
                            on=ZONE_SLOT_KEY, validate="many_to_one")
              .merge(static, on="cell_id", validate="many_to_one"))
    joined["pilot_cell_rank"] = joined.cell_id.map(ranks).astype("Int64")
    joined["baseline_cell_selected"] = joined.zone_selected & joined.cell_rank.le(TOP_CELLS)
    rank = joined.cell_rank.where(joined.branch.ne("tide_watch"), joined.pilot_cell_rank)
    joined["two_branch_cell_selected"] = joined.two_branch_selected & rank.le(TOP_CELLS).fillna(False)
    return joined, ranks


def observation_requests(zonal, evidence):
    """Ask for the same road sites in different forcing regimes, regardless of flood labels."""
    sites = evidence.loc[evidence.map_ref.isin([
        "https://www.openstreetmap.org/way/1342714940",
        "https://www.openstreetmap.org/way/907749708",
    ]), ["location", "possible_cells", "map_ref"]].drop_duplicates(subset=["map_ref"]).copy()
    sites["cell_id"] = [ids[0] if len(ids) == 1 else None for ids in sites.possible_cells]
    sites["site_description"] = sites.map_ref.map({
        "https://www.openstreetmap.org/way/1342714940": "Mặt đường Bình Quới trước Thánh thất Bình Thạnh",
        "https://www.openstreetmap.org/way/907749708": "Mặt đường trước Trường Tiểu học Bình Quới Tây, 376 Bình Quới",
    })
    slots = zonal.copy()
    slots["week_start"] = slots.local_date - pd.to_timedelta(slots.local_date.dt.day_of_week, unit="D")
    high = slots.tide_phu_an_level_m.ge(1.4) & slots.tide_slot_proximity.gt(0)
    wet = slots.forecast_rain_sum_mm.gt(0)
    slots["sampling_reason"] = np.select(
        [high, wet, slots.tide_phu_an_level_m.notna() & slots.forecast_rain_sum_mm.eq(0)],
        ["high_tide", "rain_without_high_tide", "low_forcing"], default="insufficient")
    # Rotate time of day each week, so quiet comparison windows do not all fall at midnight.
    week_num = (slots.week_start - slots.week_start.min()).dt.days // 7
    slots["slot_rotation"] = (slots.slot_id - week_num) % 8
    order = ["week_start", "sampling_reason", "slot_rotation", "local_date", "slot_id"]
    sample = (slots.loc[slots.sampling_reason.ne("insufficient")].sort_values(order)
              .drop_duplicates(["week_start", "sampling_reason"]))
    fields = ZONE_SLOT_KEY + ["slot_start_local", "slot_end_local", "sampling_reason"]
    return sites[["cell_id", "site_description", "map_ref"]].merge(sample[fields], how="cross")


def metrics(outcomes):
    data = outcomes[outcomes.target.eq(1)]
    info = {}
    for name, key in [("cell_slots", LABEL_KEY), ("zone_slots", ZONE_SLOT_KEY), ("events", ["event_group"])]:
        grouped = data.groupby(key)[["zone_selected", "two_branch_selected", "baseline_cell_selected",
                                     "two_branch_cell_selected"]].any()
        info[name] = {"known": len(grouped), **{k: int(v) for k, v in grouped.sum().items()}}
    return info


def run(output, public_followup=False):
    inputs = {name: SOURCE / f"{name}.parquet" for name in ("zone_priority_3h", "verified_cell_flood_3h",
                                                            "cell_features", "cell_addresses")}
    inputs.update(grid=ROOT / "data/interim/cell_lookup.gpkg", ward=RAW / "boundaries/hcm_wards_2025.geojson",
                  osm=RAW / "osm/thanh_da_landmarks.osm.json", catalog=ROOT / "config/thanh_da_pilot_evidence.json")
    zones = pd.read_parquet(inputs["zone_priority_3h"])
    prior = pd.read_parquet(inputs["verified_cell_flood_3h"])
    for table in (zones, prior):
        table["local_date"] = pd.to_datetime(table.local_date).dt.as_unit("ms")
    cells = pd.read_parquet(inputs["cell_features"])
    pilot = pilot_cells(cells, inputs["ward"])
    pilot_zone = pilot[ZONE].iat[0]
    ranked = select_zones(zones, pilot_zone)
    catalog = json.loads(inputs["catalog"].read_bytes())
    version = VERSION
    if public_followup:
        version = "thanh_da_pilot_v2"
        inputs["additional_evidence"] = ROOT / "config/thanh_da_public_followup.json"
        extra = json.loads(inputs["additional_evidence"].read_bytes())
        catalog["observations"].extend(extra["observations"])
    evidence = new_evidence(catalog, inputs["osm"], inputs["grid"], pilot_zone)
    targets = verified_labels(prior, evidence)
    replay, ranks = replay_targets(targets, ranked, cells, pilot)
    rain, tide, issues, pdfs = extract_gauges(RAW / "tide/hcm")
    ctx = gauge_predictors(rain, tide)
    zone_fields = ZONE_SLOT_KEY + WEATHER + ["rain_ready", "decision_at_utc", "assumed_available_at_utc",
                                             "tide_issued_at_local", "tide_source_ref", "slot_start_local",
                                             "slot_end_local", "zone_selected", "two_branch_selected", "branch"]
    zonal = ranked.loc[ranked[ZONE].eq(pilot_zone), zone_fields].merge(ctx, on="local_date", how="left",
                                                                      validate="many_to_one")
    for field in ["assumed_available_at_utc", "tide_issued_at_local", "prior_issue_local"]:
        if zonal[field].gt(zonal.decision_at_utc).any():
            raise ValueError(f"Feature available after cutoff: {field}")
    addresses = pd.read_parquet(inputs["cell_addresses"], filters=[("address_order", "=", 1)],
                                columns=["cell_id", "address_hint", "address_match"])
    cell_fields = ["cell_id", ZONE, "cell_lon", "cell_lat", "cell_quality", "cell_rank"] + CELL_FEATURES
    locations = pilot[cell_fields].merge(addresses, on="cell_id", validate="one_to_one")
    panel = locations.drop(columns=ZONE).merge(zonal, how="cross")
    panel["pilot_cell_rank"] = panel.cell_id.map(ranks).astype("Int64")
    effective_rank = panel.cell_rank.where(panel.branch.ne("tide_watch"), panel.pilot_cell_rank)
    panel["cell_selected"] = (panel.two_branch_selected & effective_rank.le(TOP_CELLS)).fillna(False)
    panel = panel.merge(targets, on=LABEL_KEY+[ZONE], how="left", validate="one_to_one")
    panel["target"] = panel.target.astype("Int8")
    panel["split"] = np.where(panel.local_date < pd.Timestamp("2025-11-01"), "development", "later_events")
    if panel.groupby("event_group").split.nunique().gt(1).any():
        raise ValueError("An event straddles evaluation periods")
    if len(panel) != len(pilot) * len(DAYS) * 8 or panel.duplicated(LABEL_KEY).any():
        raise ValueError("Incomplete pilot cell-slot panel")
    panel = panel.sort_values(LABEL_KEY)
    labeled = panel.loc[panel.target.notna(), LABEL_KEY + FEATURES + ["target", "event_group", "split", "source_refs"]]
    old_keys = prior.dropna(subset=["target"])[LABEL_KEY]
    old_replay = replay.merge(old_keys, on=LABEL_KEY, validate="one_to_one")
    zone_obs = pd.concat([targets.loc[targets.target.eq(1), ZONE_SLOT_KEY + ["event_group"]],
                          evidence.loc[evidence.state.eq("flooded"), ZONE_SLOT_KEY + ["event_group"]]]).drop_duplicates()
    zone_obs = zone_obs.merge(ranked[ZONE_SLOT_KEY+["zone_selected","two_branch_selected","branch"]],
                              on=ZONE_SLOT_KEY, validate="many_to_one")
    datestart = DAYS[0].tz_localize(LOCAL_TZ)
    dateend = (DAYS[-1] + pd.Timedelta(days=1)).tz_localize(LOCAL_TZ)
    rain_period = rain[rain.end_local.between(datestart, dateend, inclusive="left")]
    tide_period = tide[tide.observed_at_local.between(datestart, dateend, inclusive="left")]
    requests = observation_requests(zonal, evidence)
    core_features = [f for f in FEATURES if f not in GAUGES + ["forecast_runoff_sum_mm"]]
    core = panel.loc[panel.cell_quality.eq("ready") & panel.rain_ready, LABEL_KEY + core_features + ["split"]]
    if core[core_features].isna().any().any():
        raise ValueError("Unsupervised core has missing features")
    counts = cells.loc[cells.cell_quality.eq("ready")].groupby(ZONE).size()
    for gate in ["zone_selected", "two_branch_selected"]:
        if ranked.loc[ranked[gate], ZONE].map(counts).fillna(0).lt(TOP_CELLS).any():
            raise ValueError("Not enough eligible cells to match the review budget")
    if len(ranks) < TOP_CELLS:
        raise ValueError("Not enough ranked pilot sites to match the cell budget")
    stats = {"unsupervised_core_features": core_features, "requested_site_slots": len(requests),
             "cell_review_budget_per_method": int(ranked.zone_selected.sum()) * TOP_CELLS,
             "pilot_cells": len(pilot), "pilot_ifs_zone": pilot_zone, "pilot_ready_cells": len(ranks),
             "period_cell_slots": len(panel), "period_3h_slots": len(zonal),
             "known_flood": int(panel.target.eq(1).sum()), "known_dry": int(panel.target.eq(0).sum()),
             "unknown": int(panel.target.isna().sum()), "pilot_events": int(labeled.event_group.nunique()),
             "counts_by_split": labeled.groupby("split").size().to_dict(),
             "city_baseline_evidence": metrics(old_replay), "city_extended_evidence": metrics(replay),
             "pilot_evidence": metrics(replay[replay.cell_id.isin(pilot.cell_id)]),
             "zone_evidence_including_new_imprecise_locations": {
                 "known":len(zone_obs[ZONE_SLOT_KEY].drop_duplicates()),
                 **zone_obs.groupby(ZONE_SLOT_KEY)[["two_branch_selected","zone_selected"]].any().sum().astype(int).to_dict()},
             "review_budget_per_method": int(ranked.zone_selected.sum()), "tide_watch_zone_slots": int(ranked.tide_watch.sum()),
             "in_period_observed_tide_extrema": tide_period.groupby("station_id").size().to_dict(),
             "rain_periods_ending_in_period_with_value": rain_period.groupby("station_id").rain_mm.count().to_dict(),
             "parsed_pdf_count_including_warmup_and_followup":len(pdfs), "bulletin_issues": issues,
             "eligible_cell_slots_for_unsupervised_core":int((panel.cell_quality.eq("ready") & panel.rain_ready).sum()),
             "null_counts_per_feature":panel[FEATURES].isna().sum().to_dict(), "feature_allowlist":FEATURES,
             "supervised_status":"requires independent verified wet and dry events in development and evaluation"}
    objects = {"pilot_observation_requests": requests, "pilot_unsupervised_core_3h": core,
               "pilot_cell_slots_3h":panel, "pilot_labeled_examples_3h":labeled, "pilot_field_evidence":evidence,
               "station_rain_24h":rain, "station_tide_extrema":tide, "verified_city_cell_gate_replay":replay,
               "verified_zone_gate_replay":zone_obs, "city_zone_selection_3h":ranked[ZONE_SLOT_KEY + [
                   "budget","zone_selected","two_branch_selected","branch","rain_signal","tide_signal"]]}
    tables = {name + ".parquet":pa.Table.from_pandas(df.reset_index(drop=True), preserve_index=False)
              for name, df in objects.items()}
    sources = {name:describe_file(path) for name,path in inputs.items()}
    sources["bulletins"] = [describe_file(p) for p in pdfs]
    sources["osm_url"] = catalog["osm_map_url"]
    publish(output or PROCESSED / version, tables, sources, stats, dataset_version=version)
    print(json.dumps(stats, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--public-followup", action="store_true", help="Include the second public-source review")
    args = parser.parse_args()
    run(args.output, args.public_followup)
