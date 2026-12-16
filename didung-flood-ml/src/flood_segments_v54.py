"""Build the two local map windows without rewriting the V5.3 research artifacts."""
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from tempfile import NamedTemporaryFile

import geopandas as gpd
import numpy as np

import flood_rank_v53 as v53
from flood_rank_v53 import CACHE, FILES, RAIN, TERRAIN, digest, scores

MODEL = 'f48c74cf4a647d00e1e17f5a727b75ae602d28fe4f7c301ff128ae58a6b24946'


def rank(frame, weights, window):
    start, cutoff = (datetime.fromisoformat(window[k]) for k in ('start', 'decision'))
    rain = {}
    for zone, row in window['rain'].items():
        amount, = row['slots']
        if row['status'] != 'on_time' or amount is None:
            continue
        issued = datetime.fromisoformat(row['run'])
        expected = (start.astimezone(timezone(timedelta(hours=7))).date() - timedelta(days=1))
        if (not np.isfinite(amount) or amount < 0 or issued.isoformat() != f'{expected}T06:00:00+00:00'
                or not issued <= datetime.fromisoformat(row['received_at']) <= cutoff):
            raise ValueError('Invalid IFS provenance')
        rain[zone] = amount
    rows = frame[frame.zone.isin(rain)].copy()
    if rows.empty:
        return []
    rows[RAIN] = rows.zone.map(rain)
    x = rows[[RAIN, *TERRAIN]].to_numpy()
    values = scores(x, weights)
    # One-at-a-time sensitivity at the training mean, not a causal attribution.
    drops = np.empty_like(x)
    for i, mean in enumerate(weights['mean']):
        changed = x.copy()
        changed[:, i] = mean
        drops[:, i] = values - scores(changed, weights)
    if not np.isfinite(drops).all():
        raise ValueError('Invalid segment score')
    rows['driver'] = np.where(drops.max(axis=1) > 0, drops.argmax(axis=1), -1)
    rows['score'] = values
    rows['rank'] = rows.score.rank(method='min', ascending=False).astype(int)
    rows = rows.sort_values(['rank', 'segment'])
    return [dict(id=segment, rank=place, driver=driver) for segment, place, driver in
            rows[['segment', 'rank', 'driver']].itertuples(index=False, name=None)]


def main():
    path = FILES / 'models.json'
    model = json.loads(path.read_bytes())
    segments = CACHE / 'segments.parquet'
    if (digest(path) != MODEL or digest(segments) != model['sha256'][segments.name]
            or digest(Path(v53.__file__)) != model['sha256']['flood_rank_v53.py']
            or model['features'] != [RAIN, *TERRAIN]):
        raise ValueError('Unexpected V5.3 artifacts')
    audit_path = CACHE / 'audit.json'
    audit_hash = digest(audit_path)
    audit = json.loads(audit_path.read_bytes())
    snapshot = json.loads((CACHE / 'local.json').read_bytes())
    now = datetime.now(timezone.utc)
    generated = datetime.fromisoformat(audit['generated_at'])
    frame = gpd.read_parquet(segments)
    if (audit['generated_at'] != snapshot['generated_at'] or audit['source'].get('station_revision') != 52001
            or not frame.segment.is_unique or len(frame) != 25681 or frame.crs.to_epsg() != 32648):
        raise ValueError('Expected V5.2 snapshot and metric segments')
    windows = {}
    for key in ('current', 'next'):
        window, run = audit['windows'][key], snapshot['windows'][key]
        cutoff, start, end = (datetime.fromisoformat(window[k]) for k in ('decision', 'start', 'end'))
        slot = timedelta(hours=3)
        if (window['id'] != run['id'] or not cutoff <= generated <= now < cutoff + slot
                or start != cutoff + (slot if key == 'next' else timedelta()) or end != start + slot
                or any(run[k] != int(datetime.fromisoformat(window[k]).timestamp() * 1000)
                       for k in ('start', 'end', 'decision'))):
            raise ValueError('Expired or inconsistent map window')
        rows = rank(frame, model['models']['original_drop0'], window)
        windows[key] = dict(run=run['id'], rows=rows)
        print('V5.4', key, len(rows), 'ranked')
    frame['length_m'] = frame.length
    roads = {r.segment: dict(road=r.road, zone=r.zone, length=r.length_m, depression=r.relative_depression_m,
                             distance=r.distance_to_named_waterway_m, coordinates=list(r.geometry.coords))
             for r in frame.to_crs(4326).itertuples()}
    with NamedTemporaryFile('w', dir=CACHE, delete=False) as out:
        temp = Path(out.name)
        try:
            json.dump(dict(model=MODEL, audit=audit_hash, windows=windows, roads=roads), out,
                      ensure_ascii=False, allow_nan=False, separators=(',', ':'))
            out.flush()
            if digest(audit_path) != audit_hash:
                raise ValueError('Snapshot changed during ranking')
            temp.replace(CACHE / 'segments-v54.json')
        finally:
            temp.unlink(missing_ok=True)


if __name__ == '__main__':
    main()
