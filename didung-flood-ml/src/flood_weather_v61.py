"""Build July–November 2026 IFS panel and separate pre-cutoff tide audit."""
import json
from pathlib import Path

import numpy as np
import pandas as pd
import requests

import flood_weather_v60 as met
from flood_features_v55 import CACHE, KEY, TZ, digest
from hcm_old_tide import ARCHIVE, parse_bulletin_extrema

OUT, SRC = CACHE/'v61', CACHE/'v61-sources'
DAYS = pd.date_range('2026-07-01','2026-11-30')


def tides():
    audit, rows = [], []
    for target in DAYS:
        day = target-pd.Timedelta(days=1)
        path = SRC/f'{day:%m%d}.pdf'
        url = f'{ARCHIVE}/{day:%Y/%m-%Y}/HCMC_TVHN_{day:%Y%m%d}.pdf'
        item = dict(target=target.date(),url=url,file=path.name,status='missing',sha256=None)
        audit.append(item)
        if not path.exists():
            continue
        item['sha256'] = digest(path)
        try:
            frame = parse_bulletin_extrema(path,day.date().isoformat(),url)
        except ValueError as error:
            item['status'] = str(error)
            continue
        frame = frame[frame.nominal_date.eq(target)]
        if len(frame)!=8 or not frame.issued_at_local.lt(target.tz_localize(TZ)).all():
            raise ValueError(f'Invalid tide cutoff: {path}')
        item['status'] = 'parsed'
        rows.append(frame)
    pd.concat(rows).to_csv(OUT/'tides.csv',index=False)
    pd.DataFrame(audit).to_csv(OUT/'bulletins.csv',index=False)
    return len(rows)


def build():
    old = met.OUT/'archive.json'
    if digest(old)!='f7d99039ac482b8d5f76918045d99172603ec27faae753a3441f6cfa3ca171e0':
        raise ValueError('Changed V6.0 archive')
    ref = json.loads(old.read_bytes())
    if digest(met.GRID)!=ref['grid'] or digest(Path(met.__file__))!=ref['code']:
        raise ValueError('Changed IFS grid or parser')
    centers = json.loads(met.GRID.read_bytes())['centres']
    SRC.mkdir(exist_ok=True)
    OUT.mkdir(exist_ok=True)
    history, current = {}, {}
    padding = pd.date_range(end=DAYS[0]-pd.Timedelta(days=1),periods=90)
    original = met.SOURCE
    for run in padding-pd.Timedelta(days=1):
        name = f'{run:%Y%m%d}T0600Z.json'
        if digest(original/name)!=ref['sha256'][name]:
            raise ValueError(f'Changed historical run: {name}')
    with requests.Session() as client:
        before = met.archive(client,padding,centers,history)
        try:
            met.SOURCE = SRC
            extra = met.archive(client,DAYS,centers,current)
        finally:
            met.SOURCE = original
    h = pd.concat([before,extra],ignore_index=True)
    # All-null JSON runs otherwise leave None in an object array, not numeric missing values.
    h['runoff'] = h.runoff.astype(float)
    bad = h.runoff.lt(0)
    h.loc[bad,'runoff'] = np.nan
    w = met.panel(h)
    zones = sorted(pd.read_parquet(CACHE/'v55/road.parquet',columns=['zone']).zone.unique())
    w = w[w.zone.isin(zones) & w.local_date.ge(DAYS[0].date())].copy()
    w['availability_basis'] = 'assumed_run_delay_6h'
    if (len(w)!=17136 or w.rain_reference_days.ne(90).any() or not w.set_index(KEY).index.equals(
            pd.MultiIndex.from_product([zones,DAYS.date,range(8)]))):
        raise ValueError('Incomplete IFS coverage')
    w.to_parquet(OUT/'weather.parquet',index=False)
    info = dict(url=met.SINGLE_RUN_URL,grid=ref['grid'],history=history,sha256=current,
                invalid_runoff_hours=int(bad.sum()),parsed_bulletins=tides(),code=digest(Path(__file__)),
                artifacts={f:digest(OUT/f) for f in ['weather.parquet','bulletins.csv','tides.csv']})
    (OUT/'archive.json').write_text(json.dumps(info,indent=2)+'\n')
    print(w.groupby(pd.to_datetime(w.local_date).dt.month)[['forecast_rain_sum_mm','forecast_runoff_sum_mm','soil_mean']].count())


if __name__=='__main__':
    build()
