"""Prepare the V6.0 pilot, freeze prospective Trend scores and audit reviewed evidence offline."""
import argparse
from collections import defaultdict
import csv
from datetime import date, datetime, timedelta
import fcntl
from hashlib import file_digest
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

import geopandas as gpd
import numpy as np
import pandas as pd

from flood_features_v55 import CACHE, OUT, TZ, digest, save
from flood_local_v61 import weather
from hcm_old_tide import ARCHIVE, STATIONS, parse_bulletin_extrema

ROOT = CACHE/'v62'
SAMPLE = OUT/'sample-v60.csv'
MODEL = 'e3d75c2b28cc8b1dcf1f1400abc7e760678cc7c5ae98ecb70dc7b1dfd782a89d'
PREDICT = Path(__file__).with_name('flood_predict_v61.py')
LOCK = {
    SAMPLE: '1d2e8a89c19c7210772c22e3f45f4d4ba599ec6cb74dd5dfc67ae5ed2aa724b9',
    CACHE/'segments.parquet': '544aa0d64ec6fac31ab789e05729ea88f426d4b635386499d08d3be77ddb7807',
    CACHE/'v55/road.parquet': '5a6947d4985f72d0a39b597b18e717f9d81d7892d98c8f7fde8b6711cf426a9d',
    CACHE/'v61/manifest.json': MODEL,
    OUT/'evidence-v61.csv': '1e430db055dcde652cf64cd9b06570729e17395ae78e379400f0dba06ba92039',
    OUT/'sources-v61.csv': '63dafc79e8269c4d5b1d9abd95dc4294c5ccb4e68be1270bba2e7f0346715eea',
    CACHE/'v61/tides.csv': '5d8022a1ccb2a1394c8dd9b4614506412b491620e083a3bbd320628376641a68',
    CACHE/'v61/bulletins.csv': '611c45d8fdcfe7e4a9b9ad7ba4399ac0a40dbfce15ee2220cfe888bfaf98c04f',
    CACHE/'v60-sources/HCMC_TVHN_20261215.pdf': 'fd2ebe6fbc7c13a4b1fb4ac6892e95663c57d5dfa0ab6a2e6cc0add50d7c51ac',
    PREDICT: '2625d7a98c08356b441b961e371e46bb397db0e94212c0ef62a684b67e9ad777',
    PREDICT.with_name('flood_local_v61.py'): 'd318b12faa6d4aa66914f87bdaf4cf2ce2c2e1dfe278f63c4f6bee7d64ae2f31',
}
FIELDS = ['visit','segment','kind','start_ict','end_ict','extent','basis','verified','reviewer','file','sha256','note']


def schedule(stage):
    keys = ['segment','zone','road']
    roads = pd.read_parquet(CACHE/'v55/road.parquet',columns=keys+['structure','length_m'])
    plan = pd.read_csv(SAMPLE,dtype={'inclusion_probability':str}).drop(columns='target').merge(roads,on=keys,validate='m:1')
    plan['inclusion_probability'] = plan.inclusion_probability.astype(float)
    plan = plan.sort_values(['local_date','slot_id','zone']).reset_index(drop=True)
    plan.insert(0,'visit',[f'V{i:03}' for i in range(1,len(plan)+1)])
    dates = pd.to_datetime(plan.local_date)
    plan['start_ict'] = dates.dt.tz_localize(TZ)+pd.to_timedelta(plan.slot_id*3,unit='h')
    plan['end_ict'] = plan.start_ict+pd.Timedelta(hours=3)
    weeks = (dates-pd.Timestamp('2027-01-04')).dt.days//7
    if (len(plan)!=448 or not weeks.between(0,3).all() or not plan.slot_id.between(0,7).all()
            or not plan.groupby([weeks,'zone','slot_id']).size().eq(1).all() or plan.segment.nunique()!=383):
        raise ValueError('Unexpected survey strata')
    np.testing.assert_allclose(1/plan.inclusion_probability,7*plan.zone.map(roads.groupby('zone').size()),rtol=1e-12)
    np.testing.assert_allclose((1/plan.inclusion_probability).sum(),28*8*25681,rtol=1e-12)
    plan.to_csv(stage/'schedule.csv',index=False)
    plan[['visit','segment']].reindex(columns=FIELDS).to_csv(stage/'observations.csv',index=False)
    lines = gpd.read_parquet(CACHE/'segments.parquet').merge(plan[keys].drop_duplicates(),on=keys,validate='1:1')
    if len(lines)!=383 or not lines.is_valid.all() or lines.is_empty.any():
        raise ValueError('Incomplete survey geometry')
    (stage/'segments.geojson').write_text(lines[keys+['geometry']].to_json(to_wgs84=True,drop_id=True,ensure_ascii=False))
    return plan


def tides(stage):
    # Published day-ahead extrema, not observed water levels or station-to-road assignments.
    audit = pd.read_csv(CACHE/'v61/bulletins.csv')[['target','status','url','sha256']]
    pdf = CACHE/'v60-sources/HCMC_TVHN_20261215.pdf'
    url = f'{ARCHIVE}/2026/12-2026/{pdf.name}'
    extra = parse_bulletin_extrema(pdf,'2026-12-15',url)
    extra = extra[extra.nominal_date.eq(pd.Timestamp('2026-12-16'))].copy()
    extra['nominal_date'] = extra.nominal_date.dt.strftime('%Y-%m-%d')
    audit.loc[len(audit)] = ['2026-12-16','parsed',url,digest(pdf)]
    pairs = pd.concat([pd.read_csv(CACHE/'v61/tides.csv'),extra],ignore_index=True)
    pairs = pairs.rename(columns={'nominal_date':'target'})
    issued = pd.to_datetime(pairs.issued_at_local,utc=True).dt.tz_convert(TZ)
    at = pd.to_datetime(pairs.at_local,utc=True).dt.tz_convert(TZ)
    midnight = pd.to_datetime(pairs.target).dt.tz_localize(TZ)
    if (not (issued.dt.normalize()==midnight-pd.Timedelta(days=1)).all()
            or not (at.isna() | at.dt.normalize().eq(midnight)).all()
            or not pairs.source_ref.eq(pairs.target.map(audit.set_index('target').url)).all()):
        raise ValueError('Unverified bulletin dates or source')
    pairs['slot_id'] = at.dt.hour//3
    index = ['target','station_id','slot_id']
    panel = pd.MultiIndex.from_product([audit.target,STATIONS,range(8)],names=index).to_frame(index=False)
    panel = panel.merge(audit,on='target',validate='m:1')
    panel['issued_ict'] = panel.target.map(issued.groupby(pairs.target).first())
    pairs['usable'] = at.notna() & np.isfinite(pairs.level_m)
    counts = pairs.groupby(index[:2]).usable.sum().rename('usable_pairs_day')
    panel = panel.merge(counts,on=index[:2],how='left',validate='m:1')
    for kind in ['peak','trough']:
        values = pairs.loc[pairs.usable & pairs.extreme.eq(kind),index+['at_local','level_m']]
        panel = panel.merge(values.rename(columns={'at_local':kind+'_ict','level_m':kind+'_m'}),on=index,how='left',validate='1:1')
    if len(panel)!=2464 or panel[['peak_m','trough_m']].count().sum()!=1155:
        raise ValueError('Lost station extrema')
    panel.to_csv(stage/'station-slots.csv',index=False)


def freeze(day):
    start = pd.Timestamp(day,tz=TZ)
    now = pd.Timestamp.now(tz=TZ)
    if not start-pd.Timedelta(hours=5)<=now<start+pd.Timedelta(hours=21):
        raise ValueError('Freeze from 19:00 ICT the previous day until before 21:00 on target day')
    folder = ROOT/'forecasts'/str(day)
    folder.parent.mkdir(exist_ok=True)
    if folder.exists():
        return folder
    with TemporaryDirectory(dir=folder.parent) as tmp:
        stage = Path(tmp)
        w,hashes = weather(day)
        w.to_parquet(stage/'weather.parquet',index=False)
        save(stage/'runs.json',hashes)
        subprocess.run([CACHE/'v58-runtime/bin/python',PREDICT,stage],check=True,
                       env={**os.environ,'OPENBLAS_NUM_THREADS':'1'})
        ready = pd.Timestamp.now(tz=TZ)
        save(stage/'freeze.json',dict(ready_ict=ready.isoformat(),manifest_sha256=digest(stage/'manifest.json'),
                                      code=digest(Path(__file__))))
        stage.rename(folder)
    return folder


def scores(folder,now):
    stamp = json.loads((folder/'freeze.json').read_bytes())
    manifest = folder/'manifest.json'
    info = json.loads(manifest.read_bytes())
    ready = pd.Timestamp(stamp['ready_ict'])
    start = pd.Timestamp(folder.name,tz=TZ)
    run = start-pd.Timedelta(hours=11)
    if (digest(manifest)!=stamp['manifest_sha256'] or info['model_sha256']!=MODEL or info['day']!=folder.name
            or info['replayed_cases']!=17 or pd.Timestamp(info['run_init_utc'])!=run
            or not run+pd.Timedelta(hours=6)<=pd.Timestamp(info['generated_at'])<=ready<=now):
        raise ValueError(f'Invalid forecast provenance: {folder}')
    for name in ['weather.parquet','runs.json','ranking.parquet','top10.csv']:
        if digest(folder/name)!=info['sha256'][name]:
            raise ValueError(f'Changed forecast: {folder/name}')
    frame = pd.read_parquet(folder/'ranking.parquet',columns=['segment','zone','slot_id','start_ict','timing','rank','logit','ifs_mm'])
    if (len(frame)!=205448 or frame.duplicated(['segment','slot_id']).any()
            or not frame.start_ict.eq(start+pd.to_timedelta(frame.slot_id*3,unit='h')).all()):
        raise ValueError('Invalid forecast keys')
    usable = frame.start_ict.gt(ready) & frame.timing.eq('before_slot')
    return frame.loc[usable].drop(columns='timing').assign(ready_ict=ready,before_midnight=ready<start)


def observations(path,plan,now):
    events = defaultdict(list)
    if not path:
        return events
    slots = plan.set_index('visit')
    with path.open(encoding='utf-8-sig',newline='') as stream:
        reader = csv.DictReader(stream)
        if reader.fieldnames!=FIELDS:
            raise ValueError('Use the observations.csv header')
        for row in reader:
            if None in row or None in row.values():
                raise ValueError(f'Malformed CSV line {reader.line_num}')
            visit,segment,kind,a,b,extent,basis,verified,reviewer,file,sha,note = (v.strip() for v in row.values())
            if visit not in slots.index or slots.at[visit,'segment']!=segment:
                raise ValueError(f'Unknown visit/segment on line {reader.line_num}')
            if not any(row[k].strip() for k in FIELDS[2:]):
                continue
            slot = slots.loc[visit]
            if kind=='missed':
                if not note or now<slot.end_ict or any([a,b,extent,basis,verified,file,sha]):
                    raise ValueError(f'{visit}: missing visit needs a reason after slot end')
                events[visit].append((kind,None,None,None))
                continue
            if (kind not in ('dry','flood') or extent not in ('full','partial') or verified not in ('0','1')
                    or basis not in ('point','continuous') or not all([reviewer,note,file,sha,a])):
                raise ValueError(f'{visit}: incomplete evidence metadata')
            left = datetime.fromisoformat(a)
            right = datetime.fromisoformat(b) if b else left
            if ((basis=='point' and b) or (basis=='continuous' and (not b or left==right))
                    or left.utcoffset()!=timedelta(hours=7) or right.utcoffset()!=timedelta(hours=7)
                    or not slot.start_ict<=left<slot.end_ict or not left<=right<=min(now,slot.end_ict)):
                raise ValueError(f'{visit}: invalid observation time')
            source = (path.parent/file).resolve()
            if basis=='continuous' and source.suffix.lower() in ('.png','.jpg','.jpeg','.webp','.heic','.avif'):
                raise ValueError(f'{visit}: still image cannot establish continuous coverage')
            if Path(file).is_absolute() or not source.is_relative_to(path.parent.resolve()) or not source.is_file():
                raise ValueError(f'{visit}: expected local evidence file beside the CSV or in a subfolder')
            with source.open('rb') as data:
                if not source.stat().st_size or file_digest(data,'sha256').hexdigest()!=sha:
                    raise ValueError(f'{visit}: evidence SHA-256 mismatch')
            events[visit].append((kind if verified=='1' else 'unverified',left,right,extent))
    return events


def gaps(slot,intervals):
    cursor = slot.start_ict
    missing = []
    for left,right in sorted(intervals):
        if left==right:
            continue
        if cursor<left:
            missing.append((cursor,left))
        cursor = max(cursor,right)
    if cursor<slot.end_ict:
        missing.append((cursor,slot.end_ict))
    seconds = sum((b-a for a,b in missing),timedelta()).total_seconds()
    return seconds,missing


def label(slot,events,now):
    flood = [(a,b) for k,a,b,_ in events if k=='flood']
    dry = [(a,b) for k,a,b,s in events if k=='dry' and s=='full']
    unseen,_ = gaps(slot,((a,b) for k,a,b,_ in events if k in ('dry','flood')))
    uncovered,missing = gaps(slot,dry)
    missed = any(k=='missed' for k,*_ in events)
    # A point belongs to [start, end); two zero-duration observations may coincide.
    conflict = any(a==c or a<=c<b or c<=a<d for a,b in flood for c,d in dry)
    target = None
    if conflict or (missed and len(events)>1):
        status = 'conflict'
    elif flood:
        status,target = 'positive',1
    elif any(k=='unverified' for k,*_ in events):
        status = 'needs_review'
    elif not missing and now>=slot.end_ict:
        status,target = 'negative',0
    elif missed:
        status = 'missed'
    elif events:
        status = 'weak_dry'
    else:
        status = 'pending' if now<slot.end_ict else 'unreported'
    return dict(visit=slot.visit,status=status,target=target,temporal_coverage=1-unseen/10800,
                full_dry_coverage=1-uncovered/10800,uncovered_dry_seconds=uncovered,records=len(events),
                dry_gaps_ict=';'.join(f'{a.isoformat()}/{b.isoformat()}' for a,b in missing))


def replay_evidence(stage,now):
    # Same segment, different dates: an EXIF flood and two dry instants 68 minutes apart.
    rows = pd.read_csv(OUT/'evidence-v61.csv').set_index('id').loc[['P10','D02','D03']]
    sources = pd.read_csv(OUT/'sources-v61.csv').set_index('file')
    events = defaultdict(list)
    for r in rows.itertuples():
        file = r.photo if r.time_basis=='exif' else r.file
        if digest(CACHE/'v61-sources'/file)!=sources.at[file,'sha256']:
            raise ValueError(f'Changed evidence: {file}')
        at = pd.Timestamp(f'{r.local_date} {r.time_ict}',tz=TZ)
        events[r.local_date].append(('flood' if r.status=='positive' else 'dry',at,at,'partial'))
    slots = rows.drop_duplicates('local_date').rename_axis('visit').reset_index()
    slots['start_ict'] = pd.to_datetime(slots.local_date).dt.tz_localize(TZ)+pd.to_timedelta(slots.slot_id*3,unit='h')
    slots['end_ict'] = slots.start_ict+pd.Timedelta(hours=3)
    result = [label(r,events[r.local_date],now) for r in slots.itertuples()]
    if [r['target'] for r in result]!=[1,None] or any(r['temporal_coverage'] for r in result):
        raise ValueError('Historical point coverage mismatch')
    slots[['visit','local_date','segment','road']].merge(pd.DataFrame(result),on='visit').to_csv(stage/'replay.csv',index=False)


def survey(stage,path,now):
    plan = schedule(stage)
    tides(stage)
    replay_evidence(stage,now)
    if path:
        (stage/'review.csv').write_bytes(path.read_bytes())
    events = observations(path,plan,now)
    if path and digest(path)!=digest(stage/'review.csv'):
        raise ValueError('Review changed during import')
    labels = pd.DataFrame([label(r,events[r.visit],now) for r in plan.itertuples()])
    labels['target'] = labels.target.astype('Int8')
    parts,forecasts = [],{}
    keys = ['segment','zone','slot_id','start_ict']
    for day,visits in plan.groupby('local_date'):
        folder = ROOT/'forecasts'/day
        if folder.exists():
            eligible = scores(folder,now)
            parts.append(visits[['visit',*keys]].merge(eligible,on=keys,validate='1:1'))
            forecasts[day] = digest(folder/'freeze.json')
    cols = ['visit','ready_ict','before_midnight','rank','logit','ifs_mm']
    matched = pd.concat(parts)[cols] if parts else pd.DataFrame(columns=cols)
    result = plan.merge(labels,on='visit',validate='1:1').merge(matched,on='visit',how='left',validate='1:1')
    if len(result)!=448 or result.loc[result.target.eq(0),'full_dry_coverage'].ne(1).any():
        raise ValueError('Invalid survey labels')
    result.to_csv(stage/'audit.csv',index=False)
    return dict(visits=len(result),segments=result.segment.nunique(),status=labels.status.value_counts().to_dict(),
                forecasts=forecasts,matched=len(matched),labeled_with_forecast=int((result.target.notna() & result.logit.notna()).sum()),
                calibration='blocked_missing_representative_labels',probability=None,cause=None)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--forecast',type=date.fromisoformat,help='Freeze first V6.1 forecast for YYYY-MM-DD (ICT)')
    mode.add_argument('--observations',type=Path,help='Reviewed CSV, with evidence paths relative to it')
    args = parser.parse_args()
    ROOT.mkdir(exist_ok=True)
    with (ROOT/'.lock').open('a') as lock, TemporaryDirectory(dir=ROOT) as tmp:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        for file,expected in LOCK.items():
            if digest(file)!=expected:
                raise ValueError(f'Changed input: {file}')
        if args.forecast:
            folder = freeze(args.forecast)
            eligible = scores(folder,pd.Timestamp.now(tz=TZ))
            print(f'{folder}: {len(eligible)} eligible scores, {eligible.slot_id.nunique()} slots')
            return
        now = pd.Timestamp.now(tz=TZ)
        stage = Path(tmp)
        report = survey(stage,args.observations,now)
        print(json.dumps(report,ensure_ascii=False))
        save(stage/'manifest.json',dict(**report,as_of=now.isoformat(),code=digest(Path(__file__)),
             inputs={str(f.relative_to(CACHE.parents[2])):h for f,h in LOCK.items()},
             sha256={p.name:digest(p) for p in sorted(stage.iterdir())}))
        target = ROOT/f'{now:%Y%m%dT%H%M%S%f}-ICT'
        stage.rename(target)
        print(target)


if __name__=='__main__':
    main()
