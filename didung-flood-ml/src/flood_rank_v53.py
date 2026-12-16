"""Offline presence/background MLP. Scores rank segments; they are not flood probabilities."""
import argparse
import json
from datetime import date, datetime, timezone
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd

from flood_rank_v5 import (CACHE, GRID, METRIC_CRS, OSM, OUT, RAIN, SPLIT, TERRAIN, V15,
                           credit, digest, fit, match, name_key, save, weather)

SEEDS = (17, 29, 43)
RATE, PENALTY, LIMIT, PATIENCE, DELTA = .05, .01, 300, 25, .0001
EXTRA = {'NEWS-1008-NTB-H68': 'nguyễn thái bình', 'NEWS-1008-QH-HEM47': 'quốc hương',
         'NEWS-1021-TXS-TT1': 'trần xuân soạn', 'HOT-1022-TXS': 'trần xuân soạn'}
FILES = OUT / 'v53'


def slot(r):
    return r['day'], r['slot']


def points(frame, rain, train):
    log = pd.read_parquet(V15 / 'flood_observation_log.parquet')
    rows = log[log.evidence_id.isin(EXTRA)].drop_duplicates().set_index('evidence_id')
    if not rows.index.is_unique or set(rows.index) != set(EXTRA):
        raise ValueError('Review V15 point identities')
    geometry = gpd.GeoSeries.from_wkt(rows.location_wkt_wgs84, crs=4326).to_crs(METRIC_CRS)
    seen = {(slot(r), r['segment']) for r in train}
    for key, road in EXTRA.items():
        r, pt = rows.loc[key], geometry.loc[key]
        start, end = r.observed_start_local, r.observed_end_local
        day, hour = r.local_date, int(r.slot_id)
        record = dict(evidence=key, source=r.source_ref, note=r.evidence_note, event=r.event_group_id,
                      day=str(day), slot=hour, road=road, start=str(start), end=str(end), zone=r.weather_zone_id)
        if (r.target != 1 or not str(r.source_ref).startswith('https://') or day >= SPLIT or
                pd.isna(start) or pd.isna(end) or start > end or start.date() != day or end.date() != day or
                start.hour // 3 != hour or end.hour // 3 != hour or road not in name_key(r.place_reported)):
            record['status'] = 'invalid_evidence'
        else:
            near = frame.iloc[frame.sindex.query(pt.buffer(.5))]
            ids = [s.segment for s in near.itertuples() if s.road == road and s.geometry.buffer(.5).covers(pt)
                   and s.zone == r.weather_zone_id]
            if len(ids) != 1:
                record['status'] = 'no_unique_segment'
            elif (day, hour) not in rain.index or not np.isfinite(rain.at[(day, hour), r.weather_zone_id]):
                record['status'] = 'missing_weather'
            elif (slot(record), ids[0]) in seen:
                record['status'] = 'duplicate_segment_slot'
            else:
                seen.add((slot(record), ids[0]))
                record.update(segment=ids[0], status='train')
        yield record


def load():
    meta, labels, segments = OUT / 'model.json', OUT / 'matches.json', CACHE / 'segments.parquet'
    if (digest(meta) != 'b55e2afc886bb9e8f96515f5284bc3b929c8abc0656816014b7b4edc1f2a5205' or
            digest(labels) != 'a8b969c3f048fa48c28023ccd798be343e22e8ba9a8bbe39eb53be688d01788e'):
        raise ValueError('V5 baseline changed')
    base = json.loads(meta.read_text())
    hashes = {p.name: digest(p) for p in [GRID, OSM, V15 / 'cell_features.parquet',
                                         V15 / 'flood_observation_log.parquet', V15 / 'zone_priority_3h.parquet']}
    if hashes != base['sha256'] or digest(segments) != base['segments_sha256']:
        raise ValueError('V5 inputs changed')
    hashes.update({p.name: digest(p) for p in [segments, meta, labels, Path(__file__)]})
    frame, rain = gpd.read_parquet(segments), weather()
    records = json.loads(labels.read_text())
    if match(frame, rain) != [{k: v for k, v in r.items() if k not in ('model', 'rain', 'seen')} for r in records]:
        raise ValueError('V5 matches changed')
    train = [r for r in records if r['status'] == 'train']
    holdout = [r for r in records if r['status'] == 'holdout']
    extra = list(points(frame, rain, train))
    extended = train + [r for r in extra if r['status'] == 'train']
    zones = rain.columns.get_indexer(frame.zone)
    if (len(frame) != 25681 or not frame.segment.is_unique or (zones < 0).any() or
            {r['event'] for r in extended} & {r['event'] for r in holdout}):
        raise ValueError('Invalid segment inventory or event split')
    inputs = {}
    for day, hour in sorted({slot(r) for r in extended + holdout}):
        mm = rain.loc[(date.fromisoformat(day), hour)].to_numpy()[zones]
        x = np.column_stack([mm, frame[TERRAIN].to_numpy()])
        if not np.isfinite(x).all():
            raise ValueError('Incomplete slot')
        inputs[day, hour] = x
    return base, hashes, frame, inputs, train, extended, holdout, extra


def initialize(rng):
    # Three input rows, hidden bias row, output weights. Softmax cancels an output bias.
    return np.vstack([rng.normal(0, 1 / np.sqrt(3), (3, 4)), np.zeros(4), rng.normal(0, .5, 4)])


def predict(x, w):
    return np.tanh(x @ w[:3] + w[3]) @ w[4]


def objective(groups, w, dropout=0., rng=None):
    total, count, grad = 0., 0, np.zeros_like(w)
    for x, hits in groups:
        h = np.tanh(x @ w[:3] + w[3])
        mask = (rng.random(h.shape) >= dropout) / (1 - dropout) if dropout else 1.
        hidden = h * mask
        scores = hidden @ w[4]
        scores -= scores.max()
        mass = np.exp(scores)
        total += len(hits) * np.log(mass.sum()) - scores[hits].sum()
        count += len(hits)
        if rng is not None:
            ds = mass * (len(hits) / mass.sum())
            ds[hits] -= 1
            grad[4] += ds @ hidden
            dh = ds[:, None] * w[4] * mask * (1 - h*h)
            grad[:3] += x.T @ dh
            grad[3] += dh.sum(axis=0)
    if rng is None:
        return total / count
    penalty = w.copy()
    penalty[3] = 0
    return total / count + PENALTY * (penalty**2).sum() / 2, grad / count + PENALTY * penalty


def check_gradient(x):
    groups = [((x[:32] - x.mean(axis=0)) / x.std(axis=0), [2, 7])]
    w = initialize(np.random.default_rng(17))
    def loss(weights):
        return objective(groups, weights, .2, np.random.default_rng(29))
    _, analytic = loss(w)
    step = 1e-5
    numerical = np.empty_like(w)
    for index in np.ndindex(w.shape):
        d = np.zeros_like(w)
        d[index] = step
        numerical[index] = (loss(w + d)[0] - loss(w - d)[0]) / (2 * step)
    if not np.allclose(numerical, analytic, atol=1e-7, rtol=1e-6):
        raise ValueError('Dropout gradient mismatch')
    return float(abs(numerical - analytic).max())


def learn(groups, valid, seed, dropout, epochs):
    rng = np.random.default_rng(seed)
    w = initialize(rng)
    best, best_epoch, history = np.inf, 0, []
    for epoch in range(1, epochs + 1):
        loss, grad = objective(groups, w, dropout, rng)
        w -= RATE * grad
        val = objective(valid, w) if valid else None
        if not np.isfinite(w).all() or not np.isfinite(loss) or (valid and not np.isfinite(val)):
            raise ValueError('Non-finite training state')
        history.append([float(loss), val])
        if valid and val < best - DELTA:
            best, best_epoch = val, epoch
        if valid and epoch - best_epoch >= PATIENCE:
            break
    return w.tolist(), dict(seed=seed, best_epoch=best_epoch if valid else None, losses=history)


def prepare(rows, valid, inputs, lookup):
    background = np.vstack([inputs[k] for k in sorted({slot(r) for r in rows})])
    mean, scale = background.mean(axis=0), background.std(axis=0)
    if not (scale > 0).all():
        raise ValueError('Constant feature')
    def groups(records):
        return [((inputs[k] - mean) / scale, [lookup[r['segment']] for r in records if slot(r) == k])
                for k in sorted({slot(r) for r in records})]
    return groups(rows), groups(valid), dict(mean=mean.tolist(), scale=scale.tolist())


def train_models(rows, inputs, lookup, tag, history):
    events = list(dict.fromkeys(r['event'] for r in sorted(rows, key=slot)))
    folds = []
    for i in range(2, len(events)):
        past = [r for r in rows if r['event'] in events[:i]]
        future = [r for r in rows if r['event'] == events[i]]
        if max(map(slot, past)) >= min(map(slot, future)):
            raise ValueError('Overlapping event periods')
        folds.append((events[i], *prepare(past, future, inputs, lookup)[:2]))
    groups, _, norm = prepare(rows, [], inputs, lookup)
    linear, _ = fit(groups)
    models = {tag + '_linear': dict(**norm, coefficients=linear.tolist())}
    for dropout in (0., .2):
        name = f'{tag}_drop{int(dropout*100)}'
        runs = []
        for event, training, valid in folds:
            for seed in SEEDS:
                _, trace = learn(training, valid, seed, dropout, LIMIT)
                runs.append(dict(validation=event, **trace))
        epochs = int(np.ceil(np.median([r['best_epoch'] for r in runs])))
        weights = []
        for seed in SEEDS:
            w, trace = learn(groups, [], seed, dropout, epochs)
            weights.append(w)
            runs.append(dict(validation=None, **trace))
        history[name] = runs
        models[name] = dict(**norm, epochs=epochs, dropout=dropout, weights=weights)
        print(name, 'epochs:', epochs, 'folds:', len(folds), flush=True)
    return models


def scores(x, model):
    z = (x - model['mean']) / model['scale']
    if 'coefficients' in model:
        return z @ model['coefficients']
    return np.mean([predict(z, np.asarray(w)) for w in model['weights']], axis=0)


def evaluate(model, holdout, inputs, lookup):
    details, events = [], {}
    for r in holdout:
        x = inputs[slot(r)]
        values = scores(x, model) if model else x[:, 0]
        if not np.isfinite(values).all():
            raise ValueError('Invalid holdout scores')
        result = credit(values, lookup[r['segment']])
        fraction = (result['rank'] - 1 + .5 * (result['tied'] - 1)) / (len(values) - 1)
        events.setdefault(r['event'], []).append(fraction)
        details.append(result)
    return dict(event_fraction=float(np.mean([np.mean(v) for v in events.values()])),
                top10=sum(r['top10'] for r in details), cases=details)


def local():
    path = FILES / 'models.json'
    benchmark = json.loads((FILES / 'benchmark.json').read_text())
    model = json.loads(path.read_text())
    segments = CACHE / 'segments.parquet'
    if (digest(path) != benchmark['model_sha256'] or digest(segments) != model['sha256'][segments.name] or
            digest(Path(__file__)) != model['sha256'][Path(__file__).name]):
        raise ValueError('V5.3 artifact mismatch')
    audit = json.loads((CACHE / 'audit.json').read_text())
    snapshot = json.loads((CACHE / 'local.json').read_text())
    window = audit['windows']['current']
    now = datetime.now(timezone.utc)
    start, end, cutoff = [datetime.fromisoformat(window[key]) for key in ('start', 'end', 'decision')]
    if (not cutoff <= start <= now < end or window['id'] != snapshot['windows']['current']['id'] or
            not cutoff <= datetime.fromisoformat(audit['generated_at']) <= now):
        raise ValueError('Expired or inconsistent local snapshot')
    rain = {zone: row['slots'][0] for zone, row in window['rain'].items() if row['status'] == 'on_time'
            and row['slots'][0] is not None and np.isfinite(row['slots'][0]) and row['slots'][0] >= 0
            and datetime.fromisoformat(row['run']) <= datetime.fromisoformat(row['received_at']) <= cutoff}
    frame = pd.read_parquet(segments, columns=['segment', 'road', 'zone', *TERRAIN])
    frame = frame[frame.zone.isin(rain)].copy()
    if frame.empty:
        raise ValueError('No eligible rain input')
    frame[RAIN] = frame.zone.map(rain)
    x = frame[model['features']].to_numpy()
    for name, weights in model['models'].items():
        frame[name] = scores(x, weights)
        if not np.isfinite(frame[name]).all():
            raise ValueError('Non-finite local scores')
        frame[name + '_rank'] = frame[name].rank(method='min', ascending=False).astype(int)
    directory = CACHE / 'v53'
    directory.mkdir(exist_ok=True)
    frame.to_parquet(directory / 'local-ranking.parquet', index=False)
    info = dict(purpose='review_only', run=window['id'], start=window['start'], end=window['end'],
                model_sha256=benchmark['model_sha256'], rain=rain, eligible=len(frame), excluded=25681-len(frame))
    save(directory / 'local.json', info)
    print(info)


def run():
    base, hashes, frame, inputs, train, extended, holdout, extra = load()
    lookup = dict(zip(frame.segment, range(len(frame))))
    gradient_error = check_gradient(next(iter(inputs.values())))
    models, history = {}, {}
    for tag, rows in [('original', train), ('extended', extended)]:
        models.update(train_models(rows, inputs, lookup, tag, history))
    for field in ('mean', 'scale', 'coefficients'):
        if not np.allclose(models['original_linear'][field], base[field], rtol=1e-10, atol=1e-12):
            raise ValueError('Linear baseline changed')
    save(FILES / 'models.json', dict(version='5.3', numpy=np.__version__, sha256=hashes, features=[RAIN, *TERRAIN],
         seeds=SEEDS, rate=RATE, l2=PENALTY, max_epochs=LIMIT, patience=PATIENCE, delta=DELTA, models=models))
    restored = json.loads((FILES / 'models.json').read_text())['models']
    results = {'rain': evaluate(None, holdout, inputs, lookup)}
    for name, model in restored.items():
        x = inputs[slot(holdout[0])]
        if not np.array_equal(scores(x, model), scores(x, models[name])):
            raise ValueError('Weight roundtrip changed scores')
        result = evaluate(model, holdout, inputs, lookup)
        if 'weights' in model:
            result['seeds'] = [evaluate({**model, 'weights': [w]}, holdout, inputs, lookup) for w in model['weights']]
        results[name] = result
    for name, key in [('rain', 'rain'), ('original_linear', 'model')]:
        if results[name]['cases'] != [r[key] for r in holdout]:
            raise ValueError('Holdout baseline mismatch')
    for name, r in results.items():
        r['improved'] = all(r['event_fraction'] < results[b]['event_fraction'] and r['top10'] >= results[b]['top10']
                            for b in ('rain', 'original_linear'))
        print(name, r['event_fraction'], r['top10'], r['improved'])
    save(FILES / 'benchmark.json', dict(model_sha256=digest(FILES / 'models.json'), gradient_error=gradient_error,
         train=[r['evidence'] for r in train], extra=extra, holdout=[r['evidence'] for r in holdout], results=results))
    pd.DataFrame([(name, run['validation'], run['seed'], run['best_epoch'], i, loss, val)
                  for name, runs in history.items() for run in runs for i, (loss, val) in enumerate(run['losses'], 1)],
                 columns=['model', 'validation', 'seed', 'best_epoch', 'epoch', 'train_objective', 'val_loss']).to_csv(
                     FILES / 'epochs.csv', index=False)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--local', action='store_true', help='Score the current local window separately')
    if parser.parse_args().local:
        local()
    else:
        run()
