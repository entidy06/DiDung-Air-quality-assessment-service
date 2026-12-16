"""Build the reviewed OSM catalogue, trace archive inputs and prepare replay data."""
import json
from datetime import date

import pandas as pd

from flood_inputs import CSGT, OUT, REPORT, ROOT, ZONE, bulletin, digest, save

NAMES = {
    "R1": ("Bảy Hiền", "Ngã tư Bảy Hiền"),
    "R2": ("Mai Chí Thọ", "Mai Chí Thọ – Tố Hữu"),
    "R3": ("Huỳnh Tấn Phát", "Huỳnh Tấn Phát – Phú Thuận"),
    "T1": ("Thanh Đa", "Kè lô F, cư xá Thanh Đa"),
    "T2": ("Trần Xuân Soạn", "Trần Xuân Soạn · Lâm Văn Bền – Huỳnh Tấn Phát"),
    "T3": ("Nguyễn Thị Thập", "Nguyễn Thị Thập – Tân Mỹ"),
}
WAYS = [1218673270, 1294874724, 1267828446, 718322231, 1267582544, 395926804, 1267582546, 1267582545]


def catalog():
    osm = json.loads((ROOT / "data/raw/osm/hcm_old_roads.overpass.json").read_text())
    ways = {w["id"]: w for w in osm["elements"] if w["type"] == "way"}
    nodes = {}
    for w in ways.values():
        for key, point in zip(w["nodes"], w["geometry"], strict=True):
            if key not in (1768341197, 2304554792, 366466532, 1767857978, 366408843):
                continue
            coord, names = nodes.setdefault(key, ([point["lon"], point["lat"]], set()))
            if coord != [point["lon"], point["lat"]]:
                raise ValueError("OSM coordinate conflict")
            names.add(w["tags"].get("name", "").removeprefix("Đường "))
    crossings = {1768341197: ["Huỳnh Tấn Phát", "Phú Thuận"], 2304554792: ["Nguyễn Thị Thập", "Tân Mỹ"],
                 366466532: ["Lâm Văn Bền", "Trần Xuân Soạn"], 1767857978: ["Trần Xuân Soạn", "Huỳnh Tấn Phát"]}
    for key, names in crossings.items():
        if not set(names).issubset(nodes[key][1]):
            raise ValueError(f"Road names changed at {key}")
    last = 366466532
    line = [nodes[last][0]]
    for wid in WAYS:
        w = ways[wid]
        if w["tags"]["name"] != "Trần Xuân Soạn" or w["tags"].get("layer", "0") != "0":
            raise ValueError("Review discontinuity")
        part = list(zip(w["nodes"], w["geometry"], strict=True))
        if part[-1][0] == last:
            part.reverse()
        if wid == WAYS[0]:
            part = part[w["nodes"].index(last):]
        if part[0][0] != last:
            raise ValueError("Disconnected ways")
        line.extend([p["lon"], p["lat"]] for _, p in part[1:])
        last = part[-1][0]
    if last != 1767857978:
        raise ValueError("Unexpected endpoint")
    cells = pd.read_parquet(ROOT / "data/processed/hcm_old_zone_review_v15/cell_features.parquet",
                            columns=["cell_id", "cell_lon", "cell_lat", "weather_zone_id"])
    sites = []
    for key, (street, name) in NAMES.items():
        anchor = {"R3": 1768341197, "T2": 366408843, "T3": 2304554792}.get(key)
        xy = nodes[anchor][0] if anchor else [None, None]
        refs = {}
        for x, y in (line if key == "T2" else [xy] if anchor else []):
            nearest = cells.loc[((cells.cell_lon-x)**2 + (cells.cell_lat-y)**2).idxmin()]
            if max(abs(nearest.cell_lon-x), abs(nearest.cell_lat-y)) > 1/480 or nearest.weather_zone_id != ZONE:
                raise ValueError(f"Review zone for {key}")
            refs[nearest.cell_id] = nearest.weather_zone_id
        sites.append(dict(site_id=key, revision=1, street_name=street, display_name=name,
                          from_name="Lâm Văn Bền" if key == "T2" else None,
                          to_name="Huỳnh Tấn Phát" if key == "T2" else None,
                          geometry=dict(type="LineString", coordinates=line) if key == "T2" else
                          dict(type="Point", coordinates=xy) if anchor else None,
                          anchor_lon=xy[0], anchor_lat=xy[1], zone_id=ZONE if anchor else None,
                          rain_sensitive=True if key.startswith("R") else None,
                          tide_sensitive=True if key.startswith("T") else None, station_links=[],
                          reviewed_at="2026-12-13T18:42:00+07:00" if anchor else None, active=bool(anchor),
                          evidence=dict(source=CSGT, known_from="2026-10-07", anchor_node=anchor,
                                        cells=refs, ways=WAYS if key=="T2" else [],
                                        osm= osm["osm3s"]["timestamp_osm_base"],
                                        review="CSGT + OSM + MODIS grid" if anchor else "pending")))
    return sites


def prepare():
    sites = catalog()
    save(REPORT / "flood-watch-v4/sites.json", sites)
    source = ROOT / "data/processed/hcm_old_3h_v3"
    rain = pd.read_parquet(source / "forecast_zone_3h.parquet")
    if len(rain) != 11648 or rain.duplicated(["weather_zone_id","local_date","slot_id"]).any():
        raise ValueError("Unexpected weather keys")
    target = rain[rain.weather_zone_id == ZONE].sort_values(["local_date","slot_id"])
    if not (target.weather_model.eq("ecmwf_ifs") & target.run_init_utc.le(target.assumed_available_at_utc)
            & target.assumed_available_at_utc.le(target.decision_at_utc)).all():
        raise ValueError("Unexpected weather source")
    labels = pd.read_parquet(source / "cell_labels_3h.parquet")
    events = labels[(labels.target == 1) & (labels.cell_id == "h28v07:r4449:c3231")]
    tide = []
    for split in ("validation", "test"):
        for row in pd.read_csv(REPORT / f"tide-d1-v2/{split}/sources.csv").itertuples():
            path = ROOT / row.file
            if digest(path) != row.sha256:
                raise ValueError(row.file)
            tide.extend(bulletin(path, date.fromisoformat(row.day), row.url))
    pairs = pd.read_parquet(ROOT / "reports/tide_regression_v2/three_seasons_v2/test/daily_pairs.parquet")
    pred = pd.read_csv(REPORT / "tide-d1-v2/final/predictions.csv")
    pairs["target_date"] = pairs.target_date.astype(str)
    merged = pairs.merge(pred[pred.strategy=="ridge"][["station_id","target_date","predicted_m"]],
                         on=["station_id","target_date"], validate="one_to_one")
    save(OUT / "replay.json", dict(
        tide=tide, rain=[r.forecast_rain_sum_mm if r.forecast_rain_hours == 3 else None for r in target.itertuples()],
        events=[dict(day=str(r.local_date), slot=int(r.slot_id), group=r.event_group_id) for r in events.itertuples()],
        zones=rain.groupby("weather_zone_id").rain_ready.sum().astype(int).to_dict(),
        pairs=merged[["station_id","forecast_peak_m","forecast_second_m","predicted_m"]].to_dict("records")))
    print("Prepared", len(sites), "sites,", len(merged), "pairs,", len(tide), "station editions")

