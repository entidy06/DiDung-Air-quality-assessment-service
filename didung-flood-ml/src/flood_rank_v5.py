"""Conditional presence/background ranking. Unreported roads are never dry labels."""
import hashlib
import json
import argparse
from collections import Counter
from datetime import date, datetime, timezone

import geopandas as gpd
import numpy as np
import pandas as pd
import shapely as sh
from shapely.geometry import mapping

from flood_sites_v5 import CACHE, GRID, METRIC_CRS, OSM, OUT, TERRAIN, V15, digest, name_key, network, save

SPLIT = date(2025, 11, 1)
L2 = 1.0
RAIN = 'forecast_rain_sum_mm'


def segments():
    """Generate candidate IDs before reading any observations. One connected line per IFS zone."""
    roads, snapshot, grid, _, clipped = network()
    types = {'motorway', 'trunk', 'primary', 'secondary', 'tertiary', 'unclassified', 'residential', 'living_street'}
    ways = {w['id'] for w in json.loads(OSM.read_bytes())['elements'] if w['tags']['highway'] in types}
    roads = roads[roads.osm_way_id.isin(ways)]
    names, lines = [], []
    for name, group in roads.groupby('road_key'):
        parts = sh.get_parts(sh.line_merge(sh.union_all(group.geometry)))
        lines.extend(parts)
        names.extend([name] * len(parts))
    zones = clipped.groupby(grid.weather_zone_id).agg(lambda x: sh.union_all(x.to_numpy()))
    bounds = gpd.GeoSeries(zones, crs=4326).to_crs(METRIC_CRS)
    lines = np.asarray(lines)
    i, j = sh.STRtree(bounds).query(lines, predicate='intersects')
    parts, idx = sh.get_parts(sh.intersection(lines[i], bounds.to_numpy()[j]), return_index=True)
    valid = (sh.get_type_id(parts) == 1) & (sh.length(parts) >= 5)
    lines, idx = parts[valid], idx[valid]
    keys = np.asarray(names)[i[idx]]
    zone = bounds.index.to_numpy()[j[idx]]
    cells = clipped.to_crs(METRIC_CRS).to_numpy()
    a, b = sh.STRtree(cells).query(lines, predicate='intersects')
    length = sh.length(sh.intersection(lines[a], cells[b]))
    keep = (length > 0) & (zone[a] == grid.weather_zone_id.to_numpy()[b])
    a, b, length = a[keep], b[keep], length[keep]
    total = np.bincount(a, length, minlength=len(lines))
    complete = (total > 0) & (abs(total - sh.length(lines)) < .1)
    features = {}
    for col in TERRAIN:
        sums = np.bincount(a, length * grid[col].to_numpy()[b], minlength=len(lines))
        complete &= np.isfinite(sums)
        features[col] = sums / np.where(total > 0, total, 1)
    ids = [hashlib.sha256(k.encode() + g.wkb).hexdigest()[:20] for k, g in zip(keys, sh.normalize(lines))]
    frame = gpd.GeoDataFrame(dict(segment=ids, road=keys, zone=zone, **features), geometry=lines, crs=METRIC_CRS)
    frame = frame[complete].drop_duplicates('segment').sort_values('segment').reset_index(drop=True)
    CACHE.mkdir(parents=True, exist_ok=True)
    frame.to_parquet(CACHE / 'segments.parquet', index=False)
    return frame, dict(snapshot=snapshot, before_terrain=len(lines), eligible=len(frame))


def weather():
    d = pd.read_parquet(V15 / 'zone_priority_3h.parquet')
    ok = (d.rain_ready & d.weather_model.eq('ecmwf_ifs') & d.forecast_rain_hours.eq(3)
          & d.run_init_utc.le(d.assumed_available_at_utc) & d.assumed_available_at_utc.le(d.decision_at_utc)
          & d.decision_at_utc.le(d.slot_start_utc) & np.isfinite(d[RAIN]) & d[RAIN].ge(0))
    return d[ok].pivot(index=['local_date', 'slot_id'], columns='weather_zone_id', values=RAIN)


def match(frame, rain):
    log = pd.read_parquet(V15 / 'flood_observation_log.parquet')
    data = log[(log.target == 1) & log.location_wkt_wgs84.str.startswith('LINESTRING', na=False)]
    data = data.drop_duplicates(['location_wkt_wgs84', 'local_date', 'slot_id']).copy()
    data['line'] = gpd.GeoSeries.from_wkt(data.location_wkt_wgs84, crs=4326).to_crs(METRIC_CRS)
    records, seen = [], set()
    for r in data.sort_values(['local_date', 'slot_id', 'evidence_id']).itertuples():
        key = (r.local_date, int(r.slot_id))
        row = dict(evidence=r.evidence_id, source=r.source_ref, event=r.event_group_id,
                   day=str(key[0]), slot=key[1], status='unmatched')
        records.append(row)
        if (pd.isna(r.source_ref) or pd.isna(r.observed_start_local) or r.observed_start_local.date() != key[0]
                or r.observed_start_local.hour // 3 != key[1]):
            row['status'] = 'check_time_or_source'
            continue
        # Require full reported extent on a single named candidate (0.5 m reprojection tolerance).
        subset = frame.iloc[frame.sindex.query(r.line.buffer(.5))]
        text = name_key(r.place_reported + ' ' + r.evidence_note)
        hits = [s for s in subset.itertuples() if s.road in text and s.geometry.buffer(.5).covers(r.line)]
        if len(hits) != 1:
            row['status'] = 'ambiguous' if hits else 'no_full_match'
            continue
        s = hits[0]
        row.update(segment=s.segment, road=s.road, zone=s.zone)
        if s.zone != r.weather_zone_id or key not in rain.index or not np.isfinite(rain.at[key, s.zone]):
            row['status'] = 'zone_or_weather_mismatch'
        elif (key, s.segment) in seen:
            row['status'] = 'duplicate_segment_slot'
        else:
            seen.add((key, s.segment))
            row['status'] = 'train' if key[0] < SPLIT else 'holdout'
    return records


def fit(groups):
    # Each event slot has its own background normalizer; each unique reported segment-slot counts once.
    w = np.zeros(3)
    for iteration in range(50):
        grad, hessian = L2 * w, L2 * np.eye(3)
        for x, hits in groups:
            score = x @ w
            mass = np.exp(score - score.max())
            p = mass / mass.sum()
            mean = p @ x
            grad += len(hits) * mean - x[hits].sum(axis=0)
            centered = x - mean
            hessian += len(hits) * (centered.T * p) @ centered
        if np.max(np.abs(grad)) < 1e-8:
            return w, iteration
        w -= np.linalg.solve(hessian, grad)
    raise ValueError('Ranking did not converge')


def credit(scores, index):
    value = scores[index]
    higher = int((scores > value).sum())
    tied = int((scores == value).sum())
    return dict(rank=higher + 1, tied=tied, top10=min(1., max(0., (.1 * len(scores) - higher) / tied)))


def rank_local(preview=False):
    """Separate research export: no alert thresholds or publication to the map API."""
    model = json.loads((OUT / 'model.json').read_text())
    frame = gpd.read_parquet(CACHE / 'segments.parquet')
    if (digest(CACHE / 'segments.parquet') != model['segments_sha256']
            or model['features'] != [RAIN, *TERRAIN] or model['kind'] != 'conditional_presence_background'):
        raise ValueError('Rebuild matching ranking weights and segments')
    audit = json.loads((CACHE / 'audit.json').read_text())
    if preview and 'preview' not in audit:
        raise ValueError('Run scripts/flood-local.mjs --supabase before preview')
    current = audit['preview'] if preview else audit['windows']['current']
    now = datetime.now(timezone.utc)
    start = datetime.fromisoformat(current['start'])
    if not (now < start if preview else start <= now < datetime.fromisoformat(current['end'])):
        raise ValueError('Expired local window; rerun scripts/flood-local.mjs')
    cutoff = datetime.fromisoformat(audit['generated_at'] if preview else current['decision'])
    mm = {z: row['slots'][0] for z, row in current['rain'].items() if (preview or row['status'] == 'on_time')
          and row['slots'][0] is not None and np.isfinite(row['slots'][0]) and row['slots'][0] >= 0
          and datetime.fromisoformat(row['received_at']) <= cutoff <= now}
    if not mm:
        raise ValueError('No eligible local rain input')
    selected = frame[frame.zone.isin(mm)].copy()
    selected[RAIN] = selected.zone.map(mm)
    x = selected[model['features']].to_numpy()
    selected['score'] = ((x - model['mean']) / model['scale']) @ model['coefficients']
    if not np.isfinite(selected.score).all():
        raise ValueError('Invalid ranking inputs')
    selected['rank'] = selected.score.rank(method='min', ascending=False).astype(int)
    selected = selected.sort_values(['rank', 'segment'])
    stem = 'preview-midnight' if preview else 'local-ranking'
    selected.to_parquet(CACHE / f'{stem}.parquet', index=False)
    result = json.loads(selected.head(20).to_json(drop_id=True, to_wgs84=True))
    result['meta'] = dict(purpose='preview_only' if preview else 'review_only', source=audit['source'],
                          start=current['start'], end=current['end'], run=current['run' if preview else 'id'],
                          rain_mm=mm, eligible=len(selected), excluded=len(frame)-len(selected),
                          model_sha256=digest(OUT / 'model.json'))
    save(CACHE / f'{stem}.geojson', result)
    print(result['meta'])


def run():
    frame, counts = segments()
    rain = weather()
    records = match(frame, rain)
    train = [r for r in records if r['status'] == 'train']
    holdout = [r for r in records if r['status'] == 'holdout']
    groups = {r['event'] for r in train}
    if len(groups) < 2 or not holdout or groups.intersection(r['event'] for r in holdout):
        save(OUT / 'matches.json', records)
        raise ValueError('Insufficient independent events')
    zones = rain.columns.get_indexer(frame.zone)
    if (zones < 0).any():
        raise ValueError('Unknown IFS zone')
    terrain = frame[TERRAIN].to_numpy()
    lookup = dict(zip(frame.segment, frame.index))
    def inputs(day, slot):
        mm = rain.loc[(date.fromisoformat(day), slot)].to_numpy()[zones]
        if not np.isfinite(mm).all():
            raise ValueError('Incomplete weather for comparison slot')
        return np.column_stack([mm, terrain])

    keys = sorted({(r['day'], r['slot']) for r in train})
    sets = [(inputs(*key), [lookup[r['segment']] for r in train if (r['day'], r['slot']) == key]) for key in keys]
    background = np.vstack([x for x, _ in sets])
    mean, scale = background.mean(axis=0), background.std(axis=0)
    if not np.all(scale > 0):
        raise ValueError('Constant feature')
    w, steps = fit([((x - mean) / scale, idx) for x, idx in sets])
    features = []
    seen = {r['segment'] for r in train}
    for r in holdout:
        x = inputs(r['day'], r['slot'])
        scores = ((x - mean) / scale) @ w
        i = lookup[r['segment']]
        r.update(seen=r['segment'] in seen, model=credit(scores, i), rain=credit(x[:, 0], i))
        geom = frame.geometry.iloc[[i]].to_crs(4326).iat[0]
        features.append(dict(type='Feature', geometry=mapping(geom), properties=dict(segment=r['segment'],
            day=r['day'], slot=r['slot'], name=r['road'], score=float(scores[i]), **r['model'])))
    for key in ('model', 'rain'):
        counts[key] = {kind: dict(top10=sum(r[key]['top10'] for r in rows), n=len(rows)) for kind, rows in
                       [('all', holdout), ('seen', [r for r in holdout if r['seen']]),
                        ('unseen', [r for r in holdout if not r['seen']])]}
    counts.update(matches=Counter(r['status'] for r in records), train_events=len(groups),
                  holdout_events=len({r['event'] for r in holdout}), background=len(background))
    sources = [OSM, GRID, *(V15 / f'{s}.parquet' for s in ('cell_features', 'zone_priority_3h', 'flood_observation_log'))]
    labels = pd.read_parquet(V15 / 'labeled_cell_examples_3h.parquet')
    classifier = dict(status='blocked_missing_labels', positive_cells=int(labels.target.eq(1).sum()),
                      dry_cells=int(labels.target.eq(0).sum()))
    save(OUT / 'matches.json', records)
    save(OUT / 'holdout.geojson', dict(type='FeatureCollection', features=features))
    save(OUT / 'zones.json', sorted(frame.zone.unique().tolist()))
    save(OUT / 'model.json', dict(kind='conditional_presence_background', features=[RAIN, *TERRAIN],
         mean=mean.tolist(), scale=scale.tolist(), coefficients=w.tolist(), l2=L2, iterations=steps,
         split=str(SPLIT), counts=counts, classifier=classifier, sha256={p.name: digest(p) for p in sources},
         segments_sha256=digest(CACHE / 'segments.parquet'),
         segment_ids_sha256=hashlib.sha256('\n'.join(frame.segment).encode()).hexdigest()))
    print(counts, w)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--local', action='store_true', help='Score the current, unexpired local snapshot')
    mode.add_argument('--preview', action='store_true', help='Research only: next midnight using DB inputs received so far')
    args = parser.parse_args()
    if args.local or args.preview:
        rank_local(args.preview)
    else:
        run()
