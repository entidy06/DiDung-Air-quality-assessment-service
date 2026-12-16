"""Factorized segment × 3h features. Never feed retrospective data into live forecasts."""
import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import shapely as sh

from flood_rank_v53 import CACHE, FILES, METRIC_CRS, OSM, OUT, RAIN, TERRAIN, V15, digest, load, save
from flood_sites_v5 import network

DEST = CACHE / 'v55'
HOURS = V15.parent.parent / 'interim/weather_feature_forecasts_hourly.parquet'
TIDES = V15.parent / 'hcm_old_3h_v3/tide_station_3h.parquet'
LINKS = CACHE / 'v52/station-segments.parquet'
TZ = 'Asia/Ho_Chi_Minh'
KEY = ['zone', 'local_date', 'slot_id']
RAIN_COLS = [RAIN, 'forecast_rain_max_hour_mm', 'forecast_wet_hours']
WINDOWS = (6, 12, 24, 72)
STATIC = ['elevation_mean_m', 'slope_mean_deg', 'built_up_fraction', 'persistent_water_fraction',
          'water_observed_fraction', 'dem_valid_fraction', 'worldcover_valid_fraction']


def terrain(frame, grid, clipped):
    cells = pd.read_parquet(V15 / 'cell_features.parquet').set_index('cell_id').loc[grid.cell_id]
    lines, polygons = frame.geometry.to_numpy(), clipped.to_crs(METRIC_CRS).to_numpy()
    i, j = sh.STRtree(polygons).query(lines, predicate='intersects')
    m = sh.length(sh.intersection(lines[i], polygons[j]))
    keep = (m > 0) & (frame.zone.to_numpy()[i] == grid.weather_zone_id.to_numpy()[j])
    i, j, m = i[keep], j[keep], m[keep]
    total = np.bincount(i, m, minlength=len(frame))
    if not (np.abs(total - sh.length(lines)) < .1).all() or not cells.cell_quality.iloc[j].eq('ready').all():
        raise ValueError('Incomplete cell coverage')
    for col in TERRAIN + STATIC:
        values = np.bincount(i, m * cells[col].to_numpy()[j]) / total
        if col in TERRAIN:
            np.testing.assert_allclose(values, frame[col], rtol=0, atol=1e-9)
        else:
            frame[col] = values
    low = np.full(len(frame), np.inf)
    np.minimum.at(low, i, cells.elevation_min_m.to_numpy()[j])
    frame['elevation_min_m'] = low
    frame['length_m'] = sh.length(lines)
    if not np.isfinite(frame[STATIC + ['elevation_min_m']]).all().all():
        raise ValueError('Missing DEM or land cover')


def structures(frame, roads):
    tags = {w['id']: w['tags'] for w in json.loads(OSM.read_bytes())['elements']}
    lines = frame.geometry.to_numpy()
    tree = sh.STRtree(lines)
    special = roads.loc[[any(k in tags[w] for k in ('bridge', 'tunnel', 'layer')) for w in roads.osm_way_id]]
    geometries = special.geometry.to_numpy()
    attrs = pd.DataFrame([tags[w] for w in special.osm_way_id])
    bridge = attrs.bridge.isin(['yes', 'viaduct'])
    layer = attrs.layer.fillna('0').astype(int)
    # A transverse intersection is not a length of bridge deck. Allow 1 mm at clipped endpoints.
    a, b = tree.query(geometries, predicate='intersects')
    same = special.road_key.to_numpy()[a] == frame.road.to_numpy()[b]
    length = sh.length(sh.intersection(lines[b], sh.buffer(geometries[a], .001)))
    for label, mask in [('bridge', bridge), ('tunnel', attrs.tunnel.eq('yes')),
                        ('above', layer.gt(0)), ('below', layer.lt(0)),
                        ('other', (attrs.bridge.notna() & ~bridge) | (attrs.tunnel.notna() & attrs.tunnel.ne('yes')))]:
        use = same & mask.to_numpy()[a] & (length > .05)
        frame[label + '_fraction'] = np.minimum(1, np.bincount(b[use], length[use], minlength=len(frame)) / frame.length_m)
    cross = (~same & bridge.to_numpy()[a] & (layer.to_numpy()[a] > 0)
             & sh.crosses(geometries[a], lines[b]))
    frame['crosses_bridge'] = np.bincount(b[cross], minlength=len(frame)) > 0
    deck, tunnel = frame.bridge_fraction, frame.tunnel_fraction
    frame['structure'] = np.select([deck.ge(.999), tunnel.ge(.999), deck.gt(0) | tunnel.gt(0),
                                    frame[['above_fraction', 'below_fraction', 'other_fraction']].gt(0).any(axis=1),
                                    frame.crosses_bridge],
                                   ['bridge', 'tunnel', 'mixed', 'other_layer', 'possible_under_bridge'], 'unmarked')


def rain_panel(hours):
    """Rows are local days, columns are 24 consecutive hour-ending amounts (01…24)."""
    values = hours.to_numpy(dtype=float, na_value=np.nan)
    if values.shape[1] != 24 or np.isinf(values).any() or (values < 0).any() or hours.index.has_duplicates:
        raise ValueError('Invalid IFS input')
    out = []
    for zone, group in hours.groupby(level='zone', sort=False):
        dates = group.index.get_level_values('local_date')
        if not np.array_equal(dates, pd.date_range(dates[0], dates[-1]).date):
            raise ValueError('IFS day gap; add explicit nulls')
        h = group.to_numpy(dtype=float, na_value=np.nan).reshape(-1, 3)
        total = h.sum(axis=1).round(6)
        d = pd.DataFrame(dict(zone=zone, local_date=np.repeat(dates, 8), slot_id=np.tile(np.arange(8), len(group))))
        d[RAIN], d[RAIN_COLS[1]] = total, h.max(axis=1)
        d[RAIN_COLS[2]] = pd.Series((h >= .1).sum(axis=1)).where(np.isfinite(total)).astype('Int8')
        prior = d[RAIN].shift(1)
        for n in WINDOWS:
            d[f'prior_ifs_{n}h_mm'] = prior.rolling(n // 3).sum().round(6)
        pct, counts = [], []
        for start in range(0, len(total), 8):
            past = total[max(0, start - 90 * 8):start].reshape(-1, 8)
            ref = np.sort(past[np.isfinite(past).all(axis=1)].ravel())
            counts.extend([len(ref) // 8] * 8)
            x = total[start:start + 8]
            if len(ref) < 56:
                pct.extend([np.nan] * 8)
            else:
                mid = (np.searchsorted(ref, x, 'left') + np.searchsorted(ref, x, 'right')) / (2 * len(ref))
                pct.extend(np.where(np.isfinite(x), mid, np.nan))
        d['rain_reference_days'], d['rain_percentile'] = counts, pct
        out.append(d)
    return pd.concat(out, ignore_index=True)


def historical():
    h = pd.read_parquet(HOURS).rename(columns={'weather_zone_id': 'zone'})
    offset = (h.valid_at_utc - h.decision_at_utc) / pd.Timedelta(hours=1)
    if not (h.model.eq('ecmwf_ifs') & h.source_grid_id.eq(h.zone)
            & h.assumed_available_at_utc.eq(h.run_init_utc + pd.Timedelta(hours=6))
            & h.assumed_available_at_utc.le(h.decision_at_utc) & offset.isin(range(25))
            & h.decision_at_utc.dt.tz_convert(TZ).dt.tz_localize(None).eq(h.local_date)).all():
        raise ValueError('Invalid forecast timing')
    h['local_date'], h['hour'] = h.local_date.dt.date, offset.astype(int)
    hours = h[h.hour.gt(0)].pivot(index=KEY[:2], columns='hour', values='precipitation')
    z = pd.read_parquet(V15 / 'zone_priority_3h.parquet').rename(columns={'weather_zone_id': 'zone'})
    meta = ['run_init_utc', 'assumed_available_at_utc', 'decision_at_utc']
    cols = KEY + meta + ['slot_start_utc', 'availability_basis', 'forecast_runoff_sum_mm']
    source = h[KEY[:2] + meta + ['precipitation_source_file', 'supplemental_source_file']].drop_duplicates()
    d = z[cols].merge(source, on=KEY[:2] + meta, validate='many_to_one').merge(
        rain_panel(hours), on=KEY, validate='one_to_one')
    if (len(d) != len(z) or not d.decision_at_utc.le(d.slot_start_utc).all()
            or not d.slot_start_utc.eq(d.decision_at_utc + pd.to_timedelta(d.slot_id * 3, unit='h')).all()):
        raise ValueError('Forecast calendar mismatch')
    np.testing.assert_allclose(d[RAIN_COLS].to_numpy(float), z[RAIN_COLS].to_numpy(float), rtol=0, atol=1e-8)
    return d


def station_peaks(weather):
    times = weather.drop_duplicates(KEY[1:]).set_index(KEY[1:])
    rows = []
    for r in pd.read_parquet(TIDES).itertuples():
        slot = times.loc[(r.local_date, r.slot_id)]
        for t in r.tide_extrema if r.extrema_count else []:
            age = slot.decision_at_utc - t['issued_at_local']
            if (t['extreme'] == 'peak' and pd.Timedelta(0) <= age <= pd.Timedelta(days=1)
                    and slot.slot_start_utc <= t['at_local'] < slot.slot_start_utc + pd.Timedelta(hours=3)
                    and np.isfinite(t['level_m']) and t['source_ref'].startswith('https://')):
                rows.append(dict(station=r.station_id, local_date=r.local_date, slot_id=r.slot_id, **t))
    peaks = pd.DataFrame(rows).sort_values('level_m').drop_duplicates(['station', *KEY[1:]], keep='last')
    # Research diagnostics only. V5.2 candidate is not a verified station link.
    pairs = pd.read_parquet(LINKS, columns=['segment', 'candidate']).dropna()
    pairs = pairs.merge(pd.read_parquet(CACHE / 'segments.parquet', columns=['segment', 'zone']), validate='one_to_one')
    pairs = pairs[['candidate', 'zone']].drop_duplicates().rename(columns={'candidate': 'station'})
    probe = pairs.merge(peaks, on='station').merge(weather[KEY + [RAIN]], on=KEY, validate='many_to_one')
    probe['candidate_rain_peak_mm_m'] = probe[RAIN] * probe.level_m
    return probe


def local():
    audit = CACHE / 'audit.json'
    before = digest(audit)
    snap = json.loads(audit.read_bytes())
    now = datetime.now(timezone.utc)
    current = snap['windows']['current']
    if not (snap['source']['storage'] == 'supabase-local' and pd.Timestamp(current['start']) <= now < pd.Timestamp(current['end'])
            and pd.Timestamp(snap['generated_at']) <= now):
        raise ValueError('Need current Supabase Local audit')
    result = []
    for window in ['current', 'next']:
        w = snap['windows'][window]
        start, cutoff = pd.Timestamp(w['start']).tz_convert(TZ), pd.Timestamp(w['decision'])
        if not cutoff <= pd.Timestamp(snap['generated_at']) or cutoff > start:
            raise ValueError('Future decision')
        days = pd.date_range(end=start.normalize(), periods=91).date
        zones = sorted(w['rain'])
        index = pd.MultiIndex.from_product([zones, days], names=KEY[:2])
        hours = pd.DataFrame(np.nan, index=index, columns=range(24))
        for day in days:
            rows = {}
            for folder in ['ifs-regions', 'ifs']:
                p = CACHE / folder / f'{day}-06.json'
                if p.exists():
                    rows.update(json.loads(p.read_bytes()))
            for zone, row in rows.items():
                issued, received = pd.Timestamp(row['issued_at']), pd.Timestamp(row['received_at'])
                if zone not in zones or not issued <= received <= cutoff:
                    continue
                payload = row['payload']
                sha = hashlib.sha256(json.dumps(payload, separators=(',', ':')).encode()).hexdigest()
                if (sha != row['sha256'] or payload['model'] != 'ecmwf_ifs' or payload['day'] != str(day)
                        or payload['cycle'] != '06' or len(payload['hours']) != 24
                        or f"ifs:{payload['lat']:.5f}:{payload['lon']:.5f}" != zone
                        or issued != pd.Timestamp(day, tz=TZ) - pd.Timedelta(hours=11)):
                    raise ValueError('Unexpected cached IFS payload')
                if day == start.date():
                    item = w['rain'][zone]
                    if item['status'] != 'on_time':
                        continue
                    if (sha != item['sha256'] or pd.Timestamp(item['received_at']) != received
                            or pd.Timestamp(item['run']) != issued):
                        raise ValueError('Local forecast differs from audit')
                hours.loc[(zone, day), :] = payload['hours']
        panel = rain_panel(hours)
        d = panel[panel.local_date.eq(start.date()) & panel.slot_id.eq(start.hour // 3)].copy()
        for field in ('run', 'status', 'received_at', 'sha256'):
            d[field] = [w['rain'][z][field] for z in d.zone]
        expected = [w['rain'][z]['slots'][0] for z in d.zone]
        np.testing.assert_allclose(d[RAIN], np.asarray(expected, float), equal_nan=True)
        result.append(d.assign(window=window, snapshot_id=w['id'], decision_at_utc=cutoff,
                               slot_start_utc=start.tz_convert('UTC'), availability_basis='received_at'))
    if digest(audit) != before:
        raise ValueError('Snapshot changed during export')
    d = pd.concat(result, ignore_index=True)
    path = DEST / f'local-{before[:16]}.parquet'
    d.to_parquet(path, index=False)
    print(path, d.groupby('window').count()[[RAIN, 'prior_ifs_72h_mm', 'rain_percentile']])


def build():
    _, hashes, frame, *_ = load()
    models, stations = FILES / 'models.json', OUT / 'stations-v52.json'
    if (digest(HOURS) != '0bd7895a403382f4f8c6c5968449a8d0c2018fc931457fb555592a5887188531'
            or digest(TIDES) != '2699062d90abfb67586e3cc0951b83be4049a116017c2a229e8998c5e52f24fc'
            or digest(models) != 'f48c74cf4a647d00e1e17f5a727b75ae602d28fe4f7c301ff128ae58a6b24946'
            or hashes != json.loads(models.read_bytes())['sha256']
            or digest(stations) != '33db854009e9474a2ea56d429210914ec4c17cef849dd413e19def9e5e142fe8'
            or digest(LINKS) != 'fb53cbe338b1a8d4f5ed63b67513f712734e82ebc9f52942f315bb31f3afdc7e'):
        raise ValueError('Review changed V5.5 inputs')
    roads, snapshot, grid, _, clipped = network()
    terrain(frame, grid, clipped)
    structures(frame, roads)
    frame = frame.merge(pd.read_parquet(LINKS, columns=['segment', 'candidate']), on='segment',
                        how='left', validate='one_to_one')
    # V5.2 has no verified link. Keep only a missing station key in the static table.
    frame['verified_station'] = pd.Series(pd.NA, index=frame.index, dtype='string')
    weather = historical()
    probe = station_peaks(weather)
    if not set(frame.zone) <= set(weather.zone) or weather.groupby('zone').size().ne(728).any():
        raise ValueError('Incomplete segment × time coverage')
    tables = {'road': frame.drop(columns='geometry'), 'weather': weather, 'station_probe': probe}
    hashes.update({p.name: digest(p) for p in [Path(__file__), models, stations, HOURS, LINKS, TIDES]})
    for name, table in tables.items():
        table.to_parquet(DEST / f'{name}.parquet', index=False)
    report = dict(inputs=hashes, osm=snapshot, segment_slots=len(frame) * 728, zones=frame.zone.nunique(),
                  structures=frame.structure.value_counts().to_dict(), candidates=frame.candidate.value_counts().to_dict(),
                  counts={k: v.count().to_dict() for k, v in tables.items()},
                  sha256={k: digest(DEST / f'{k}.parquet') for k in tables})
    save(DEST / 'manifest.json', report)
    print(report['structures'], report['counts']['weather'], len(probe))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--local', action='store_true')
    DEST.mkdir(exist_ok=True)
    local() if parser.parse_args().local else build()
