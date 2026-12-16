"""V5.8: fit unsupervised encoders without loading observation or label tables."""
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd
import torch
from torch import nn

BASE = Path(__file__).resolve().parents[1] / 'reports/flood-watch-v5'
OUT = BASE / 'v58'
KEY = ['zone', 'local_date', 'slot_id']
WEATHER = ['forecast_rain_sum_mm', 'forecast_rain_max_hour_mm', 'forecast_wet_hours',
           'prior_ifs_6h_mm', 'prior_ifs_12h_mm', 'prior_ifs_24h_mm', 'prior_ifs_72h_mm', 'rain_percentile']
SPATIAL = ['relative_depression_m', 'distance_to_named_waterway_m', 'elevation_mean_m', 'elevation_min_m',
           'slope_mean_deg', 'built_up_fraction', 'persistent_water_fraction', 'length_m',
           'bridge_fraction', 'tunnel_fraction', 'crosses_bridge']
HYDRO = ['forecast_runoff_sum_mm', 'soil_mean', 'rain_on_wet_ground', 'hour_sin', 'hour_cos']
CHRONOS = [f'c{i}' for i in range(256)]
ALPHA = [f'A{i:02}' for i in range(64)]
SEED = 17


def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def ae(x, mask, fit, noise, history, name):
    torch.manual_seed(SEED)
    data = torch.tensor(x[fit], dtype=torch.float32)
    observed = torch.tensor(mask[fit], dtype=torch.float32)
    n = observed.size(1)
    model = nn.Sequential(nn.Linear(data.size(1), 4), nn.Tanh(), nn.Linear(4, n))
    optimizer = torch.optim.Adam(model.parameters(), lr=.01)
    for epoch in range(80):
        for ids in torch.randperm(len(data)).split(256):
            batch = data[ids]
            inp = batch.clone()
            if noise:
                inp[:, :n] += noise * torch.randn_like(inp[:, :n]) * observed[ids]
            error = (model(inp) - batch[:, :n]).square() * observed[ids]
            loss = error.sum() / observed[ids].sum()
            optimizer.zero_grad()
            loss.backward()
            optimizer.step()
        with torch.no_grad():
            mse = ((model(data)-data[:, :n]).square()*observed).sum()/observed.sum()
            history.append((name, epoch+1, float(mse)))
    weights = {k: v.detach().numpy() for k, v in model.state_dict().items()}
    z = np.tanh(x @ weights['0.weight'].T + weights['0.bias'])
    return weights, z, z @ weights['2.weight'].T + weights['2.bias']


def clusters(z, fit):
    # Deterministic Lloyd iterations on 4D scores, only training rows set centers.
    train = z[fit]
    centers = train[np.random.default_rng(SEED).choice(len(train), 4, replace=False)]
    for _ in range(100):
        labels = ((train[:, None]-centers)**2).sum(axis=2).argmin(axis=1)
        updated = np.array([train[labels == i].mean(axis=0) for i in range(4)])
        if np.array_equal(centers, updated):
            break
        centers = updated
    if not np.isfinite(centers).all():
        raise ValueError('Collapsed cluster')
    return centers, ((z[:, None]-centers)**2).sum(axis=2).argmin(axis=1)


def encode(name, frame, keys, columns, fit, evaluate, history, neural=False):
    if frame.duplicated(keys).any() or (fit & evaluate).any() or not fit.any() or not evaluate.any():
        raise ValueError(f'Invalid split: {name}')
    raw = frame[columns].to_numpy(float, na_value=np.nan)
    observed = np.isfinite(raw)
    mean, std = np.nanmean(raw[fit], axis=0), np.nanstd(raw[fit], axis=0)
    std[std < 1e-10] = 1
    values = np.where(observed, (raw-mean)/std, 0.)
    missing = ~observed
    # Explicit masks also handle missing historical features in the local replay.
    x = np.column_stack([values, missing]) if neural else values
    center = x[fit].mean(axis=0)
    _, s, components = np.linalg.svd(x[fit]-center, full_matrices=False)
    basis = components[:4]
    z = (x-center) @ basis.T
    centers, ids = clusters(z, fit)
    n = len(columns)
    params = dict(columns=columns, mean=mean, std=std, center=center, basis=basis, centers=centers)
    report = dict(fit=int(fit.sum()), evaluation=int(evaluate.sum()),
                  variance=float((s[:4]**2).sum()/(s**2).sum()),
                  clusters=np.bincount(ids[fit], minlength=4).tolist(),
                  missing={col:int(count) for col, count in zip(columns, missing.sum(axis=0)) if count})
    result = frame[keys].copy().assign(fit=fit, evaluation=evaluate, cluster=ids)
    if neural:
        result[[f'missing_{c}' for c in columns]] = missing
    if 'scale' in frame:
        result['scale'] = frame.scale
    for method in (['pca', 'ae', 'dae'] if neural else ['pca']):
        if method == 'pca':
            reconstruction = (z @ basis + center)[:, :n]
        else:
            weights, z, reconstruction = ae(x, observed, fit, .2 if method == 'dae' else 0, history, name+'-'+method)
            params.update({method+'_'+k:v for k, v in weights.items()})
        if not np.isfinite(z).all() or np.linalg.matrix_rank(z[fit]) != 4:
            raise ValueError(f'Invalid embedding {name}/{method}')
        error = (reconstruction-values)**2
        report[method] = {group:float(error[subset][observed[subset]].mean())
                          for group, subset in [('fit', fit), ('evaluation', evaluate)]}
        result[[f'{method}{i}' for i in range(4)]] = z
    result.to_parquet(OUT / f'{name}.parquet', index=False)
    np.savez(OUT / f'{name}.npz', **params)
    return result, report


def compare(z, data, cols):
    # Exploratory correlation on held-out rows, not prediction accuracy.
    pcs = [f'pca{i}' for i in range(4)]
    corr = pd.concat([z[pcs], data[cols]], axis=1).loc[z.evaluation].corr().loc[pcs, cols]
    return corr.abs().max().dropna().to_dict()


def vectors(keys, month, methods=('pca', 'dae', 'pca')):
    """Compose a requested batch only. Input keys: segment, local_date, slot_id."""
    if month not in (10, 11) or len(methods) != 3 or not set(methods) <= {'pca', 'ae', 'dae'}:
        raise ValueError('Unknown fold or encoder')
    result = keys[['segment', 'local_date', 'slot_id']].merge(
        pd.read_parquet(BASE / 'v55/road.parquet', columns=['segment', 'zone']), how='left', validate='m:1')
    columns = []
    for kind, method in zip(('weather', 'spatial', 'hydro'), methods):
        name, index = ('spatial', ['segment']) if kind == 'spatial' else (f'{kind}-{month}', KEY)
        rename = {f'{method}{i}':f'{kind}{i}' for i in range(4)}
        part = pd.read_parquet(OUT / f'{name}.parquet', columns=[*index, *rename])
        result = result.merge(part.rename(columns=rename), how='left', validate='m:1')
        columns.extend(rename.values())
    if not np.isfinite(result[columns]).all().all():
        raise ValueError('Missing segment or forecast vector')
    return result


def build():
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    roads = pd.read_parquet(BASE / 'v55/road.parquet')
    if roads.verified_station.notna().any():
        raise ValueError('Revisit V5.8 station policy')
    fit = roads.road.map(lambda s:int(hashlib.sha256(s.encode()).hexdigest()[:8], 16) % 5 != 0).to_numpy()
    history, report = [], {}
    _, report['spatial'] = encode('spatial', roads, ['segment'], SPATIAL, fit, ~fit, history, True)
    alpha = roads[['segment']].merge(pd.read_parquet(OUT / 'alphaearth.parquet'), how='left', validate='1:1')
    if alpha[ALPHA].isna().any().any() or not alpha.coverage.between(0, 1).all():
        raise ValueError('Incomplete satellite coverage')
    z, stats = encode('satellite', alpha, ['segment'], ALPHA, fit, ~fit, history)
    report['satellite'] = dict(stats, min_coverage=float(alpha.coverage.min()), pixels=int(alpha.pixels.sum()),
                               correlation=compare(z, roads, SPATIAL))
    w = pd.read_parquet(BASE / 'v55/weather.parquet')
    w = w[w.zone.isin(roads.zone)].sort_values(KEY).reset_index(drop=True)
    if not (w.assumed_available_at_utc.le(w.decision_at_utc) & w.decision_at_utc.le(w.slot_start_utc)).all():
        raise ValueError('Forecast past cutoff')
    soil = pd.read_parquet(OUT / 'chronos-soil.parquet')
    w = w.merge(soil[KEY+['soil_mean']], how='left', validate='1:1')
    local = pd.read_parquet(BASE / 'v55/local-8b53ab8364393782.parquet')
    if not (local.status.eq('on_time') & pd.to_datetime(local.received_at).le(local.decision_at_utc)).all():
        raise ValueError('Late local input')
    panel = pd.concat([w, local], ignore_index=True)
    panel['rain_on_wet_ground'] = panel.forecast_rain_sum_mm * panel.soil_mean
    panel['hour_sin'] = np.sin(panel.slot_id.astype(float)*np.pi/4)
    panel['hour_cos'] = np.cos(panel.slot_id.astype(float)*np.pi/4)
    rain = pd.read_parquet(OUT / 'chronos-rain.parquet').merge(w[KEY+WEATHER], validate='1:1')
    tide = pd.read_parquet(OUT / 'chronos-tide-probe.parquet')
    for month in [10, 11]:
        for kind, frame, keys, columns in [('weather', panel, KEY, WEATHER), ('hydro', panel, KEY, HYDRO),
                                          ('rain', rain, KEY, CHRONOS), ('soil', soil, KEY, CHRONOS),
                                          ('station', tide, ['station', 'local_date'], CHRONOS)]:
            name = f'{kind}-{month}'
            dates = pd.to_datetime(frame.local_date)
            train = dates.lt(f'2025-{month}-01').to_numpy()
            test = dates.dt.to_period('M').eq(f'2025-{month}').to_numpy()
            z, stats = encode(name, frame, keys, columns, train, test, history, kind in ('weather', 'hydro'))
            if kind in ('rain', 'soil'):
                stats['correlation'] = compare(z, frame, WEATHER if kind == 'rain' else ['soil_mean'])
            report[name] = stats
    pd.DataFrame(history, columns=['model', 'epoch', 'fit_mse']).to_csv(OUT / 'epochs.csv', index=False)
    replay = roads[['segment', 'zone']].merge(local[KEY], on='zone')
    snapshot = vectors(replay, 11)
    if len(snapshot) != 2*len(roads) or snapshot.duplicated(['segment', 'local_date', 'slot_id']).any():
        raise ValueError('Incomplete local replay')
    report['local_replay'] = dict(rows=len(snapshot), weather_only_zones=local.zone.nunique(),
                                  source=sha(BASE / 'v55/local-8b53ab8364393782.parquet'))
    report['sha256'] = {p.name:sha(p) for p in sorted(OUT.iterdir()) if p.suffix in ('.csv', '.parquet', '.npz')}
    report['sources'] = {p.name:sha(p) for p in sorted((BASE/'v58-sources').rglob('*'))
                         if p.suffix in ('.parquet', '.json', '.safetensors')}
    text = json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False)
    (OUT / 'manifest.json').write_text(text+'\n')
    for k, v in report.items():
        if 'pca' in v:
            print(k, v['fit'], v['evaluation'], round(v['variance'], 4),
                  [round(v[m]['evaluation'], 5) for m in ('pca', 'ae', 'dae') if m in v])


if __name__ == '__main__':
    build()
