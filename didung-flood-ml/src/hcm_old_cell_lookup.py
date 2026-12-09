"""Locate cells on the street map and derive terrain, land cover and waterway features."""

import json
import re
import unicodedata

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
import shapely
from rasterio.features import geometry_mask
from rasterio.windows import Window, from_bounds
from shapely import STRtree

from hcm_old_geography import METRIC_CRS

LAND_COVER_CLASSES = [10, 20, 30, 40, 50, 60, 70, 80, 90, 95, 100]
CELL_FEATURES = ["relative_depression_m", "built_up_fraction", "distance_to_named_waterway_m"]
NON_ROADS = {"abandoned", "construction", "platform", "proposed", "razed"}
NEAR_ROAD_METRES = 300


def name_key(value):
    text = " ".join(unicodedata.normalize("NFC", value).casefold().split())
    return re.sub(r"^đường\s+", "", text)


def read_grid(path):
    grid = gpd.read_file(path, layer="city_cells").sort_values("cell_id").reset_index(drop=True)
    city = gpd.read_file(path, layer="historical_boundary").geometry.union_all()
    if (grid.crs.to_epsg() != 4326 or grid.cell_id.duplicated().any()
            or not city.is_valid or len(grid.modis_tile.unique()) != 1):
        raise ValueError("Unexpected historical city grid")
    clip = grid.geometry.to_numpy(copy=True)
    boundary_cells = grid.city_fraction.lt(1 - 1e-7)
    clip[boundary_cells] = shapely.intersection(clip[boundary_cells], city)
    if shapely.is_empty(clip).any() or (shapely.area(clip) <= 0).any():
        raise ValueError("A cell lacks area inside the study boundary")
    clipped = gpd.GeoSeries(clip, crs=grid.crs)
    return grid, city, clipped


def centres(grid):
    return gpd.GeoSeries(gpd.points_from_xy(grid.cell_lon, grid.cell_lat), crs=grid.crs)


def relative_depression(grid, points):
    land = grid.surface_status.eq("land_candidate") & grid.dem_valid_fraction.ge(0.5)
    land &= grid.elevation_mean_m.notna()
    valid = grid.loc[land, "elevation_mean_m"].reset_index()
    eligible = points[land].to_numpy()
    focal, neighbours = STRtree(eligible).query(eligible, predicate="dwithin", distance=750)
    other = focal != neighbours
    heights = pd.Series(valid.elevation_mean_m.to_numpy()[neighbours[other]], index=focal[other])
    counts = heights.groupby(level=0).size().reindex(valid.index, fill_value=0)
    medians = heights.groupby(level=0).median().reindex(valid.index)
    values = (medians - valid.elevation_mean_m).where(counts.ge(8))
    return (pd.DataFrame({"index": valid["index"], "depression_neighbour_count": counts,
                          "relative_depression_m": values})
            .set_index("index").reindex(grid.index))


def worldcover_features(path, grid, city, clipped):
    """Intersect aligned 10 m pixels with historical HCMC, including fractional boundary pixels."""
    with rasterio.open(path) as raster:
        window = from_bounds(*grid.total_bounds, transform=raster.transform)
        rounded = np.rint(window.flatten()).astype(int)
        if raster.crs.to_epsg() != 4326 or not np.allclose(rounded, window.flatten(), atol=1e-6, rtol=0):
            raise ValueError("WorldCover must align with the cell boundaries in WGS84")
        window = Window(*rounded)
        data = raster.read(1, window=window)
        transform = raster.window_transform(window)

    row = grid.modis_row.to_numpy() - grid.modis_row.min()
    col = grid.modis_col.to_numpy() - grid.modis_col.min()
    block = 25
    if data.shape != ((row.max() + 1) * block, (col.max() + 1) * block):
        raise ValueError("Expected a block of 25 × 25 WorldCover pixels per MODIS cell")

    cells = np.full((row.max() + 1, col.max() + 1), -1, dtype=int)
    cells[row, col] = grid.index
    weight = geometry_mask([city], out_shape=data.shape, transform=transform, invert=True).astype("float32")
    edge = geometry_mask([city.boundary], out_shape=data.shape, transform=transform, all_touched=True, invert=True)
    r, c = np.nonzero(edge)
    index = cells[r // block, c // block]
    r, c, index = r[index >= 0], c[index >= 0], index[index >= 0]
    west, north = transform * (c, r)
    pixel = shapely.box(west, north + transform.e, west + transform.a, north)
    portion = shapely.area(shapely.intersection(clipped.to_numpy()[index], pixel))
    weight[r, c] = np.clip(portion / abs(transform.a * transform.e), 0, 1)

    shape = (cells.shape[0], block, cells.shape[1], block)
    coverage = weight.reshape(shape).transpose(0, 2, 1, 3)[row, col]
    classes = data.reshape(shape).transpose(0, 2, 1, 3)[row, col]
    total = coverage.sum(axis=(1, 2))
    valid = np.isin(classes, LAND_COVER_CLASSES)
    known = (coverage * valid).sum(axis=(1, 2))
    land = (coverage * (valid & (classes != 80))).sum(axis=(1, 2))
    built = (coverage * (classes == 50)).sum(axis=(1, 2))
    valid_fraction = pd.Series(known).div(pd.Series(total).where(total > 0))
    return pd.DataFrame({"worldcover_valid_fraction": valid_fraction,
                         "built_up_fraction": pd.Series(built).div(pd.Series(land).where(land > 0))
                         .where(valid_fraction.ge(0.5))})


def nearest_named_water(path, points):
    water = gpd.read_file(path, columns=["name", "osm_id"])
    natural_names = water.name.astype("string").fillna("").map(name_key)
    water = water.loc[natural_names.str.contains(r"\b(?:sông|kênh|kinh|rạch)\b", regex=True)].copy()
    water = water.sort_values(["osm_id", "name"]).to_crs(METRIC_CRS).reset_index(drop=True)
    water.geometry = water.geometry.make_valid()
    if not len(water):
        raise ValueError("No named river/canal polygons in the reviewed IRD layer")
    (cell, match), distance = STRtree(water.geometry).query_nearest(points, return_distance=True)
    matches = pd.DataFrame({"cell": cell, "match": match, "distance_to_named_waterway_m": distance})
    matches = matches.sort_values(["cell", "distance_to_named_waterway_m", "match"]).drop_duplicates("cell")
    matches["nearest_waterway_name"] = water.name.to_numpy()[matches.match]
    matches["nearest_waterway_osm_id"] = water.osm_id.to_numpy()[matches.match]
    return matches.drop(columns="match").set_index("cell"), len(water)


def read_roads(path):
    payload = json.loads(path.read_text(encoding="utf-8"))
    records = []
    for item in payload["elements"]:
        tags = item["tags"]
        if tags["highway"] in NON_ROADS or not tags["name"].strip() or len(item.get("geometry", [])) < 2:
            continue
        line = shapely.LineString([(node["lon"], node["lat"]) for node in item["geometry"]])
        if not line.is_empty and line.is_valid:
            records.append((item["id"], tags["name"], name_key(tags["name"]), line))
    roads = gpd.GeoDataFrame(records, columns=["osm_way_id", "road_name", "road_key", "geometry"],
                             geometry="geometry", crs="EPSG:4326").sort_values("osm_way_id").reset_index(drop=True)
    if payload.get("remark") or roads.empty or roads.osm_way_id.duplicated().any():
        raise ValueError("The archived OSM road response is partial, duplicated or empty")
    return roads.to_crs(METRIC_CRS), payload["osm3s"]["timestamp_osm_base"]


def address_rows(grid, clipped, roads, wards_path, snapshot):
    clipped_m = clipped.to_crs(METRIC_CRS)
    original = centres(grid)
    anchor = original.where(shapely.covers(clipped, original), clipped.representative_point()).to_crs(METRIC_CRS)
    road_index = STRtree(roads.geometry)
    cells, ways = road_index.query(clipped_m, predicate="intersects")
    segments = shapely.intersection(clipped_m.to_numpy()[cells], roads.geometry.to_numpy()[ways])
    lengths = shapely.length(segments)
    inside = lengths > 1
    hits = pd.DataFrame({"cell": cells[inside], "way": ways[inside], "road_length_in_cell_m": lengths[inside],
                         "geometry": shapely.point_on_surface(segments[inside])})
    hits["road_key"] = roads.road_key.to_numpy()[hits.way]
    grouped = hits.groupby(["cell", "road_key"])
    hits["road_length_in_cell_m"] = grouped.road_length_in_cell_m.transform("sum")
    hits["road_way_count"] = grouped.way.transform("nunique")
    hits = (hits.sort_values(["cell", "way"]).drop_duplicates(["cell", "road_key"])
            .assign(address_match="road_in_cell", road_distance_m=0.0))

    unmatched = grid.index.difference(hits.cell)
    (left, ways), distance = road_index.query_nearest(anchor.iloc[unmatched], max_distance=NEAR_ROAD_METRES,
                                                       return_distance=True)
    near = pd.DataFrame({"cell": unmatched[left], "way": ways, "road_distance_m": distance,
                         "geometry": anchor.iloc[unmatched[left]].to_numpy()})
    near = near.sort_values(["cell", "road_distance_m", "way"]).drop_duplicates("cell")
    near["address_match"] = "road_near_cell"
    fallback = grid.index.difference(pd.concat([hits.cell, near.cell], ignore_index=True))
    extra = pd.DataFrame({"cell": fallback, "geometry": anchor.iloc[fallback].to_numpy(),
                          "address_match": "coordinates_only"})
    addresses = pd.concat([hits, near, extra], ignore_index=True)
    addresses = addresses.merge(roads.drop(columns=["geometry", "road_key"]), how="left", left_on="way",
                                right_index=True, validate="many_to_one")
    points = gpd.GeoDataFrame(addresses, geometry="geometry", crs=METRIC_CRS).to_crs("EPSG:4326")
    wards = gpd.read_file(wards_path, columns=["code", "name"]).to_crs("EPSG:4326")
    wards.geometry = wards.geometry.make_valid()
    wards = wards.rename(columns={"code": "ward_code", "name": "ward_name"})
    matches = points[["geometry"]].sjoin(wards, how="inner", predicate="covered_by")
    unique = matches.loc[~matches.index.duplicated(keep=False), ["ward_code", "ward_name"]]
    addresses = addresses.join(unique)
    addresses["ward_status"] = np.select([addresses.ward_name.notna(), addresses.index.isin(matches.index)],
                                         ["matched_polygon", "overlapping_polygons"], default="without_polygon_match")
    addresses["address_lon"] = points.geometry.x
    addresses["address_lat"] = points.geometry.y
    addresses["osm_way_id"] = addresses.osm_way_id.astype("Int64")
    addresses["osm_way_ref"] = "https://www.openstreetmap.org/way/" + addresses.osm_way_id.astype("string")
    addresses["address_source_snapshot_utc"] = snapshot
    addresses["cell_id"] = grid.cell_id.to_numpy()[addresses.cell]
    addresses["weather_zone_id"] = grid.weather_zone_id.to_numpy()[addresses.cell]
    addresses = addresses.sort_values(["cell_id", "road_length_in_cell_m", "road_name", "osm_way_id"],
                                     ascending=[True, False, True, True]).reset_index(drop=True)
    addresses["address_order"] = addresses.groupby("cell_id").cumcount() + 1
    hints = addresses[["road_name", "ward_name"]].fillna("")
    addresses["address_hint"] = [", ".join(part for part in (*location, "TP.HCM") if part)
                                 for location in hints.itertuples(index=False, name=None)]
    return addresses.drop(columns=["cell", "way", "road_key", "geometry"])


def rank_cells(grid, priority_zones, worldcover_path, water_path, city, clipped):
    points = centres(grid).to_crs(METRIC_CRS)
    water, count = nearest_named_water(water_path, points)
    cells = pd.concat([grid.drop(columns="geometry"), relative_depression(grid, points),
                       worldcover_features(worldcover_path, grid, city, clipped), water], axis=1)
    cells["cell_quality"] = np.select(
        [cells.surface_status.ne("land_candidate"), cells.dem_valid_fraction.lt(0.5),
         cells[CELL_FEATURES].isna().any(axis=1), ~cells.weather_zone_id.isin(priority_zones)],
        ["non_land_surface", "insufficient_dem", "missing_spatial_feature", "zone_never_selected"],
        default="ready",
    )
    ready = cells.loc[cells.cell_quality.eq("ready")].copy()
    ready["waterway_proximity_m"] = -ready.distance_to_named_waterway_m
    values = ["relative_depression_m", "built_up_fraction", "waterway_proximity_m"]
    components = ["depression_percentile", "built_up_percentile", "waterway_proximity_percentile"]
    p = ready.groupby("weather_zone_id")[values].rank(method="average", pct=True)
    ready[components] = p.to_numpy()
    ready["cell_score"] = ready[components].mean(axis=1)
    by_zone = ready.groupby("weather_zone_id")
    ready["cell_rank_with_ties"] = by_zone.cell_score.rank(method="min", ascending=False).astype("Int32")
    ready["cell_tie_count"] = ready.groupby(["weather_zone_id", "cell_score"]).cell_id.transform("size")
    ready = ready.sort_values(["weather_zone_id", "cell_score", "cell_id"], ascending=[True, False, True])
    ready["cell_rank"] = ready.groupby("weather_zone_id").cumcount() + 1
    ready["ranked_cells_in_zone"] = by_zone.cell_id.transform("size")
    fields = [*components, "cell_score", "cell_rank", "cell_rank_with_ties", "cell_tie_count", "ranked_cells_in_zone"]
    return cells.join(ready[fields]), count
