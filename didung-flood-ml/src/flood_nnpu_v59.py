"""Walk-forward PU ranking experiments. No class-prior fit or probability export."""
import json
from pathlib import Path

import numpy as np
import pandas as pd
import torch
from torch import nn
from torch.nn.functional import softplus

from flood_embed_v58 import BASE, OUT as EMB, KEY, WEATHER, SPATIAL, HYDRO, sha

OUT = BASE / 'v59'
DOC = Path(__file__).resolve().parents[2] / 'docs/reports/flood-watch-v5'
SEEDS = (17, 29, 43)
REFERENCE = .001  # Sensitivity reference, not an estimate.
SOURCES = {'v588/manifest.json':'b390a4c559f82fcf713c70fd0a00ee7cfcb027c3fba1306c3fddfbbc89289e3e',
           'v58/manifest.json':'93b21d309de464ad66401ac116f446f4e36af0e09e9096710bc25a6ad21a027e',
           'v55/manifest.json':'58dd44e17c31a38b228b07f03bf1d504da0a633a7d686789bb2e400a600f3388'}


def inputs():
    for name, expected in SOURCES.items():
        path = BASE / name
        if sha(path) != expected:
            raise ValueError(f'Changed manifest: {name}')
        for file, checksum in json.loads(path.read_bytes())['sha256'].items():
            if sha(path.parent / (file+'.parquet' if name.startswith('v55/') else file)) != checksum:
                raise ValueError(f'Changed input: {file}')
    for file, expected in [('model.json','b55e2afc886bb9e8f96515f5284bc3b929c8abc0656816014b7b4edc1f2a5205'),
                           ('v53/models.json','f48c74cf4a647d00e1e17f5a727b75ae602d28fe4f7c301ff128ae58a6b24946')]:
        if sha(DOC / file) != expected:
            raise ValueError(f'Changed model: {file}')
    p = pd.read_parquet(BASE / 'v588/positive.parquet')
    r = pd.read_parquet(BASE / 'v55/road.parquet').set_index('segment')
    w = pd.read_parquet(BASE / 'v55/weather.parquet')
    w = w[w.zone.isin(r.zone)].sort_values(KEY).reset_index(drop=True)
    if (len(r) != 25681 or not r.index.is_unique or len(w) != 14*728 or w.duplicated(KEY).any() or r.verified_station.notna().any()
            or not w.assumed_available_at_utc.le(w.decision_at_utc).all() or not w.decision_at_utc.le(w.slot_start_utc).all()
            or not p.target.eq(1).all() or p.groupby('event_id').month.nunique().max() != 1
            or p.groupby('article_sha256').month.nunique().max() != 1 or not p.zone.eq(p.segment.map(r.zone)).all()):
        raise ValueError('Invalid population, split or cutoff')
    w = w.merge(pd.read_parquet(EMB / 'chronos-soil.parquet',columns=KEY+['soil_mean']),on=KEY,how='left',validate='1:1')
    w['rain_on_wet_ground'] = w.forecast_rain_sum_mm*w.soil_mean
    w['hour_sin'], w['hour_cos'] = np.sin(w.slot_id.astype(float)*np.pi/4), np.cos(w.slot_id.astype(float)*np.pi/4)
    dates = pd.date_range('2025-09-01','2025-11-30').date
    if not w.set_index(KEY).index.equals(pd.MultiIndex.from_product([sorted(r.zone.unique()),dates,range(8)])):
        raise ValueError('Unexpected zone calendar')
    p['i'] = r.index.get_indexer(p.segment)
    p['t'] = [(d-dates[0]).days*8+s for d,s in zip(p.local_date,p.slot_id)]
    return r,w,p


def blocks(r,w,month):
    def load(kind, static=False):
        name = kind if static else f'{kind}-{month}'
        idx = r.index if static else w.set_index(KEY).index
        z = pd.read_parquet(EMB / f'{name}.parquet').set_index('segment' if static else KEY).loc[idx]
        if not z.index.equals(idx):
            raise ValueError(f'Duplicate keys: {name}')
        if not static and not np.array_equal(z.fit, pd.to_datetime(w.local_date).dt.month < month):
            raise ValueError('Encoder crossed cutoff')
        return z

    def raw(frame,cols):
        a = frame[cols].to_numpy(float,na_value=np.nan)
        return np.column_stack([a,np.isnan(a)])

    def z(frame,method='pca'):
        return frame[[f'{method}{j}' for j in range(4)]].to_numpy()

    s, a = load('spatial',True),load('satellite',True)
    rain,weather,hydro = load('rain'),load('weather'),load('hydro')
    if not s.fit.equals(a.fit) or s.groupby(r.road).fit.nunique().max() > 1:
        raise ValueError('Inconsistent road split')
    chronos = np.column_stack([z(rain),rain.scale])
    wp,sp,hp = z(weather),z(s,'dae'),z(hydro)
    groups = {'E0':(raw(r,SPATIAL),raw(w,WEATHER+HYDRO)),
              'E4':(sp,np.hstack([wp,hp])), 'E5':(sp,np.hstack([chronos,hp])),
              'E6':(z(a),np.hstack([wp,hp])), 'E7':(z(a),np.hstack([chronos,hp])),
              'E8':(np.hstack([r[SPATIAL].to_numpy(float),z(a)]),np.hstack([raw(w,WEATHER+HYDRO),chronos]))}
    for i,method in enumerate(('pca','ae','dae'),1):
        groups[f'E{i}'] = z(s,method),np.hstack([z(weather,method),z(hydro,method)])
    for n,m in [(2,1),(2,2),(4,2)]:
        groups[f'E4-{n+2*m}D'] = sp[:,:n],np.hstack([wp[:,:m],hp[:,:m]])
    groups['static'] = sp,wp[:,:0]
    groups['dynamic'] = sp[:,:0],groups['E4-8D'][1]
    groups['legacy3'] = r[SPATIAL[:2]].to_numpy(),w[WEATHER[:1]].to_numpy()
    return groups,s.fit.to_numpy()


def fit(xp,background,check,widths,drop,pi,seed):
    torch.manual_seed(seed)
    layers, size = [], xp.shape[1]
    for width in widths:
        layers.extend([nn.Linear(size,width),nn.Tanh(),nn.Dropout(drop)])
        size = width
    layers.append(nn.Linear(size,1))
    nn.init.constant_(layers[-1].bias,np.log(pi/(1-pi)))
    net = nn.Sequential(*layers)
    optimizer = torch.optim.Adam(net.parameters(),lr=.02)

    def loss(x):
        pos = net(xp)
        correction = softplus(net(x)).mean()/pi - softplus(pos).mean()
        penalty = .005*sum(layer.weight.square().sum() for layer in layers if isinstance(layer,nn.Linear))
        return softplus(-pos).mean()+correction.clamp_min(0)+penalty,correction

    best,trace = np.inf,[]
    for epoch in range(1,201):
        net.train()
        optimizer.zero_grad()
        value,correction = loss(background(2048))
        value.backward()
        optimizer.step()
        if epoch % 5 == 0:
            net.eval()
            with torch.no_grad():
                monitor = float(loss(check)[0])
            if not np.isfinite(monitor):
                raise ValueError('Non-finite nnPU objective')
            trace.append((epoch,float(value.detach()),float(correction.detach()),monitor))
            if monitor < best-1e-4:
                best,stop = monitor,epoch
                state = {k:v.detach().clone() for k,v in net.state_dict().items()}
            if epoch-stop >= 25:
                break
    net.load_state_dict(state)
    return net,stop,trace


def experiments(priors):
    for pi in priors:
        for widths in [(),(4,)]:
            yield 'E4',widths,0,pi,'all'
    for widths in [(4,),(8,),(8,4)]:
        for drop in [0,.2]:
            if widths != (4,) or drop:
                yield 'E4',widths,drop,REFERENCE,'all'
    for name in ['E0','E1','E2','E3','E5','E6','E7','E8','E4-4D','E4-6D','E4-8D','static','dynamic','legacy3']:
        yield name,(4,),0,REFERENCE,'all'
    for name in ['E4','E4-8D','E5']:
        for variant in ['timed','heldout_roads']:
            yield name,(4,),0,REFERENCE,variant
        if name != 'E4':
            for pi in priors:
                if pi != REFERENCE:
                    yield name,(4,),0,pi,'all'


def rank(scores,i):
    if not np.isfinite(scores).all():
        raise ValueError('Non-finite score')
    higher,tied = int((scores>scores[i]).sum()),int((scores==scores[i]).sum())
    return dict(rank=higher+1,tied=tied,ahead=(higher+(tied-1)/2)/(len(scores)-1),
                rr=float(np.mean(1/np.arange(higher+1,higher+tied+1))),
                **{f'top{k}':min(1,max(0,((k/100)*len(scores)-higher)/tied)) for k in [1,5,10]})


def fold(r,w,p,month,priors,history,details,weights,temporal):
    groups,spatial_fit = blocks(r,w,month)
    zones = np.unique(r.zone,return_inverse=True)[1]*728
    ids = np.arange(len(r))
    past, future = p[p.month<month],p[p.month==month]
    cutoff = int((pd.to_datetime(w.local_date).dt.month<month).sum()//14)
    if past.t.max() >= cutoff or future.t.min() < cutoff:
        raise ValueError('Bad forecast split')

    def evaluate(config,records,score):
        for t,rows in records.groupby('t'):
            values = score(t)
            for row in rows.itertuples():
                details.append(dict(month=month,model=config,evidence=row.evidence_id,event=row.event_id,
                                    unseen=row.road not in set(past.road),timed=row.time_basis!='bounded',
                                    **rank(values,row.i)))

    mm = w.forecast_rain_sum_mm.to_numpy()
    evaluate('IFS',future,lambda t:mm[zones+t])
    times = np.arange(cutoff,cutoff+int((pd.to_datetime(w.local_date).dt.month==month).sum()//14))
    def within_segment(tag,values):
        # Retrospective temporal diagnostic: other dates are unlabeled, not negative.
        for row in future.itertuples():
            scores = values(row.i,times)
            for scope,mask in [('month',times>=cutoff),('same_hour',times%8==row.slot_id)]:
                pos = np.flatnonzero(times[mask]==row.t).item()
                temporal.append(dict(month=month,model=tag,evidence=row.evidence_id,event=row.event_id,
                                     scope=scope,n=int(mask.sum()),**rank(scores[mask],pos)))
    within_segment('IFS',lambda i,t:mm[zones[i]+t])
    if month == 11:
        linear = json.loads((DOC/'model.json').read_bytes())
        mlp = json.loads((DOC/'v53/models.json').read_bytes())['models']['original_drop0']
        terrain = r[linear['features'][1:]].to_numpy()
        def old(t,model):
            x = (np.column_stack([mm[zones+t],terrain])-model['mean'])/model['scale']
            if 'coefficients' in model:
                return x @ model['coefficients']
            return np.mean([np.tanh(x @ a[:3]+a[3]) @ a[4] for a in np.asarray(model['weights'])],axis=0)
        evaluate('V5.0',future,lambda t:old(t,linear))
        evaluate('V5.3',future,lambda t:old(t,mlp))

    for name,widths,drop,pi,variant in experiments(priors):
        train,test,pool = past,future,ids
        if variant == 'timed':
            train,test = past[past.time_basis!='bounded'],future[future.time_basis!='bounded']
        if variant == 'heldout_roads':
            pool = ids[spatial_fit]
            train,test = past[spatial_fit[past.i]],future[~spatial_fit[future.i]]
            if set(r.iloc[pool].road) & set(test.road):
                raise ValueError('Held-out road in background')
        model = '-'.join(map(str,widths)) or 'logistic'
        tag = f'{name}_{model}_drop{int(drop*100)}_pi{pi:g}_{variant}'
        key = f'{month}_{tag}'
        static,dynamic = groups[name]
        def batch(i,t):
            return np.column_stack([static[i],dynamic[zones[i]+t]])

        def draw(rng,n):
            # Product measure on all eligible segments × all pre-cutoff slots, including P.
            return batch(pool[rng.integers(len(pool),size=n)],rng.integers(cutoff,size=n))

        ref = draw(np.random.default_rng(101),32768)
        mean,scale = np.nanmean(ref,axis=0),np.nanstd(ref,axis=0)
        scale[scale<1e-8] = 1
        if not np.isfinite(mean).all() or not np.isfinite(scale).all():
            raise ValueError('Invalid scaler')
        weights[key+'_mean'],weights[key+'_scale'] = mean,scale
        def standard(x):
            return torch.from_numpy(np.where(np.isnan(x),0,(x-mean)/scale).astype('float32'))

        xp = standard(batch(train.i.to_numpy(),train.t.to_numpy()))
        check = standard(draw(np.random.default_rng(103),8192))
        nets = []
        for seed in SEEDS:
            rng = np.random.default_rng(seed)
            net,stop,trace = fit(xp,lambda n:standard(draw(rng,n)),check,widths,drop,pi,seed)
            history.extend((month,tag,seed,len(train),xp.shape[1],stop,*row) for row in trace)
            for k,v in net.state_dict().items():
                weights[f'{key}_{seed}_{k}'] = v.numpy()
            nets.append(net)
        @torch.no_grad()
        def score(t):
            x = standard(batch(ids,t))
            return np.mean([net(x).numpy().ravel() for net in nets],axis=0)
        evaluate(tag,test,score)
        if name in ('E4','E4-8D','E5','static','dynamic','E0') and widths==(4,) and not drop and pi==REFERENCE and variant=='all':
            @torch.no_grad()
            def time_score(i,t):
                x = standard(batch(np.full_like(t,i),t))
                return np.mean([net(x).numpy().ravel() for net in nets],axis=0)
            within_segment(tag,time_score)
        if name in ('E4','E4-8D','E5') and widths==(4,) and not drop and pi==REFERENCE and variant=='all':
            for net,seed in zip(nets,SEEDS):
                evaluate(f'{tag}_seed{seed}',test,lambda t:net(standard(batch(ids,t))).detach().numpy().ravel())
    print('fold',month,'complete',len(details),'case rankings',flush=True)


def build():
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    r,w,p = inputs()
    info = json.loads((BASE/'v588/manifest.json').read_bytes())
    history,details,weights,temporal = [],[],{},[]
    for month in [10,11]:
        fold(r,w,p,month,info['scenarios'],history,details,weights,temporal)
    cases = pd.DataFrame(details)
    if cases.duplicated(['month','model','evidence']).any() or not cases.ahead.between(0,1).all():
        raise ValueError('Bad ranking')
    old = json.loads((DOC/'v53/benchmark.json').read_bytes())
    for model,field in [('IFS','rain'),('V5.0','original_linear'),('V5.3','original_drop0')]:
        actual = cases[cases.model.eq(model)].set_index('evidence').loc[old['holdout']]
        if actual[['rank','tied','top10']].to_dict('records') != old['results'][field]['cases']:
            raise ValueError(f'Baseline rank mismatch: {model}')
    summary = []
    for (month,model),g in cases.groupby(['month','model']):
        for group,s in [('all',g),('unseen',g[g.unseen]),('timed',g[g.timed])]:
            if s.empty:
                continue
            summary.append(dict(month=month,model=model,group=group,n=len(s),events=s.event.nunique(),
                                event_ahead=s.groupby('event').ahead.mean().mean(),mean_ahead=s.ahead.mean(),
                                mrr=s.rr.mean(),**s[['top1','top5','top10']].mean().to_dict()))
    OUT.mkdir(exist_ok=True)
    timing = pd.DataFrame(temporal)
    if not timing.loc[timing.model.str.startswith('static_'),'ahead'].eq(.5).all():
        raise ValueError('Static ranking varies over time')
    timing.to_csv(OUT/'temporal.csv',index=False)
    np.savez(OUT/'weights.npz',**weights)
    cases.to_csv(OUT/'cases.csv',index=False)
    cols = ['month','model','seed','positive','dim','selected_epoch','epoch','loss','correction','monitor']
    pd.DataFrame(history,columns=cols).to_csv(OUT/'epochs.csv',index=False)
    result = pd.DataFrame(summary)
    result.to_csv(OUT/'summary.csv',index=False)
    report = dict(scope='offline_ranking_only',probability=None,class_prior=None,reference=REFERENCE,
                  scenarios=info['scenarios'],seeds=SEEDS,inputs=SOURCES,torch=torch.__version__,
                  runs=len({row[:3] for row in history}),code=sha(Path(__file__)),
                  sha256={f:sha(OUT/f) for f in ['weights.npz','cases.csv','epochs.csv','summary.csv','temporal.csv']})
    (OUT/'manifest.json').write_text(json.dumps(report,indent=2)+'\n')
    print(result[result.group.eq('all') & result.model.isin(['IFS','V5.0','V5.3','E4_logistic_drop0_pi0.001_all',
          'E4_4_drop0_pi0.001_all'])].to_string(index=False))


if __name__ == '__main__':
    build()
