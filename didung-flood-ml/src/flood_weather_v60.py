"""Extend the V5.5 IFS archive without changing training inputs."""
import json
from pathlib import Path
from time import sleep

import numpy as np
import pandas as pd
import requests

from download_hcm_old_weather_features import FEATURE_WEATHER_DIR, IFS_FIELDS, SINGLE_RUN_URL, fetch
from flood_features_v55 import CACHE, HOURS, KEY, TZ, digest, rain_panel

OUT = CACHE / 'v60'
SOURCE = CACHE / 'v60-sources'
GRID = FEATURE_WEATHER_DIR.parent / 'hcm_old_ifs_grid.json'


def archive(client, days, centers, hashes):
    coords = {k: ','.join(str(c[i]) for c in centers) for i,k in enumerate(['latitude','longitude'])}
    rows = []
    for day in days:
        cutoff = day.tz_localize(TZ).tz_convert('UTC')
        run = cutoff - pd.Timedelta(hours=11)
        path = SOURCE / f'{run:%Y%m%d}T0600Z.json'
        options = dict(**coords, timezone='UTC', cell_selection='nearest', run=f'{run:%Y-%m-%dT%H:%M}',
                       models='ecmwf_ifs', forecast_hours=36, hourly=','.join(IFS_FIELDS))
        if not path.exists():
            sleep(2)
        result = fetch(client, SINGLE_RUN_URL, options, path, len(centers))
        if result['status']=='error':
            raise ValueError(result)
        hashes[path.name] = digest(path)
        times = pd.date_range(run,periods=36,freq='h').strftime('%Y-%m-%dT%H:%M').tolist()
        for i, item in enumerate(json.loads(path.read_bytes())):
            lat,lon = centers[item.get('location_id',i)]
            h = item['hourly']
            if (item['latitude'],item['longitude']) != (lat,lon) or h['time'] != times or any(
                    len(h[k])!=36 or item['hourly_units'][k]!=unit for k,unit in zip(IFS_FIELDS,('mm','m³/m³','mm'))):
                raise ValueError(f'IFS grid, units or hours changed: {path}')
            for j in range(12,36):  # 01…24 ICT, hour-ending precipitation and runoff
                rows.append((f'ifs:{lat:.5f}:{lon:.5f}',day.date(),j-11,*(h[k][j] for k in IFS_FIELDS)))
    return pd.DataFrame(rows,columns=[*KEY[:2],'hour',*IFS_FIELDS])


def panel(h):
    h = h.sort_values([*KEY[:2],'hour']).reset_index(drop=True)
    if (not np.isfinite(h.precipitation).all() or (h[list(IFS_FIELDS)]<0).any().any()
            or h.soil_moisture_0_to_7cm.gt(1).any() or not h.groupby(KEY[:2]).size().eq(24).all()):
        raise ValueError('Invalid IFS hours')
    w = rain_panel(h.pivot(index=KEY[:2],columns='hour',values='precipitation'))
    wet = h.groupby('zone').soil_moisture_0_to_7cm.transform(lambda a:a.rolling(72,min_periods=1).max()).gt(0)
    w['soil_mean'] = np.where(wet.to_numpy()[2::3],h.soil_moisture_0_to_7cm.to_numpy().reshape(-1,3).mean(1),np.nan)
    w['forecast_runoff_sum_mm'] = h.runoff.to_numpy().reshape(-1,3).sum(1).round(6)
    w['decision_at_utc'] = pd.to_datetime(w.local_date).dt.tz_localize(TZ).dt.tz_convert('UTC')
    w['run_init_utc'] = w.decision_at_utc - pd.Timedelta(hours=11)
    w['assumed_available_at_utc'] = w.run_init_utc + pd.Timedelta(hours=6)
    w['slot_start_utc'] = w.decision_at_utc + pd.to_timedelta(w.slot_id*3,unit='h')
    return w


def build():
    if (digest(GRID)!='8eda8fed21b21cd44178c37bcf514a225188f74be3f8c7dfecd8e9c8cc573dec'
            or digest(HOURS)!='0bd7895a403382f4f8c6c5968449a8d0c2018fc931457fb555592a5887188531'):
        raise ValueError('Changed V5.5 sources')
    centers = json.loads(GRID.read_bytes())['centres']
    SOURCE.mkdir(exist_ok=True)
    OUT.mkdir(exist_ok=True)
    h = pd.read_parquet(HOURS).rename(columns={'weather_zone_id':'zone'})
    h['hour'] = ((h.valid_at_utc-h.decision_at_utc)/pd.Timedelta(hours=1)).astype(int)
    h['local_date'] = h.local_date.dt.date
    h = h.loc[h.hour.gt(0),[*KEY[:2],'hour',*IFS_FIELDS]]
    zones = pd.read_parquet(CACHE/'v55/road.parquet').zone.unique()
    old = pd.read_parquet(CACHE/'v55/weather.parquet').merge(
        pd.read_parquet(CACHE/'v58/chronos-soil.parquet',columns=KEY+['soil_mean']),on=KEY,how='left',validate='1:1')
    old = old[old.zone.isin(zones)].set_index(KEY).sort_index()
    dec = panel(h).set_index(KEY).loc[old.index]
    cols = ['soil_mean','forecast_runoff_sum_mm','forecast_rain_sum_mm','rain_percentile','prior_ifs_72h_mm']
    np.testing.assert_allclose(dec[cols],old[cols],rtol=0,atol=1e-7)
    hashes,parts = {},[]
    invalid_runoff = 0
    with requests.Session() as client:
        for month in ['2025-12','2026-06']:
            start = pd.Timestamp(month+'-01')
            end = start + pd.offsets.MonthEnd(0)
            days = pd.date_range(start if month=='2025-12' else start-pd.Timedelta(days=90),end)
            extra = archive(client,days,centers,hashes)
            # Negative hourly runoff in March padding is unusable; retain raw JSON for audit.
            bad = extra.runoff.lt(0)
            invalid_runoff += int(bad.sum())
            extra.loc[bad,'runoff'] = np.nan
            w = panel(pd.concat([h,extra],ignore_index=True) if month=='2025-12' else extra)
            w = w[w.zone.isin(zones) & w.local_date.ge(start.date())]
            if len(w)!=14*8*end.day or w.rain_reference_days.ne(90).any():
                raise ValueError('Incomplete evaluation calendar')
            parts.append(w)
            print(month,w.count().to_dict(),flush=True)
    pd.concat(parts,ignore_index=True).to_parquet(OUT/'weather.parquet',index=False)
    (OUT/'archive.json').write_text(json.dumps(dict(url=SINGLE_RUN_URL,grid=digest(GRID),history=digest(HOURS),
        code=digest(Path(__file__)),invalid_runoff_hours=invalid_runoff,
        weather=digest(OUT/'weather.parquet'),sha256=hashes),indent=2)+'\n')


if __name__=='__main__':
    build()
