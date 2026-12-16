"""Reviewed flood presence, not inferred absences. Preserve rejected and supporting records."""
import hashlib
import json
from pathlib import Path

import geopandas as gpd
import pandas as pd
import shapely as sh
from bs4 import BeautifulSoup
from PIL import Image

from flood_features_v55 import CACHE, DEST, KEY, METRIC_CRS, OSM, OUT, RAIN, TZ, V15, digest, load, save
from flood_rank_v53 import EXTRA, SPLIT
from hcm_old_cell_lookup import read_roads

PILOT = V15.parent / 'pilot_flood_labels_500m_v2/evidence_index.parquet'
ARCHIVE = CACHE / 'v56-sources'
RESULT = CACHE / 'v56'
LABEL = ['segment', 'local_date', 'slot_id']
TXS = 'trần xuân soạn'
REVIEW = {
    **EXTRA, 'HOT-0910-TXS': TXS, 'P500-LEAD-0910-TT2': TXS, 'HOT-1119-TXS': TXS,
    'NEWS-1105-TXS-TT1': TXS, 'PUB-1106-TXS': TXS, 'HOT-1106-PHL': 'phạm hữu lầu',
    'MAP-1003-NVQ-548': 'nguyễn văn quá', 'NEWS-1008-LVL-FM105A': 'lê văn lương',
    'NEWS-1008-QH-GATE3-DT': 'quốc hương', 'NEWS-1012-TNV-HEM218': 'hẻm 218 đường tô ngọc vân',
    'NEWS-1023-PD-PHA': 'phú định', 'NEWS-1028-NTS-BV175': 'nguyễn thái sơn',
    'NEWS-1112-GA-DHQG': 'song hành xa lộ hà nội', 'PHOTO-0910-QL50-GPS': 'quốc lộ 50',
    'PHOTO-1024-PTH-2792': 'hẻm 2792 phạm thế hiển', 'PRESS-1108-DT158': 'ðề thám',
    'P500V2-1108-THD96': 'trần hưng đạo', 'P500V2-1108-BV-102': 'bùi viện',
    'P500V2-1108-BV-36': 'bùi viện', 'P500-PRESS-1108-3T2-163': '3 tháng 2',
    'TN-1104-LTT': 'lê thánh tôn', 'TN-1104-PNL': 'phạm ngũ lão', 'TN-1104-NAN': 'nguyễn an ninh',
}
# Attribution in the reporting, never a training input or a causal conclusion.
TIDE = {'NEWS-1021-TXS-TT1', 'HOT-1022-TXS', 'NEWS-1023-PD-PHA', 'PHOTO-1024-PTH-2792',
        'NEWS-1105-TXS-TT1', 'PUB-1106-TXS', 'HOT-1106-PHL', 'IRD24-1106-PHL-295-HTP',
        'IRD44-1106-D1-ERA', 'P500-LEAD-0910-TT2', 'HOT-0910-TXS', 'HOT-1119-TXS',
        'HOT-1119-PHL', 'PRESS-1108-DT158', 'TT-1007-TXS'}
BOUNDED = {'NEWS-1008-NTB-H68', 'NEWS-1008-QH-HEM47', 'NEWS-1008-LVL-FM105A',
           'NEWS-1008-QH-GATE3-DT', 'NEWS-1012-TNV-HEM218', 'NEWS-1028-NTS-BV175',
           'MAP-1003-NVQ-548', 'PHOTO-1024-PTH-2792', 'NEWS-1112-GA-DHQG',
           'P500V2-1108-THD96', 'P500V2-1108-BV-102', 'P500V2-1108-BV-36'}
DEPTH = {
    'PUB-0908-NDT': 'Cực đại cả đợt trên đoạn khoảng 1 m, không có giờ cực đại.',
    'WEB-0909-NDT': 'Gần bánh xe máy.', 'WEB-1101-LVL': 'Có nơi lút bánh xe máy.',
    'WEB-1104-LELAI': 'Nơi sâu nhất cao hơn bánh xe máy.', 'NEWS-1105-TXS-TT1': 'Gần đầu gối.',
    'PUB-0918-VL': 'Khoảng 30 cm tại nút giao, chưa rõ nhánh.',
    'HOT-1119-PHL': 'Ước tính 10–20 cm trên tuyến, thiếu đoạn.',
    'NEWS-1021-TXS-TT1': 'Có nơi đến bánh xe máy.', 'HOT-0910-TXS': 'Ngang ống pô.',
}
ADDITIONS = [
    ('TT-1007-TXS', '2025-10-07', None, 'flooded', 'Chiều, thiếu giờ chụp và mốc đoạn.',
     'https://tuoitre.vn/trieu-cuong-dang-cao-nguoi-dan-tp-hcm-lai-loi-nuoc-gio-tan-tam-20251007185247031.htm'),
    ('DRY-1125-TXS', '2026-11-25', '18:00', 'dry_at_observation', 'Ghi nhận mặt đường khô lúc 18h.',
     'https://dantri.com.vn/thoi-su/nhieu-tuyen-duong-khu-nam-tphcm-het-ngap-trong-ngay-dong-cong-ngan-trieu-20261125213156303.htm'),
    ('DRY-1127-TXS', '2026-11-27', '19:00', 'dry_at_observation', 'Khoảng 19h không ngập theo chú thích ảnh.',
     'https://tuoitre.vn/mua-lon-bat-ngo-o-tphcm-nhieu-duong-ngap-duong-tran-xuan-soan-khong-bi-anh-huong-100261127203725456.htm'),
    ('DRY-1128-TXS', '2026-11-28', None, 'dry_at_observation', 'Dưới chân cầu Tân Thuận, sau khoảng 30 phút mưa.',
     'https://tuoitre.vn/mua-to-dung-thoi-diem-trieu-cuong-cao-o-tphcm-du-an-ngan-trieu-lien-phat-huy-tac-dung-100261128170153756.htm'),
]


def inventory():
    log = pd.read_parquet(V15 / 'flood_observation_log.parquet')
    pilot = pd.read_parquet(PILOT)
    if (digest(PILOT) != '2de4335114177e58406719e0f5be931f9143d737e6ca6d15d497ba88192ce6b8'
            or not pilot.loc[pilot.origin.eq('v15_local_cache'), 'evidence_id'].isin(log.evidence_id).all()):
        raise ValueError('Review pilot changes')
    cols = ['evidence_id', 'source_ref', 'observed_state', 'event_group_id', 'local_date', 'slot_id',
            'observed_start_local', 'observed_end_local', 'location_wkt_wgs84', 'location_ref', 'location_method',
            'place_reported', 'evidence_note', 'published_as_reported', 'weather_zone_id', 'target']
    records = log[cols].drop_duplicates().rename(columns={'event_group_id': 'event_id', 'target': 'cell_target'})
    records['origin'] = 'V15'
    more = []
    for r in pilot[pilot.origin.eq('public_source_review')].itertuples():
        start, end = r.observed_start_utc.tz_convert(TZ), r.observed_end_utc.tz_convert(TZ)
        more.append(dict(evidence_id=r.evidence_id, source_ref=r.source_url, observed_state=r.observed_state,
                         event_id=r.event_id, local_date=pd.Timestamp(r.observed_local_date).date(),
                         observed_start_local=start, observed_end_local=end, location_wkt_wgs84=r.geometry_wkt_wgs84,
                         location_ref=r.location_reference, location_method=r.location_method, origin='pilot',
                         place_reported=r.observed_scope, evidence_note=r.source_review_note, prior_qa=r.qa_status,
                         published_as_reported=r.published_as_reported, media_offset=r.media_offset))
    for key, day, hour, state, note, url in ADDITIONS:
        more.append(dict(evidence_id=key, source_ref=url, observed_state=state, origin='press',
                         place_reported='Trần Xuân Soạn', local_date=pd.Timestamp(day).date(), evidence_note=note,
                         observed_start_local=pd.Timestamp(f'{day} {hour}', tz=TZ) if hour else pd.NaT))
    d = pd.concat([records, pd.DataFrame(more)], ignore_index=True).set_index('evidence_id')
    if not d.index.is_unique:
        raise ValueError('Conflicting evidence IDs')
    d['source_event_id'] = d.event_id
    # Conservative split: keep both reports about 10 September in the existing V15 event.
    d.loc['P500-LEAD-0910-TT2', 'event_id'] = d.loc['HOT-0910-TXS', 'event_id']
    d['article'] = d.source_ref.str.split(' | ', regex=False).str[0]
    qdnd = d.source_ref.str.contains('https://www.qdnd.vn/', regex=False, na=False)
    d.loc[qdnd, 'article'] = d.loc[qdnd, 'source_ref'].str.split(' | ', regex=False).str[-1]
    cache = {d.at[p.stem, 'article']: p for p in sorted(ARCHIVE.glob('*.html'))}
    d['article_sha256'] = d.article.map({url: digest(p) for url, p in cache.items()})
    d['article_file'] = d.article.map({url: p.name for url, p in cache.items()})
    return d


def archive_index(d):
    sources = {}
    for path in sorted(ARCHIVE.glob('*.html')):
        sources[path.name] = dict(url=d.at[path.stem, 'article'], sha256=digest(path))
    for path in sorted(ARCHIVE.glob('*.jpg')):
        prefix, _, number = path.stem.rpartition('-')
        if path.stem in ('NEWS-1021-TXS-TT1', 'PHOTO-0910-QL50-GPS'):
            key, figure = path.stem, 5 if path.stem.startswith('NEWS') else 1
        else:
            key = {'TN-1104': 'WEB-1104-LELAI', 'TN-1119': 'HOT-1119-TXS', 'TT-1007-TXS': 'TT-1007-TXS'}[prefix]
            figure = int(number)
        article = d.at[key, 'article_file']
        html = BeautifulSoup((ARCHIVE / article).read_bytes(), 'html.parser')
        img = html.select('figure img')[figure]
        with Image.open(path) as image:
            exif = image.getexif().get_ifd(34665).get(36867)
        sources[path.name] = dict(url=img.get('data-original') or img['src'], sha256=digest(path),
                                  article=article, figure=figure, date_time_original=exif)
    fingerprint = hashlib.sha256(json.dumps(sources, sort_keys=True).encode()).hexdigest()
    if fingerprint != 'f8cb45374331e2a28347313b7bb92fc76dd3eaba62f0bd1d30634a2834e65549':
        raise ValueError('Review changed article, photo or source URL')
    return sources


def photo_review(d, archive, roads):
    osm = roads.set_index('osm_way_id').geometry
    pnl = sh.line_merge(sh.union_all(osm.loc[[1174192434, 724042273, 1174192435, 285894645, 1218693155]]))
    ltt = d.loc['DAY-HCM-20251104-01-h28v07:r4427:c3215-20251104', 'location_wkt_wgs84']
    for key, line, text in [('TN-1104-PNL', pnl, 'Phạm Ngũ Lão từ vòng giao Cống Quỳnh tới Nguyễn Thái Học'),
                            ('TN-1104-NAN', osm.loc[35113810], 'Nguyễn An Ninh hướng chợ Bến Thành, way 35113810'),
                            ('TN-1104-LTT', None, 'Lê Thánh Tôn từ Pasteur đến Trương Định')]:
        d.loc[key] = d.loc['WEB-1104-LELAI']
        d.loc[key, ['cell_target', 'slot_id', 'weather_zone_id']] = pd.NA
        d.at[key, 'location_ref'] = 'https://www.openstreetmap.org/copyright'
        d.loc[key, ['origin', 'place_reported', 'location_method']] = ['photo', text, 'bounded_road']
        d.at[key, 'location_wkt_wgs84'] = ltt if line is None else gpd.GeoSeries([line], crs=METRIC_CRS).to_crs(4326)[0].wkt
        d.at[key, 'evidence_note'] = 'Ảnh Thanh Niên thấy nước phủ mặt đường. Dùng phạm vi định vị, không suy ngập toàn đoạn.'
    # Both bridge crossings are on the same surface road. The photo does not resolve which crossing.
    d.at['HOT-1119-TXS', 'location_wkt_wgs84'] = sh.MultiPoint([
        sh.from_wkt(d.at[k, 'location_wkt_wgs84']) for k in ['NEWS-1021-TXS-TT1', 'P500-LEAD-0910-TT2']]).wkt
    d.at['HOT-1119-TXS', 'location_method'] = 'two_possible_crossings'
    d.at['HOT-1119-TXS', 'evidence_note'] = 'Ảnh gần cầu Tân Thuận 1 và 2. Giờ chụp riêng, không lấy giờ đỉnh triều.'
    for key, filename in [
        ('TN-1104-PNL', 'TN-1104-4'), ('TN-1104-LTT', 'TN-1104-6'), ('TN-1104-NAN', 'TN-1104-13'),
        ('HOT-1119-TXS', 'TN-1119-2'), ('PHOTO-0910-QL50-GPS', 'PHOTO-0910-QL50-GPS'),
        ('NEWS-1021-TXS-TT1', 'NEWS-1021-TXS-TT1'),
        ('DAY-HCM-20251119-01-h28v07:r4458:c3231-20251119', 'TN-1119-8'),
    ]:
        photo = archive[f'{filename}.jpg']
        if photo['article'] != d.at[key, 'article_file']:
            raise ValueError(f'Review photo {key}')
        at = pd.to_datetime(photo['date_time_original'], format='%Y:%m:%d %H:%M:%S').tz_localize(TZ)
        if at.date() != d.at[key, 'local_date']:
            raise ValueError('Photo date conflict')
        d.loc[key, ['photo_url', 'photo_sha256', 'photo_file']] = [photo['url'], photo['sha256'], f'{filename}.jpg']
        d.at[key, 'observed_start_local'] = d.at[key, 'observed_end_local'] = at


def locate(frame, row, road, structures):
    g = gpd.GeoSeries.from_wkt([row.location_wkt_wgs84], crs=4326).to_crs(METRIC_CRS)[0]
    if not g.is_valid or g.is_empty:
        raise ValueError('Invalid reviewed geometry')
    near = frame.iloc[frame.sindex.query(g.buffer(.5))]
    hits = []
    for s in near[near.road.eq(road)].itertuples():
        if g.geom_type == 'Polygon':
            covered = s.geometry.intersection(g).length > 0
        else:
            covered = s.geometry.buffer(.5).covers(g)
        if covered:
            hits.append(s)
    if len(hits) != 1:
        return None, 'ambiguous' if hits else 'no_full_match'
    s = hits[0]
    if s.structure in ('bridge', 'tunnel', 'other_layer') or (road == TXS and s.structure != 'possible_under_bridge'):
        return None, 'check_level'
    if s.structure == 'mixed' and structures[structures.road_key.eq(road)].intersects(g.buffer(.5)).any():
        return None, 'check_level'
    if pd.notna(row.weather_zone_id) and s.zone != row.weather_zone_id:
        return None, 'zone_conflict'
    return s, 'matched'


def build():
    _, _, frame, _, _, extended, holdout, _ = load()
    manifest = json.loads((DEST / 'manifest.json').read_bytes())
    if any(digest(DEST / f'{k}.parquet') != v for k, v in manifest['sha256'].items()):
        raise ValueError('Rebuild V5.5')
    road = pd.read_parquet(DEST / 'road.parquet')
    frame = frame.merge(road[['segment', 'structure']], validate='one_to_one')
    weather = pd.read_parquet(DEST / 'weather.parquet')
    d = inventory()
    archive = archive_index(d)
    tagged = {w['id'] for w in json.loads(OSM.read_bytes())['elements'] if {'bridge', 'tunnel'} & w['tags'].keys()}
    ways, _ = read_roads(OSM)
    photo_review(d, archive, ways)
    structures = ways[ways.osm_way_id.isin(tagged)]
    names = {r['evidence']: r['road'] for r in json.loads((OUT / 'matches.json').read_bytes()) if 'road' in r}
    names.update(REVIEW)
    d['status'] = 'not_reviewed_for_segment'
    d.loc[d.cell_target.eq(1), 'status'] = 'unresolved_extent_or_road'
    d.loc[d.observed_state.ne('flooded'), 'status'] = 'no_flood_confirmation'
    d.loc[d.observed_state.eq('dry_at_observation'), 'status'] = 'insufficient_dry_coverage'
    d.at['TT-1007-TXS', 'status'] = 'unresolved_time_and_extent'
    d['depth_report'] = d.index.map(DEPTH)
    d['reported_driver'] = d.index.map({k: ('tide' if k in TIDE else 'rain') for k in set(names) | TIDE})
    d['target'] = pd.Series(pd.NA, index=d.index, dtype='Int8')
    for key, name in names.items():
        r = d.loc[key]
        start, end = r.observed_start_local, r.observed_end_local
        if (r.observed_state != 'flooded' or pd.isna(r.event_id) or not r.event_id or not r.article.startswith('https://')
                or pd.isna(r.article_sha256) or pd.isna(start) or start.date() != r.local_date):
            raise ValueError(f'Missing reviewed source or time: {key}')
        slot = start.hour // 3
        if ((pd.notna(r.slot_id) and slot != r.slot_id) or
                (pd.notna(end) and (end < start or end.date() != start.date() or end.hour // 3 != slot))):
            raise ValueError(f'Check observation interval: {key}')
        s, status = locate(frame, r, name, structures)
        d.loc[key, ['slot_id', 'status']] = [slot, status]
        if s:
            basis = 'photo_exif' if pd.notna(r.photo_sha256) else 'bounded' if key in BOUNDED else 'reported'
            d.loc[key, ['segment', 'road', 'zone', 'time_basis']] = [s.segment, s.road, s.zone, basis]
    d['time_confidence'] = d.time_basis.map({'photo_exif': 'high', 'reported': 'medium', 'bounded': 'low'})
    baseline = {(r['segment'], r['day'], r['slot']) for r in extended + holdout}
    # Prefer the original V5.3 record when another report supports the same key.
    prior = [r['evidence'] for r in extended + holdout]
    matched = d[d.status.eq('matched')].copy()
    matched = pd.concat([matched.loc[prior], matched.drop(index=prior)])
    if matched.groupby(LABEL).event_id.nunique().gt(1).any():
        raise ValueError('Conflicting event IDs')
    duplicates = matched.duplicated(LABEL)
    d.loc[matched.index, 'primary_id'] = matched.reset_index().groupby(LABEL)['evidence_id'].transform('first').to_numpy()
    d.loc[matched.index[duplicates], 'status'] = 'support_same_key'
    d.loc[matched.index[~duplicates], 'target'] = 1
    d.loc[d.target.eq(1), 'status'] = 'accepted'
    labels = d[d.target.notna()].reset_index().sort_values(['local_date', 'slot_id', 'segment'])
    keys = [(r.segment, str(r.local_date), r.slot_id) for r in labels.itertuples()]
    if (not baseline.issubset(keys) or len(set(keys)) != len(keys) or len(baseline) != 15
            or not set(prior) <= set(labels.evidence_id)):
        raise ValueError('V5.3 key regression or duplicate')
    labels['in_v53'] = [k in baseline for k in keys]
    labels['period'] = labels.local_date.lt(SPLIT).map({True: 'sep_oct', False: 'nov_seen'})
    if labels.groupby('event_id').period.nunique().gt(1).any():
        raise ValueError('Event overlaps cutoff')
    features = labels[LABEL].merge(road, on='segment', validate='many_to_one').merge(weather, on=KEY, validate='many_to_one')
    # Only verified stations can supply road-level values. Never join via candidate.
    probe = pd.read_parquet(DEST / 'station_probe.parquet').rename(columns={'station': 'verified_station', 'level_m': 'verified_tide_m'})
    fields = KEY + ['verified_station']
    features = features.merge(probe[fields + ['verified_tide_m']], on=fields, how='left', validate='many_to_one')
    features['verified_rain_tide_mm_m'] = features[RAIN] * features.verified_tide_m
    if (len(features) != len(labels) or features[RAIN].isna().any() or features.verified_tide_m.notna().any()
            or d.loc[d.observed_state.ne('flooded'), 'target'].notna().any()):
        raise ValueError('Feature or evidence mismatch')
    RESULT.mkdir(exist_ok=True)
    d.reset_index().to_parquet(RESULT / 'evidence.parquet', index=False)
    features.to_parquet(RESULT / 'features.parquet', index=False)
    labels.to_parquet(RESULT / 'labels.parquet', index=False)
    cols = LABEL + ['road', 'event_id', 'evidence_id', 'time_basis', 'time_confidence', 'observed_start_local', 'observed_end_local',
                    'reported_driver', 'depth_report', 'article', 'photo_url', 'in_v53', 'period', 'target']
    labels[cols].to_csv(RESULT / 'labels.csv', index=False)
    info = dict(status='blocked_missing_labels', inputs={p.name: digest(p) for p in [Path(__file__), PILOT, DEST / 'manifest.json']},
                archive=archive,
                sha256={k: digest(RESULT / k) for k in ['labels.csv', 'labels.parquet', 'evidence.parquet', 'features.parquet']},
                origins=d.origin.value_counts().to_dict(), decisions=d.status.value_counts().to_dict(),
                labels={'wet': int(labels.target.eq(1).sum()), 'dry': int(labels.target.eq(0).sum())},
                segments=labels.segment.nunique(), events=labels.event_id.nunique(),
                time_basis=labels.time_basis.value_counts().to_dict(), periods=labels.period.value_counts().to_dict(),
                sources=labels.article.nunique(), prior_keys=int(labels.in_v53.sum()), new_keys=int((~labels.in_v53).sum()))
    save(RESULT / 'manifest.json', info)
    print({k: v for k, v in info.items() if k not in ['archive', 'sha256', 'inputs']})


if __name__ == '__main__':
    build()
