"""V5.7: preserve observed positives; unlabeled is a lazy anti-join, never dry."""
import hashlib
import json
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import pyarrow.parquet as pq
import shapely as sh

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / 'reports/flood-watch-v5'
OUT = CACHE / 'v57'
GROUND = CACHE / 'v57-sources/groundsource.parquet'
ADM = ROOT / 'data/raw/boundaries/gadm41_VNM_1.json.zip'
SOUTH = 'HồChíMinh BìnhDương BìnhPhước TâyNinh ĐồngNai BàRịa-VũngTàu LongAn TiềnGiang ĐồngTháp AnGiang KiênGiang CầnThơ HậuGiang VĩnhLong BếnTre TràVinh SócTrăng BạcLiêu CàMau'.split()
KEY = ['segment', 'local_date', 'slot_id']
ZONE = ['zone', *KEY[1:]]


def digest(path, algorithm='sha256'):
    with path.open('rb') as f:
        return hashlib.file_digest(f, algorithm).hexdigest()


def baseline():
    files = {'segments.parquet': '544aa0d64ec6fac31ab789e05729ea88f426d4b635386499d08d3be77ddb7807',
             'v55/manifest.json': '58dd44e17c31a38b228b07f03bf1d504da0a633a7d686789bb2e400a600f3388',
             'v56/manifest.json': '44e942c1e61d5ed425aac702e38fd6a659131966e039aa95bf6ad37c348526fc'}
    for version in ('v55', 'v56'):
        manifest = json.loads((CACHE / version / 'manifest.json').read_bytes())
        for name, sha in manifest['sha256'].items():
            files[f'{version}/{name}' + ('.parquet' if version == 'v55' else '')] = sha
    for name, sha in files.items():
        if digest(CACHE / name) != sha:
            raise ValueError(f'Changed baseline: {name}')
    return files


def normalize(roads):
    d = pd.read_parquet(CACHE / 'v56/evidence.parquet')
    positive = d.status.eq('accepted')
    dry = d.observed_state.eq('dry_at_observation')
    known = positive | dry | d.status.eq('support_same_key')
    start, end = d.observed_start_local, d.observed_end_local
    point = known & start.notna() & (end.eq(start) | end.isna())
    d['normalized_slot'] = d.slot_id.fillna(start.dt.hour // 3)
    offset = (start - start.dt.normalize()).dt.total_seconds() / 60 - 180 * d.normalized_slot.astype(float)
    if not (offset[known & start.notna()].between(0, 180, inclusive='left').all()
            and start[positive].dt.date.eq(d.local_date[positive]).all()):
        raise ValueError('Inconsistent local slot')
    d['centrality_linear'] = (2 * np.minimum(offset, 180-offset) / 180).where(point)
    d['centrality_quadratic'] = (4 * offset * (180-offset) / 180**2).where(point)
    # V5.6 time ranges bracket uncertain observations, not continuous monitoring.
    d['temporal_coverage'] = np.where(point, 0., np.nan)
    geo = gpd.GeoSeries.from_wkt(d.location_wkt_wgs84.replace('', None), crs=4326).to_crs(32648)
    line = geo.geom_type.eq('LineString') & d.segment.notna()
    length = d.segment.map(roads.set_index('segment').length)
    d['mapped_fraction'] = (geo.length / length).where(line).clip(upper=1)
    d['spatial_coverage'] = d.mapped_fraction.where(d.location_method.eq('bounded_reported_segment'))
    d['source_confidence'] = np.select([d.photo_sha256.notna(), d.article_sha256.notna()],
                                       ['archived_photo', 'archived_article'], 'reference_only')
    d['location_confidence'] = np.select([d.segment.notna() & geo.geom_type.eq('Polygon'), d.segment.notna(),
                                          geo.notna()], ['unique_frontage', 'unique_segment', 'unresolved'], 'unknown')
    d['label_type'] = np.select([positive, dry, d.status.eq('support_same_key'), d.observed_state.eq('flooded')],
                                ['positive', 'weak_dry', 'duplicate_support', 'weak_flood'], 'excluded')
    d['label_confidence'] = np.select([positive & d.time_basis.eq('bounded'), positive, dry],
                                      ['context_time', 'timed_positive', 'insufficient'], 'unassigned')
    p = d[positive].copy()
    p['fold_month'] = pd.to_datetime(p.local_date).dt.month
    old = pd.read_parquet(CACHE / 'v56/labels.parquet')
    if (p.duplicated(KEY).any() or not p.target.eq(1).all() or d.target[~positive].notna().any()
            or p.groupby('event_id').fold_month.nunique().max() != 1
            or len(p.merge(old, on=KEY+['evidence_id', 'event_id'], validate='1:1')) != len(p) or len(p) != 34):
        raise ValueError('Changed V5.6 positive set or event leakage')
    p.to_parquet(OUT / 'positive.parquet', index=False)
    d[~positive].to_parquet(OUT / 'weak.parquet', index=False)
    return p, d.label_type.value_counts().to_dict()


def unlabeled_day(day):
    """Read only one date's segment × slot keys. Target intentionally nullable."""
    w = pd.read_parquet(CACHE / 'v55/weather.parquet', columns=ZONE, filters=[('local_date', '=', day)])
    r = pd.read_parquet(CACHE / 'v55/road.parquet', columns=['segment', 'zone'])
    p = pd.read_parquet(OUT / 'positive.parquet', columns=KEY, filters=[('local_date', '=', day)])
    u = r.merge(w, on='zone').merge(p, on=KEY, how='left_anti', validate='1:1')
    if len(u) + len(p) != len(r) * 8:
        raise ValueError('Missing or duplicate keys')
    return u.assign(target=pd.Series(pd.NA, index=u.index, dtype='Int8'), label_type='unlabeled')


def groundsource(roads, p):
    if digest(GROUND, 'md5') != 'abd508a8a061b2947a8754c1bde613f4':
        raise ValueError('Groundsource v2 MD5 mismatch')
    adm = gpd.read_file(ADM).to_crs(4326)
    if len(adm) != 63 or len(adm[adm.NAME_1.isin(SOUTH)]) != 19:
        raise ValueError('Expected pre-merger boundaries')
    bounds = sh.box(*adm.total_bounds)
    parts = []
    source = pq.ParquetFile(GROUND)
    for batch in source.iter_batches(batch_size=16000):
        frame = batch.to_pandas()
        geom = sh.from_wkb(frame.pop('geometry').to_numpy())
        keep = sh.intersects(geom, bounds)
        parts.append(gpd.GeoDataFrame(frame[keep], geometry=geom[keep], crs=4326))
    candidates = pd.concat(parts, ignore_index=True)
    point = candidates.geometry.representative_point()
    matches = gpd.sjoin(gpd.GeoDataFrame(geometry=point), adm[['NAME_1', 'geometry']], predicate='within')
    if matches.index.has_duplicates:
        raise ValueError('Ambiguous province assignment')
    vn = candidates.loc[matches.index].copy()
    vn['province'] = matches.NAME_1
    vn['south'] = vn.province.isin(SOUTH)
    vn['label_type'] = 'weak_area_day'
    vn['target'] = pd.Series(pd.NA, index=vn.index, dtype='Int8')
    if vn.uuid.duplicated().any() or not (vn.flood_start_date <= vn.flood_end_date).all():
        raise ValueError('Invalid event keys or dates')
    vn.sort_values('uuid').to_parquet(OUT / 'groundsource-vn.parquet', index=False)
    south = vn[vn.south]
    city = south[south.province.eq('HồChíMinh')]
    period = city[(city.flood_start_date <= '2025-11-30') & (city.flood_end_date >= '2025-09-01')]
    regional = south[(south.flood_start_date <= '2025-11-30') & (south.flood_end_date >= '2025-09-01')]
    # Check *all* nearby polygons, even if their representative point is outside HCMC.
    lines = roads.set_index('segment').to_crs(4326).geometry
    pairs = []
    for row in p.itertuples():
        date = row.local_date.isoformat()
        same = candidates[(candidates.flood_start_date <= date) & (candidates.flood_end_date >= date)]
        for match in same[same.intersects(lines[row.segment])].itertuples():
            pairs.append((row.evidence_id, match.uuid, match.english_location_name, match.area_km2))
    hits = pd.DataFrame(pairs, columns=['evidence_id', 'uuid', 'location', 'area_km2'])
    hits.to_csv(OUT / 'possible-overlap.csv', index=False)
    review = regional[['uuid', 'province', 'english_location_name', 'location_type', 'flood_start_date',
                       'flood_end_date', 'area_km2', 'earliest_publish_date', 'latest_publish_date']].copy()
    review['possible_overlap'] = review.uuid.isin(hits.uuid)
    review.sort_values(['province', 'flood_start_date', 'uuid']).to_csv(OUT / 'south-review.csv', index=False)
    return dict(doi='10.5281/zenodo.24553440', license='CC BY 4.0', sha256=digest(GROUND), adm=digest(ADM),
                global_rows=source.metadata.num_rows, vietnam=len(vn), south=len(south), hcm=len(city),
                by_province=south.province.value_counts().to_dict(), city_types=city.location_type.value_counts().to_dict(),
                city_period=len(period), south_period=len(regional), city_routes=int(period.location_type.eq('ROUTE').sum()),
                city_median_km2=float(city.area_km2.median()),
                overlap_pairs=len(hits), overlap_positives=hits.evidence_id.nunique(), overlap_uuids=hits.uuid.nunique())


def build():
    OUT.mkdir(exist_ok=True)
    inputs = baseline()
    roads = gpd.read_parquet(CACHE / 'segments.parquet')
    p, counts = normalize(roads)
    weather = pd.read_parquet(CACHE / 'v55/weather.parquet')
    days = sorted(weather.local_date.unique())
    if (weather.duplicated(ZONE).any() or weather.groupby('zone').size().ne(len(days)*8).any()
            or not set(roads.zone) <= set(weather.zone) or len(p.merge(weather, on=ZONE, validate='m:1')) != len(p)):
        raise ValueError('Incomplete grid')
    for day in (days[0], p.local_date.mode()[0], days[-1]):
        u = unlabeled_day(day)
        if u.target.notna().any() or not u.merge(p, on=KEY).empty:
            raise ValueError('PU partition overlap')
    stats = groundsource(roads, p)
    report = dict(inputs=inputs, labels=counts, events=p.event_id.nunique(), positive=len(p), negative=0,
                  unlabeled=len(roads)*len(days)*8-len(p), class_prior=None, groundsource=stats,
                  timed=int(p.centrality_linear.count()), spatial=int(p.spatial_coverage.count()),
                  sha256={f.name: digest(f) for f in sorted(OUT.glob('*')) if f.suffix in ('.parquet', '.csv')})
    text = json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False)
    (OUT / 'manifest.json').write_text(text+'\n')
    print(text)


if __name__ == '__main__':
    build()
