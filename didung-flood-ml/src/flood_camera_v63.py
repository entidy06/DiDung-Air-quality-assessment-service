"""Offline camera proximity audit. No stream access, coverage claims or labels."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import geopandas as gpd
import numpy as np
import pandas as pd
import shapely as sh

from flood_features_v55 import CACHE, digest, save
from flood_survey_v62 import LOCK, SAMPLE, schedule

SOURCE = CACHE/'v63-sources/cameras.json'
URL = 'https://raw.githubusercontent.com/MeoPaoo/camera-giao-thong-data/4cc3cd58a6989e23448bc2560a0f90a815eaf01a/docs/cameras.json'
OUT = CACHE/'v63/camera'


def audit(stage):
    files = {p:LOCK[p] for p in [SAMPLE,CACHE/'v55/road.parquet',CACHE/'segments.parquet']}
    files[SOURCE] = '0c14af5cd24f592cd8bf1e88998017aa8c5167987c71f9d370fc8a57eef130d3'
    for path,sha in files.items():
        if digest(path)!=sha:
            raise ValueError(f'Changed audit source: {path}')
    catalog = json.loads(SOURCE.read_bytes())
    cameras = pd.DataFrame(catalog['cameras'])
    if len(cameras)!=794 or not cameras.id.is_unique or not np.isfinite(cameras[['latitude','longitude']]).all().all():
        raise ValueError('Unexpected camera catalog')
    with TemporaryDirectory(dir=stage) as tmp:
        plan = schedule(Path(tmp))
    lines = gpd.read_parquet(CACHE/'segments.parquet').set_index('segment').loc[plan.segment]
    if lines.crs.to_epsg()!=32648:
        raise ValueError('Expected metric road geometry')
    points = gpd.points_from_xy(cameras.longitude,cameras.latitude,crs=4326).to_crs(lines.crs).to_numpy()
    roads = lines.geometry.to_numpy()[:,None]
    near = sh.distance(roads,points)
    # For a point and a polyline, farthest distance occurs at a vertex.
    far = sh.hausdorff_distance(roads,points)
    if not (np.isfinite(far) & np.isfinite(near) & (near<=far+1e-8)).all():
        raise ValueError('Invalid metric distances')
    i,j = np.where(near<=200)
    pairs = plan.iloc[i][['visit','segment','road','local_date','slot_id','structure','length_m']].copy()
    pairs['catalog_id'] = cameras.id.to_numpy()[j]
    pairs['name'] = cameras.name.to_numpy()[j]
    pairs['lists_video'] = cameras.videoUrl.notna().to_numpy()[j]
    pairs['nearest_m'],pairs['farthest_m'] = near[i,j],far[i,j]
    pairs.sort_values(['farthest_m','visit','catalog_id']).to_csv(stage/'review.csv',index=False)
    counts = []
    for radius in (25,50,100,200):
        close = pairs[pairs.nearest_m<=radius]
        whole = close[close.farthest_m<=radius]
        counts.append(dict(radius_m=radius,near_visits=close.visit.nunique(),whole_visits=whole.visit.nunique(),
                           whole_with_video_url=whole[whole.lists_video].visit.nunique()))
    return dict(source=URL,updated=catalog['updatedAt'],cameras=len(cameras),visits=len(plan),
                candidates=len(pairs),counts=counts,verified_coverage=0,code=digest(Path(__file__)),
                inputs={p.name:h for p,h in files.items()},review=digest(stage/'review.csv'))


if __name__=='__main__':
    OUT.parent.mkdir(exist_ok=True)
    with TemporaryDirectory(dir=OUT.parent) as tmp:
        stage = Path(tmp)
        report = audit(stage)
        save(stage/'manifest.json',report)
        if not OUT.exists():
            stage.rename(OUT)
        elif digest(OUT/'manifest.json')!=digest(stage/'manifest.json') or digest(OUT/'review.csv')!=report['review']:
            raise ValueError('Changed review; preserving original')
        print(json.dumps(report))
