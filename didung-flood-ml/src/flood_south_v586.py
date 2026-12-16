"""Regional case inventory and event-conditioned IFS context; never a PU background."""
import json
from time import sleep

import geopandas as gpd
import numpy as np
import pandas as pd
import requests

from download_hcm_old_weather import COMMON, URL
from flood_pu_v57 import CACHE, digest

SRC = CACHE / 'v586-sources'
OUT = CACHE / 'v586'


def rain(client, day, points):
    run = pd.Timestamp(day, tz='UTC') - pd.Timedelta(hours=18)
    params = COMMON | {'run':run.strftime('%Y-%m-%dT%H:%M'),
                       'latitude':','.join(points.lat.map(str)), 'longitude':','.join(points.lon.map(str))}
    request = requests.Request('GET', URL, params=params).prepare().url
    path = SRC / f'{day}.json'
    if not path.exists():
        response = client.get(request, timeout=60)
        response.raise_for_status()
        body = response.json()
        path.write_text(json.dumps(dict(request=request, response=body)))
        sleep(max(.4, len(points)/8))  # Keep single-run location requests below the minute quota.
    cached = json.loads(path.read_bytes())
    rows = cached['response']
    if isinstance(rows, dict):
        rows = [rows]
    if cached['request'] != request or len(rows) != len(points):
        raise ValueError(f'Unexpected IFS request {day}')
    decision = run + pd.Timedelta(hours=11)
    ends = pd.date_range(decision + pd.Timedelta(hours=1), periods=24, freq='h')
    for (lat, lon), row in zip(points.itertuples(index=False, name=None), rows):
        grid = row['latitude'], row['longitude']
        if (row['utc_offset_seconds'] or row['hourly_units']['precipitation'] != 'mm'
                or np.hypot(grid[0]-lat, grid[1]-lon) > .1):
            raise ValueError(f'Invalid grid {day}')
        series = pd.Series(row['hourly']['precipitation'], index=pd.to_datetime(row['hourly']['time'], utc=True))
        x = series.loc[ends].to_numpy(float).reshape(8, 3)
        if not np.isfinite(x).all() or x.min() < 0 or series.index[0] != run:
            raise ValueError(f'Incomplete run {day}')
        for slot, mm in enumerate(x.sum(axis=1)):
            yield dict(local_date=day, lat=lat, lon=lon, slot_id=slot, run_init_utc=run,
                       decision_at_utc=decision, assumed_available_at_utc=run+pd.Timedelta(hours=6),
                       grid_lat=grid[0], grid_lon=grid[1], forecast_rain_sum_mm=round(mm, 6))


def build():
    SRC.mkdir(exist_ok=True)
    OUT.mkdir(exist_ok=True)
    path = CACHE / 'v57/groundsource-vn.parquet'
    if digest(path) != 'f353f8460843472f53ed2fbd1e502359808b42fd71181efe923ca5866e39636a':
        raise ValueError('Changed Groundsource inventory')
    south = gpd.read_parquet(path, filters=[('south', '=', True)]).sort_values('uuid')
    south['canonical'] = south.groupby(['flood_start_date','flood_end_date',south.geometry.to_wkb()]).uuid.transform('first')
    point = south.representative_point()
    south['lat'], south['lon'] = point.y.round(6), point.x.round(6)
    south.to_parquet(OUT / 'south.parquet', index=False)
    days = []
    for r in south[south.uuid.eq(south.canonical)].itertuples():
        first, last = max('2025-09-01', r.flood_start_date), min('2025-11-30', r.flood_end_date)
        for day in pd.date_range(first, last).date:
            days.append((r.uuid, day, r.lat, r.lon))
    cases = pd.DataFrame(days, columns=['uuid', 'local_date', 'lat', 'lon'])
    data = []
    with requests.Session() as client:
        for day, group in cases.groupby('local_date'):
            points = group[['lat', 'lon']].drop_duplicates().sort_values(['lat', 'lon'])
            data.extend(rain(client, day, points))
    weather = pd.DataFrame(data)
    key = ['local_date', 'lat', 'lon']
    linked = cases.merge(weather, on=key)
    if (weather.duplicated(key+['slot_id']).any() or len(linked) != len(cases)*8
            or not weather.assumed_available_at_utc.le(weather.decision_at_utc).all()
            or weather.groupby(['grid_lat','grid_lon','local_date','slot_id']).forecast_rain_sum_mm.nunique().gt(1).any()
            or linked.duplicated(['uuid', 'local_date', 'slot_id']).any() or south.target.notna().any()):
        raise ValueError('Incomplete regional context')
    linked.to_parquet(OUT / 'event-ifs.parquet', index=False)
    summary = dict(records=len(south), unique=south.canonical.nunique(), period=cases.uuid.nunique(),
                   provinces=south[south.uuid.isin(cases.uuid)].province.nunique(), days=cases.local_date.nunique(),
                   event_days=len(cases), point_days=len(weather)//8, linked_slots=len(linked),
                   grids=len(weather[['grid_lat','grid_lon']].drop_duplicates()),
                   dry_forecast_days=int(linked.groupby(['uuid','local_date']).forecast_rain_sum_mm.sum().eq(0).sum()),
                   sources={p.name:digest(p) for p in sorted(SRC.glob('*.json'))},
                   sha256={p.name:digest(p) for p in sorted(OUT.glob('*.parquet'))})
    (OUT / 'manifest.json').write_text(json.dumps(summary, indent=2)+'\n')
    print({k:v for k,v in summary.items() if k!='sources'})


if __name__ == '__main__':
    build()
