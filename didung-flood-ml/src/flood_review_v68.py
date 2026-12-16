"""V6.4–6.8 offline comparisons on frozen archives; no production model selection."""
import json
from itertools import permutations
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
import pandas as pd
import torch
from torch import nn

import flood_validate_v60 as v60
import flood_validate_v61 as v61
from flood_nnpu_v59 import BASE, DOC, KEY, REFERENCE, SEEDS, blocks, fit, inputs, rank, sha

OUT = BASE/'v68'
TIDE = BASE/'v63/encoder'
SURVEY = BASE/'v62/20261216T012406192962-ICT'
GATES = DOC/'gates-v63.csv'
LOCK = {v61.OUT/'manifest.json':'e3d75c2b28cc8b1dcf1f1400abc7e760678cc7c5ae98ecb70dc7b1dfd782a89d',
        TIDE/'manifest.json':'c00d56297cbd9bdf7b1a51297d6f997e0e619734a0ddab269df2df30c7b7921b',
        SURVEY/'manifest.json':'87ba011f08e3f96440c7dc10ad5227eec59a2daf5472d846ee56408983b31e48',
        GATES:'11bb577d5b1b38012960c66eebb476b1564906157546f28df1b7f462dcae4553'}
GROUPS = {'spatial':slice(0,4),'rain':slice(4,6),'hydro':slice(6,8),'clock':slice(8,10)}


def hydrology(stage,roads):
    links = pd.read_parquet(BASE/'v52/station-segments.parquet').set_index('segment').loc[roads.index]
    if not links.candidate.equals(roads.candidate) or roads.verified_station.notna().any():
        raise ValueError('Recheck station assignments')
    links[['waterway','shore_m','candidate','reason']].assign(verified_station=roads.verified_station,
        verified_gate=None,eligible=False).to_parquet(stage/'links.parquet')
    gates = pd.read_csv(GATES)
    catalog = pd.read_parquet(BASE/'v52/CongDap.parquet')
    catalog['gate'] = catalog.tenCongDap.str.removeprefix('Cống ')
    candidates = gates.groupby('gate').size().rename('records').reset_index().merge(
        catalog[['gate','FID','diaDiem','location_status']],on='gate',how='left',validate='1:m')
    candidates['excluded_homonym'] = candidates.gate.eq('Cầu Kinh') & ~candidates.diaDiem.str.contains('quận 7')
    if (not gates.usage.eq('retrospective_only').all() or candidates.FID.isna().any()
            or candidates[~candidates.excluded_homonym].gate.nunique()!=8):
        raise ValueError('Gate source changed')
    candidates.assign(eligible=False).to_csv(stage/'gates.csv',index=False)

    stations = pd.read_parquet(TIDE/'stations.parquet')
    valid = stations.available
    days = pd.to_datetime(stations.loc[valid,'local_date'])
    train = days.between('2025-09-01','2025-11-30').to_numpy(copy=True)
    if (train.sum()!=1392 or (~train).sum()!=2384 or days[~train].min().year!=2026
            or stations.duplicated(['station_id','local_date','slot_id']).any()):
        raise ValueError('Bad station split')
    with np.load(TIDE/'tide.npz') as enc:
        x = (stations.loc[valid,enc['columns'].tolist()].to_numpy(float)-enc['mean'])/enc['std']
        basis = enc['basis']
    np.testing.assert_allclose(x@basis.T,stations.loc[valid,['tide0','tide1']])
    reconstructions,weights = {'PCA':x@basis.T@basis},{}
    data = torch.tensor(x,dtype=torch.float32)
    batch = data[train]
    for seed in SEEDS:
        torch.manual_seed(seed)
        model = nn.Sequential(nn.Linear(8,2),nn.Tanh(),nn.Linear(2,8))
        opt = torch.optim.Adam(model.parameters(),lr=.01)
        for _ in range(500):
            opt.zero_grad()
            (model(batch)-batch).square().mean().backward()
            opt.step()
        with torch.no_grad():
            z = model[:2](data)
            stations.loc[valid,[f'ae{seed}_0',f'ae{seed}_1']] = z.numpy()
            reconstructions[f'AE{seed}'] = model[2](z).numpy()
        weights.update({f'{seed}_{k}':v.numpy() for k,v in model.state_dict().items()})
    rows = []
    for name,reconstruction in reconstructions.items():
        mse = ((x-reconstruction)**2).mean(axis=1)
        if not np.isfinite(mse).all():
            raise ValueError('Invalid tide reconstruction')
        for period,mask in [('train',train),('later',~train)]:
            rows.append(dict(model=name,period=period,n=mask.sum(),mse=mse[mask].mean()))
    pd.DataFrame(rows).to_csv(stage/'tide.csv',index=False)
    stations.to_parquet(stage/'stations.parquet',index=False)
    np.savez(stage/'tide-ae.npz',**weights)


def ledger(stage,roads,p):
    weak = BASE/'v57/weak.parquet'
    v60.verify({weak:json.loads((weak.parent/'manifest.json').read_bytes())['sha256'][weak.name]})
    obs = pd.read_parquet(weak)
    recent,review = v61.evidence(roads,p,obs)
    early = v60.evidence(roads,p)
    early = early[early.time_basis.ne('bounded')]
    past = p.rename(columns={'event_id':'event','evidence_id':'id'})
    cols = ['id','event','segment','road','local_date','slot_id','time_basis','article_sha256']
    combined = pd.concat([part[cols].assign(source=version) for part,version in
                          [(past,'v588'),(early,'v60'),(recent,'v61')]],ignore_index=True)
    combined['id'] = combined.source+':'+combined.id
    combined['event'] = combined.source+':'+combined.event
    combined['split'] = np.where(combined.source.eq('v588'),'fit','retrospective')
    if (not combined.id.is_unique or combined.duplicated(['segment','local_date','slot_id']).any()
            or combined.groupby('article_sha256').source.nunique().max()!=1
            or early.photo_sha256.isin(recent.photo_sha256.dropna()).any()
            or len(p)!=40 or len(early)!=5 or len(recent)!=17):
        raise ValueError('Inconsistent evidence or split')
    combined['month'] = pd.to_datetime(combined.local_date).dt.strftime('%Y-%m')
    combined.assign(target=1).to_csv(stage/'positive.csv',index=False)
    audit = pd.read_csv(SURVEY/'audit.csv')
    dry = obs[obs.label_type.eq('weak_dry')]
    if (len(audit)!=448 or not audit.visit.is_unique or not audit.status.eq('pending').all()
            or audit.target.notna().any() or dry.target.notna().any()
            or json.loads((BASE/'v588/manifest.json').read_bytes())['negative']):
        raise ValueError('Reassess calibration with revised labels')
    return combined[combined.split.eq('retrospective')],dict(weak_dry=len(dry)+review['weak_dry'],
        pending=len(audit),negative=0,prior=None,probability=None,cause=None,
        calibration='blocked_missing_representative_labels')


def dynamic(w,enc,*,training=False):
    rain = v61.trend(w,np.empty((len(w),2)),enc)[:,:2]
    soil = w.soil_mean.to_numpy(float)
    h = np.column_stack([w.forecast_runoff_sum_mm,soil,w.forecast_rain_sum_mm*soil]).astype(float)
    if training:
        enc.update(hydro_mean=np.nanmean(h,axis=0),hydro_std=np.nanstd(h,axis=0))
    z = np.column_stack([np.where(np.isnan(h),0,(h-enc['hydro_mean'])/enc['hydro_std']),np.isnan(h)])
    if training:
        enc['hydro_center'] = z.mean(axis=0)
        enc['hydro_basis'] = np.linalg.svd(z-enc['hydro_center'],full_matrices=False)[2][:2]
    phase = w.slot_id.to_numpy(float)*np.pi/4
    return np.column_stack([rain,(z-enc['hydro_center'])@enc['hydro_basis'].T,np.sin(phase),np.cos(phase)])


def train(stage,r,w,p,sp,enc):
    dyn = dynamic(w,enc,training=True)
    n = w.local_date.nunique()*8
    offsets = np.unique(r.zone,return_inverse=True)[1]*n
    history,weights,models = [],{},{}
    for name,widths,drop,omit in [('split10',(4,),0,()),('wide10',(8,),0,()),('deep10',(8,4),0,()),
            ('drop10',(4,),.2,()),('no-clock',(4,),0,('clock',)),('no-hydro',(4,),0,('hydro',)),
            ('rain6',(4,),0,('clock','hydro'))]:
        cols = np.concatenate([np.arange(10)[s] for group,s in GROUPS.items() if group not in omit])

        def batch(i,t):
            return np.column_stack([sp[i],dyn[offsets[i]+t]])

        def draw(rng,size):
            return batch(rng.integers(len(r),size=size),rng.integers(n,size=size))

        ref = draw(np.random.default_rng(101),32768)
        mean,scale = ref.mean(axis=0),ref.std(axis=0)
        scale[scale<1e-8] = 1
        def standard(x):
            return torch.tensor(((x-mean)/scale)[:,cols],dtype=torch.float32)

        weights.update({name+'_cols':cols,name+'_mean':mean,name+'_scale':scale})
        xp = standard(batch(p.i.to_numpy(),p.t.to_numpy()))
        check = standard(draw(np.random.default_rng(103),8192))
        nets = []
        for seed in SEEDS:
            rng = np.random.default_rng(seed)
            net,stop,trace = fit(xp,lambda size:standard(draw(rng,size)),check,widths,drop,REFERENCE,seed)
            nets.append(net.eval())
            history.extend((name,seed,stop,*row) for row in trace)
            weights.update({f'{name}_{seed}_{k}':v.numpy() for k,v in net.state_dict().items()})
        models[name] = nets,mean,scale,cols
    np.savez(stage/'models.npz',**weights,**enc)
    pd.DataFrame(history,columns=['model','seed','best','epoch','loss','correction','monitor']).to_csv(
        stage/'epochs.csv',index=False)
    return models


def explain(score,x,mean):
    # Missing groups have zero contribution because the scorer omits their columns.
    parts = np.zeros((4,10))
    for i,s in enumerate(GROUPS.values()):
        parts[i,s] = x[s]-mean[s]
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
    return dict(reference=values[0],logit=values[-1],**dict(zip(GROUPS,phi)))


@torch.no_grad()
def compare(stage,r,sp,panel,cases,models,enc):
    with np.load(v61.OUT/'weights.npz') as weights:
        refs = {k:v61.scorer(weights,k) for k in ('static','trend','E4-refit')}
    with np.load(v60.OLD/'weights.npz') as weights:
        original = v60.scorer(weights,'E4-8D')
    results,parts = [],[]
    for month,g in cases.groupby('month'):
        w = panel[pd.to_datetime(panel.local_date).dt.strftime('%Y-%m').eq(month)].sort_values(KEY)
        ref,phi = v61.evaluate(r,sp,w,g,refs,original,enc)
        results.append(ref)
        parts.append(phi)
        features = dynamic(w,enc)
        dates = sorted(w.local_date.unique())
        n = len(dates)*8
        offsets = np.unique(r.zone,return_inverse=True)[1]*n
        rows,contributions = [],[]
        for name,(nets,mean,scale,cols) in models.items():
            def score(x):
                z = torch.tensor(((x-mean)/scale)[:,cols],dtype=torch.float32)
                return np.mean([net(z).numpy().ravel() for net in nets],axis=0)

            for c in g.itertuples():
                i = r.index.get_loc(c.segment)
                t = dates.index(c.local_date)*8+c.slot_id
                loc = score(np.column_stack([sp,features[offsets+t]]))
                x = np.column_stack([np.tile(sp[i],(n,1)),features[offsets[i]:offsets[i]+n]])
                time = score(x)
                part = explain(score,x[t],mean)
                np.testing.assert_allclose([loc[i],time[t]],part['logit'],rtol=0,atol=3e-6)
                contributions.append(dict(id=c.id,model=name,ifs_mm=w.forecast_rain_sum_mm.iat[offsets[i]+t],**part))
                for scope,values,pos in [('segment',loc,i),('month',time,t),('same_hour',time[c.slot_id::8],t//8)]:
                    rows.append(dict(id=c.id,model=name,scope=scope,n=len(values),**rank(values,pos)))
        results.append(pd.DataFrame(rows))
        parts.append(pd.DataFrame(contributions))
    detail = pd.concat(results).merge(cases[['id','event','month']],on='id',validate='m:1')
    keys = ['id','model','scope']
    if detail.duplicated(keys).any() or len(detail)!=len(cases)*3*(len(models)+6):
        raise ValueError('Missing or duplicate ranks')
    prior = pd.read_csv(v61.OUT/'cases.csv')
    prior['id'] = 'v61:'+prior.id
    saved = prior[prior.model.isin(refs) | prior.model.eq('IFS')].set_index(keys)[['rank','tied']]
    pd.testing.assert_frame_equal(detail.set_index(keys).loc[saved.index,saved.columns],saved)
    detail.to_csv(stage/'cases.csv',index=False)
    pd.concat(parts).to_csv(stage/'explain.csv',index=False)
    rows = []
    for period,subset in [('all',detail),*detail.groupby('month')]:
        for (name,scope),frame in subset.groupby(['model','scope']):
            rows.append(dict(period=period,model=name,scope=scope,n=len(frame),events=frame.event.nunique(),
                event_ahead=frame.groupby('event').ahead.mean().mean(),**frame[['top1','top5','top10','rr']].mean()))
    pd.DataFrame(rows).to_csv(stage/'summary.csv',index=False)


def build(stage):
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    v60.verify(LOCK)
    v60.verify({Path(v61.__file__):json.loads((v61.OUT/'manifest.json').read_bytes())['code']})
    for folder in (v61.OUT,TIDE,SURVEY):
        info = json.loads((folder/'manifest.json').read_bytes())
        v60.verify({folder/f:h for f,h in info['sha256'].items()})
    panel = v61.verify_inputs()
    roads,w,p = inputs()
    hydrology(stage,roads)
    cases,status = ledger(stage,roads,p)
    sp = blocks(roads,w,11)[0]['E4-8D'][0]
    with np.load(v61.OUT/'rain.npz') as rain:
        enc = dict(rain)
    models = train(stage,roads,w,p,sp,enc)
    panel = pd.concat([pd.read_parquet(v60.OUT/'weather.parquet'),panel],ignore_index=True)
    compare(stage,roads,sp,panel,cases,models,enc)
    report = dict(scope='retrospective_only',training=len(p),evaluation=len(cases),events=cases.event.nunique(),
        assumed_pi=REFERENCE,seeds=SEEDS,verified_stations=int(roads.verified_station.notna().sum()),**status,
        inputs={str(f.relative_to(BASE.parents[2])):h for f,h in LOCK.items()},code=sha(Path(__file__)),
        sha256={f.name:sha(f) for f in sorted(stage.iterdir())})
    (stage/'manifest.json').write_text(json.dumps(report,indent=2)+'\n')


if __name__=='__main__':
    with TemporaryDirectory(dir=BASE) as tmp:
        stage = Path(tmp)
        build(stage)
        if OUT.exists():
            v60.verify({OUT/f.name:sha(f) for f in stage.iterdir()})
        else:
            stage.rename(OUT)
        print((OUT/'manifest.json').read_text())
