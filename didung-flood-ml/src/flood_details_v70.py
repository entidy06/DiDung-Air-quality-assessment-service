"""Build display-only evidence; never join historical causes into training or forecasts."""
from collections import defaultdict
import json
from pathlib import Path

import geopandas as gpd
import pandas as pd

from flood_map_v70 import CACHE, NETWORK, digest, survey

root = Path(__file__).resolve().parents[1]
events = root/'data/raw/ird/HCMC_floods/Layer_files/HCMC_Floods_BDD.gpkg'
model = CACHE/'v61/manifest.json'
explanations = CACHE/'v61/explain.csv'
if (digest(NETWORK) != survey.LOCK[NETWORK] or digest(model) != survey.MODEL or
        digest(explanations) != json.loads(model.read_bytes())['sha256']['explain.csv'] or
        digest(events) != 'e0ea50ababae30cd93ac52fb3e42f0b28a8c8da946ed7129d263372883a698ee'):
    raise ValueError('Unexpected road, model or IRD version')

reference, = pd.read_csv(explanations).query('model == "trend"').reference.unique()
roads = gpd.read_parquet(NETWORK).set_index('segment')
# Obs_239 is reused for two streets. Use GeoPackage FIDs instead.
observations = gpd.read_file(events, engine='pyogrio', fid_as_index=True,
    columns=['Location_name','Location_type','Geocoding_method','Cause']).to_crs(32648)
if roads.crs.to_epsg() != 32648 or len(observations) != 425 or not observations.index.is_unique:
    raise ValueError('Invalid geometry or observation keys')
history = defaultdict(dict)
for row in observations.itertuples():
    if row.Location_type.strip() not in ('Street','National Highway','Provincial Road') or row.Geocoding_method.strip() not in ('Street point','Exact point'):
        continue
    name = ' '.join(row.Location_name.lower().split()).removeprefix('đường ')
    distances = roads.loc[roads.road == name].distance(row.geometry)
    for segment in distances[distances <= 100].index:
        history[segment].setdefault(row.Cause, []).append(row.Index)

details = dict(model=survey.MODEL, reference=reference, history=history,
               source='Hardy & Radziute (2026), https://doi.org/10.23708/8Y16HU, CC BY 4.0')
output = root.parent/'src/lib/flood/trend-details.json'
output.write_text(json.dumps(details, sort_keys=True, allow_nan=False, indent=2) + '\n')
print(f'{len(history)} segments with IRD history; Trend reference {reference}')
