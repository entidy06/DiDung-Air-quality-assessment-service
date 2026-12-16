"""V5.2 offline spatial evidence. A path is not a hydraulic model."""
import json
from collections import Counter, deque
from datetime import datetime, timezone
from hashlib import sha256

import geopandas as gpd
import pandas as pd
import requests
import shapely as sh

from flood_stations_v51 import (BULLETIN, CACHE, CITY, METRIC_CRS, OUT, SEGMENTS, STATIONS, WATER,
                                city_data, city_tables, digest, nearest_shores, network, save)

LOCAL = CACHE / 'v52'
GAZETTES = {
    '47734.pdf': dict(decision='254/QĐ-UBND', date='2025-01-17', page=53, row=8,
        url='https://congbao.hochiminhcity.gov.vn/DKC.MFiles.CB/Gazette/DownLoadFileResult/47734',
        sha256='02801aa3acce48e7df9fc9d3a520676f101499866960e2328d9814998e678e1e'),
    '993.pdf': dict(decision='993/QĐ-UBND', date='2025-03-14', page=8, row=43,
        url='https://congbao.hochiminhcity.gov.vn/cong-bao/van-ban/quyet-dinh/so/993-qd-ubnd/ngay/14-03-2025/tai-ve/47820',
        sha256='005d287e67d5372b43ef56107646c02c353dfca81ae6abb90f3155ae78b68f98'),
}
OPERATION = 'https://hdnd.hochiminhcity.gov.vn/tin-tuc/tin-tong-hop/tphcm-van-hanh-he-thong-ngan-trieu-sau-10-nam-cho-doi'
START = '2026-11-25'


def sources():
    for name, source in GAZETTES.items():
        path = LOCAL / name
        if not path.exists():
            response = requests.get(source['url'], timeout=30)
            response.raise_for_status()
            if sha256(response.content).hexdigest() != source['sha256']:
                raise ValueError(f'Review new gazette: {name}')
            path.write_bytes(response.content)
        if digest(path) != source['sha256']:
            raise ValueError(f'Gazette mismatch: {name}')
    base = OUT / 'stations-v51.json'
    history = OUT / 'station-history-v51.json'
    if (digest(base) != '07554ad21ba8ccb65aa4806333351de4ebbe6deca6df52161b67c843362db3a4' or
            digest(history) != '607053d89133f2853b147b638b0cda962a5b9f87f1080c2c79b059f2d7201403'):
        raise ValueError('V5.1 evidence changed')
    prior = json.loads(base.read_text())
    paths = [OUT / 'sites.json', OUT / 'catalog.json', WATER, BULLETIN, SEGMENTS, CITY / 'MucNuoc.xls', CITY / 'ThuyHe_line.xls']
    hashes = {p.name: digest(p) for p in paths}
    if any(prior['sha256'][k] != v for k, v in hashes.items()):
        raise ValueError('V5.1 geography or source changed')
    hashes.update({p.name: digest(p) for p in [base, history, CITY / 'CongDap.xls', CITY / 'DeBao_BoBao.xls']})
    return prior, json.loads(history.read_text()), hashes


def infrastructure():
    (gates, levees), urls = city_tables([CITY / 'CongDap.xls', CITY / 'DeBao_BoBao.xls'])
    if (len(gates), len(levees)) != (3707, 1365):
        raise ValueError('Review changed infrastructure inventory')
    gates['location_status'] = 'missing_xy'
    gates.loc[(gates.toaDoX > 0) & (gates.toaDoY > 0), 'location_status'] = 'unknown_crs'
    levees['location_status'] = 'description_only'
    counts = {}
    for name, frame in [('CongDap', gates), ('DeBao_BoBao', levees)]:
        text = frame.diaDiem + ' ' + (frame.viTri if name == 'DeBao_BoBao' else '')
        frame['mentions_area'] = text.str.normalize('NFC').str.contains(r'\b(?:nhà bè|quận\s*7|q\.?\s*7)\b', case=False)
        counts[name] = dict(total=len(frame), area_mentions=int(frame.mentions_area.sum()),
                            location=Counter(frame.location_status), local=Counter(frame[frame.mentions_area].location_status))
        frame.to_parquet(LOCAL / f'{name}.parquet', index=False)
    control = levees.set_index('FID').loc[491]
    if control.tenKenhMuo.strip() != 'Kênh Tẻ' or 'cầu Tân Thuận' not in control.viTri or 'triều' not in control.mucTieuNhi:
        raise ValueError('Review Kênh Tẻ control')
    return dict(sources=urls, inventory=counts, control=dict(file='DeBao_BoBao.xls', fid=491, osm_id='51254525',
                description=control.viTri, purpose=control.mucTieuNhi, gate_state=None),
                operation=dict(start=START, published='2026-11-26', source=OPERATION))


def routes(root, edges):
    # Breadth-first layers count all equal-length shortest paths before expanding children.
    paths, counts, queue = {root: [root]}, Counter({root: 1}), deque([root])
    while queue:
        node = queue.popleft()
        if len(paths[node]) == 4:
            continue
        for other in sorted(edges[node]):
            if other not in paths:
                paths[other] = [other, *paths[node]]
                queue.append(other)
            if len(paths[other]) == len(paths[node]) + 1:
                counts[other] += counts[node]
    return paths, counts


def route_table(water, edges, roots):
    table = {}
    for station, root in roots.items():
        paths, counts = routes(root, edges)
        for node, path in paths.items():
            if path[-1] != root or any(b not in edges[a] for a, b in zip(path, path[1:])):
                raise ValueError('Disconnected route')
            ids = [water.osm_id.iat[j] for j in path]
            table.setdefault(node, {})[station] = dict(parts=[int(water.part.iat[j]) for j in path], osm_ids=ids,
                names=[water.name.iat[j] for j in path], hops=len(path)-1, shortest_count=counts[node],
                kenh_te='51254525' in ids)
    return table


def classify(frame, water, tree, table):
    matches = nearest_shores(frame, tree)
    for i, depression in enumerate(frame.relative_depression_m):
        options = matches[i]
        node, distance = options[0] if len(options) == 1 else (None, None)
        paths = table.get(node, {})
        direct = [s for s, route in paths.items() if route['hops'] <= 1]
        if not options:
            reason = 'no_geometry'
        elif len(options) > 1:
            reason = 'ambiguous_shore'
        elif distance > 500:
            reason = 'shore_over_500m'
        elif pd.isna(depression):
            reason = 'missing_terrain'
        else:
            reason = None
        eligible = reason is None
        if eligible:
            if not paths:
                reason = 'no_route'
            elif len(paths) > 1:
                reason = 'multiple_stations'
            elif next(iter(paths.values()))['shortest_count'] > 1:
                reason = 'multiple_paths'
        yield dict(shore_part=int(water.part.iat[node]) if node is not None else None,
                   waterway=water.name.iat[node] if node is not None else None,
                   shore_m=round(distance, 2) if distance is not None else None,
                   alias_only=direct[0] if eligible and len(direct) == 1 else None,
                   candidate=next(iter(paths)) if not reason else None, reason=reason, routes=paths)


def history_summary(rows, site):
    result = {}
    for station in STATIONS:
        observations = [r for r in rows if r['site'] == site and r['station'] == station]
        result[station] = {}
        for period, after in [('before', False), ('since', True)]:
            group = [r for r in observations if (r['start'][:10] >= START) == after]
            lags = [v for r in group if r['status'] == 'matched' for v in r['peaks'][0]['lag_minutes']]
            result[station][period] = dict(observations=len(group), events=len({r['event'] for r in group}),
                lag_minutes=[min(lags), max(lags)] if lags else None)
    return result


def build():
    LOCAL.mkdir(exist_ok=True, parents=True)
    prior, history, hashes = sources()
    controls = infrastructure()
    points, _, _ = city_data()
    water, tree, edges, gauges, roots, stats = network(points, LOCAL)
    if gauges != prior['gauges'] or set(roots) != {'phu_an'}:
        raise ValueError('Review station locations')
    gauge = gauges['nha_be']
    selected = water[(water.osm_id == '19997528') & (water.name == 'Rạch Dơi - Sông Kinh')]
    if (len(selected) != 1 or gauge['osm'] != ['19997528'] or gauge['river'] != 'Sông Đồng Điền'
            or gauge['distance_m'] > 100 or gauges['phu_an']['osm'] != ['3850169']):
        raise ValueError('Reviewed alias outside scope')
    roots['nha_be'] = int(selected.index[0])
    gauge.update(matched=True, alias='Rạch Dơi - Sông Kinh (Sông Đồng Điền)', evidence=list(GAZETTES))
    table = route_table(water, edges, roots)
    segments = gpd.read_parquet(SEGMENTS)
    if len(segments) != 25681 or not segments.segment.is_unique or segments.crs != METRIC_CRS:
        raise ValueError('Segment inventory mismatch')
    spatial = pd.DataFrame(classify(segments, water, tree, table))
    spatial['segment'] = segments.segment.to_numpy()
    spatial.to_parquet(LOCAL / 'station-segments.parquet', index=False)
    stats.update(segments=len(spatial), baseline=prior['stats']['spatial_candidates'],
                 alias_only=Counter(spatial.alias_only.dropna()), candidates=Counter(spatial.candidate.dropna()),
                 excluded_segments=Counter(spatial.reason.dropna()))
    sites = json.loads((OUT / 'sites.json').read_text())
    previous = prior['reviews']
    if len(sites) != 19 or {s['site_id'] for s in sites} != set(previous):
        raise ValueError('Site inventory mismatch')
    frame = gpd.GeoDataFrame({'relative_depression_m': [(previous[s['site_id']]['terrain'] or {}).get('relative_depression_m')
                                                       for s in sites]}, geometry=[sh.geometry.shape(s['geometry'])
                                                       if s['geometry'] else None for s in sites], crs=4326).to_crs(METRIC_CRS)
    reviews = {}
    for site, row in zip(sites, classify(frame, water, tree, table), strict=True):
        key = site['site_id']
        if row['shore_m'] != previous[key]['shore_m'] or row['waterway'] != previous[key]['waterway']:
            raise ValueError(f'Changed shore: {key}')
        if site['active'] and not site['tide_sensitive']:
            row['reason'] = 'no_tide_evidence'
        station = row['candidate'] if site['active'] and site['tide_sensitive'] else None
        reasons = {s: ('no_route' if s not in row['routes'] and row['shore_part'] is not None
                       else row['reason'] or 'spatial_candidate') for s in STATIONS}
        reviews[key] = dict(**row, revision=site['revision'], station=station, status='estimated' if station else 'unknown',
                            reasons=reasons, history=history_summary(history, key))
    stats['sites'] = Counter(r['status'] for r in reviews.values())
    result = dict(sha256=hashes, sources=prior['sources'], gazettes=GAZETTES, gauges=gauges,
                  infrastructure=controls, stats=stats, reviews=reviews)
    report = OUT / 'stations-v52.json'
    reviewed_at = datetime.now(timezone.utc).isoformat(timespec='milliseconds')
    if report.exists():
        old = json.loads(report.read_text())
        reviewed_at = old.pop('reviewed_at')
        if old != result:
            raise ValueError('Changed evidence: allocate a new revision before publication')
    save(report, dict(reviewed_at=reviewed_at, **result))
    print(stats, {k: r['station'] for k, r in reviews.items() if r['station']})


if __name__ == '__main__':
    build()
