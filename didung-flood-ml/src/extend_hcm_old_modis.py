"""Recover MODIS flood-product evidence across 1-, 2-, and 3-day windows."""

from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq
from rasterio.transform import rowcol
from rasterio.windows import Window

from download_data import TILE, write_json
from preprocess_data import DATA, DAYS, TILE_TRANSFORM, available_asset, read_modis_window, read_records

FILL = 255
PRODUCTS = {
    "1d_cs": ("CS_1Day", 1),
    "1d": ("_1Day", 1),
    "2d": ("_2Day", 2),
    "3d": ("_3Day", 3),
}
LAYERS = {
    f"{key}_{product}": f"{stem}{suffix}_250m"
    for product, (suffix, _) in PRODUCTS.items()
    for key, stem in (("code", "Flood"), ("valid_count", "ValidCounts"),
                      ("water_count", "WaterCounts"))
}


def cell_window():
    cells = pd.read_parquet(DATA / "interim" / "terrain_cells.parquet")
    rows, cols = rowcol(TILE_TRANSFORM, cells.cell_lon, cells.cell_lat)
    if (not cells.cell_id.is_unique or not cells.modis_tile.eq(TILE).all()
            or not np.array_equal(rows, cells.modis_row)
            or not np.array_equal(cols, cells.modis_col)):
        raise ValueError("Historic HCMC coordinates do not match unique native MODIS pixels")
    top, left = rows.min(), cols.min()
    height, width = rows.max() - top + 1, cols.max() - left + 1
    return cells, Window(left, top, width, height), (rows - top) * width + cols - left


def read_archive(window, indices):
    products = {key: np.full((len(DAYS), len(indices)), FILL, dtype="uint8") for key in LAYERS}
    dates = {day.strftime("%Y-%m-%d"): i for i, day in enumerate(DAYS)}
    paths = {}
    for record in read_records("modis"):
        day = record["day"]
        if day not in dates:
            continue
        source = available_asset(record)
        if source is None:
            continue
        if day in paths:
            raise ValueError(f"More than one archived file for MODIS day {day}")
        values = read_modis_window(source, window, day, layers=LAYERS)
        for name, data in values.items():
            products[name][dates[day]] = data[indices]
        paths[day] = record["path"]
    if not paths:
        raise ValueError("No MCDWD HDF files found in the target period")
    for product, (_, days) in PRODUCTS.items():
        code = products[f"code_{product}"]
        valid = products[f"valid_count_{product}"]
        water = products[f"water_count_{product}"]
        if (not np.isin(code, [0, 1, 2, 3, FILL]).all()
                or ((valid != FILL) & (valid > 32 * days)).any()
                or ((water != FILL) & (water > 32 * days)).any()):
            raise ValueError(f"MCDWD data outside the documented range for {product}")
    return products, paths


def choose_window(products, allow_later_end):
    """Select the shortest usable window covering the anchor, then earliest ending date."""
    shape = products["code_1d_cs"].shape
    chosen_code = np.full(shape, FILL, dtype="uint8")
    chosen_product = np.zeros(shape, dtype="uint8")
    chosen_offset = np.full(shape, FILL, dtype="uint8")
    for product_id, (name, (_, duration)) in enumerate(PRODUCTS.items(), start=1):
        for offset in range(duration if allow_later_end else 1):
            # A window ending at D + offset spans D only when offset < duration.
            length = shape[0] - offset
            available = products[f"code_{name}"][offset:]
            fill = (chosen_code[:length] == FILL) & (available != FILL)
            chosen_code[:length][fill] = available[fill]
            chosen_product[:length][fill] = product_id
            chosen_offset[:length][fill] = offset
    return chosen_code, chosen_product, chosen_offset


def summarize(cells, products, selection, later):
    matched = {
        "one_day_cs": products["code_1d_cs"] != FILL,
        "either_one_day": (products["code_1d_cs"] != FILL) | (products["code_1d"] != FILL),
        "ending_here": selection[0] != FILL,
        "overlapping_retrospective": later[0] != FILL,
    }
    daily = pd.DataFrame({"anchor_date_utc": DAYS, "scope_cells": len(cells)})
    spatial = cells[["cell_id", "cell_lon", "cell_lat", "surface_status"]].copy()
    metrics = {}
    for name, mask in matched.items():
        by_date = mask.sum(axis=1)
        by_cell = mask.sum(axis=0)
        daily[f"{name}_cells"] = by_date
        spatial[f"{name}_days"] = by_cell
        metrics[name] = {
            "usable_cell_dates": int(mask.sum()),
            "usable_fraction": float(mask.mean()),
            "days_without_any_usable_cell": int((by_date == 0).sum()),
            "cells_with_at_least_one_usable_date": int((by_cell > 0).sum()),
        }
    valid_1d = products["valid_count_1d"]
    same_day_samples = (valid_1d > 0) & (valid_1d != FILL)
    sample_only = same_day_samples & ~matched["either_one_day"]
    daily["has_1d_samples_without_1d_class_cells"] = sample_only.sum(axis=1)
    spatial["has_1d_samples_without_1d_class_days"] = sample_only.sum(axis=0)
    metrics["one_day_samples_without_one_day_class"] = int(sample_only.sum())
    metrics["cells_with_class_or_one_day_samples"] = int(
        (matched["overlapping_retrospective"] | same_day_samples).any(axis=0).sum()
    )
    return daily, spatial, metrics


def write_evidence(path, cells, products, paths, selection, later):
    fields = [("cell_id", pa.string()), ("anchor_date_utc", pa.date32()),
              ("anchor_hdf_path", pa.string())]
    fields += [(key, pa.uint8()) for key in LAYERS]
    for context in ("ending_here", "overlapping"):
        fields += [(f"{context}_code", pa.uint8()), (f"{context}_layer", pa.string()),
                   (f"{context}_window_days", pa.uint8()),
                   (f"{context}_window_start_utc", pa.date32()),
                   (f"{context}_window_end_utc", pa.date32()),
                   (f"{context}_hdf_path", pa.string())]
    schema = pa.schema(fields)
    days = DAYS.to_numpy(dtype="datetime64[D]")
    names = np.array([None, *PRODUCTS], dtype=object)
    lengths = np.array([0, *(duration for _, duration in PRODUCTS.values())], dtype="uint8")
    archives = np.array([paths.get(day.strftime("%Y-%m-%d")) for day in DAYS], dtype=object)
    with pq.ParquetWriter(path, schema, compression="zstd") as writer:
        for index, day in enumerate(days):
            row = {"cell_id": cells.cell_id, "anchor_date_utc": np.repeat(day, len(cells)),
                   "anchor_hdf_path": np.repeat(archives[index], len(cells))}
            row.update({name: data[index] for name, data in products.items()})
            for context, (codes, chosen, offsets) in (("ending_here", selection), ("overlapping", later)):
                product = chosen[index]
                present = product != 0
                end_idx = index + np.where(present, offsets[index], 0)
                end = days[end_idx]
                start = end - (lengths[product].astype("int64") - 1)
                row.update({
                    f"{context}_code": codes[index],
                    f"{context}_layer": names[product],
                    f"{context}_window_days": pa.array(lengths[product], mask=~present),
                    f"{context}_window_start_utc": pa.array(start, mask=~present, type=pa.date32()),
                    f"{context}_window_end_utc": pa.array(end, mask=~present, type=pa.date32()),
                    f"{context}_hdf_path": np.where(present, archives[end_idx], None),
                })
            writer.write_table(pa.Table.from_pydict(row, schema=schema))


def main():
    cells, window, indices = cell_window()
    products, sources = read_archive(window, indices)
    ending = choose_window(products, allow_later_end=False)
    overlapping = choose_window(products, allow_later_end=True)
    daily, spatial, metrics = summarize(cells, products, ending, overlapping)
    summary = {
        "scope": "pre-merger HCMC, native h28v07",
        "cells": len(cells), "anchor_days_utc": len(DAYS), "cell_dates": len(cells) * len(DAYS),
        "first_anchor_utc": DAYS[0].date().isoformat(), "last_anchor_utc": DAYS[-1].date().isoformat(),
        "files_read": len(sources), "coverage": metrics, "nasa_layers": LAYERS,
        "missing_code": FILL,
        "overlapping_policy": "Retrospective only; shortest window, earliest end; "
                              "uses archived endings only and may include later UTC dates",
    }
    names = [
        Path("interim/modis_extended_evidence_utc.parquet"),
        Path("processed/modis_extended_daily_coverage.parquet"),
        Path("processed/modis_extended_cell_coverage.parquet"),
        Path("processed/modis_extended_summary.json"),
    ]
    with TemporaryDirectory(prefix=".modis-extended-", dir=DATA) as temporary:
        staged = Path(temporary)
        for relative in names:
            (staged / relative).parent.mkdir(parents=True, exist_ok=True)
        write_evidence(staged / names[0], cells, products, sources, ending, overlapping)
        daily.to_parquet(staged / names[1], index=False)
        spatial.to_parquet(staged / names[2], index=False)
        write_json(staged / names[3], summary)
        for relative in names:
            (staged / relative).replace(DATA / relative)
    print(f"{len(sources)} HDF files, {len(cells):,} cells × {len(DAYS)} UTC dates")
    print(daily.filter(regex=r"_cells$").sum().drop("scope_cells").to_string())
    print(f"{metrics['cells_with_class_or_one_day_samples']:,} cells with a class or sample counts")


if __name__ == "__main__":
    main()
