"""Build the HCMC MODIS grid and one label-review row per cell and local day."""

import argparse
import csv
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import geopandas as gpd
import numpy as np
import pandas as pd
import shapely
from rasterio.transform import from_bounds as grid_from_bounds
from rasterio.windows import from_bounds

from download_data import DAYS, END, RAW, ROOT, START, TILE
from preprocess_data import REVIEWS, TILE_TRANSFORM

INTERIM = ROOT / "data" / "interim"
BOUNDARY_ARCHIVE = RAW / "boundaries" / "vnm_admin_boundaries.geojson.zip"
BOUNDARY_SOURCE = "https://data.humdata.org/dataset/cod-ab-vnm"
BOUNDARY_MEMBER = "vnm_admin1.geojson"
CITY_CODE = "VN79"
TILE_SIZE = 4800


def load_boundary(archive):
    """Read the post-merger ADM1 boundary from the local GSO/HDX archive."""
    with ZipFile(archive) as source:
        with source.open(BOUNDARY_MEMBER) as member:
            provinces = gpd.read_file(member)
    city = provinces.loc[provinces["adm1_pcode"].eq(CITY_CODE)].to_crs(4326)
    if len(provinces) != 34 or len(city) != 1 or city["version"].iat[0] != "v02":
        raise ValueError("Expected the v02 Vietnam COD-AB with 34 ADM1 areas and one VN79")
    geometry = city.geometry.iat[0]
    if geometry.geom_type not in {"Polygon", "MultiPolygon"} or not geometry.is_valid:
        raise ValueError("Expected a valid polygon or multipolygon for VN79")
    return city


def tile_cells(city, tile, transform):
    """Keep native pixels with positive-area overlap with the city's polygon."""
    southwest = transform * (0, TILE_SIZE)
    northeast = transform * (TILE_SIZE, 0)
    tile_bounds = shapely.box(*southwest, *northeast)
    boundary = city.intersection(tile_bounds)
    window = from_bounds(*boundary.bounds, transform=transform)
    left = max(0, int(np.floor(window.col_off)))
    right = min(TILE_SIZE, int(np.ceil(window.col_off + window.width)))
    top = max(0, int(np.floor(window.row_off)))
    bottom = min(TILE_SIZE, int(np.ceil(window.row_off + window.height)))
    rows, cols = (axis.ravel() for axis in np.mgrid[top:bottom, left:right])
    west, south = transform * (cols, rows + 1)
    east, north = transform * (cols + 1, rows)
    pixels = shapely.box(west, south, east, north)

    shapely.prepare(boundary)
    intersects = shapely.intersects(boundary, pixels)
    pixels, rows, cols = pixels[intersects], rows[intersects], cols[intersects]
    west, south = west[intersects], south[intersects]
    east, north = east[intersects], north[intersects]
    edge = ~shapely.contains_properly(boundary, pixels)
    keep = np.ones(len(pixels), dtype=bool)
    keep[edge] = shapely.area(shapely.intersection(boundary, pixels[edge])) > 0
    rows, cols = rows[keep], cols[keep]
    return gpd.GeoDataFrame(
        {
            "cell_id": [f"{tile}:r{row:04d}:c{col:04d}"
                        for row, col in zip(rows, cols, strict=True)],
            "modis_tile": tile,
            "modis_row": rows,
            "modis_col": cols,
            "cell_lon": (west[keep] + east[keep]) / 2,
            "cell_lat": (south[keep] + north[keep]) / 2,
        },
        geometry=pixels[keep],
        crs=4326,
    )


def write_reviews(path, cells, prior_reviews):
    """Carry over existing review fields exactly and leave new rows blank."""
    valid_cells = set(cells["cell_id"])
    dates = [day.isoformat() for day in DAYS]
    valid_dates = set(dates)
    saved = {}
    seen = set()
    with prior_reviews.open(encoding="utf-8", newline="") as source:
        reader = csv.reader(source, strict=True)
        if next(reader, None) != REVIEWS:
            raise ValueError("Unexpected columns in the pilot review CSV")
        for row in reader:
            if len(row) != len(REVIEWS):
                raise ValueError(f"Invalid pilot review at CSV line {reader.line_num}")
            cell_id, local_date, *review = row
            key = cell_id, local_date
            if cell_id not in valid_cells or local_date not in valid_dates or key in seen:
                raise ValueError(f"Duplicate or out-of-scope pilot review key: {key}")
            seen.add(key)
            if any(review):
                saved[key] = review

    empty = ("", "", "", "")
    with path.open("w", encoding="utf-8", newline="") as target:
        writer = csv.writer(target, quoting=csv.QUOTE_ALL, lineterminator="\n")
        writer.writerow(REVIEWS)
        for cell_id in cells["cell_id"]:
            writer.writerows(
                (cell_id, day, *saved.get((cell_id, day), empty)) for day in dates
            )
    return sum(bool(review[2]) for review in saved.values()), sum(
        bool(review[0]) for review in saved.values()
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--boundary", type=Path, default=BOUNDARY_ARCHIVE)
    parser.add_argument("--pilot-reviews", type=Path, default=INTERIM / "label_reviews.csv")
    parser.add_argument("--output", type=Path, default=INTERIM / "citywide")
    args = parser.parse_args()
    if args.output.exists():
        parser.error("Output already exists; use a new --output directory to preserve any reviews")

    boundary = load_boundary(args.boundary)
    city = boundary.geometry.iat[0]
    southern_transform = grid_from_bounds(100, 0, 110, 10, TILE_SIZE, TILE_SIZE)
    cells = pd.concat(
        [tile_cells(city, TILE, TILE_TRANSFORM), tile_cells(city, "h28v08", southern_transform)],
        ignore_index=True,
    )
    if not cells["cell_id"].is_unique or not shapely.covers(
        shapely.coverage_union_all(cells.geometry.array), city
    ):
        raise ValueError("Grid has duplicate keys or does not cover the entire VN79 polygon")

    args.output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=args.output.parent, prefix=".citywide-") as temporary:
        staged = Path(temporary) / "citywide"
        staged.mkdir()
        gpkg = staged / "cell_lookup.gpkg"
        boundary.to_file(gpkg, layer="city_boundary", driver="GPKG", index=False)
        cells.to_file(gpkg, layer="city_cells", driver="GPKG", index=False, mode="a")
        sources, labels = write_reviews(staged / "label_reviews.csv", cells, args.pilot_reviews)
        with args.boundary.open("rb") as archive:
            checksum = hashlib.file_digest(archive, "sha256").hexdigest()
        rows = len(cells) * len(DAYS)
        summary = {
            "boundary_source": BOUNDARY_SOURCE,
            "boundary_attribution": "General Statistics Office of Vietnam, published by OCHA/HDX",
            "boundary_license": "CC BY-IGO",
            "boundary_version": "v02",
            "boundary_archive_sha256": checksum,
            "boundary_pcode": CITY_CODE,
            "boundary_valid_on": pd.Timestamp(boundary["valid_on"].iat[0]).date().isoformat(),
            "boundary_bounds_wgs84": list(city.bounds),
            "cell_size_degrees": 10 / TILE_SIZE,
            "selection": "Native MODIS cells with positive-area overlap with the VN79 polygon",
            "cells_by_tile": cells["modis_tile"].value_counts().to_dict(),
            "cells": len(cells),
            "local_timezone": "Asia/Ho_Chi_Minh",
            "first_local_date": START.isoformat(),
            "last_local_date": END.isoformat(),
            "review_rows": rows,
            "rows_with_source_ref": sources,
            "rows_without_source_ref": rows - sources,
            "rows_with_flood_label": labels,
        }
        (staged / "grid_summary.json").write_text(
            json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        staged.rename(args.output)
    print(f"{len(cells):,} cells × {len(DAYS)} days → {rows:,} review rows in {args.output}")


if __name__ == "__main__":
    main()
