"""Link reviewed and public flood observations without inferring unlabeled cells."""

import json
import re

import geopandas as gpd
import numpy as np
import pandas as pd
import shapely
from shapely import STRtree
from shapely.geometry import Polygon
from shapely.ops import substring

from hcm_old_3h_evidence import LABEL_KEY
from hcm_old_cell_lookup import name_key
from hcm_old_geography import METRIC_CRS
from hcm_old_zone_priority import local_dates
from preprocess_data import DAYS, LOCAL_TZ

IRD_URL = "https://doi.org/10.23708/8Y16HU"


def ward_key(value):
    return re.sub(r"^(phường|xã|đặc khu)\s+", "", name_key(value))


class EvidenceLocator:
    """Resolve only explicitly reported intersections and bounded street sections."""

    def __init__(self, grid, clipped, roads, wards_path, *, landmarks=(), landmark_way_ids=None):
        self.grid = grid
        self.cells = clipped.to_crs(METRIC_CRS).to_numpy()
        self.tree = STRtree(self.cells)
        self.roads = {name: group.geometry.to_numpy() for name, group in roads.groupby("road_key")}
        wards = gpd.read_file(wards_path, columns=["name"]).to_crs(METRIC_CRS)
        self.wards = {name: group.geometry.make_valid().union_all()
                      for name, group in wards.groupby(wards.name.map(ward_key))}
        self.landmarks = {}
        landmark_way_ids = landmark_way_ids or {}
        for path in landmarks:
            elements = json.loads(path.read_bytes())["elements"]
            nodes = {item["id"]: (item["lon"], item["lat"]) for item in elements if item["type"] == "node"}
            selected = landmark_way_ids.get(path)
            for way in (item for item in elements if item["type"] == "way"):
                if selected is not None and way["id"] not in selected:
                    continue
                polygon = Polygon([nodes[node] for node in way["nodes"]])
                if not polygon.is_valid or polygon.is_empty:
                    raise ValueError(f"Invalid landmark polygon: {way['id']}")
                self.landmarks[way["id"]] = gpd.GeoSeries([polygon], crs=4326).to_crs(METRIC_CRS).iat[0]

    def locate(self, record):
        if record["mode"] == "mapped_point":
            point = shapely.Point(record["point_lon_lat"])
            landmark = gpd.GeoSeries([point], crs=4326).to_crs(METRIC_CRS).iat[0]
            area = landmark.buffer(record["position_uncertainty_m"])
            positions = self.tree.query(area, predicate="intersects")
            exact = len(positions) == 1 and self.cells[positions[0]].covers(area)
            return self.result(positions, "mapped_road_point", geometry=area, exact=exact)

        key = name_key(record.get("road", ""))
        road = shapely.union_all(self.roads.get(key, []))
        ward = self.wards.get(ward_key(record.get("ward", "")))
        if ward is not None:
            # Allow for the centerline of a street that follows a ward boundary.
            road = road.intersection(ward.buffer(35))
        if road.is_empty:
            positions = self.tree.query(ward, predicate="intersects") if ward is not None else []
            return self.result(positions, "ward_only" if ward is not None else "unlocated")
        mode = record["mode"]
        if mode == "road":
            return self.result(self.crossed_cells(road), "reported_road_without_exact_extent")
        if mode == "single_cell_road":
            frontage = road.buffer(6)
            positions = self.tree.query(frontage, predicate="intersects")
            full_coverage = len(positions) == 1 and self.cells[positions[0]].covers(frontage)
            return self.result(positions, "reported_road_in_one_cell", geometry=frontage, exact=full_coverage)
        if mode in {"frontage", "address_frontage"}:
            if mode == "address_frontage":
                point = shapely.Point(record["address_lon_lat"])
                landmark = gpd.GeoSeries([point], crs=4326).to_crs(METRIC_CRS).iat[0]
            else:
                landmark = self.landmarks[record["osm_way_id"]]
            gap = landmark.distance(road)
            max_gap = 20 if mode == "address_frontage" else 50
            if gap > max_gap:
                raise ValueError(f"Landmark has no nearby road: {record['id']}")
            radius = 20 if mode == "address_frontage" else gap + 20
            frontage = road.intersection(landmark.buffer(radius)).buffer(6)
            positions = self.tree.query(frontage, predicate="intersects")
            method = "address_frontage" if mode == "address_frontage" else "landmark_frontage"
            return self.result(positions, method, geometry=frontage, exact=len(positions) == 1)

        anchors = [road.intersection(shapely.union_all(self.roads.get(name_key(name), [])))
                   for name in record["anchors"]]
        if any(point.is_empty for point in anchors):
            return self.result(self.crossed_cells(road), "map_anchor_unresolved")
        if mode == "crossing":
            positions = self.tree.query(anchors[0], predicate="intersects")
            # A two-carriageway junction may touch several cells. Preserve the
            # possible cells whenever the cited location alone cannot choose one.
            exact = len(positions) == 1
            geometry = anchors[0].intersection(shapely.union_all(self.cells[positions]))
            return self.result(positions, "named_crossing" if exact else "crossing_multiple_cells",
                               geometry=geometry, exact=exact)
        if mode != "segment":
            raise ValueError(f"Unknown evidence geometry specification: {mode}")

        sections = []
        for line in shapely.get_parts(shapely.line_merge(road)):
            if line.geom_type != "LineString" or line.is_ring:
                continue
            locations = [shapely.get_coordinates(line.intersection(end)) for end in anchors]
            if any(len(points) == 0 for points in locations):
                continue
            ends = [shapely.line_locate_point(line, shapely.points(points)) for points in locations]
            if any(np.ptp(distances) > 80 for distances in ends):
                continue
            left, right = sorted(float(np.median(distances)) for distances in ends)
            if right - left > 5:
                sections.append(substring(line, left, right))
        if len(sections) != 1:
            return self.result(self.crossed_cells(road), "map_section_unresolved")
        section = sections[0]
        return self.result(self.crossed_cells(section), "bounded_reported_segment", geometry=section, exact=True)

    def crossed_cells(self, geometry):
        hits = self.tree.query(geometry, predicate="intersects")
        return hits[shapely.length(shapely.intersection(self.cells[hits], geometry)) > 1]

    def result(self, indices, method, *, geometry=None, exact=False):
        candidates = self.grid.iloc[sorted(set(indices))][["cell_id", "weather_zone_id"]]
        shape = None
        if geometry is not None and not geometry.is_empty:
            shape = gpd.GeoSeries([geometry], crs=METRIC_CRS).to_crs("EPSG:4326").iat[0].wkt
        if exact and not candidates.empty:
            matched = candidates.assign(location_method=method, location_wkt_wgs84=shape)
            if method == "bounded_reported_segment":
                matched["mapped_segment_length_m"] = geometry.length
                matched["mapped_length_in_cell_m"] = shapely.length(
                    shapely.intersection(self.cells[candidates.index], geometry)
                )
            return matched.to_dict("records")
        zones = candidates.weather_zone_id.unique()
        return [{"weather_zone_id": zones[0] if len(zones) == 1 else None, "location_method": method,
                 "possible_weather_zones": sorted(zones), "possible_cell_count": len(candidates),
                 "possible_cell_ids": candidates.cell_id.tolist(),
                 "location_wkt_wgs84": shape}]


def event_time(day, interval):
    if not interval:
        return None, pd.NaT, pd.NaT
    first, last = [pd.Timestamp(f"{day}T{clock}", tz=LOCAL_TZ) for clock in interval]
    if first > last:
        raise ValueError(f"Time bounds are inverted for {day}")
    slot = first.hour // 3 if first.hour // 3 == last.hour // 3 else None
    return slot, first, last


def web_records(path, locator):
    collection = json.loads(path.read_text(encoding="utf-8"))
    records = []
    for item in collection["observations"]:
        day = pd.Timestamp(item["local_date"])
        if day not in DAYS or not item["source_ref"].startswith("https://"):
            raise ValueError(f"Observation {item['id']} lacks an in-period day or a source URL")
        slot, start, end = event_time(item["local_date"], item.get("time"))
        for location in locator.locate(item):
            exact = "cell_id" in location
            records.append(location | {
                "evidence_id": item["id"], "evidence_type": "reviewed_public_report",
                "event_group_id": item["event_group_id"], "local_date": day, "slot_id": slot,
                "target": 1 if exact and slot is not None else None,
                "verified_cell_day_flood": exact, "observed_state": "flooded", "place_reported": item["place"],
                "observed_start_local": start, "observed_end_local": end,
                "source_ref": item["source_ref"], "published_as_reported": item.get("published"),
                "evidence_note": item["note"], "location_ref": item.get("location_ref"),
            })
    return records, collection["catalogue_checks"]


def prior_reviews(slots_path, daily_path):
    labels = local_dates(pd.read_parquet(slots_path))
    catalog = local_dates(pd.read_csv(daily_path, dtype=str, keep_default_na=False))
    covered = set(zip(labels.cell_id, labels.local_date, strict=True))
    records = []
    for row in labels.itertuples(index=False):
        if row.local_date not in DAYS:
            continue
        records.append({"evidence_id": f"SLOT-{row.event_id}-{row.cell_id}-{row.local_date:%Y%m%d}-{row.slot_id}",
                        "evidence_type": "reviewed_slot", "event_group_id": row.event_group_id,
                        "local_date": row.local_date, "slot_id": row.slot_id, "target": row.target,
                        "cell_id": row.cell_id, "verified_cell_day_flood": row.flood_label == 1,
                        "observed_state": row.observed_state, "observed_start_local": row.observed_start_local,
                        "observed_end_local": row.observed_end_local, "source_ref": row.source_ref,
                        "location_method": row.location_precision, "location_wkt_wgs84": row.location_wkt_wgs84,
                        "location_ref": row.location_ref, "evidence_note": row.slot_note})
    for row in catalog.itertuples(index=False):
        if (row.cell_id, row.local_date) in covered or row.local_date not in DAYS:
            continue
        exact = row.review_status == "confirmed" and row.flood_label == "1"
        records.append({"evidence_id": f"DAY-{row.event_id}-{row.cell_id}-{row.local_date:%Y%m%d}",
                        "evidence_type": "reviewed_day", "event_group_id": row.event_group_id or row.event_id,
                        "local_date": row.local_date, "cell_id": row.cell_id if exact else None,
                        "candidate_cell_id": row.cell_id if not exact else None, "verified_cell_day_flood": exact,
                        "observed_state": row.observed_state or "unresolved", "source_ref": row.source_ref,
                        "observed_start_local": row.observed_start_local, "observed_end_local": row.observed_end_local,
                        "location_method": row.location_precision, "location_wkt_wgs84": row.location_wkt_wgs84,
                        "location_ref": row.location_ref, "evidence_note": row.reason})
    return records


def ird_leads(path):
    inventory = local_dates(pd.read_parquet(path))
    return [{"evidence_id": f"IRD-{row.Obs_id}", "evidence_type": "ird_historical_lead",
             "local_date": row.local_date, "place_reported": row.Location_name, "candidate_cell_id": row.cell_id,
             "source_ref": IRD_URL, "provider_source_id": row.Source_id,
             "provider_reference_hint": row.source_ref_candidates, "location_method": row.Geocoding_method,
             "location_wkt_wgs84": shapely.Point(row.report_lon, row.report_lat).wkt,
             "verified_cell_day_flood": False, "observed_state": "unverified_catalogue_record",
             "evidence_note": f"IRD precision {row.Spatial_precision}. The database date has no slot time."}
            for row in inventory.loc[inventory.in_scope_period].itertuples(index=False)]


def review_ird_catalogue(locations_path, registry_path, inventory_path, review_path, evidence):
    """Track date precision and the disposition of each in-period or undated 2025 lead."""
    raw = pd.read_csv(locations_path, sep="\t", dtype="string")
    raw["local_date"] = pd.to_datetime(raw["Date"].str.strip(), format="%d/%m/%Y")
    dated = raw.local_date.between(DAYS[0], DAYS[-1])
    undated = raw.local_date.isna() & raw.Year.eq(str(DAYS[0].year))
    leads = raw.loc[dated | undated, [
        "Obs_id", "local_date", "Year", "Location name", "Source id", "Province",
        "Geocoding method", "Spatial precision", "Duration (h)",
    ]].copy()
    leads.columns = ["obs_id", "local_date", "reported_year", "reported_place", "provider_source_id", "province",
                     "ird_geocoding_method", "ird_spatial_precision", "ird_duration_hours"]
    leads["provider_source_id"] = leads.provider_source_id.str.strip()
    registry = pd.read_csv(registry_path, sep="\t", dtype="string")
    registry["Source_id"] = registry.Source_id.str.strip()
    registry = registry.loc[registry.Source_id.isin(leads.provider_source_id)].drop_duplicates()
    leads["ird_source_entry"] = leads.provider_source_id.map(registry.set_index("Source_id").URL.str.strip())
    if leads.ird_source_entry.isna().any():
        raise ValueError("A reviewed IRD source is missing from the source register")
    leads["date_precision"] = np.where(leads.local_date.notna(), "day", "year")
    inventory = pd.read_parquet(inventory_path, columns=[
        "Obs_id", "local_date", "Source_id", "cell_id", "in_scope_period",
    ]).rename(columns={"Obs_id": "obs_id", "Source_id": "provider_source_id",
                       "cell_id": "candidate_cell_id", "local_date": "inventory_local_date"})
    inventory = inventory.loc[inventory.obs_id.isin(leads.obs_id)]
    leads = leads.merge(inventory, on=["obs_id", "provider_source_id"], how="left", validate="one_to_one")
    matched = leads.in_scope_period.notna()
    outside = leads.province.str.strip().isin(["Bình Dương", "Bà Rịa-Vũng Tàu"])
    if not (matched | outside).all() or not leads.loc[matched, "local_date"].equals(
        leads.loc[matched, "inventory_local_date"]
    ):
        raise ValueError("IRD table and spatial inventory disagree for reviewed observations")
    leads = leads.drop(columns=["inventory_local_date", "in_scope_period"])
    leads["inside_old_city"] = leads.candidate_cell_id.notna()

    review = json.loads(review_path.read_text(encoding="utf-8"))
    source_reviews = review["source_reviews"]
    overrides = review["observation_reviews"]
    if set(leads.provider_source_id) != set(source_reviews) or not set(overrides).issubset(leads.obs_id):
        raise ValueError("IRD review does not match the catalogue leads")
    rows = []
    for lead in leads.itertuples(index=False):
        details = source_reviews[lead.provider_source_id] | overrides.get(lead.obs_id, {})
        if not lead.inside_old_city:
            details.update(status="outside_old_city", reason="Điểm danh nghĩa nằm ngoài ranh TP.HCM cũ.")
        rows.append(details)
    leads = pd.concat([leads, pd.DataFrame(rows)], axis=1)
    matched_ids = set(evidence.loc[evidence.target.notna(), "evidence_id"])
    if not set(leads.review_evidence_id.dropna()).issubset(matched_ids):
        raise ValueError("A reviewed IRD evidence ID did not resolve to a verified outcome")
    summary = {
        "dataset_ref": IRD_URL,
        "raw_observation_rows": len(raw),
        "dated_in_study_period": int(dated.sum()),
        "year_only_2025": int(undated.sum()),
        "date_precision_counts": leads.date_precision.value_counts().to_dict(),
        "dated_with_reported_duration": int(leads.loc[leads.local_date.notna(), "ird_duration_hours"].notna().sum()),
        "within_old_city": int(leads.inside_old_city.sum()),
        "status_counts": leads.status.value_counts().to_dict(),
    }
    return leads, summary


def build_evidence(locations, zones, curated_path, locator, slots_path, daily_path, ird_path, *, supplements=()):
    curated, sources = web_records(curated_path, locator)
    for supplement in supplements:
        observations, source_checks = web_records(supplement, locator)
        curated.extend(observations)
        sources.extend(source_checks)
    records = curated + prior_reviews(slots_path, daily_path) + ird_leads(ird_path)
    evidence = local_dates(pd.DataFrame(records))
    by_cell = locations.drop_duplicates("cell_id").set_index("cell_id")
    zone = evidence.cell_id.map(by_cell.weather_zone_id)
    known = evidence.cell_id.notna()
    if (known & zone.isna()).any() or (known & evidence.weather_zone_id.notna() & evidence.weather_zone_id.ne(zone)).any():
        raise ValueError("A located flood record does not match the cell lookup")
    evidence["weather_zone_id"] = zone.fillna(evidence.weather_zone_id)
    evidence["candidate_weather_zone_id"] = evidence.candidate_cell_id.map(by_cell.weather_zone_id)
    evidence["slot_id"] = evidence.slot_id.astype("Int8")
    evidence["target"] = evidence.target.astype("Int8")
    for field in ["observed_start_local", "observed_end_local"]:
        evidence[field] = pd.to_datetime(evidence[field], utc=True, format="mixed").dt.tz_convert(LOCAL_TZ)
    evidence["address_hint"] = evidence.cell_id.map(by_cell.address_hint)
    evidence["place_reported"] = evidence.place_reported.fillna(evidence.address_hint)
    evidence["evidence_row"] = evidence.groupby("evidence_id").cumcount() + 1
    zone_fields = ["weather_zone_id", "local_date", "slot_id", "zone_rank", "zone_selected", "zone_score"]
    evidence = evidence.merge(zones[zone_fields], on=zone_fields[:3], how="left", validate="many_to_one")
    return evidence.sort_values(["local_date", "slot_id", "evidence_id", "evidence_row"]), sources


def compile_targets(evidence, cells, queue):
    known = evidence.dropna(subset=[*LABEL_KEY, "target"])
    grouped = known.groupby(LABEL_KEY, as_index=False)
    targets = grouped.agg(
        target=("target", "first"), target_types=("target", "nunique"),
        verified_record_count=("evidence_id", "nunique"),
        source_refs=("source_ref", lambda values: sorted(set(values.dropna()))),
        event_groups=("event_group_id", lambda values: sorted(set(values.dropna()))),
        weather_zone_id=("weather_zone_id", "first"), zone_rank=("zone_rank", "first"),
        zone_selected=("zone_selected", "first"), address_hint=("address_hint", "first"),
    )
    targets["target"] = targets.target.where(targets.target_types.eq(1))
    targets["evidence_status"] = np.where(targets.target_types.eq(1), "verified", "conflicting_review")
    assigned = targets.merge(cells[["cell_id", "cell_rank", "cell_quality"]], on="cell_id", validate="many_to_one")
    assigned = assigned.merge(queue[LABEL_KEY + ["review_group"]], on=LABEL_KEY, how="left", validate="one_to_one")
    return assigned.drop(columns="target_types")
