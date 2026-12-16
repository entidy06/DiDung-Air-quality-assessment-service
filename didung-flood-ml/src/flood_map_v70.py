"""Publish only pre-slot Trend rankings, without changing V6.2/V6.3 archives."""
import fcntl
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

import geopandas as gpd
import numpy as np
import pandas as pd

from flood_daily_v63 import DAY, LOCK, survey
from flood_features_v55 import CACHE, TZ, digest, save

ROOT = CACHE/'v70'
NETWORK = CACHE/'segments.parquet'
ROAD_HASH = '83eb3a97a56e438dac9960f62c53be62995e6f0d575d291fb8a24338cf682c58'
PARTS = ['spatial','rain','hydro','clock']


def roads():
    path = ROOT/'roads.json'
    if not path.exists():
        frame = gpd.read_parquet(NETWORK)
        if len(frame)!=25681 or not frame.segment.is_unique or frame.crs.to_epsg()!=32648:
            raise ValueError('Invalid road network')
        frame['length_m'] = frame.length
        data = {r.segment:dict(road=r.road,zone=r.zone,length=r.length_m,depression=r.relative_depression_m,
                 distance=r.distance_to_named_waterway_m,coordinates=list(r.geometry.coords))
                for r in frame.to_crs(4326).itertuples()}
        with TemporaryDirectory(dir=ROOT) as tmp:
            temp = Path(tmp)/path.name
            temp.write_text(json.dumps(data,ensure_ascii=False,allow_nan=False,separators=(',',':')))
            temp.rename(path)
    if digest(path)!=ROAD_HASH:
        raise ValueError('Unexpected V7 geometry; check projection and source before publishing')
    return ROAD_HASH


def publish(source):
    day = source.name
    folder = ROOT/day
    model = CACHE/'v61'
    catalog_path = CACHE/'v55/road.parquet'
    if (digest(NETWORK)!=survey.LOCK[NETWORK] or digest(catalog_path)!=survey.LOCK[catalog_path]
            or digest(model/'manifest.json')!=survey.MODEL
            or digest(Path(survey.__file__))!=LOCK[Path(survey.__file__)]):
        raise ValueError('Changed model, network or freeze protocol')
    weights = json.loads((model/'manifest.json').read_bytes())['sha256']
    for name in ['weights.npz','rain.npz']:
        if digest(model/name)!=weights[name]:
            raise ValueError(f'Changed Trend weights: {name}')
    stamp = json.loads((source/'freeze.json').read_bytes())
    # The first locked forecast predates the final V6.2 survey script. Pin that exact freeze only.
    frozen = digest(source/'freeze.json')
    if stamp['code']!=LOCK[Path(survey.__file__)] and frozen!='d11b167a9864326b662b704fb69e22e0884005ce2153ae35f33863ff8ac459e9':
        raise ValueError('Unknown forecast protocol')
    frame = survey.scores(source,pd.Timestamp.now(tz=TZ))
    info = dict(day=day,ready_ict=stamp['ready_ict'],freeze=frozen,
                model=survey.MODEL,network=survey.LOCK[NETWORK],roads=roads())
    if folder.exists():
        saved = json.loads((folder/'manifest.json').read_bytes())
        hashes = {str(i):digest(folder/f'{i}.json') for i in frame.slot_id.unique()}
        if saved!=dict(**info,slots=hashes):
            raise ValueError(f'Changed V7 archive: {day}')
        return
    catalog = pd.read_parquet(catalog_path,columns=['segment','zone']).set_index('segment')
    detail = pd.read_parquet(source/'ranking.parquet',columns=['segment','slot_id','reference',*PARTS])
    frame = frame.merge(detail,on=['segment','slot_id'],validate='1:1',how='left')
    if (not np.isfinite(frame[['ifs_mm','logit','reference',*PARTS]]).all().all() or frame.ifs_mm.lt(0).any()
            or not frame.zone.eq(frame.segment.map(catalog.zone)).all() or not frame.slot_id.between(0,7).all()):
        raise ValueError('Invalid Trend inputs')
    np.testing.assert_allclose(frame.reference+frame[PARTS].sum(axis=1),frame.logit,rtol=0,atol=1e-9)
    with TemporaryDirectory(dir=ROOT) as tmp:
        stage = Path(tmp)
        hashes = {}
        for slot,g in frame.groupby('slot_id'):
            if (len(g)!=25681 or g.zone.nunique()!=14 or not g.groupby('zone').ifs_mm.nunique().eq(1).all()
                    or not g['rank'].eq(g.logit.rank(method='min',ascending=False)).all()):
                raise ValueError(f'Incomplete or inconsistent slot: {slot}')
            rows = g.sort_values(['rank','segment'])[['segment','rank','ifs_mm',*PARTS]]
            file = stage/f'{slot}.json'
            rows.to_json(file,orient='values',double_precision=15)
            hashes[str(slot)] = digest(file)
        save(stage/'manifest.json',dict(**info,slots=hashes))
        stage.rename(folder)
    print(f'V7 {day}: {len(frame)} scores, {len(hashes)} slots')


if __name__=='__main__':
    daily = Path(__file__).with_name('flood_daily_v63.py')
    if sys.argv[1:]:
        sys.exit(subprocess.call([sys.executable,daily,*sys.argv[1:]]))
    ROOT.mkdir(exist_ok=True)
    with (ROOT/'.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        today = pd.Timestamp.now(tz=TZ).date()
        result = subprocess.call([sys.executable,daily])
        errors = []
        for day in (today+DAY,today):
            source = survey.ROOT/'forecasts'/str(day)
            if source.exists():
                try:
                    publish(source)
                except (OSError,ValueError,KeyError,AssertionError) as exc:
                    errors.append(f'V7 {day}: {exc}')
        if errors:
            raise SystemExit('\n'.join(errors))
        sys.exit(result)
