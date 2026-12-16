"""Fixed MODIS cells, climatological water cover, and NASADEM features."""

from contextlib import ExitStack
from zipfile import ZipFile

import geopandas as gpd
import numpy as np
import rasterio
import shapely
from rasterio.enums import Resampling
from rasterio.merge import merge
from rasterio.warp import calculate_default_transform, reproject
from rasterio.windows import Window, bounds, from_bounds, transform

from build_citywide_grid import tile_cells
from download_data import RAW, TILE
from download_hcm_old_weather import BOUNDARY_ARCHIVE
from preprocess_data import TILE_TRANSFORM

METRIC_CRS = "EPSG:32648"
DEM_TILES = ("n10e106", "n10e107", "n11e106")
WATER_PATH = RAW / "water" / "occurrence_100E_20N_v1_5_2024.tif"
TERRAIN = ["elevation_mean_m", "elevation_min_m", "slope_mean_deg"]


def geography():
    with ZipFile(BOUNDARY_ARCHIVE) as archive, archive.open("gadm41_VNM_1.json") as member:
        provinces = gpd.read_file(member)
    boundary = provinces.loc[provinces.GID_1.eq("VNM.25_1")].to_crs(4326)
    if len(provinces) != 63 or len(boundary) != 1 or not boundary.is_valid.all():
        raise ValueError("Expected one valid pre-merger HCMC feature in GADM 4.1 ADM1 VNM")

    city = boundary.geometry.item()
    cells = tile_cells(city, TILE, TILE_TRANSFORM)
    if not shapely.covers(shapely.coverage_union_all(cells.geometry.array), city):
        raise ValueError("MODIS grid does not cover the full historical boundary")
    clipped = cells.geometry.intersection(city).to_crs(METRIC_CRS)
    cells["city_fraction"] = (clipped.area / cells.to_crs(METRIC_CRS).area).clip(0, 1)
    top, left = cells[["modis_row", "modis_col"]].min()
    bottom, right = cells[["modis_row", "modis_col"]].max() + 1
    window = Window(left, top, right - left, bottom - top)
    indices = ((cells.modis_row - top) * int(window.width) + cells.modis_col - left).to_numpy()
    return boundary, cells, window, indices


def aggregate(source, source_transform, source_crs, window, indices, method=Resampling.average):
    target = np.full((int(window.height), int(window.width)), np.nan, dtype="float32")
    reproject(
        source, target, src_transform=source_transform, src_crs=source_crs,
        src_nodata=np.nan, dst_transform=transform(window, TILE_TRANSFORM),
        dst_crs="EPSG:4326", dst_nodata=np.nan, resampling=method,
    )
    return target.ravel()[indices]


def terrain(cells, window, indices):
    dem_dir = RAW / "nasadem"
    with ExitStack() as stack:
        sources = []
        for tile in DEM_TILES:
            archive = dem_dir / f"NASADEM_HGT_{tile}.zip"
            path = (f"zip://{archive}!{tile}.hgt" if archive.is_file() else
                    dem_dir / f"NASADEM_HGT_{tile}.tif")
            dataset = stack.enter_context(rasterio.open(path))
            if dataset.crs.to_epsg() != 4326 or dataset.nodata != -32768:
                raise ValueError(f"Unexpected CRS or NoData in {tile}")
            sources.append(dataset)
        west, south, east, north = bounds(window, TILE_TRANSFORM)
        pad = 0.001  # Surround the analysis window for DEM resampling and slope.
        dem, affine = merge(sources, bounds=(west-pad, south-pad, east+pad, north+pad),
                            dtype="float32", nodata=np.nan)
    elevation = dem[0]
    cells["dem_valid_fraction"] = aggregate(
        np.isfinite(elevation).astype("float32"), affine, "EPSG:4326", window, indices
    )
    cells["elevation_mean_m"] = aggregate(elevation, affine, "EPSG:4326", window, indices)
    cells["elevation_min_m"] = aggregate(
        elevation, affine, "EPSG:4326", window, indices, Resampling.min
    )

    metric_affine, width, height = calculate_default_transform(
        "EPSG:4326", METRIC_CRS, elevation.shape[1], elevation.shape[0],
        *rasterio.transform.array_bounds(*elevation.shape, affine), resolution=30,
    )
    metric_dem = np.full((height, width), np.nan, dtype="float32")
    reproject(elevation, metric_dem, src_transform=affine, src_crs="EPSG:4326",
              src_nodata=np.nan, dst_transform=metric_affine, dst_crs=METRIC_CRS,
              dst_nodata=np.nan, resampling=Resampling.bilinear)
    slope_y, slope_x = np.gradient(metric_dem, 30)
    slope = np.where(np.isfinite(metric_dem), np.degrees(np.arctan(np.hypot(slope_x, slope_y))),
                     np.nan)
    cells["slope_mean_deg"] = aggregate(slope, metric_affine, METRIC_CRS, window, indices)


def water_cover(cells, window, indices):
    """Quantify long-term water without treating JRC pixels lacking data as dry."""
    with rasterio.open(WATER_PATH) as source:
        study = from_bounds(*bounds(window, TILE_TRANSFORM), transform=source.transform)
        left, top = np.floor([study.col_off, study.row_off]).astype(int)
        right, bottom = np.ceil([study.col_off + study.width, study.row_off + study.height]).astype(int)
        roi = Window(left, top, right - left, bottom - top)
        occurrence = source.read(1, window=roi)
        affine, crs = source.window_transform(roi), source.crs
    observed = occurrence <= 100
    persistent = np.where(observed, occurrence >= 90, np.nan).astype("float32")
    cells["water_observed_fraction"] = aggregate(
        observed.astype("float32"), affine, crs, window, indices
    )
    cells["persistent_water_fraction"] = aggregate(persistent, affine, crs, window, indices)
    cells["surface_status"] = np.select(
        [cells.water_observed_fraction.lt(0.5) | cells.persistent_water_fraction.isna(),
         cells.persistent_water_fraction.ge(0.5)],
        ["insufficient_water_history", "mostly_persistent_water"],
        default="land_candidate",
    )
