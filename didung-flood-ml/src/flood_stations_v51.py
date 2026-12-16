"""Offline station review. Spatial candidates never authorize a tide alert."""
import json
import subprocess
import unicodedata
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory

import geopandas as gpd
import pandas as pd
import shapely as sh

from flood_sites_v5 import CACHE, DATA, METRIC_CRS, OUT, V15, digest, save

CITY = DATA / 'raw/hcm_open_disaster'
WATER = DATA / 'raw/ird/HCMC_floods/Layer_files/HCMC_water.gpkg'
BULLETIN = DATA / 'raw/tide/hcm/HCMC_TVHN_20251107.pdf'
OBS = V15 / 'flood_observation_log.parquet'
PEAKS = DATA / 'processed/thanh_da_pilot_v2/station_tide_extrema.parquet'
SEGMENTS = CACHE / 'segments.parquet'
STATIONS = {'phu_an': ('Phú An', 'Sông Sài Gòn'), 'nha_be': ('Nhà Bè', 'Sông Đồng Điền')}


def city_tables(paths):
    files = json.loads((CITY / 'source_audit.json').read_text())['files']
    with TemporaryDirectory() as tmp:
        for path in paths:
            if digest(path) != files[path.name]['sha256']:
                raise ValueError(f'Changed city source: {path}')
        subprocess.run(['libreoffice', f'-env:UserInstallation={Path(tmp).as_uri()}/profile', '--headless',
                        '--convert-to', 'csv', '--outdir', tmp, *paths], check=True, timeout=90)
        tables = []
        for path in paths:
            sheet = files[path.name]['sheets'][0]
            frame = pd.read_csv(Path(tmp) / f'{path.stem}.csv', keep_default_na=False)
            if len(frame) != sheet['rows'] or list(frame) != sheet['columns'] or not frame.FID.is_unique:
                raise ValueError(f'Unexpected city table: {path}')
            tables.append(frame)
    return tables, {p.name: files[p.name]['url'] for p in paths}


def city_data():
    (gauges, lines), urls = city_tables([CITY / 'MucNuoc.xls', CITY / 'ThuyHe_line.xls'])
    points = gauges[['tenTram', 'kinhDo', 'viDo']].drop_duplicates().set_index('tenTram')
    if not points.index.is_unique or set(points.index) != {name for name, _ in STATIONS.values()}:
        raise ValueError('Ambiguous station coordinates')
    attributes = defaultdict(list)
    for row in lines.itertuples():
        name = unicodedata.normalize('NFC', row.Ten.strip()).casefold()
        if not name:
            continue
        attributes[name].append(dict(fid=row.FID, district=row.ViTri.strip(), start=row.DiemDau.strip(), end=row.DiemCuoi.strip()))
    return points, attributes, urls


def network(points, output=CACHE):
    parts = gpd.read_file(WATER).to_crs(METRIC_CRS).explode(ignore_index=True)
    parts['name'] = parts.name.str.normalize('NFC').str.strip()
    keep = parts.is_valid & ~parts.is_empty & parts.name.str.match(r'(?i)^(?:(?:sông|kênh|rạch|tắc)\s+|(?:r|k|sg)\.)\S', na=False)
    water = parts[keep].copy()
    water['part'] = water.index
    water = water.reset_index(drop=True)
    tree = sh.STRtree(water.geometry.to_numpy())
    edges = defaultdict(set)
    for a, b in tree.query(tree.geometries, predicate='intersects').T:
        if a != b:
            edges[int(a)].add(int(b))
    parts['included'] = keep
    parts['neighbors'] = [[] for _ in range(len(parts))]
    for i, neighbors in edges.items():
        parts.at[water.part.iat[i], 'neighbors'] = sorted(int(water.part.iat[j]) for j in neighbors)
    parts[['osm_id', 'name', 'included', 'neighbors']].rename_axis('part').reset_index().to_parquet(
        output / 'station-network.parquet', index=False)
    gauges, roots = {}, {}
    for station, (label, river) in STATIONS.items():
        lon, lat = points.loc[label].tolist()
        if not (106.29 < lon < 107.08 and 10.3 < lat < 11.21):
            raise ValueError('Gauge outside HCMC')
        point = gpd.GeoSeries([sh.Point(lon, lat)], crs=4326).to_crs(METRIC_CRS).iat[0]
        ids, distances = tree.query_nearest(point, return_distance=True)
        nearest = sorted(map(int, ids))
        if len(nearest) == 1 and distances[0] <= 100 and water.name.iat[nearest[0]] == river:
            roots[station] = nearest[0]
        gauges[station] = dict(name=label, lon=lon, lat=lat, river=river, matched=station in roots,
                               nearest=[water.name.iat[i] for i in nearest], osm=[water.osm_id.iat[i] for i in nearest],
                               distance_m=round(float(distances[0]), 2))
    stats = dict(parts=len(parts), excluded=int((~keep).sum()), invalid=int((~parts.is_valid).sum()),
                 edges=sum(map(len, edges.values())) // 2, crs=METRIC_CRS)
    return water, tree, edges, gauges, roots, stats


def nearest_shores(frame, tree):
    pairs, distances = tree.query_nearest(frame.geometry.to_numpy(), return_distance=True)
    matches = defaultdict(list)
    for (i, j), d in zip(pairs.T, distances):
        matches[int(i)].append((int(j), float(d)))
    return matches


def spatial(frame, water, tree, edges, roots):
    matches = nearest_shores(frame, tree)
    for i, depression in enumerate(frame.relative_depression_m):
        options = sorted(matches[i])
        node, distance = options[0] if options else (None, None)
        reasons, paths = {}, {}
        for station in STATIONS:
            root = roots.get(station)
            if node is None:
                reasons[station] = 'no_geometry'
            elif root is None:
                reasons[station] = 'gauge_water_conflict'
            elif len(options) > 1:
                reasons[station] = 'ambiguous_shore'
            elif distance > 500:
                reasons[station] = 'shore_over_500m'
            elif pd.isna(depression):
                reasons[station] = 'missing_terrain'
            elif root != node and root not in edges[node]:
                reasons[station] = 'no_direct_connection'
            else:
                route = [node] if root == node else [node, root]
                paths[station] = [int(water.part.iat[j]) for j in route]
                reasons[station] = 'spatial_candidate'
        candidate = next(iter(paths)) if len(paths) == 1 else None
        yield dict(waterway=water.name.iat[node] if len(options) == 1 else None,
                   shore_m=round(distance, 2) if distance is not None else None,
                   osm_ids=[water.osm_id.iat[j] for j, _ in options], candidate=candidate,
                   path=paths.get(candidate, []), **reasons)


def compare_history(catalog):
    log = pd.read_parquet(OBS)
    log = log[log.target == 1].drop_duplicates('evidence_id').set_index('evidence_id')
    data = pd.read_parquet(PEAKS)
    peaks = data[data.extreme == 'peak'].drop_duplicates(['station_id', 'observed_at_local', 'level_m'])
    seen, rows = set(), []
    for site, entry in catalog.items():
        for ref in entry.get('history', []):
            r = log.loc[ref['id']]
            geom = sh.from_wkt(r.location_wkt_wgs84)
            if (geom.geom_type not in ('Point', 'MultiPoint') or geom.distance(sh.geometry.shape(entry['geometry'])) >= 1e-8
                    or str(r.local_date) != ref['date'] or r.slot_id != ref['slot'] or r.source_ref != ref['source']):
                raise ValueError(f'Observation mismatch: {ref["id"]}')
            start, end = r.observed_start_local, r.observed_end_local
            if pd.isna(start) or pd.isna(end):
                start = pd.Timestamp(r.local_date, tz='Asia/Ho_Chi_Minh') + pd.Timedelta(hours=3 * int(r.slot_id))
                end = start + pd.Timedelta(hours=3)
            key = (site, r.event_group_id, start, end)
            if key in seen:
                continue
            if end < start:
                raise ValueError('Inverted observation interval')
            seen.add(key)
            for station in STATIONS:
                values = peaks[peaks.station_id == station]
                times = values.observed_at_local
                gap = (start - times).clip(lower=pd.Timedelta(0)) + (times - end).clip(lower=pd.Timedelta(0))
                best = values[(gap == gap.min()) & (gap <= pd.Timedelta(hours=3))]
                matches = [dict(at=p.observed_at_local.isoformat(), level_m=p.level_m, source=p.source_ref,
                                issued=p.issued_at_local.isoformat(),
                                lag_minutes=[round((t-p.observed_at_local).total_seconds()/60, 2) for t in (start, end)])
                           for p in best.itertuples()]
                rows.append(dict(site=site, event=r.event_group_id, observation=ref, start=start.isoformat(),
                                 end=end.isoformat(), station=station, peaks=matches,
                                 status='no_measured_peak_within_3h' if not matches else 'tie' if len(matches) > 1 else 'matched'))
    return rows


def build():
    paths = [OUT / 'sites.json', OUT / 'catalog.json', CITY / 'MucNuoc.xls', CITY / 'ThuyHe_line.xls',
             WATER, BULLETIN, SEGMENTS, OBS, PEAKS]
    hashes = {p.name: digest(p) for p in paths}
    if (hashes[WATER.name] != 'd51cb71b184405199358dd0f1d514519f4ceb2d0924a3f63b662dd586b95bba6'
            or hashes[BULLETIN.name] != '74bdc3b22439bee42a4238bc9cc4f4dfeef1620aef2cfd51c6ffada3c67cb935'
            or hashes[SEGMENTS.name] != json.loads((OUT / 'model.json').read_text())['segments_sha256']):
        raise ValueError('Review changed hydrography, bulletin or ML segments')
    points, attributes, urls = city_data()
    urls[WATER.name] = 'https://doi.org/10.23708/8Y16HU'
    urls[BULLETIN.name] = 'https://www.phongchonglutbaotphcm.gov.vn/phocadownload/2025/11-2025/HCMC_TVHN_20251107.pdf'
    water, tree, edges, gauges, roots, stats = network(points)
    segments = gpd.read_parquet(SEGMENTS)
    if segments.crs != METRIC_CRS or not segments.segment.is_unique or segments.geometry.isna().any():
        raise ValueError('Invalid segment layer')
    spatial_rows = pd.DataFrame(spatial(segments, water, tree, edges, roots))
    spatial_rows['segment'] = segments.segment.to_numpy()
    spatial_rows['relative_depression_m'] = segments.relative_depression_m.to_numpy()
    spatial_rows.to_parquet(CACHE / 'station-segments.parquet', index=False)
    sites = json.loads((OUT / 'sites.json').read_text())
    catalog = {r['site_id']: r for r in json.loads((OUT / 'catalog.json').read_text())['entries']}
    entries = [catalog[s['site_id']] for s in sites]
    frame = gpd.GeoDataFrame({'relative_depression_m': [r.get('terrain', {}).get('relative_depression_m') for r in entries]},
                             geometry=[sh.geometry.shape(s['geometry']) if s['geometry'] else None for s in sites],
                             crs=4326).to_crs(METRIC_CRS)
    reviews = {}
    for site, entry, row in zip(sites, entries, spatial(frame, water, tree, edges, roots), strict=True):
        if site['geometry'] != entry.get('geometry'):
            raise ValueError('Site geometry mismatch')
        candidate = row['candidate'] if site['active'] and site['tide_sensitive'] else None
        reviews[site['site_id']] = dict(**row, revision=site['revision'], station=candidate,
            status='estimated' if candidate else 'unknown', terrain=entry.get('terrain'),
            sensitive=site['tide_sensitive'] is True, city_matches=attributes.get((row['waterway'] or '').casefold(), []))
    history = compare_history({s: catalog[s] for s in reviews})
    stats.update(segments=len(segments), spatial_candidates=int(spatial_rows.candidate.notna().sum()),
                 sites=Counter(r['status'] for r in reviews.values()), events=len({r['event'] for r in history}),
                 comparisons=Counter(r['status'] for r in history))
    report = OUT / 'stations-v51.json'
    result = dict(sha256=hashes, sources=urls, gauges=gauges, stats=stats, reviews=reviews)
    if report.exists():
        previous = json.loads(report.read_text())
        reviewed_at = previous.pop('reviewed_at')
        if previous != result:
            raise ValueError('Review changed: allocate a new station revision before import')
    else:
        reviewed_at = datetime.now(timezone.utc).isoformat(timespec='milliseconds')
    save(OUT / 'station-history-v51.json', history)
    save(report, dict(reviewed_at=reviewed_at, **result))
    print(stats, {s: r['station'] for s, r in reviews.items() if r['station']})


if __name__ == '__main__':
    build()
