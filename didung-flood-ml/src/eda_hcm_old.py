"""Explore the pre-merger HCMC data at their native spatial and temporal levels."""

import argparse
import csv
import json
from pathlib import Path

import geopandas as gpd
import matplotlib

matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter
import numpy as np
import pandas as pd
import pyarrow.parquet as pq

from download_data import ROOT
from hcm_old_forcing import RAIN, TIDE
from hcm_old_geography import METRIC_CRS
from preprocess_data import REVIEWS
from update_modis_label_reviews import manual_review_mask

DATA = ROOT / "data"
CODE = "modis_shadow_masked_code"
INDICATORS = [*RAIN, *TIDE]
TERRAIN = ["elevation_mean_m", "elevation_min_m", "slope_mean_deg"]


def weather_profile(forcing):
    """Summarize rain across the 16 sampled sites and count tide once per day."""
    groups = forcing.groupby("local_date")
    if groups[TIDE].nunique().gt(1).any().any():
        raise ValueError("Tide forecasts disagree across zones on the same day")
    daily = groups[RAIN[0]].agg(["min", "median", "max"])
    daily = daily.rename(columns={col: f"rain_{col}_mm" for col in daily})
    return daily.join(groups[TIDE].first())


def satellite_profile(path, cells):
    """Separate observed and water-detected counts, preserving UTC dates."""
    observations = pd.read_parquet(path, columns=["cell_id", CODE])
    grouped = observations.assign(
        observed=observations[CODE].ne(255),
        code3=observations[CODE].eq(3),
    ).groupby("cell_id").agg(utc_days=("observed", "size"),
                             observed_days=("observed", "sum"),
                             code3_days=("code3", "sum"))
    profile = cells[["cell_id", "surface_status"]].merge(
        grouped, left_on="cell_id", right_index=True, validate="one_to_one"
    )
    if len(profile) != len(cells):
        raise ValueError("Satellite evidence keys do not cover the expected cells")
    profile["observed_fraction"] = profile.observed_days / profile.utc_days
    area = profile.groupby("surface_status")[["utc_days", "observed_days", "code3_days"]].sum()
    area["code3_share_of_observed"] = area.code3_days / area.observed_days.replace(0, np.nan)
    return profile, area


def reviewed_cases(path, cells, forcing):
    """Join precise review keys to the assigned IFS site without using reviews as targets."""
    columns = {*REVIEWS, "modis_source_ref"}
    reviews = pd.read_csv(path, dtype="string", usecols=lambda col: col in columns)
    reviews = reviews.loc[manual_review_mask(reviews), REVIEWS].copy()
    reviews["local_date"] = pd.to_datetime(reviews["local_date"], format="%Y-%m-%d")
    reviews = reviews.merge(cells[["cell_id", "weather_zone_id", "weather_grid_distance_m"]],
                            on="cell_id", validate="many_to_one")
    lookup = forcing[["weather_zone_id", "local_date", *INDICATORS]].copy()
    lookup["rain_percentile_within_zone"] = (
        lookup.groupby("weather_zone_id")[RAIN[0]].rank(pct=True, method="average")
    )
    return reviews.merge(lookup, on=["weather_zone_id", "local_date"], validate="many_to_one")


def plot_daily(daily, satellite, path):
    fig, (rain, tide, modis) = plt.subplots(3, 1, figsize=(11, 8), layout="constrained")
    dates = daily.index
    rain.fill_between(dates, daily.rain_min_mm, daily.rain_max_mm, color="#b8dfed",
                      label="Khoảng nhỏ nhất–lớn nhất ở 16 vị trí")
    rain.plot(dates, daily.rain_median_mm, color="#006889", lw=1.7, label="Trung vị")
    rain.set(title="Mưa dự báo theo ngày địa phương", ylabel="mm/ngày", ylim=(0, None))
    rain.legend(loc="upper left", frameon=False, fontsize=9)

    for name, color, title in zip(TIDE, ("#6e3692", "#b65f0a"), ("Phú An", "Nhà Bè"), strict=True):
        tide.plot(dates, daily[name], label=title, color=color, lw=1.5, marker=".", ms=3)
    tide.set(title="Đỉnh triều dự báo theo ngày địa phương", ylabel="m")
    tide.legend(loc="lower left", frameon=False, fontsize=9)
    for axis in (rain, tide):
        axis.axvline(pd.Timestamp("2025-11-06"), ls="--", lw=1, color="#a12d37")
        axis.axvline(pd.Timestamp("2025-11-08"), ls=":", lw=1, color="#a12d37")
    rain.text(pd.Timestamp("2025-11-06"), 0.94, "06/11 và 08/11", ha="right",
              color="#8a2334", transform=rain.get_xaxis_transform(), fontsize=9)

    modis.plot(satellite["modis_date_utc"], satellite[f"{CODE}_valid_cells"] / satellite.cells_in_scope,
               color="#177560", lw=1.4, label="Ô có mã quan sát")
    modis.set(title="Độ phủ quan sát MODIS 1 ngày đã che bóng mây", ylabel="Tỷ lệ ô",
              xlabel="Ngày sản phẩm (UTC)", ylim=(0, 1))
    modis.yaxis.set_major_formatter(PercentFormatter(xmax=1))
    for axis in (rain, tide, modis):
        axis.set_xlim(dates[0], dates[-1])
        axis.xaxis.set_major_locator(mdates.DayLocator(bymonthday=(1, 15)))
        axis.xaxis.set_major_formatter(mdates.DateFormatter("%d/%m"))
        axis.grid(axis="y", color="#e5e7eb")
        axis.spines[["right", "top"]].set_visible(False)
    fig.savefig(path, dpi=160)
    plt.close(fig)


def plot_geography(gpkg, forcing, profile, path):
    cells = gpd.read_file(gpkg, layer="city_cells").to_crs(METRIC_CRS)
    boundary = gpd.read_file(gpkg, layer="historical_boundary").to_crs(METRIC_CRS)
    cells = cells.merge(profile[["cell_id", "observed_fraction"]], on="cell_id", validate="one_to_one")
    sites = forcing[["weather_lat", "weather_lon"]].drop_duplicates()
    sites = gpd.GeoSeries(
        gpd.points_from_xy(sites.weather_lon, sites.weather_lat), crs=4326
    ).to_crs(METRIC_CRS)
    fig, axes = plt.subplots(1, 3, figsize=(12, 5.4), layout="constrained")
    info = [
        ("elevation_mean_m", "Cao độ trung bình", "m", "terrain"),
        ("weather_grid_distance_m", "Khoảng cách đến tâm IFS", "km", "YlGnBu"),
        ("observed_fraction", "Ngày có quan sát MODIS", "% số ngày UTC", "BuPu"),
    ]
    cells["weather_grid_distance_m"] /= 1000
    cells["observed_fraction"] *= 100
    for ax, (field, title, unit, cmap) in zip(axes, info, strict=True):
        cells.plot(ax=ax, column=field, cmap=cmap, linewidth=0, legend=True,
                   legend_kwds={"label": unit, "orientation": "horizontal", "shrink": 0.78,
                                "pad": 0.02})
        boundary.boundary.plot(ax=ax, color="#303943", linewidth=0.65)
        ax.set_title(title, fontsize=11)
        ax.set_axis_off()
    sites.plot(ax=axes[1], color="#fff2cc", edgecolor="#152b44", markersize=24, linewidth=0.8)
    fig.savefig(path, dpi=175)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "reports" / "eda-hcm-cu")
    out = parser.parse_args().output
    out.mkdir(parents=True, exist_ok=True)
    interim, processed = DATA / "interim", DATA / "processed"
    cells = pd.read_parquet(interim / "terrain_cells.parquet")
    forcing = pd.read_parquet(processed / "unsupervised_zone_daily.parquet")
    coverage = pd.read_parquet(processed / "modis_daily_coverage.parquet")
    coverage["modis_date_utc"] = pd.to_datetime(coverage.modis_date_utc)
    ird = pd.read_parquet(interim / "ird_observations.parquet").loc[lambda x: x.in_scope_period]
    daily = weather_profile(forcing)
    profile, surface = satellite_profile(interim / "modis_cell_day_utc.parquet", cells)
    cases = reviewed_cases(interim / "label_reviews.csv", cells, forcing)

    both_tide = daily[TIDE].dropna()
    land = cells.loc[cells.surface_status.eq("land_candidate"), TERRAIN]
    summary = {
        "cells": len(cells),
        "cell_days": pq.ParquetFile(processed / "unsupervised_cell_daily.parquet").metadata.num_rows,
        "zone_days": len(forcing),
        "unique_zones": forcing.weather_zone_id.nunique(),
        "zone_days_usable": forcing[["rain_ready", "rain_tide_ready"]].sum().to_dict(),
        "missing_either_tide_local_dates": daily.index.difference(both_tide.index).strftime("%Y-%m-%d").tolist(),
        "rain_features_spearman": float(forcing[RAIN].corr(method="spearman").iloc[0, 1]),
        "station_peaks_spearman_by_day": float(both_tide.corr(method="spearman").iloc[0, 1]),
        "rain_daily_median_vs_tide_spearman": daily[["rain_median_mm", *TIDE]].corr(
            method="spearman"
        ).loc["rain_median_mm", TIDE].to_dict(),
        "land_terrain_median": land.median().to_dict(),
        "land_terrain_spearman": land.corr(method="spearman").to_dict(),
        "weather_distance_km_quantiles": (cells.weather_grid_distance_m / 1000)
        .quantile([0.5, 0.95, 1]).to_dict(),
        "modis_utc_day_completely_unobserved": int(coverage[f"{CODE}_valid_cells"].eq(0).sum()),
        "modis_daily_median_observed_fraction": float(
            (coverage[f"{CODE}_valid_cells"] / coverage.cells_in_scope).median()
        ),
        "modis_cells_never_observed": int(profile.observed_days.eq(0).sum()),
        "modis_per_cell_observed_fraction_quantiles": profile.observed_fraction.quantile(
            [0.5, 0.95, 1]
        ).to_dict(),
        "modis_coverage_by_surface": surface.to_dict(orient="index"),
        "ird_cause_counts": ird.Cause.value_counts().to_dict(),
        "ird_precision_counts": ird.Spatial_precision.value_counts().to_dict(),
        "review_sources": int(cases.source_ref.notna().sum()),
        "positive_verified_rows": int(cases.flood_label.eq("1").sum()),
        "negative_verified_rows": int(cases.flood_label.eq("0").sum()),
        "verified_positive_events": cases.loc[cases.flood_label.eq("1"), "event_id"].nunique(),
    }

    plot_daily(daily, coverage, out / "mua-trieu-modis.png")
    plot_geography(interim / "cell_lookup.gpkg", forcing, profile, out / "ban-do-phu-du-lieu.png")
    cases.to_csv(out / "doi-chieu-nguon.csv", index=False, quoting=csv.QUOTE_ALL)
    daily.to_csv(out / "chuoi-theo-ngay.csv")
    (out / "thong-ke.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n",
                                      encoding="utf-8")
    print(f"EDA complete: {len(cells):,} cells, {len(forcing):,} zone-days → {out}")


if __name__ == "__main__":
    main()
