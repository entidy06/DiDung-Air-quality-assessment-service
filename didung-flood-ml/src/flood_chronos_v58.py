"""Frozen Chronos-T5-tiny, forecast-only inputs. Keep tide probes off road keys."""
import hashlib
from pathlib import Path

import numpy as np
import pandas as pd
import torch
from chronos import ChronosPipeline

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / 'reports/flood-watch-v5'
OUT = CACHE / 'v58'
MODEL = CACHE / 'v58-sources/chronos-t5-tiny'
HOURS = ROOT / 'data/interim/weather_feature_forecasts_hourly.parquet'
KEY = ['zone', 'local_date', 'slot_id']


@torch.no_grad()
def embed(pipe, x):
    # Mean scaling removes magnitude; retain tokenizer scale separately.
    unique, inverse = np.unique(x.astype('float32'), axis=0, return_inverse=True)
    rows = []
    for batch in torch.from_numpy(unique).split(64):
        states, scale = pipe.embed(batch)
        if states.shape[1:] != (batch.size(1)+1, 256):
            raise ValueError('Expected 256D EOS token')
        rows.append(torch.cat([states[:, -1], scale.reshape(-1, 1)], dim=1).numpy())
    vectors = np.concatenate(rows)[inverse]
    if not np.isfinite(vectors).all():
        raise ValueError('Nonfinite Chronos state')
    return pd.DataFrame(vectors, columns=[f'c{i}' for i in range(256)] + ['scale'])


def weather(pipe):
    h = pd.read_parquet(HOURS).rename(columns={'weather_zone_id': 'zone'})
    roads = pd.read_parquet(CACHE / 'v55/road.parquet', columns=['zone'])
    h = h[h.zone.isin(roads.zone) & h.valid_at_utc.gt(h.decision_at_utc)].sort_values(['zone', 'valid_at_utc'])
    w = pd.read_parquet(CACHE / 'v55/weather.parquet')
    w = w[w.zone.isin(roads.zone)].sort_values(KEY).reset_index(drop=True)
    if not (h.assumed_available_at_utc.le(h.decision_at_utc).all() and
            h.groupby('zone').valid_at_utc.diff().dropna().eq(pd.Timedelta(hours=1)).all()):
        raise ValueError('Late or nonconsecutive forecast')
    for field, name in [('precipitation', 'rain'), ('soil_moisture_0_to_7cm', 'soil')]:
        sequences = []
        for zone, group in h.groupby('zone'):
            slots = w[w.zone.eq(zone)]
            # Previous 69h + target 3h, all are IFS forecasts available by local midnight.
            ends = group.iloc[74::3]
            if not (np.array_equal(ends.valid_at_utc, slots.slot_start_utc + pd.Timedelta(hours=3))
                    and np.array_equal(ends.decision_at_utc, slots.decision_at_utc)):
                raise ValueError('Chronos window mismatch')
            sequences.append(np.lib.stride_tricks.sliding_window_view(group[field].to_numpy(), 72)[3::3])
        x = np.concatenate(sequences)
        if name == 'rain':
            np.testing.assert_allclose(x[:, -3:].sum(axis=1), w.forecast_rain_sum_mm, atol=1e-6)
        keep = (x > 0).any(axis=1) if name == 'soil' else np.ones(len(x), bool)
        keys = w.loc[keep, KEY].reset_index(drop=True)
        result = pd.concat([keys, embed(pipe, x[keep])], axis=1)
        if name == 'soil':
            result['soil_mean'] = x[keep, -3:].mean(axis=1)
        result.to_parquet(OUT / f'chronos-{name}.parquet', index=False)
        print(name, len(result), flush=True)


def tides(pipe):
    t = pd.read_parquet(CACHE / 'v55/station_probe.parquet')
    issued = t.issued_at_local
    day = pd.to_datetime(t.local_date).dt.tz_localize('Asia/Ho_Chi_Minh')
    if not (day-issued).between(pd.Timedelta(0), pd.Timedelta(days=1)).all():
        raise ValueError('Invalid tide issue time')
    daily = t.groupby(['station', 'local_date']).level_m.max().unstack('station')
    calendar = pd.date_range('2025-09-01', '2025-11-30').date
    rows = []
    for station, series in daily.reindex(calendar).items():
        x = np.lib.stride_tricks.sliding_window_view(series.to_numpy(), 14)
        keep = np.isfinite(x).all(axis=1)
        rows.append(embed(pipe, x[keep]).assign(station=station, local_date=calendar[13:][keep]))
    result = pd.concat(rows, ignore_index=True)
    result.to_parquet(OUT / 'chronos-tide-probe.parquet', index=False)
    print('station-only', len(result))


if __name__ == '__main__':
    OUT.mkdir(exist_ok=True)
    for path, sha in [(MODEL / 'model.safetensors', 'eed458758bd8165d80f496a90bcd2cfed9f1bf7d7b08677acd64e0f7d72bdcf2'),
                      (MODEL / 'config.json', 'b107d9011b8cf4557d2cae9d2ab5be07af8ff102d2d4ff19b452f44c3af76552'),
                      (HOURS, '0bd7895a403382f4f8c6c5968449a8d0c2018fc931457fb555592a5887188531')]:
        if hashlib.sha256(path.read_bytes()).hexdigest() != sha:
            raise ValueError(f'Changed input {path}')
    torch.set_num_threads(4)
    pipeline = ChronosPipeline.from_pretrained(str(MODEL), local_files_only=True)
    pipeline.model.eval()
    weather(pipeline)
    tides(pipeline)
