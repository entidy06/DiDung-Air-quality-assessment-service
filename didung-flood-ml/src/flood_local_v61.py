"""Run the full offline V6.1 trend model for one ICT day, without touching the watcher."""
import argparse
from datetime import date
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

import numpy as np
import pandas as pd
import requests

import flood_weather_v60 as met
from flood_features_v55 import CACHE, TZ, digest

LOCAL = CACHE/'v61-local'


def weather(day):
    archive = CACHE/'v61/archive.json'
    if digest(archive)!='105c61c6e374f4fd25c755761987a133b9561776737af9793a718e9720c2877c':
        raise ValueError('V6.1 archive changed')
    ref = json.loads(archive.read_bytes())
    if digest(met.GRID)!=ref['grid'] or digest(Path(met.__file__))!='e6b3b95dc25d25a1a712227d577e00d9fe2aa333670a43bdb41b458b0feaeb80':
        raise ValueError('IFS grid or parser changed')
    centers = json.loads(met.GRID.read_bytes())['centres']
    days = pd.date_range(end=day,periods=91)
    history = days[days<'2026-12-01']
    hashes,parts = {},[]
    with requests.Session() as client:
        if len(history):
            met.SOURCE = CACHE/'v61-sources'
            for run in history-pd.Timedelta(days=1):
                name = f'{run:%Y%m%d}T0600Z.json'
                if digest(met.SOURCE/name)!=ref['sha256'][name]:
                    raise ValueError(f'Historical IFS changed: {name}')
            parts.append(met.archive(client,history,centers,hashes))
        met.SOURCE = LOCAL/'ifs'
        met.SOURCE.mkdir(parents=True,exist_ok=True)
        parts.append(met.archive(client,days[len(history):],centers,hashes))
    h = pd.concat(parts,ignore_index=True)
    h['runoff'] = h.runoff.astype(float)
    h.loc[h.runoff.lt(0),'runoff'] = np.nan
    panel = met.panel(h)
    w = panel.loc[panel.local_date.eq(day)].copy()
    if len(hashes)!=91 or len(w)!=len(centers)*8 or w.rain_reference_days.ne(90).any():
        raise ValueError('Incomplete 90-day history')
    # Midnight is the nominal V6.1 cutoff. Only a completed local run can precede a future slot.
    return w,hashes


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    today = pd.Timestamp.now(tz=TZ).date()
    parser.add_argument('--day',type=date.fromisoformat,default=today,help='YYYY-MM-DD (ICT)')
    args = parser.parse_args()
    if not date(2026,12,1)<=args.day<=today:
        parser.error('Choose 2026-12-01 through today (ICT)')
    w,hashes = weather(args.day)
    with TemporaryDirectory(dir=LOCAL) as tmp:
        stage = Path(tmp)
        w.to_parquet(stage/'weather.parquet',index=False)
        (stage/'runs.json').write_text(json.dumps(hashes,indent=2)+'\n')
        subprocess.run([CACHE/'v58-runtime/bin/python',Path(__file__).with_name('flood_predict_v61.py'),stage],
                       check=True,env={**os.environ,'OPENBLAS_NUM_THREADS':'1'})
        generated = pd.Timestamp(json.loads((stage/'manifest.json').read_bytes())['generated_at'])
        target = LOCAL/str(args.day)/f'{generated:%Y%m%dT%H%M%S%f}-ICT'
        target.parent.mkdir(exist_ok=True)
        stage.rename(target)
        print(target)


if __name__=='__main__':
    main()
