"""AlphaEarth 2024: cache only COG blocks intersecting HCMC road buffers."""
import hashlib
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
import requests
import shapely as sh

CACHE = Path(__file__).resolve().parents[1] / 'reports/flood-watch-v5'
SRC = CACHE / 'v58-sources'
OUT = CACHE / 'v58'
AXES = [f'A{i:02}' for i in range(64)]


def chunk(url, start, end, etag=None):
    headers = {'Range': f'bytes={start}-{end}'}
    if etag:
        headers['If-Match'] = etag
    for attempt in range(4):
        try:
            r = requests.get(url, headers=headers, timeout=90, stream=True)
            r.raise_for_status()
            if r.status_code != 206 or not r.headers['Content-Range'].startswith(f'bytes {start}-{end}/'):
                raise ValueError('Expected exact COG byte range')
            data = r.content
            if len(data) != end - start + 1:
                raise ValueError('Truncated COG block')
            return data, r.headers['ETag']
        except requests.RequestException:
            if attempt == 3:
                raise


def fetch(tile, tree):
    url = 'https://data.source.coop/tge-labs/aef/v1/annual/2024/48N/' + Path(tile.path).name
    path = SRC / (Path(tile.path).stem + '.partial.tiff')
    meta = path.with_suffix('.json')
    if not meta.exists():
        header, etag = chunk(url, 0, 1048575)
        path.write_bytes(header)
        meta.write_text(json.dumps(dict(url=url, etag=etag, hashes={'0': hashlib.sha256(header).hexdigest()})))
    info = json.loads(meta.read_text())
    with path.open('rb') as f:
        if info['url'] != url or hashlib.sha256(f.read(1048576)).hexdigest() != info['hashes']['0']:
            raise ValueError('Changed AlphaEarth header')
    with rasterio.open(path) as ds:
        # Source COGs are bottom-up: row 0 is the southern edge, not the north.
        if (ds.crs.to_epsg() != 32648 or list(ds.descriptions) != AXES or ds.nodata != -128
                or tuple(ds.transform)[:6] != (10, 0, tile.utm_west, 0, 10, tile.utm_south)):
            raise ValueError('Unexpected AlphaEarth grid')
        windows = []
        for (y, x), w in ds.block_windows(1):
            indices = tree.query(sh.box(*ds.window_bounds(w)), predicate='intersects')
            if len(indices):
                windows.append((x, y, w, indices))
        spans = []
        for band in ds.indexes:
            for x, y, *_ in windows:
                start, size = [int(ds.get_tag_item(f'BLOCK_{key}_{x}_{y}', 'TIFF', band))
                               for key in ('OFFSET', 'SIZE')]
                if spans and start == spans[-1][1] + 9:
                    spans[-1][1] = start + size - 1
                else:
                    spans.append([start, start + size - 1])

    def download(span):
        start, end = span
        if str(start) in info['hashes']:
            with path.open('rb') as f:
                f.seek(start)
                data = f.read(end - start + 1)
            if hashlib.sha256(data).hexdigest() == info['hashes'][str(start)]:
                return
        data, tag = chunk(url, start, end, info['etag'])
        if tag != info['etag']:
            raise ValueError('Changed AlphaEarth tile')
        with path.open('r+b') as f:
            f.seek(start)
            f.write(data)
        return str(start), hashlib.sha256(data).hexdigest()

    with ThreadPoolExecutor(8) as pool:
        for entry in pool.map(download, spans):
            if entry:
                info['hashes'][entry[0]] = entry[1]
                meta.write_text(json.dumps(info, sort_keys=True))
    print(path.name, len(windows), 'blocks', flush=True)
    return path, windows


def build():
    OUT.mkdir(exist_ok=True)
    roads = gpd.read_parquet(CACHE / 'segments.parquet')
    buffers = roads.geometry.buffer(20).to_numpy()
    tree = sh.STRtree(buffers)
    xmin, ymin, xmax, ymax = roads.total_bounds
    tiles = pd.read_parquet(SRC / 'aef_index.parquet', filters=[('year', '=', 2024), ('utm_zone', '=', '48N')])
    tiles = tiles[(tiles.utm_west < xmax + 20) & (tiles.utm_east > xmin - 20)
                  & (tiles.utm_south < ymax + 20) & (tiles.utm_north > ymin - 20)]
    sums = np.zeros((len(roads), 64))
    total, valid = np.zeros((2, len(roads)), dtype=int)
    sh.prepare(buffers)
    for tile in tiles.itertuples():
        path, windows = fetch(tile, tree)
        with rasterio.open(path) as ds:
            for _, _, w, indices in windows:
                raw = ds.read(window=w)
                left, south = ds.xy(w.row_off, w.col_off)
                for i in indices:
                    a, b, c, d = buffers[i].bounds
                    x = np.arange(max(0, np.ceil((a-left)/10)), min(w.width, np.floor((c-left)/10)+1), dtype=int)
                    y = np.arange(max(0, np.ceil((b-south)/10)), min(w.height, np.floor((d-south)/10)+1), dtype=int)
                    iy, ix = np.nonzero(sh.contains_xy(buffers[i], left+x*10, south+y[:, None]*10))
                    pixels = raw[:, y[iy], x[ix]].T
                    total[i] += len(pixels)
                    values = pixels[(pixels != -128).all(axis=1)].astype(float) / 127.5
                    valid[i] += len(values)
                    sums[i] += (values * np.abs(values)).sum(axis=0)
    if not valid.all():
        raise ValueError('Missing road buffer')
    result = pd.DataFrame(sums / valid[:, None], columns=AXES)
    result = result.assign(segment=roads.segment.to_numpy(), pixels=valid, coverage=valid/total)
    result.to_parquet(OUT / 'alphaearth.parquet', index=False)
    print(result[['pixels', 'coverage']].describe())


if __name__ == '__main__':
    build()
