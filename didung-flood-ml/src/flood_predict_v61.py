"""V6.1 CPU inference with frozen spatial DAE vectors, PCA encoders and three nnPU heads."""
import json
from math import comb
from pathlib import Path
import sys

import numpy as np
import pandas as pd
import torch

from flood_validate_v61 import BASE, KEY, LABELS, OUT, SEEDS, WEATHER, scorer, sha, trend, v60


def load():
    v60.verify({OUT/'manifest.json':'e3d75c2b28cc8b1dcf1f1400abc7e760678cc7c5ae98ecb70dc7b1dfd782a89d',
                BASE/'v55/road.parquet':'5a6947d4985f72d0a39b597b18e717f9d81d7892d98c8f7fde8b6711cf426a9d',
                BASE/'v58/spatial.parquet':'a4874393385dc70597c74603d2ec2d542d3f359a5495f33f237133e1296a6dea',
                BASE/'v58/hydro-11.npz':'ddec79888f174332d9a7097f3ccfa9a6ca3075683026479bceb3cc04e0e7f5f3',
                BASE/'v58/weather-11.npz':'e566aab44be35526e66fda0f87eb661b492f2ae242b0cf24b99e8a931e88f675'})
    info = json.loads((OUT/'manifest.json').read_bytes())
    v60.verify({OUT/f:info['sha256'][f] for f in ['weights.npz','rain.npz','archive.json','cases.csv','explain.csv']})
    v60.verify({Path(__file__).with_name('flood_validate_v61.py'):info['code'],
                LABELS:info['inputs']['docs/reports/flood-watch-v5/evidence-v61.csv'],
                OUT/'weather.parquet':json.loads((OUT/'archive.json').read_bytes())['artifacts']['weather.parquet']})
    roads = pd.read_parquet(BASE/'v55/road.parquet',columns=['segment','road','zone']).set_index('segment')
    spatial = pd.read_parquet(BASE/'v58/spatial.parquet').set_index('segment').loc[roads.index]
    sp = spatial[[f'dae{i}' for i in range(4)]].to_numpy()
    if len(roads)!=25681 or not spatial.index.equals(roads.index) or not roads.index.is_unique:
        raise ValueError('Unexpected segment keys')
    with np.load(OUT/'weights.npz') as weights:
        score,mean = scorer(weights,'trend')
    with np.load(OUT/'rain.npz') as enc:
        if enc['columns'].tolist()!=WEATHER:
            raise ValueError('Weather input order changed')
        rain = dict(enc)
    return roads,sp,score,mean,rain


def explain(score,mean,x,clock):
    # Same four coalitions as V6.0, batched over all segments instead of one case at a time.
    ref = np.broadcast_to(mean,x.shape)
    values = []
    for mask in range(16):
        z = ref.copy()
        if mask&1:
            z[:,:4] = x[:,:4]
        if mask&2:
            z[:,4:6] = x[:,4:6]
        if mask&4:
            z[:,6:] = x[:,6:]-clock
        if mask&8:
            z[:,6:] += clock
        values.append(score(z).astype(float))
    phi = {}
    for bit,name in zip([1,2,4,8],['spatial','rain','hydro','clock']):
        phi[name] = sum((values[m|bit]-values[m])/(4*comb(3,m.bit_count())) for m in range(16) if not m&bit)
    np.testing.assert_allclose(values[0]+sum(phi.values()),values[-1],rtol=0,atol=1e-9)
    return dict(logit=values[-1],reference=values[0],**phi)


def replay(roads,sp,score,mean,rain):
    cases = pd.read_csv(LABELS).query('status=="positive"').set_index('id')
    expected = pd.read_csv(OUT/'cases.csv').query('model=="trend" and scope=="segment"').set_index('id')
    parts = pd.read_csv(OUT/'explain.csv').query('model=="trend"').set_index('id')
    w = pd.read_parquet(OUT/'weather.parquet').set_index(KEY)
    for key,c in cases.iterrows():
        g = w.xs((pd.Timestamp(c.local_date).date(),int(c.slot_id)),level=['local_date','slot_id'],drop_level=False).reset_index()
        dyn,clock = v60.dynamic(g)
        idx = pd.Index(g.zone).get_indexer(roads.zone)
        if (idx<0).any():
            raise ValueError('Missing replay zone')
        x = np.column_stack([sp,trend(g,dyn,rain)[idx]])
        i = roads.index.get_loc(c.segment)
        actual = v60.rank(score(x),i)
        if any(actual[k]!=expected.at[key,k] for k in ['rank','tied']):
            raise ValueError(f'V6.1 replay mismatch: {key}')
        phi = explain(score,mean,x[i:i+1],clock[idx[i]])
        np.testing.assert_allclose([a.item() for a in phi.values()],parts.loc[key,list(phi)].to_numpy(float),rtol=0,atol=2e-6)
    return len(cases)


def predict(stage):
    torch.set_num_threads(1)
    roads,sp,score,mean,rain = load()
    checked = replay(roads,sp,score,mean,rain)
    w = pd.read_parquet(stage/'weather.parquet')
    day = w.local_date.unique().item()
    w = w[w.zone.isin(roads.zone)].sort_values(KEY).reset_index(drop=True)
    expected = pd.MultiIndex.from_product([sorted(roads.zone.unique()),[day],range(8)])
    midnight = pd.Timestamp(day,tz='Asia/Ho_Chi_Minh').tz_convert('UTC')
    if (len(w)!=112 or not w.set_index(KEY).index.equals(expected) or w.rain_reference_days.ne(90).any()
            or not np.isfinite(w[WEATHER].to_numpy(float,na_value=np.nan)).all()
            or not w.run_init_utc.eq(midnight-pd.Timedelta(hours=11)).all()
            or not w.slot_start_utc.eq(midnight+pd.to_timedelta(w.slot_id*3,unit='h')).all()):
        raise ValueError('Incomplete or mistimed IFS input')
    dyn,clock = v60.dynamic(w)
    features = trend(w,dyn,rain)
    zones = np.unique(roads.zone,return_inverse=True)[1]*8
    rows = []
    for slot in range(8):
        idx = zones+slot
        x = np.column_stack([sp,features[idx]])
        parts = explain(score,mean,x,clock[idx])
        if not np.isfinite(parts['logit']).all():
            raise ValueError('Non-finite prediction')
        start = midnight.tz_convert('Asia/Ho_Chi_Minh')+pd.Timedelta(hours=3*slot)
        frame = roads.reset_index().assign(slot_id=slot,start_ict=start,end_ict=start+pd.Timedelta(hours=3),
            ifs_mm=w.forecast_rain_sum_mm.to_numpy()[idx],**parts,probability=None,cause=None)
        frame['rank'] = frame.logit.rank(method='min',ascending=False).astype(int)
        rows.append(frame.sort_values(['rank','segment']))
    result = pd.concat(rows,ignore_index=True)
    now = pd.Timestamp.now(tz='Asia/Ho_Chi_Minh')
    result['timing'] = np.where(result.start_ict>now,'before_slot','replay')
    result.to_parquet(stage/'ranking.parquet',index=False)
    result.groupby('slot_id').head(10).to_csv(stage/'top10.csv',index=False)
    report = dict(model='V6.1 trend',model_sha256=sha(OUT/'manifest.json'),seeds=SEEDS,generated_at=now.isoformat(),
                  run_init_utc=w.run_init_utc.iloc[0].isoformat(),day=str(day),rows=len(result),replayed_cases=checked,
                  missing=w[['forecast_runoff_sum_mm','soil_mean']].isna().sum().to_dict(),
                  before_slot=int(result.loc[result.timing.eq('before_slot'),'slot_id'].nunique()),
                  calibration='blocked_missing_representative_labels',probability=None,cause=None,
                  sha256={f:sha(stage/f) for f in ['weather.parquet','runs.json','ranking.parquet','top10.csv']})
    (stage/'manifest.json').write_text(json.dumps(report,indent=2)+'\n')
    print(f'{day}: {len(result)} scores, {checked} reference cases verified, {report["before_slot"]} future slots')


if __name__=='__main__':
    predict(Path(sys.argv[1]))
