"""V5.8.7–8: reviewed increments, weak bags and prior-identification audit."""
import json
from itertools import product

import geopandas as gpd
import numpy as np
import pandas as pd
from PIL import Image

from flood_evidence_v56 import locate
from flood_pu_v57 import CACHE, KEY, ZONE, baseline, digest
from flood_south_v586 import OUT as SOUTH, SRC

OUT = CACHE / 'v588'
PRIORS = [.0001, .0005, .001, .005, .01, .02]
NEW = {'WEB-0909-TXS':'trần xuân soạn', 'NEWS-1120-TXS-TT2':'trần xuân soạn',
       'NEWS-1022-RC-DAT-TQN':'rạch cùng', 'PHOTO-1106-PHL-15B-EVENING':'phạm hữu lầu',
       'NEWS-1104-BV-DQD':'bùi viện'}
ARCHIVE = {'WEB-0909-TXS':'56143189a83f1d951abd000d1528ba35d60532b1119ee82f4854175e0a4cd93d',
           'PUB-1109-NVK':'ef273cbe81c6a4125f44f152b1f97f9516b00b3f281111f939d778308b9b57b1',
           'WEB-1024-NVK':'744505c696a109452f343a4fb54d3174c726b2c25f8bf1573a650cba599f455a',
           'WEB-1026-NVK':'d660570ae62d2b17d4ccd88755f358500d181b0e9dfca0d8db34bc98c25da55f',
           'NEWS-1120-TXS-TT2':'a9f378088c6734b2bd39d8cbf6212ea77ec0e2bfa93fa40ea12c4676e3472efa'}
BAGS = {'PUB-0911-NVK':'nguyễn văn khối', 'PUB-1028-NVK':'nguyễn văn khối',
        'PUB-1109-NVK':'nguyễn văn khối',
        'HOT-1022-HTP':'huỳnh tấn phát', 'NEWS-1121-HTP-PT-TN':'huỳnh tấn phát',
        'NEWS-1106-NVL-SCV':'nguyễn văn linh', 'NEWS-1112-HHL-VVK':'hồ học lãm',
        'P500-PRESS-1108-3T2-163':'3 tháng 2'}


def reviewed(roads, weak):
    p = pd.read_parquet(CACHE / 'v57/positive.parquet')
    cols = KEY + ['zone','road','event_id','evidence_id','time_basis','article','article_sha256',
                  'observed_start_local','observed_end_local','location_wkt_wgs84','evidence_note']
    extra = []
    for key, name in (NEW | BAGS | {'NEWS-1120-D1-ERA':'d1'}).items():
        source = 'NEWS-1120-TXS-TT2' if key == 'NEWS-1120-D1-ERA' else key
        row = weak.loc[source].copy()
        if key != source:
            # Separate observation in the same article, on the mapped 497 m Era Town road.
            row.location_wkt_wgs84 = p.set_index('evidence_id').at['IRD44-1106-D1-ERA','location_wkt_wgs84']
            row.observed_start_local = row.observed_end_local = pd.Timestamp('2025-11-20 15:30+07:00')
            row.evidence_note = 'Báo Tin tức: D1 dài 500 m ngập lúc 15:30, khu The Era Town. OSM way 205341984.'
        if source in ARCHIVE:
            path, sha = SRC / f'{source}.html', ARCHIVE[source]
        else:
            path, sha = CACHE / 'v56-sources' / row.article_file, row.article_sha256
        start, end = row.observed_start_local, row.observed_end_local
        if (digest(path) != sha or row.observed_state != 'flooded' or not row.article.startswith('https://') or start.date() != row.local_date
                or start.hour // 3 != row.slot_id or end < start or end.date() != row.local_date
                or end.hour // 3 != row.slot_id or not row.event_id):
            raise ValueError(f'Review {key}')
        if key in BAGS:
            continue
        # Only these manually reviewed surface roads. Stop before mixed-level matching.
        segment, reason = locate(roads, row, name, None)
        if not segment:
            raise ValueError(f'{key}: {reason}')
        basis = 'bounded' if key == 'PHOTO-1106-PHL-15B-EVENING' else 'reported'
        if key == 'NEWS-1022-RC-DAT-TQN':
            photo = SRC / f'{key}.jpg'
            with Image.open(photo) as image:
                stamp = image.getexif().get_ifd(34665)[36867]
            if (digest(photo) != '2768fd9e4769c1568cd738e7749db2d5f4efa208d541618dd6cc98d026e98152'
                    or stamp != '2025:10:22 18:16:21' or row.location_ref not in path.read_text()):
                raise ValueError('Photo provenance')
            basis = 'photo_exif'
            row.observed_start_local = row.observed_end_local = pd.Timestamp('2025-10-22 18:16:21+07:00')
        record = row.to_dict() | dict(segment=segment.segment, zone=segment.zone, road=name, evidence_id=key,
                                      article_sha256=sha, time_basis=basis)
        if source == 'NEWS-1120-TXS-TT2':
            record['event_id'] = 'HCM-20251120-21-TIDE'
        extra.append(record)
    result = pd.concat([p[cols].assign(version='v57'), pd.DataFrame(extra)[cols].assign(version='v588')], ignore_index=True)
    result = result.sort_values(['local_date','slot_id','segment']).assign(target=1)
    result['month'] = pd.to_datetime(result.local_date).dt.month
    if (result.duplicated(KEY).any() or result.groupby('event_id').month.nunique().max() != 1
            or result.groupby('article').event_id.nunique().max() != 1 or result[cols[:9]].isna().any().any()):
        raise ValueError('Duplicate, split event or missing metadata')
    result.to_parquet(OUT / 'positive.parquet', index=False)
    result.to_csv(OUT / 'positive.csv', index=False)
    return result


def bags(roads, weak, p):
    decisions = weak[['event_id','article','local_date','slot_id','status','location_method','article_sha256',
                      'observed_start_local','observed_end_local','evidence_note']].copy()
    for key, sha in ARCHIVE.items():
        if digest(SRC / f'{key}.html') != sha:
            raise ValueError(f'Changed source {key}')
        decisions.loc[key, 'article_sha256'] = sha
    decisions.loc['NEWS-1120-TXS-TT2','event_id'] = 'HCM-20251120-21-TIDE'
    decisions['review'] = np.select([weak.index.isin(NEW), weak.slot_id.isna(), weak.location_wkt_wgs84.isna(),
                                      weak.article_sha256.isna()],
                                     ['positive','no_verified_slot','no_geometry','unarchived'], 'unresolved')
    decisions.loc['NEWS-1105-BV-DQD-S0','review'] = 'conflicting_date'
    decisions.loc['WEB-1106-PHL-15B','review'] = 'support_same_key'
    geometry = gpd.GeoSeries.from_wkt(weak.location_wkt_wgs84.replace('',None), crs=4326).to_crs(32648)
    decisions['nearby_segments'] = [len(roads.sindex.query(g.buffer(.5),predicate='intersects')) if g else 0 for g in geometry]
    positive = set(p[KEY].itertuples(index=False, name=None))
    members, review, used = [], [], set()
    names = roads.road.str.replace('ð','đ')

    def add(key, name, shape, days, slots, source, event=None, zone=None):
        local = source == 'article'
        subset = roads[names.eq(name)]
        if local and shape is not None:
            subset = subset[subset.intersects(shape.buffer(.5))]
            if shape.geom_type == 'MultiPoint' and not subset.geometry.union_all().buffer(.5).covers(shape):
                raise ValueError(f'Incomplete crossing {key}')
        elif source == 'groundsource':
            subset = subset[subset.intersection(shape).length.gt(0)]
        keys = list(product(sorted(subset.segment), days, slots))
        overlap = len(set(keys) & positive)
        bad_level = not subset.structure.isin(['unmarked','possible_under_bridge']).all()
        if not keys:
            status = 'no_segment'
        elif overlap or key in possible:
            status = 'overlap_positive'
        elif used.intersection(keys):
            status = 'overlap_bag'
        elif bad_level:
            status = 'level_uncertain'
        elif local:
            if not 2 <= len(keys) <= 4 or (pd.notna(zone) and not subset.zone.eq(zone).all()):
                raise ValueError(f'Invalid bag {key}')
            status = 'reviewed_bag'
        elif len(keys) > 256:
            status = 'too_broad'
        else:
            status = 'candidate_only'
        review.append(dict(bag=key, source=source, event_id=event, road=name, first=days[0], last=days[-1],
                           segments=len(subset), instances=len(keys), overlaps=overlap, area_day_overlap=key in possible,
                           status=status, bag_target=1 if status == 'reviewed_bag' else None))
        if status in ('reviewed_bag','candidate_only'):
            members.extend((key,*k,1 if local else None) for k in keys)
            used.update(keys)
        return status

    south = gpd.read_parquet(SOUTH / 'south.parquet')
    lines = roads.set_index('segment').geometry.to_crs(4326)
    possible = set()
    for row in p.itertuples():
        date = row.local_date.isoformat()
        same = south[(south.flood_start_date <= date) & (south.flood_end_date >= date)]
        possible.update(same[same.intersects(lines[row.segment])].uuid)
    for key, name in BAGS.items():
        row = weak.loc[key]
        shape = None if key == 'PUB-1109-NVK' else geometry.loc[key]
        decisions.loc[key,'review'] = add(key,name,shape,[row.local_date],[row.slot_id],
                                           'article',row.event_id,row.weather_zone_id)
    key = 'NEWS-1121-RC-BENDA'
    sha = digest(SRC / 'TP-1121-RC.html')
    if sha != '4573eeb13e18408e4fa06d3934901580521c3c827cce363c01149a77bdf37330':
        raise ValueError('Changed Rạch Cùng source')
    event = 'HCM-20251120-21-TIDE'
    decisions.loc[key,['article_sha256','event_id']] = [sha,event]
    decisions.loc[key,'review'] = add(key,'rạch cùng',None,[weak.at[key,'local_date']],range(8),'article_day',event)
    for key in ('WEB-1024-NVK','WEB-1026-NVK'):
        decisions.loc[key,'review'] = add(key,'nguyễn văn khối',None,[weak.at[key,'local_date']],range(8),
                                           'article_day',weak.at[key,'event_id'])
    routes = south[south.province.eq('HồChíMinh') & south.location_type.eq('ROUTE') & south.uuid.eq(south.canonical)
                   & south.flood_start_date.ge('2025-09-01') & south.flood_end_date.le('2025-11-30')]
    for r in routes.to_crs(32648).itertuples():
        days = pd.date_range(r.flood_start_date,r.flood_end_date).date
        add(r.uuid,r.english_location_name.lower().removeprefix('đường '),r.geometry,days,range(8),'groundsource')
    audit = pd.DataFrame(review)
    instances = pd.DataFrame(members, columns=['bag',*KEY,'bag_target']).astype({'bag_target':'Int8'})
    instances['target'] = pd.Series(pd.NA, index=instances.index, dtype='Int8')
    confirmed = instances[instances.bag_target.notna()]
    sources = pd.concat([p,decisions.loc[list(BAGS)]],ignore_index=True)
    if (instances.duplicated(KEY).any() or confirmed.bag.nunique() != len(BAGS)
            or sources.groupby('article_sha256').event_id.nunique().max() != 1
            or sources.groupby('event_id').local_date.apply(lambda days:len({d.month for d in days})).max() != 1
            or not instances.merge(p,on=KEY).empty or instances.target.notna().any()):
        raise ValueError('Duplicated or contaminated bags')
    decisions.to_csv(OUT / 'weak-review.csv')
    audit.to_csv(OUT / 'bags.csv',index=False)
    instances.to_parquet(OUT / 'instances.parquet',index=False)
    return dict(review=decisions.review.value_counts().to_dict(), bags=audit.status.value_counts().to_dict(),
                regional_overlap_uuids=len(possible),
                confirmed_instances=len(confirmed), candidate_instances=len(instances)-len(confirmed))


def audit(roads,p):
    weather = pd.read_parquet(CACHE / 'v55/weather.parquet')
    w = weather[weather.zone.isin(roads.zone)]
    if (len(w) != 14*728 or w.duplicated(ZONE).any() or not w.assumed_available_at_utc.le(w.decision_at_utc).all()
            or not w.decision_at_utc.le(w.slot_start_utc).all() or not roads.segment.is_unique):
        raise ValueError('Invalid background')
    rows = p.merge(w,on=ZONE,validate='m:1')
    if len(rows) != len(p):
        raise ValueError('Unmatched positive')
    regional = pd.read_parquet(SOUTH / 'event-ifs.parquet')
    regional['zone'] = [f'ifs:{a:.5f}:{b:.5f}' for a,b in zip(regional.grid_lat,regional.grid_lon)]
    common = regional.merge(weather,on=ZONE,validate='m:1')
    if (common.empty or not common.run_init_utc_x.eq(common.run_init_utc_y).all()
            or not np.allclose(common.forecast_rain_sum_mm_x,common.forecast_rain_sum_mm_y,atol=1e-6,rtol=0)):
        raise ValueError('Regional IFS differs from local archive')
    for month in [10,11]:
        for branch,method in [('spatial','dae'),('weather','pca'),('hydro','pca')]:
            static = branch == 'spatial'
            file = 'spatial' if static else f'{branch}-{month}'
            key = ['segment'] if static else ZONE
            z = pd.read_parquet(CACHE / f'v58/{file}.parquet')
            panel = (roads if static else w)[key].merge(z,how='left',on=key,validate='1:1')
            if not np.isfinite(panel[[f'{method}{i}' for i in range(4)]]).all().all():
                raise ValueError('Missing embedding')
            if not static and not panel.fit.eq(pd.to_datetime(panel.local_date).dt.month.lt(month)).all():
                raise ValueError('Future fitting data')
    total = len(roads)*728
    counts = roads.groupby('zone').size().to_frame('segments')
    counts['observed'] = p.groupby('zone').size().reindex(counts.index,fill_value=0)
    counts.to_csv(OUT / 'zone-bias.csv')
    top = counts.observed.idxmax()
    prior = pd.DataFrame({'assumed_prior':PRIORS})
    prior['implied_positive_keys'] = prior.assumed_prior * total
    prior['implied_reporting_fraction'] = len(p)/prior.implied_positive_keys
    prior.to_csv(OUT / 'prior-sensitivity.csv',index=False)
    return dict(positive=len(p),days=p.local_date.nunique(),events=p.event_id.nunique(),roads=p.road.nunique(),
                matched_ifs=len(common),time_basis=p.time_basis.value_counts().to_dict(),zone_slots=len(p.drop_duplicates(ZONE)),
                alley_observed=int(p.road.str.startswith('hẻm ').sum()),alley_segments=int(roads.road.str.startswith('hẻm ').sum()),
                most_reported_road=p.road.value_counts().head(3).to_dict(),
                segments=p.segment.nunique(),articles=p.article.nunique(),month=p.month.value_counts().to_dict(),
                zones=p.zone.nunique(),top_zone=top,top_share=float(counts.loc[top,'observed']/len(p)),
                top_background=float(counts.loc[top,'segments']/len(roads)), zero_rain=int(rows.forecast_rain_sum_mm.eq(0).sum()),
                slots=p.slot_id.astype(int).value_counts().to_dict(),population=total,unlabeled=total-len(p),
                negative=0,prior=None,conditional_lower_bound=len(p)/total,scenarios=PRIORS,
                calibration=False, scope='offline_sensitivity_ranking_only')


if __name__ == '__main__':
    OUT.mkdir(exist_ok=True)
    baseline()
    for version, expected in [('v57','74b23a66f1aa36d47cce2e21ba9f2ff5bfee00fc0dbb3c0ffc7e9b94802c575e'),
                              ('v58','93b21d309de464ad66401ac116f446f4e36af0e09e9096710bc25a6ad21a027e')]:
        path = CACHE / version / 'manifest.json'
        if digest(path) != expected or any(digest(path.parent / k)!=v for k,v in json.loads(path.read_bytes())['sha256'].items()):
            raise ValueError(f'Changed inputs {version}')
    roads = gpd.read_parquet(CACHE / 'segments.parquet').merge(
        pd.read_parquet(CACHE / 'v55/road.parquet', columns=['segment','structure']),validate='1:1')
    weak = pd.read_parquet(CACHE / 'v57/weak.parquet',filters=[('label_type','=','weak_flood')]).set_index('evidence_id')
    regional = json.loads((SOUTH / 'manifest.json').read_bytes())
    if any(digest(SOUTH / k) != v for k,v in regional['sha256'].items()):
        raise ValueError('Changed regional inputs')
    p = reviewed(roads,weak)
    report = dict(**bags(roads,weak,p), **audit(roads,p))
    report['regional'] = regional
    report['archive'] = {f.name:digest(f) for f in sorted(SRC.iterdir()) if f.suffix in ('.html','.jpg')}
    report['sha256'] = {f.name:digest(f) for f in sorted(OUT.iterdir()) if f.suffix in ['.parquet','.csv']}
    (OUT / 'manifest.json').write_text(json.dumps(report,indent=2,ensure_ascii=False,allow_nan=False)+'\n')
    print({k:v for k,v in report.items() if k!='regional'})
