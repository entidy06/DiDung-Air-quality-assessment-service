"""Freeze Trend via V6.2 and archive an independent station-only tide embedding."""
import argparse
from collections import defaultdict
from datetime import timedelta
import fcntl
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

import numpy as np
import pandas as pd
import requests

import flood_survey_v62 as survey
from flood_features_v55 import CACHE, TIDES, TZ, digest, save
from hcm_old_tide import ARCHIVE, STATIONS, parse_bulletin_extrema

ROOT = CACHE/'v63'
ENC = ROOT/'encoder'
DAY = timedelta(days=1)
COLS = ['peak_m','peak_offset_h','trough_m','trough_offset_h','max_peak_m','min_trough_m','peaks','troughs']
LOCK = {TIDES:'2699062d90abfb67586e3cc0951b83be4049a116017c2a229e8998c5e52f24fc',
        Path(survey.__file__):'be99c6263937ceeb517168a4a81b4e82ce856e34f16ec343e33a1a8636cad95a',
        Path(__file__).with_name('hcm_old_tide.py'):'44f6b5b9846d62f42c4ef6bb16b896a2b7a796a03f70a88c5292eb6e931c308d'}


def bulletin(day):
    issue = day-DAY
    return f'{ARCHIVE}/{issue:%Y/%m-%Y}/HCMC_TVHN_{issue:%Y%m%d}.pdf'


def features(days,events):
    groups = defaultdict(dict)
    for station,day,kind,at,level,issued,url in events:
        if (station not in STATIONS or kind not in ('peak','trough') or at.date()!=day
                or issued.date()!=day-DAY or url!=bulletin(day) or not np.isfinite(level)):
            raise ValueError(f'Invalid tide source or time: {station} {day}')
        group = groups[station,day]
        if (kind,at) in group:
            raise ValueError('Duplicate station extremum')
        group[kind,at] = level
    rows = []
    for day in days:
        for station in STATIONS:
            group = groups[station,day]
            peaks = sorted((at,v) for (k,at),v in group.items() if k=='peak')
            troughs = sorted((at,v) for (k,at),v in group.items() if k=='trough')
            if max(len(peaks),len(troughs))>2:
                raise ValueError('Unexpected daily extrema')
            for slot in range(8):
                start = pd.Timestamp(day,tz=TZ)+timedelta(hours=3*slot)
                middle = start+timedelta(minutes=90)
                values = []
                for pairs in (peaks,troughs):
                    if pairs:
                        at,level = min(pairs,key=lambda p:abs(p[0]-middle))
                        values.extend([level,(at-middle).total_seconds()/3600])
                    else:
                        values.extend([np.nan,np.nan])
                values.extend([max((v for _,v in peaks),default=np.nan),min((v for _,v in troughs),default=np.nan),
                               len(peaks),len(troughs)])
                rows.append([station,day,slot,start,*values])
    return pd.DataFrame(rows,columns=['station_id','local_date','slot_id','start_ict',*COLS])


def project(frame,encoder):
    x = frame[COLS].to_numpy(float)
    valid = np.isfinite(x).all(axis=1)
    with np.load(encoder) as model:
        if model['columns'].tolist()!=COLS:
            raise ValueError('Unexpected tide input order')
        z = ((x[valid]-model['mean'])/model['std']) @ model['basis'].T
    if not np.isfinite(z).all():
        raise ValueError('Non-finite station embedding')
    frame['available'] = valid
    frame.loc[valid,['tide0','tide1']] = z
    return int(valid.sum())


def prepare(stage):
    for path,sha in {**survey.LOCK,**LOCK}.items():
        if digest(path)!=sha:
            raise ValueError(f'Input changed: {path}')
    training = pd.read_parquet(TIDES)
    events = [(r.station_id,r.local_date,e['extreme'],e['at_local'],e['level_m'],e['issued_at_local'],e['source_ref'])
              for r in training.itertuples() if r.extrema_count for e in r.tide_extrema
              if e['issued_at_local'].date()==r.local_date-DAY]
    train = features(pd.date_range('2025-09-01','2025-11-30').date,events)
    x = train[COLS].dropna().to_numpy(float)
    if len(events)!=669 or x.shape!=(1392,8):
        raise ValueError('Unexpected day-ahead training coverage')
    mean,std = x.mean(axis=0),x.std(axis=0)
    _,s,basis = np.linalg.svd((x-mean)/std,full_matrices=False)
    basis = basis[:2]
    for axis in basis:
        if axis[np.abs(axis).argmax()]<0:
            axis *= -1
    np.testing.assert_allclose(basis @ basis.T,np.eye(2),atol=1e-12)
    model = stage/'tide.npz'
    np.savez(model,columns=COLS,mean=mean,std=std,basis=basis)
    survey.tides(stage)
    slots = pd.read_csv(stage/'station-slots.csv')
    events = [(r.station_id,pd.Timestamp(r.target).date(),k,pd.Timestamp(getattr(r,k+'_ict')),
               getattr(r,k+'_m'),pd.Timestamp(r.issued_ict),r.url) for r in slots.itertuples()
              for k in ('peak','trough') if pd.notna(getattr(r,k+'_m'))]
    later = features(pd.to_datetime(slots.target.unique()).date,events)
    counts = [project(frame,model) for frame in (train,later)]
    if counts!=[1392,2384] or len(later)!=2464 or len(events)!=1155:
        raise ValueError('Unexpected projection coverage')
    pd.concat([train,later],ignore_index=True).to_parquet(stage/'stations.parquet',index=False)
    roads = pd.read_parquet(CACHE/'v55/road.parquet',columns=['road','verified_station'])
    sample = pd.read_csv(survey.SAMPLE)
    names = ['cây trâm','xô viết nghệ tĩnh','ung văn khiêm','trần ngọc diện','phạm văn đồng','đỗ xuân hợp']
    camera = pd.DataFrame({'road':names})
    for key,data in [('network_segments',roads),('scheduled_visits',sample)]:
        camera[key] = camera.road.map(data.road.value_counts()).fillna(0).astype(int)
    camera.to_csv(stage/'camera-name-audit.csv',index=False)
    report = dict(fit='2025-09-01/2025-11-30',fit_slots=counts[0],projection_slots=counts[1],
                  explained_variance_ratio=(s[:2]**2/(s**2).sum()).tolist(),
                  verified_roads=int(roads.verified_station.notna().sum()),scope='station_only',
                  code=digest(Path(__file__)),inputs={p.name:h for p,h in {**LOCK,**survey.LOCK}.items()},
                  sha256={p.name:digest(p) for p in sorted(stage.iterdir())})
    save(stage/'manifest.json',report)
    print(json.dumps(report))


def station(day):
    folder = ROOT/str(day)
    if folder.exists():
        info = json.loads((folder/'manifest.json').read_bytes())
        for name in ['bulletin.pdf','stations.parquet','extrema.csv']:
            if digest(folder/name)!=info['sha256'][name]:
                raise ValueError(f'Changed archive: {folder/name}')
        return
    model = ENC/'tide.npz'
    info = json.loads((ENC/'manifest.json').read_bytes())
    if digest(model)!=info['sha256']['tide.npz']:
        raise ValueError('Changed tide PCA')
    url = bulletin(day)
    with TemporaryDirectory(dir=ROOT) as tmp:
        stage = Path(tmp)
        pdf = stage/'bulletin.pdf'
        cached = CACHE/'v60-sources'/url.split('/')[-1]
        if cached in survey.LOCK and digest(cached)==survey.LOCK[cached]:
            pdf.write_bytes(cached.read_bytes())
        else:
            response = requests.get(url,timeout=30)
            response.raise_for_status()
            if not response.content.startswith(b'%PDF-'):
                raise ValueError('Unexpected tide response')
            pdf.write_bytes(response.content)
        received = pd.Timestamp.now(tz=TZ)
        raw = parse_bulletin_extrema(pdf,(day-DAY).isoformat(),url)
        pairs = raw[raw.nominal_date.eq(pd.Timestamp(day))]
        if len(pairs)!=8 or not pairs.issued_at_local.le(received).all():
            raise ValueError('Invalid tide issue')
        pairs.to_csv(stage/'extrema.csv',index=False)
        frame = features([day],[(r.station_id,day,r.extreme,r.at_local,r.level_m,r.issued_at_local,url)
                                for r in pairs.dropna(subset=['level_m','at_local']).itertuples()])
        valid = project(frame,model)
        frame.to_parquet(stage/'stations.parquet',index=False)
        ready = pd.Timestamp.now(tz=TZ)
        eligible = int((frame.available & frame.start_ict.gt(ready)).sum())
        save(stage/'manifest.json',dict(day=str(day),url=url,issued_ict=pairs.issued_at_local.iloc[0].isoformat(),
             read_ict=received.isoformat(),ready_ict=ready.isoformat(),before_midnight=ready<pd.Timestamp(day,tz=TZ),
             scope='station_only',available=valid,before_slot=eligible,encoder=digest(model),code=digest(Path(__file__)),
             sha256={p.name:digest(p) for p in sorted(stage.iterdir())}))
        stage.rename(folder)
        print(f'{day}: {valid} station vectors, {eligible} before slot')


def daily():
    now = pd.Timestamp.now(tz=TZ)
    days = [now.date()+DAY] if now.hour>=19 else []
    if now.hour<21:
        days.append(now.date())
    errors = []
    for day in days:
        result = subprocess.run([sys.executable,survey.__file__,'--forecast',str(day)])
        if result.returncode:
            errors.append(f'{day}: Trend failed ({result.returncode})')
        try:
            station(day)
        except (OSError,ValueError,subprocess.CalledProcessError) as exc:
            errors.append(f'{day}: tide unavailable: {exc}')
    if errors:
        raise SystemExit('\n'.join(errors))


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--prepare',action='store_true',help='Fit station PCA from archived bulletins once')
    ROOT.mkdir(exist_ok=True)
    with (ROOT/'.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        if parser.parse_args().prepare:
            with TemporaryDirectory(dir=ROOT) as tmp:
                stage = Path(tmp)
                prepare(stage)
                if ENC.exists():
                    if digest(stage/'manifest.json')!=digest(ENC/'manifest.json'):
                        raise ValueError('Rebuild differs; preserving original encoder')
                else:
                    stage.rename(ENC)
        else:
            daily()
