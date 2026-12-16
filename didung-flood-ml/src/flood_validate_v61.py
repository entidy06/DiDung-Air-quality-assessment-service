"""Offline V6.1: refit nnPU on 2025 only; evaluate frozen choices on later reports."""
import json
from pathlib import Path

import numpy as np
import pandas as pd
import torch

import flood_validate_v60 as v60
from flood_nnpu_v59 import BASE, DOC, KEY, REFERENCE, SEEDS, WEATHER, blocks, fit, inputs, rank, sha

OUT, SRC = BASE/'v61', BASE/'v61-sources'
LABELS, SOURCES = DOC/'evidence-v61.csv', DOC/'sources-v61.csv'
LOCK = {LABELS:'1e430db055dcde652cf64cd9b06570729e17395ae78e379400f0dba06ba92039',
        SOURCES:'63dafc79e8269c4d5b1d9abd95dc4294c5ccb4e68be1270bba2e7f0346715eea',
        DOC.parents[1]/'specs/2026-12-15-flood-v61.md':'50c7b9a299d3f0719ee1c0e2f477ee7de02e10968ee1cfd622bfa32527a273e2',
        v60.OUT/'manifest.json':'71eea0535b4023cdad6f62c77e96779edc4675a3ff5e063ee340ca065a711949',
        OUT/'archive.json':'105c61c6e374f4fd25c755761987a133b9561776737af9793a718e9720c2877c',
        BASE/'v586-sources/NEWS-1022-RC-DAT-TQN.jpg':'2768fd9e4769c1568cd738e7749db2d5f4efa208d541618dd6cc98d026e98152',
        BASE/'v52/CongDap.parquet':'99e61cb7b58c396f79377d95a8d4cf5598da3d56000e4cbcd194f9bfb4396f61',
        BASE/'v52/station-segments.parquet':'fb53cbe338b1a8d4f5ed63b67513f712734e82ebc9f52942f315bb31f3afdc7e'}


def verify_inputs():
    v60.verify({**v60.LOCK,**LOCK})
    for folder,script in [(v60.OLD,'flood_nnpu_v59.py'),(v60.OUT,'flood_validate_v60.py')]:
        info = json.loads((folder/'manifest.json').read_bytes())
        v60.verify({folder/f:h for f,h in info['sha256'].items()})
        v60.verify({Path(__file__).with_name(script):info['code']})
    archive = json.loads((OUT/'archive.json').read_bytes())
    v60.verify({Path(__file__).with_name('flood_weather_v61.py'):archive['code']})
    for folder,key in [(OUT,'artifacts'),(SRC,'sha256'),(v60.SRC,'history')]:
        v60.verify({folder/f:h for f,h in archive[key].items()})
    bulletins = pd.read_csv(OUT/'bulletins.csv').dropna(subset='sha256')
    v60.verify({SRC/x.file:x.sha256 for x in bulletins.itertuples()})
    panel = pd.read_parquet(OUT/'weather.parquet')
    days = pd.date_range('2026-07-01','2026-11-30')
    cutoff = pd.to_datetime(panel.local_date).dt.tz_localize('Asia/Ho_Chi_Minh').dt.tz_convert('UTC')
    if (len(archive['history'])!=90 or len(archive['sha256'])!=153 or len(panel)!=17136
            or sorted(panel.local_date.unique())!=list(days.date) or panel.duplicated(KEY).any()
            or panel[WEATHER].isna().any().any() or panel.rain_reference_days.ne(90).any()
            or not (panel.decision_at_utc.eq(cutoff) & panel.run_init_utc.eq(cutoff-pd.Timedelta(hours=11))
                    & panel.assumed_available_at_utc.eq(cutoff-pd.Timedelta(hours=5))
                    & panel.slot_start_utc.eq(cutoff+pd.to_timedelta(panel.slot_id*3,unit='h'))).all()):
        raise ValueError('Incomplete calendar, rain history or bad cutoff')
    return panel


def evidence(r,p,weak):
    sources = pd.read_csv(SOURCES).set_index('file')
    v60.verify({SRC/f:h for f,h in sources.sha256.items()})
    audit = pd.read_csv(LABELS,dtype={'slot_id':'Int64'})
    for a in audit.itertuples():
        if a.time_basis=='exif' and sources.at[a.photo,'datetime_original']!=a.local_date.replace('-',':')+' '+a.time_ict:
            raise ValueError(f'EXIF mismatch: {a.id}')
    cases = audit[audit.status.eq('positive')].copy()
    cases['slot_id'] = cases.slot_id.astype(int)
    cases['month'] = cases.local_date.str[:7]
    cases['local_date'] = pd.to_datetime(cases.local_date).dt.date
    cases['zone'] = cases.segment.map(r.zone)
    cases['unseen'] = ~cases.road.isin(p.road)
    cases['source'] = cases.file.map(sources.url).str.split('/').str[2]
    cases['article_sha256'] = cases.file.map(sources.sha256)
    cases['photo_sha256'] = cases.photo.map(sources.sha256)
    past_photos = set(weak.photo_sha256.dropna()) | {sha(BASE/'v586-sources/NEWS-1022-RC-DAT-TQN.jpg')}
    if (not audit.id.is_unique or cases.duplicated(['segment','local_date','slot_id']).any()
            or not cases.road.eq(cases.segment.map(r.road)).all() or cases.local_date.min()<=p.local_date.max()
            or cases.article_sha256.isin(p.article_sha256).any() or cases.file.map(sources.url).isin(p.article).any()
            or cases.photo_sha256.dropna().isin(past_photos).any()
            or cases.groupby('file').event.nunique().max()!=1 or cases.event.isna().any()
            or not cases.time_basis.isin(['exif','report']).all()):
        raise ValueError('Invalid split, location or evidence')
    for c in cases.itertuples():
        hour = int(c.time_ict.lstrip('<>').split(':')[0])
        if (hour-int(c.time_ict.startswith('<')))//3!=c.slot_id:
            raise ValueError(f'Time outside slot: {c.id}')
    dates = pd.to_datetime(cases.local_date)
    if not dates.diff().dt.days.fillna(2).gt(1).equals(cases.event.ne(cases.event.shift()).fillna(True)):
        raise ValueError('Nonconsecutive event grouping')
    return cases, audit.status.value_counts().to_dict()


def rain_features(w):
    x = w[WEATHER].to_numpy(float,na_value=np.nan)
    # Compare equal durations: target 3 h vs prior 6 h average, last 6 h vs preceding 6 h.
    return np.column_stack([x,np.log1p(x[:,[0,1,3,4,5,6]]),x[:,0]-x[:,3]/2,2*x[:,3]-x[:,4]])


def rain_pca(w):
    x = rain_features(w)
    mean,scale = np.nanmean(x,axis=0),np.nanstd(x,axis=0)
    scale[scale<1e-8] = 1
    z = np.column_stack([np.where(np.isnan(x),0,(x-mean)/scale),np.isnan(x)])
    center = z.mean(axis=0)
    basis = np.linalg.svd(z-center,full_matrices=False)[2][:2]
    return dict(mean=mean,scale=scale,center=center,basis=basis,columns=np.array(WEATHER))


def trend(w,dyn,enc):
    x = rain_features(w)
    z = np.column_stack([np.where(np.isnan(x),0,(x-enc['mean'])/enc['scale']),np.isnan(x)])
    return np.column_stack([(z-enc['center'])@enc['basis'].T,dyn[:,2:]])


def train(r,w,p,sp,dyn,enc):
    n = w.local_date.nunique()*8
    zones = np.unique(r.zone,return_inverse=True)[1]*n
    weights,history = {},[]
    for name,features in [('static',dyn[:,:0]),('E4-refit',dyn),('trend',trend(w,dyn,enc))]:
        def batch(i,t):
            return np.column_stack([sp[i],features[zones[i]+t]])

        def draw(rng,size):
            return batch(rng.integers(len(r),size=size),rng.integers(n,size=size))

        ref = draw(np.random.default_rng(101),32768)
        mean,scale = ref.mean(axis=0),ref.std(axis=0)
        scale[scale<1e-8] = 1
        def standard(x):
            return torch.from_numpy(((x-mean)/scale).astype('float32'))

        check = standard(draw(np.random.default_rng(103),8192))
        for suffix,group in [('',p),('-timed',p[p.time_basis.ne('bounded')])]:
            model = name+suffix
            weights[model+'_mean'],weights[model+'_scale'] = mean,scale
            xp = standard(batch(group.i.to_numpy(),group.t.to_numpy()))
            for seed in SEEDS:
                rng = np.random.default_rng(seed)
                net,stop,trace = fit(xp,lambda size:standard(draw(rng,size)),check,(4,),0,REFERENCE,seed)
                history.extend((model,seed,len(group),stop,*row) for row in trace)
                for key,value in net.state_dict().items():
                    weights[f'{model}_{seed}_{key}'] = value.numpy()
    np.savez(OUT/'weights.npz',**weights)
    return pd.DataFrame(history,columns=['model','seed','positives','stop','epoch','loss','correction','monitor'])


def scorer(weights,name):
    # Reuse the frozen three-seed inference routine, translating artifact keys only.
    tag = 'static' if name.startswith('static') else 'E4-8D'
    prefix = '11_'+v60.TAGS[tag]+'_'
    return v60.scorer({prefix+k[len(name)+1:]:weights[k] for k in weights if k.startswith(name+'_')},tag)


def evaluate(r,sp,w,cases,models,original,enc):
    w = w.sort_values(KEY).reset_index(drop=True)
    static = models['static'][0](sp)
    ref,phi = v60.evaluate(r,sp,w,cases,*original,static)
    dyn,clock = v60.dynamic(w)
    extended = trend(w,dyn,enc)
    dates = sorted(w.local_date.unique())
    n = len(dates)*8
    zones = np.unique(r.zone,return_inverse=True)[1]*n
    rows,parts = [],[]
    for name,(score,mean) in models.items():
        if name=='static':
            continue
        fixed = name.startswith('static')
        features = extended if name.startswith('trend') else dyn
        if fixed:
            spatial = score(sp)
        for c in cases.itertuples():
            i = r.index.get_loc(c.segment)
            t = dates.index(c.local_date)*8+c.slot_id
            if fixed:
                temporal = np.full(n,spatial[i])
            else:
                spatial = score(np.column_stack([sp,features[zones+t]]))
                x = np.column_stack([np.tile(sp[i],(n,1)),features[zones[i]:zones[i]+n]])
                temporal = score(x)
                part = v60.explain(score,mean,x[t],clock[zones[i]+t])
                np.testing.assert_allclose([spatial[i],temporal[t]],part['logit'],rtol=0,atol=2e-6)
                parts.append(dict(id=c.id,model=name,ifs_mm=w.forecast_rain_sum_mm.iat[zones[i]+t],**part))
            for scope,values,pos in [('segment',spatial,i),('month',temporal,t),
                                     ('same_hour',temporal[c.slot_id::8],t//8)]:
                rows.append(dict(id=c.id,model=name,scope=scope,n=len(values),**rank(values,pos)))
    return pd.concat([ref,pd.DataFrame(rows)]),pd.concat([phi.assign(model='E4-8D'),pd.DataFrame(parts)])


def summarize(detail):
    rows = []
    subsets = [('primary',detail),('unseen',detail[detail.unseen]),
               ('no_boundary',detail[~detail.id.isin(['P09','P16'])]),
               ('no_photo_match',detail[detail.id.ne('P15')]),
               ('no_mixed',detail[~detail.id.isin(['P04','P07','P14'])]),
               *detail.groupby('month'),*detail.groupby('source'),*detail.groupby('time_basis'),*detail.groupby('event')]
    subsets.extend(('without_'+e,detail[detail.event.ne(e)]) for e in detail.event.unique())
    for label,frame in subsets:
        for (scope,model),g in frame.groupby(['scope','model']):
            rows.append(dict(group=label,scope=scope,model=model,n=len(g),events=g.event.nunique(),
                             event_ahead=g.groupby('event').ahead.mean().mean(),mean_ahead=g.ahead.mean(),
                             **g[['top1','top5','top10','rr']].mean().to_dict()))
    return pd.DataFrame(rows)


def build():
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    panel = verify_inputs()
    r,w,p = inputs()
    sample = v60.sampling(r)
    if (sample.to_csv(index=False)!=(v60.OUT/'sample.csv').read_text() or len(sample)!=448
            or sample.target.notna().any() or sample.groupby(['zone','slot_id']).size().ne(4).any()):
        raise ValueError('Sampling frame changed')
    weak = BASE/'v57/weak.parquet'
    v60.verify({weak:json.loads((BASE/'v57/manifest.json').read_bytes())['sha256'][weak.name]})
    observations = pd.read_parquet(weak)
    cases,review = evidence(r,p,observations)
    dry = observations.query('label_type=="weak_dry"')
    if (dry.temporal_coverage.eq(1)&dry.spatial_coverage.eq(1)).any() or json.loads((BASE/'v588/manifest.json').read_bytes())['negative']:
        raise ValueError('Reassess eligibility for calibration')
    sp,dyn = blocks(r,w,11)[0]['E4-8D']
    np.testing.assert_allclose(v60.dynamic(w)[0],dyn,rtol=0,atol=1e-10)
    enc = rain_pca(w)
    np.savez(OUT/'rain.npz',**enc)
    epochs = train(r,w,p,sp,dyn,enc)
    with np.load(OUT/'weights.npz') as weights:
        models = {name:scorer(weights,name) for name in epochs.model.unique()}
    with np.load(v60.OLD/'weights.npz') as old:
        original = v60.scorer(old,'E4-8D')
    results,parts,masked = [],[],[]
    for month,g in cases.groupby('month'):
        subset = panel[pd.to_datetime(panel.local_date).dt.strftime('%Y-%m').eq(month)]
        scores,phi = evaluate(r,sp,subset,g,models,original,enc)
        results.append(scores)
        parts.append(phi)
        sensitivity,_ = evaluate(r,sp,subset.assign(soil_mean=np.nan),g,models,original,enc)
        masked.append(sensitivity)
    detail = pd.concat(results).merge(cases[['id','month','event','source','time_basis','unseen']],on='id',validate='m:1')
    if (len(detail)!=len(cases)*27 or detail.duplicated(['id','model','scope']).any()
            or not detail[detail.model.str.startswith('static') & detail.scope.ne('segment')].ahead.eq(.5).all()):
        raise ValueError('Incomplete, duplicate or time-varying static rankings')
    missing = pd.concat(masked).merge(cases[['id','event']],on='id',validate='m:1')
    stress = missing.groupby(['scope','model','event']).ahead.mean().groupby(['scope','model']).mean()
    summary = summarize(detail)
    stress = summary[summary.group.eq('primary')].set_index(['scope','model'])[['event_ahead']].assign(no_soil=stress)
    tables = dict(cases=detail,summary=summary,explain=pd.concat(parts),epochs=epochs,missing=stress.reset_index())
    for name,frame in tables.items():
        frame.to_csv(OUT/f'{name}.csv',index=False)
    report = dict(scope='retrospective_ranking_only',seeds=SEEDS,assumed_pi=REFERENCE,training=len(p),
                  timed_training=int(p.time_basis.ne('bounded').sum()),review=review,primary=len(cases),
                  events=cases.event.nunique(),zones=cases.zone.nunique(),segments=cases.segment.nunique(),
                  unseen=int(cases.unseen.sum()),zone_slots=len(panel),segment_slots=len(r)*153*8,
                  missing=panel[WEATHER+['forecast_runoff_sum_mm','soil_mean']].isna().sum().to_dict(),
                  sample_planned=len(sample),sample_observed=0,previous_weak_dry=len(dry),negative=0,verified_stations=0,
                  calibration='blocked_missing_representative_labels',probability=None,cause=None,class_prior=None,
                  inputs={str(f.relative_to(BASE.parents[2])):h for f,h in LOCK.items()},code=sha(Path(__file__)),
                  sha256={f:sha(OUT/f) for f in ['archive.json','weights.npz','rain.npz',*(k+'.csv' for k in tables)]})
    (OUT/'manifest.json').write_text(json.dumps(report,indent=2)+'\n')
    print(tables['summary'].query('group=="primary"').round(5).to_string(index=False))


if __name__=='__main__':
    build()
