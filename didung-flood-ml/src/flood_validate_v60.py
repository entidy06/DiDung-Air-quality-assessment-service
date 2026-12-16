"""Frozen out-of-period ranking, group contributions and prospective sampling frame."""
import json
from itertools import permutations
from pathlib import Path

import numpy as np
import pandas as pd
import torch
from torch.nn.functional import linear

from flood_nnpu_v59 import BASE, DOC, EMB, HYDRO, KEY, SEEDS, WEATHER, blocks, inputs, rank, sha

OUT = BASE / 'v60'
SRC = BASE / 'v60-sources'
OLD = BASE / 'v59'
LABELS = DOC / 'evidence-v60.csv'
SOURCES = DOC / 'sources-v60.csv'
SPEC = DOC.parents[1] / 'specs/2026-12-15-flood-v60.md'
LOCAL = BASE / 'v55/local-8b53ab8364393782.parquet'
LOCK = {OLD/'manifest.json':'c9fa8c0fc411ea2b0699970762f3ca1992bc3597ea5b7842af4fc0bc52be610a',
        OUT/'archive.json':'f7d99039ac482b8d5f76918045d99172603ec27faae753a3441f6cfa3ca171e0',
        BASE/'segments.parquet':'544aa0d64ec6fac31ab789e05729ea88f426d4b635386499d08d3be77ddb7807',
        BASE/'v57/manifest.json':'74b23a66f1aa36d47cce2e21ba9f2ff5bfee00fc0dbb3c0ffc7e9b94802c575e',
        LABELS:'7ef4191131e38d76544765a73d93600b6d257fc69e4e8a4bf82265c1ad340fd5',
        SOURCES:'4f23dee300ae55ef6935303fb36ac9f04549c756e9647cc46d13074b65e27568',
        SPEC:'efa4057757be5de93ff0611d04c5ea50e97ffad4f1d52914173724218f472dc5'}
TAGS = {name:name+'_4_drop0_pi0.001_all' for name in ['E4-8D','static']}


def verify(files):
    for path,expected in files.items():
        if sha(path)!=expected:
            raise ValueError(f'Input changed: {path}')


def evidence(roads,past):
    sources = pd.read_csv(SOURCES).set_index('file')
    verify({SRC/f:h for f,h in sources.sha256.items()})
    cases = pd.read_csv(LABELS)
    cases['local_date'] = pd.to_datetime(cases.local_date).dt.date
    cases['zone'] = cases.segment.map(roads.zone)
    cases['unseen'] = ~cases.road.isin(past.loc[past.month<11,'road'])
    if (cases.duplicated(['segment',*KEY[1:]]).any() or not cases.id.is_unique
            or not cases.road.eq(cases.segment.map(roads.road)).all() or cases.local_date.min()<=past.local_date.max()
            or cases.article_sha256.isin(past.article_sha256).any() or cases.article.isin(past.article).any()
            or cases.groupby('article_sha256').event.nunique().max()!=1):
        raise ValueError('Invalid evidence split')
    for c in cases.itertuples():
        if (sources.at[c.file,'url']!=c.article or sources.at[c.file,'sha256']!=c.article_sha256
                or sources.at[c.photo,'sha256']!=c.photo_sha256):
            raise ValueError('Mismatched evidence source')
        if c.time_basis!='bounded' and int(c.time_ict.lstrip('>').split(':')[0])//3!=c.slot_id:
            raise ValueError('Time outside slot')
    return cases


def dynamic(w):
    w = w.copy()
    w['rain_on_wet_ground'] = w.forecast_rain_sum_mm*w.soil_mean
    phase = w.slot_id.astype(float)*np.pi/4
    w['hour_sin'],w['hour_cos'] = np.sin(phase),np.cos(phase)
    vectors = []
    for name,cols in [('weather',WEATHER),('hydro',HYDRO)]:
        with np.load(EMB/f'{name}-11.npz') as enc:
            if enc['columns'].tolist()!=cols:
                raise ValueError('Unexpected encoder order')
            x = w[cols].to_numpy(float,na_value=np.nan)
            z = np.column_stack([np.where(np.isnan(x),0,(x-enc['mean'])/enc['std']),np.isnan(x)])-enc['center']
            basis = enc['basis'][:2].T
            vectors.append(z @ basis)
            if name=='hydro':
                # Linear PCA lets us isolate hour_sin/cos without refitting the encoder.
                clock = z[:,3:5] @ basis[3:5]
    return np.column_stack(vectors),clock


def scorer(weights,name):
    key = '11_'+TAGS[name]+'_'
    mean,scale = weights[key+'mean'],weights[key+'scale']
    nets = [[torch.from_numpy(weights[f'{key}{seed}_{k}']) for k in ('0.weight','0.bias','3.weight','3.bias')]
            for seed in SEEDS]
    def score(x):
        z = torch.from_numpy(((x-mean)/scale).astype('float32'))
        return np.mean([linear(torch.tanh(linear(z,a,b)),c,d).numpy().ravel() for a,b,c,d in nets],axis=0)
    return score,mean


def explain(score,mean,x,clock):
    # Four additive input blocks, reference = V5.9 background mean, clock at PCA centre.
    parts = np.zeros((4,8))
    parts[0,:4] = x[:4]-mean[:4]
    parts[1,4:6] = x[4:6]-mean[4:6]
    parts[2,6:] = x[6:]-mean[6:]-clock
    parts[3,6:] = clock
    masks = (np.arange(16)[:,None] >> np.arange(4)) & 1
    values = score(mean+masks@parts).astype(float)
    phi = np.zeros(4)
    for order in permutations(range(4)):
        mask = 0
        for i in order:
            nxt = mask | (1<<i)
            phi[i] += (values[nxt]-values[mask])/24
            mask = nxt
    np.testing.assert_allclose(values[0]+phi.sum(),values[-1],rtol=0,atol=1e-10)
    return dict(reference=values[0],logit=values[-1],spatial=phi[0],rain=phi[1],hydro=phi[2],clock=phi[3])


def evaluate(roads,sp,w,cases,score,mean,static):
    w = w.sort_values(KEY).reset_index(drop=True)
    dyn,clock = dynamic(w)
    rain = w.forecast_rain_sum_mm.to_numpy()
    zones = np.unique(roads.zone,return_inverse=True)[1]
    dates = sorted(w.local_date.unique())
    slots = np.arange(len(dates)*8)
    if not w.set_index(KEY).index.equals(pd.MultiIndex.from_product([sorted(roads.zone.unique()),dates,range(8)])):
        raise ValueError('Incomplete month')
    mlp = json.loads((DOC/'v53/models.json').read_bytes())['models']['original_drop0']
    terrain = roads[['relative_depression_m','distance_to_named_waterway_m']].to_numpy()
    def predictions(i,j):
        x = (np.column_stack([rain[j],terrain[i]])-mlp['mean'])/mlp['scale']
        legacy = np.mean([np.tanh(x@a[:3]+a[3])@a[4] for a in np.asarray(mlp['weights'])],axis=0)
        return {'E4-8D':score(np.column_stack([sp[i],dyn[j]])),'static':static[i],'IFS':rain[j],'V5.3':legacy}
    rows,contributions = [],[]
    for c in cases.itertuples():
        i = roads.index.get_loc(c.segment)
        t = dates.index(c.local_date)*8+c.slot_id
        base = zones[i]*len(slots)
        j = base+t
        spatial = predictions(np.arange(len(roads)),zones*len(slots)+t)
        temporal = predictions(np.full_like(slots,i),base+slots)
        phi = explain(score,mean,np.r_[sp[i],dyn[j]],clock[j])
        np.testing.assert_allclose(phi['logit'],spatial['E4-8D'][i],rtol=0,atol=2e-6)
        contributions.append(dict(id=c.id,ifs_mm=rain[j],**phi))
        for model,values in spatial.items():
            for scope,v,pos in [('segment',values,i),('month',temporal[model],t),
                                ('same_hour',temporal[model][c.slot_id::8],t//8)]:
                rows.append(dict(id=c.id,model=model,scope=scope,n=len(v),**rank(v,pos)))
    return pd.DataFrame(rows),pd.DataFrame(contributions)


def sampling(roads):
    rng = np.random.default_rng(600)
    rows = []
    for week in range(4):
        for zone,g in roads.groupby('zone'):
            for slot in range(8):
                day = pd.Timestamp('2027-01-04')+pd.Timedelta(days=7*week+int(rng.integers(7)))
                segment = rng.choice(g.index.to_numpy())
                rows.append(dict(zone=zone,local_date=day.date(),slot_id=slot,segment=segment,road=g.at[segment,'road'],
                                 inclusion_probability=1/(7*len(g)),target=None))
    plan = pd.DataFrame(rows)
    np.testing.assert_allclose((1/plan.inclusion_probability).sum(),28*8*len(roads))
    return plan


def build():
    torch.set_num_threads(1)
    verify(LOCK)
    old = json.loads((OLD/'manifest.json').read_bytes())
    verify({OLD/f:h for f,h in old['sha256'].items()})
    verify({Path(__file__).with_name('flood_nnpu_v59.py'):old['code'],
            LOCAL:json.loads((EMB/'manifest.json').read_bytes())['local_replay']['source']})
    r,w,p = inputs()
    cases = evidence(r,p)
    sp,prev = blocks(r,w,11)[0]['E4-8D']
    np.testing.assert_allclose(dynamic(w)[0],prev,rtol=0,atol=1e-10)
    with np.load(OLD/'weights.npz') as weights:
        score,mean = scorer(weights,'E4-8D')
        static = scorer(weights,'static')[0](sp)
    nov = p[p.month==11].rename(columns={'evidence_id':'id'})
    replay,_ = evaluate(r,sp,w[pd.to_datetime(w.local_date).dt.month.eq(11)],nov,score,mean,static)
    ref = pd.concat([pd.read_csv(OLD/'cases.csv').assign(scope='segment'),pd.read_csv(OLD/'temporal.csv')])
    ref = ref[ref.month.eq(11) & ref.model.isin([*TAGS.values(),'IFS','V5.3'])].rename(columns={'evidence':'id'})
    ref['model'] = ref.model.replace({v:k for k,v in TAGS.items()})
    cols = ['id','model','scope']
    if len(ref)!=190 or not replay.set_index(cols).loc[ref.set_index(cols).index,['rank','tied']].equals(
            ref.set_index(cols)[['rank','tied']]):
        raise ValueError('Replay differs from V5.9')
    print('V5.9 replay:',len(ref),flush=True)
    local = pd.read_parquet(LOCAL).sort_values(KEY)
    if not (local.status.eq('on_time') & pd.to_datetime(local.received_at).le(local.decision_at_utc)).all():
        raise ValueError('Local input past cutoff')
    local[['soil_mean','forecast_runoff_sum_mm']] = np.nan
    shadow = []
    for slot,group in local.groupby('slot_id'):
        z = dynamic(group.set_index('zone').loc[r.zone])[0]
        logit = score(np.column_stack([sp,z]))
        if not np.isfinite(logit).all():
            raise ValueError('Non-finite shadow score')
        shadow.append(pd.DataFrame(dict(segment=r.index,snapshot_id=group.snapshot_id.unique().item(),
                                        slot_id=slot,logit=logit,rank=pd.Series(logit).rank(method='min',ascending=False))))
    archive = json.loads((OUT/'archive.json').read_bytes())
    verify({SRC/f:h for f,h in archive['sha256'].items()})
    verify({OUT/'weather.parquet':archive['weather'],Path(__file__).with_name('flood_weather_v60.py'):archive['code']})
    panel = pd.read_parquet(OUT/'weather.parquet')
    expected = pd.date_range('2025-12-01','2025-12-31').union(pd.date_range('2026-06-01','2026-06-30'))
    cutoff = pd.to_datetime(panel.local_date).dt.tz_localize('Asia/Ho_Chi_Minh').dt.tz_convert('UTC')
    if (len(panel)!=14*61*8 or sorted(panel.local_date.unique())!=list(expected.date)
            or not (panel.decision_at_utc.eq(cutoff) & panel.run_init_utc.eq(cutoff-pd.Timedelta(hours=11))
                    & panel.assumed_available_at_utc.eq(panel.run_init_utc+pd.Timedelta(hours=6))
                    & panel.slot_start_utc.eq(cutoff+pd.to_timedelta(panel.slot_id*3,unit='h'))).all()):
        raise ValueError('Bad historical cutoff')
    results,phis = [],[]
    cases['month'] = pd.to_datetime(cases.local_date).dt.strftime('%Y-%m')
    for month,g in cases.groupby('month'):
        subset = panel[pd.to_datetime(panel.local_date).dt.strftime('%Y-%m').eq(month)]
        ranks,phi = evaluate(r,sp,subset,g,score,mean,static)
        results.append(ranks)
        phis.append(phi)
    detail = pd.concat(results).merge(cases[['id','month','event','unseen','time_basis','article']],on='id',validate='m:1')
    main = detail[detail.time_basis.ne('bounded')]
    if len(detail)!=len(cases)*12 or not detail.query('model=="static" and scope!="segment"').ahead.eq(.5).all():
        raise ValueError('Incomplete ranking or varying static score')
    summary = []
    groups = [('primary',main),('unseen',main[main.unseen]),('bounded',detail[detail.time_basis.eq('bounded')]),
              ('timestamp',main[main.time_basis.isin(['camera','exif'])]),
              ('without_boundary',main[main.id.ne('P05')]),*main.groupby('month'),*main.groupby('time_basis'),
              *main.groupby(main.article.str.split('/').str[2])]
    for label,frame in groups:
        for (scope,model),g in frame.groupby(['scope','model']):
            summary.append(dict(group=label,scope=scope,model=model,n=len(g),events=g.event.nunique(),
                                event_ahead=g.groupby('event').ahead.mean().mean(),mean_ahead=g.ahead.mean(),
                                **g[['top1','top5','top10','rr']].mean().to_dict()))
    weak = BASE/'v57/weak.parquet'
    verify({weak:json.loads((BASE/'v57/manifest.json').read_bytes())['sha256'][weak.name]})
    dry = pd.read_parquet(weak).query('label_type=="weak_dry"')
    if (dry.temporal_coverage.eq(1)&dry.spatial_coverage.eq(1)).any() or json.loads((BASE/'v588/manifest.json').read_bytes())['negative']:
        raise ValueError('Review new dry evidence before calibration')
    pd.concat(shadow).to_parquet(OUT/'shadow.parquet',index=False)
    tables = {'cases':detail.drop(columns='article'),'summary':pd.DataFrame(summary),'explain':pd.concat(phis),'sample':sampling(r)}
    for name,frame in tables.items():
        frame.to_csv(OUT/f'{name}.csv',index=False)
    report = dict(scope='out_of_period_ranking_only',model='11_'+TAGS['E4-8D'],seeds=SEEDS,refit=False,
                  primary=int(main.id.nunique()),events=int(main.event.nunique()),bounded=int(len(cases)-main.id.nunique()),
                  replay=len(ref),shadow_rows=sum(map(len,shadow)),weak_dry=len(dry),negative=0,verified_stations=0,
                  calibration='blocked_missing_representative_labels',probability=None,cause=None,class_prior=None,
                  archive_runs=len(archive['sha256']),zone_slots=len(panel),segment_slots=len(r)*61*8,
                  missing=panel[WEATHER+['forecast_runoff_sum_mm','soil_mean']].isna().sum().to_dict(),
                  inputs={str(f.relative_to(BASE.parents[2])):h for f,h in LOCK.items()},code=sha(Path(__file__)),
                  sha256={f:sha(OUT/f) for f in ['archive.json','weather.parquet','shadow.parquet',*(k+'.csv' for k in tables)]})
    (OUT/'manifest.json').write_text(json.dumps(report,indent=2)+'\n')
    print(tables['summary'].query('group=="primary"').to_string(index=False))


if __name__=='__main__':
    build()
