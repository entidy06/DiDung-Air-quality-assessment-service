"""Audit CSGT entries against the archived OSM network and V15 cells."""
import json
import hashlib
import re
from collections import Counter, defaultdict
from datetime import datetime, timezone

import geopandas as gpd
import numpy as np
import pandas as pd
import requests
import shapely as sh
from bs4 import BeautifulSoup
from shapely.geometry import mapping, shape

from flood_inputs import CSGT, REPORT, ROOT, digest, save
from hcm_old_cell_lookup import METRIC_CRS, name_key, read_grid, read_roads
from hcm_old_flood_history import EvidenceLocator

DATA = ROOT / 'data'
V15 = DATA / 'processed/hcm_old_zone_review_v15'
OUT = REPORT / 'flood-watch-v5'
CACHE = ROOT / 'reports/flood-watch-v5'
OSM = DATA / 'raw/osm/hcm_old_roads.overpass.json'
GRID = DATA / 'interim/cell_lookup.gpkg'
TERRAIN = ['relative_depression_m', 'distance_to_named_waterway_m']
# Reviewed against source text, same-level nodes and ward polygons. Pin input revisions below.
REVIEWED = {'R2', 'CSGT-rain-10', 'CSGT-rain-16', 'CSGT-rain-27', 'CSGT-rain-30', 'CSGT-rain-32',
            'CSGT-rain-33', 'CSGT-rain-35', 'CSGT-rain-39', 'CSGT-rain-51', 'CSGT-rain-71',
            'CSGT-tide-06', 'CSGT-tide-09', 'CSGT-tide-37'}
PILOTS = {'Ngã tư Bảy Hiền': 'R1', 'Giao lộ Tố Hữu - Mai Chí Thọ': 'R2',
          'Đường Huỳnh Tấn Phát - Phú Thuận': 'R3', 'Bờ kè Lô F, cư xá Thanh Đa (phường Bình Quới)': 'T1',
          'Đường Trần Xuân Soạn, từ Huỳnh Tấn Phát đến Lâm Văn Bền': 'T2',
          'Giao lộ Nguyễn Thị Thập - Tân Mỹ': 'T3'}


def source():
    path = CACHE / 'csgt.html'
    meta = OUT / 'source.json'
    if not path.exists():
        response = requests.get(CSGT, timeout=25)
        response.raise_for_status()
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(response.content)
        save(meta, dict(url=CSGT, received_at=datetime.now(timezone.utc).isoformat(), sha256=digest(path)))
    if digest(path) != json.loads(meta.read_text())['sha256']:
        raise ValueError('CSGT snapshot changed')
    soup = BeautifulSoup(path.read_bytes(), 'html.parser', from_encoding='utf-8')
    return [' '.join(p.stripped_strings) for p in soup.select('p') if not p.find('p')]


def entries(lines):
    group = parent = None
    counts = Counter()
    for line in lines:
        if line.startswith(('83 điểm ngập do mưa', '39 điểm ngập do triều')):
            group, parent = ('rain' if line.startswith('83') else 'tide'), None
            continue
        if group and line.startswith('*'):
            break
        if not group or not line.startswith(('-', '+')):
            continue
        text = line[1:].strip().rstrip('.')
        if line.startswith('-'):
            parent = None
            if text.endswith(':'):
                parent = text[:-1]
                continue
        elif not parent:
            raise ValueError(f'Orphan subitem: {line}')
        counts[group] += 1
        key = PILOTS.get(text, f'CSGT-{group}-{counts[group]:02d}')
        area = re.search(r'(?:phường|xã) [^,)]+', text)
        direction = re.search('hướng [^).]+', text, re.I)
        body = re.split(r'\s*\(|, hướng ', text)[0]
        road = parent or body.split(',')[0]
        anchors = []
        section = re.search(r'(?:^|, )(?:đoạn |hướng |nhánh )?từ (.+?) (?:đến|về|ra) (.+)', body, re.I)
        if section:
            anchors = [re.sub('^giao lộ ', '', s, flags=re.I) for s in section.groups()]
        elif ',' not in body and re.search(' - | với ', body):
            road, other = re.split(' - | với ', re.sub('^Giao (?:lộ )?', '', body), maxsplit=1)
            anchors = [other]
        elif parent and body.startswith('Giao '):
            anchors = [body[5:]]
        yield dict(site_id=key, group=group, raw=line, parent=parent, road=road, anchors=anchors,
                   area=area[0] if area else None, direction=direction[0] if direction else None)


def network():
    roads, snapshot = read_roads(OSM)
    grid, city, clipped = read_grid(GRID)
    cells = pd.read_parquet(V15 / 'cell_features.parquet').set_index('cell_id').loc[grid.cell_id]
    if not np.array_equal(cells.weather_zone_id, grid.weather_zone_id):
        raise ValueError('Grid and V15 zones differ')
    grid[TERRAIN] = cells[TERRAIN].to_numpy()
    grid.loc[cells.cell_quality.ne('ready').to_numpy(), TERRAIN] = np.nan
    return roads, snapshot, grid, city, clipped


def junctions():
    nodes = defaultdict(dict)
    for w in json.loads(OSM.read_bytes())['elements']:
        tags = w['tags']
        if tags.get('layer', '0') != '0' or tags['highway'] in ('construction', 'proposed', 'proposal'):
            continue
        for node, p in zip(w['nodes'], w['geometry'], strict=True):
            nodes[name_key(tags['name'])][node] = (p['lon'], p['lat'])
    return nodes


def locate(row, nodes, locator, city):
    road, anchors = name_key(row['road']), row['anchors']
    if row['parent'] in ('Quốc lộ 51', 'Đường ĐT744') or row['area'] == 'xã Long Hải':
        return 'outside_old_city'
    if row['site_id'] == 'R1':
        # Named junction, not the nearby street also called Bảy Hiền.
        arms = ['lý thường kiệt', 'cách mạng tháng tám', 'hoàng văn thụ', 'trường chinh']
        pts = {n: nodes[a][n] for i, a in enumerate(arms) for b in arms[i+1:]
               for n in nodes[a].keys() & nodes[b].keys()}
        row['arms'] = arms
        near = {n: p for n, p in pts.items() if all(any(k in nodes[a] and sh.Point(p).distance(sh.Point(q)) < .0005
                                                       for k, q in pts.items()) for a in arms)}
        row['candidate_nodes'] = sorted(near)
        return 'verify_landmark'
    if not anchors:
        return 'missing_extent' if road in nodes else 'verify_landmark'
    shared = [sorted(nodes[road].keys() & nodes[name_key(a)].keys()) for a in anchors]
    row['shared_nodes'] = shared
    if not all(shared):
        return 'missing_anchor'
    if len(anchors) == 1:
        points = sh.MultiPoint([nodes[road][k] for k in shared[0]])
        if not city.covers(points):
            return 'outside_or_crosses_boundary'
        metric = gpd.GeoSeries([points], crs=4326).to_crs(METRIC_CRS).iat[0]
        if metric.convex_hull.length > 180:
            return 'multiple_junctions'
        node = min(shared[0], key=lambda k: sh.Point(nodes[road][k]).distance(points.centroid))
        row['anchor_node'] = node
        geom = sh.Point(nodes[road][node])
    else:
        if any(len(keys) != 1 for keys in shared):
            return 'multiple_endpoints'
        result = locator.locate(dict(mode='segment', road=road, anchors=anchors))[0]
        if result['location_method'] != 'bounded_reported_segment':
            return 'ambiguous_section'
        geom = sh.from_wkt(result['location_wkt_wgs84'])
        if not city.covers(geom) or any(geom.boundary.distance(sh.Point(nodes[road][keys[0]])) > 1e-7 for keys in shared):
            return 'check_endpoints_or_boundary'
    row['geometry'] = mapping(geom)
    return 'candidate'


def enrich(row, locator, history):
    geom = shape(row['geometry'])
    metric = gpd.GeoSeries([geom], crs=4326).to_crs(METRIC_CRS).iat[0]
    ids = locator.tree.query(metric, predicate='intersects')
    if geom.geom_type == 'LineString':
        weights = sh.length(sh.intersection(locator.cells[ids], metric))
        ids, weights = ids[weights > 0], weights[weights > 0]
        if abs(weights.sum() - metric.length) > .1:
            raise ValueError('Incomplete segment coverage')
    else:
        weights = np.ones(len(ids))
    cells = locator.grid.iloc[ids]
    row['cells'] = cells.cell_id.tolist()
    zones = cells.weather_zone_id.unique()
    row['zone_id'] = zones[0] if len(zones) == 1 else None
    if len(cells) and cells[TERRAIN].notna().all().all():
        row['terrain'] = dict(zip(TERRAIN, np.average(cells[TERRAIN], axis=0, weights=weights).tolist()))
    row['history'] = [dict(id=r.evidence_id, date=str(r.local_date), slot=int(r.slot_id), source=r.source_ref,
                           published=None if pd.isna(r.published_as_reported) else r.published_as_reported)
                      for r in history if r.geom.geom_type in ('Point', 'MultiPoint') and geom.distance(r.geom) < 1e-8]


def build():
    rows = list(entries(source()))
    counts = Counter(r['group'] for r in rows)
    print('CSGT', counts)
    if counts != {'rain': 83, 'tide': 39} or len({r['site_id'] for r in rows}) != 122:
        raise ValueError('Review source structure before publishing')
    text = json.dumps([(r['group'], r['parent'], r['raw']) for r in rows]).encode()
    if (hashlib.sha256(text).hexdigest() != 'e4859979d8cd184f5950bbd86b56a05708f0fc8ce126f1a4f2d45a36e51060c5'
            or digest(OSM) != '619bc072d057074eb3f948ba18f81a3bf3935debf64b023f1cd85a338fc95975'
            or digest(GRID) != '53d0a8f8da86587fdf994f26351b7d09ec017cd1b7759f9fa2ead49a38ad9e12'):
        raise ValueError('Review changed catalogue or geography before publication')
    roads, snapshot, grid, city, clipped = network()
    locator = EvidenceLocator(grid, clipped, roads, DATA / 'raw/boundaries/hcm_wards_2025.geojson')
    nodes = junctions()
    sites = {s['site_id']: s for s in json.loads((REPORT / 'flood-watch-v4/sites.json').read_text())}
    history = pd.read_parquet(V15 / 'flood_observation_log.parquet')
    history = history[(history.target == 1) & history.location_wkt_wgs84.notna()].drop_duplicates('evidence_id')
    history['geom'] = sh.from_wkt(history.location_wkt_wgs84.to_numpy())
    observations = list(history.itertuples())
    for row in rows:
        row['status'] = locate(row, nodes, locator, city)
        site = sites.get(row['site_id'])
        if site and site['geometry']:
            row.update(status='reviewed', geometry=site['geometry'], anchor_node=site['evidence']['anchor_node'])
        if 'geometry' in row:
            enrich(row, locator, observations)
            if site and site['geometry'] and row['zone_id'] != site['zone_id']:
                raise ValueError('Pilot zone changed')
            if not row['zone_id']:
                row['status'] = 'multiple_zones'
        if row['site_id'] in REVIEWED:
            if row['status'] != 'candidate':
                raise ValueError(f"Review required: {row['site_id']}")
            row['status'] = 'reviewed'
            road = row['road'].removeprefix('Đường ')
            anchors = row['anchors']
            xy = row['geometry']['coordinates']
            x, y = xy if len(anchors) == 1 else xy[len(xy)//2]
            sites[row['site_id']] = dict(site_id=row['site_id'], revision=2 if site else 1,
                street_name=site['street_name'] if site else road,
                display_name=site['display_name'] if site else road + ' · ' + ' – '.join(anchors),
                from_name=anchors[0] if len(anchors) == 2 else None, to_name=anchors[1] if len(anchors) == 2 else None,
                geometry=row['geometry'], anchor_lon=x, anchor_lat=y, zone_id=row['zone_id'], active=True,
                rain_sensitive=True if row['group'] == 'rain' else None,
                tide_sensitive=True if row['group'] == 'tide' else None, station_links=[],
                reviewed_at='2026-12-13T23:03:00+07:00', evidence=dict(source=CSGT, known_from='2026-10-07',
                osm=snapshot, anchor_node=row.get('anchor_node'), cells=row['cells'], review='CSGT + OSM + wards + V15'))
    if not set(sites) <= {r['site_id'] for r in rows}:
        raise ValueError('Missing pilot entry')
    print(Counter(r['status'] for r in rows))
    save(OUT / 'catalog.json', dict(source=CSGT, osm=snapshot, counts=counts, entries=rows))
    save(OUT / 'sites.json', list(sites.values()))


if __name__ == '__main__':
    build()
