"""Align published tide extrema and reviewed flood evidence with three-hour windows."""

import subprocess

import pandas as pd
import pyarrow as pa

from hcm_old_tide import EXTREMA_COLUMNS, STATIONS, parse_bulletin_extrema
from preprocess_data import DAYS, LOCAL_TZ, available_asset, read_records

SLOT_KEY = ["local_date", "slot_id"]
CELL_DAY_KEY = ["cell_id", "local_date"]
LABEL_KEY = [*CELL_DAY_KEY, "slot_id"]
EXTREMA_TYPE = pa.list_(pa.struct([
    pa.field("extreme", pa.string()),
    pa.field("at_local", pa.timestamp("us", tz=LOCAL_TZ)),
    pa.field("level_m", pa.float64()),
    pa.field("issued_at_local", pa.timestamp("us", tz=LOCAL_TZ)),
    pa.field("nominal_date", pa.date32()),
    pa.field("source_ref", pa.string()),
]))


def build_tide_slots(slots):
    frames, issues, used_paths = [], [], []
    records = read_records("tide_hcm")
    for record in records:
        path = available_asset(record)
        if path is None:
            issues.append({"day": record["day"], "issue": "unavailable_pdf"})
            continue
        try:
            frames.append(parse_bulletin_extrema(path, record["day"], record["source"]))
            used_paths.append(path)
        except (ValueError, OSError, subprocess.CalledProcessError) as error:
            issues.append({"day": record["day"], "issue": str(error)})
    if not records:
        issues.append({"issue": "missing_or_empty_tide_manifest"})
    raw = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame(columns=EXTREMA_COLUMNS)
    raw["nominal_date"] = pd.to_datetime(raw.nominal_date).astype(DAYS.dtype)
    for name in ("at_local", "issued_at_local"):
        raw[name] = pd.to_datetime(raw[name], utc=True).dt.tz_convert(LOCAL_TZ)

    nominal_midnight = raw.nominal_date.dt.tz_localize(LOCAL_TZ)
    regular = latest_bulletin(raw.loc[raw.issued_at_local.le(nominal_midnight)])
    next_midnight = nominal_midnight + pd.Timedelta(days=1)
    rollover = latest_bulletin(raw.loc[raw.issued_at_local.le(next_midnight)])
    # Select the complete bulletin snapshot before filtering its extrema. A
    # missing point in a newer bulletin does not revive an older prediction.
    events = pd.concat([
        regular.loc[regular.at_local.dt.normalize().eq(regular.nominal_date.dt.tz_localize(LOCAL_TZ))],
        rollover.loc[rollover.at_local.eq(rollover.nominal_date.dt.tz_localize(LOCAL_TZ) + pd.Timedelta(days=1))],
    ], ignore_index=True).dropna(subset=["at_local", "level_m"])
    events["local_date"] = events.at_local.dt.tz_localize(None).dt.normalize().astype(DAYS.dtype)
    events = events.loc[events.local_date.isin(DAYS)].copy()
    if events.issued_at_local.gt(events.local_date.dt.tz_localize(LOCAL_TZ)).any():
        raise ValueError("A tide prediction was issued after its target day's midnight")
    # 00:00 and the previous nominal day's 24:00 can describe the same event.
    # Prefer the most recent source, then the current nominal day on a tie.
    events = (events.sort_values(["issued_at_local", "nominal_date"])
              .drop_duplicates(["station_id", "extreme", "at_local"], keep="last"))
    events["slot_id"] = events.at_local.dt.hour // 3
    events["nominal_date"] = events.nominal_date.dt.date
    fields = [field.name for field in EXTREMA_TYPE.value_type]
    extrema = {
        key: group[fields].to_dict("records")
        for key, group in events.sort_values(["at_local", "extreme"]).groupby(["station_id", *SLOT_KEY])
    }
    panel = pd.DataFrame({"station_id": STATIONS}).merge(slots[SLOT_KEY], how="cross")
    points = [extrema.get(key, []) for key in panel.itertuples(index=False, name=None)]
    panel["extrema_count"] = [len(value) for value in points]
    table = pa.Table.from_pandas(panel.assign(local_date=panel.local_date.dt.date), preserve_index=False)
    table = table.append_column("tide_extrema", pa.array([value or None for value in points], type=EXTREMA_TYPE))
    return table, issues, used_paths


def latest_bulletin(candidates):
    latest = candidates.groupby(["station_id", "nominal_date"]).issued_at_local.transform("max")
    selected = candidates.loc[candidates.issued_at_local.eq(latest)]
    if selected.drop_duplicates().groupby(["station_id", "nominal_date"]).source_ref.nunique().gt(1).any():
        raise ValueError("Multiple tide bulletins have the same latest issuance time")
    return selected.drop_duplicates()


def build_cell_labels(annotation_path, review_path, cells, slots):
    labels = pd.read_parquet(annotation_path)
    reviews = pd.read_csv(review_path, dtype=str, keep_default_na=False)
    for frame in (labels, reviews):
        frame["local_date"] = pd.to_datetime(frame.local_date).astype(DAYS.dtype)
    if labels.duplicated(LABEL_KEY).any() or reviews.duplicated(CELL_DAY_KEY).any():
        raise ValueError("Duplicate label or review key")
    if (labels[LABEL_KEY].isna().any().any() or not labels.cell_id.isin(cells.cell_id).all()
            or not labels.slot_id.isin(range(8)).all()):
        raise ValueError("Label key is missing or outside the canonical cell grid")
    if not labels.target.dropna().isin([0, 1]).all():
        raise ValueError("Slot target must be 0, 1 or null")
    labels["target"] = labels.target.astype("Int8")
    labels["slot_id"] = labels.slot_id.astype("int8")
    reviewed_fields = [
        "flood_label", "review_status", "observed_state", "event_id", "event_group_id",
        "observed_start_local", "observed_end_local", "observed_time_note",
        "source_ref", "location_precision", "location_wkt_wgs84", "location_ref",
    ]
    matched = labels.merge(reviews[CELL_DAY_KEY + reviewed_fields], on=CELL_DAY_KEY,
                           how="left", validate="many_to_one", suffixes=("", "_review"), indicator=True)
    if not matched["_merge"].eq("both").all():
        raise ValueError("A slot annotation has no matching daily review")
    for field in reviewed_fields:
        left, right = matched[field], matched[field + "_review"]
        if field in ("observed_start_local", "observed_end_local"):
            left, right = pd.to_datetime(left, utc=True), pd.to_datetime(right, utc=True)
            equal = left.eq(right) | (left.isna() & right.isna())
        else:
            if field == "event_group_id":
                right = right.where(right.ne(""), matched.event_id_review)
            equal = left.astype("string").fillna("").eq(right.fillna(""))
        if not equal.all():
            raise ValueError(f"Slot annotation no longer matches daily review field {field}; review the source")

    positive = labels.target.eq(1).fillna(False)
    negative = labels.target.eq(0).fillna(False)
    confirmed = labels.review_status.eq("confirmed") & labels.observed_state.eq("flooded") & labels.flood_label.eq(1)
    covered = (labels.review_status.eq("confirmed") & labels.slot_evidence.eq("verified_dry_coverage")
               & labels.observed_state.eq("dry_for_window") & labels.flood_label.eq(0))
    if (positive & ~confirmed).any() or (negative & ~covered).any():
        raise ValueError("A non-null slot label lacks the required reviewed evidence")
    if labels.source_ref.fillna("").eq("").any() or labels.slot_evidence.fillna("").eq("").any():
        raise ValueError("Each slot annotation must cite its evidence and explain its time assignment")
    times = [name for name in slots.columns if name not in SLOT_KEY]
    labels = labels.drop(columns=times, errors="ignore").merge(slots, on=SLOT_KEY, how="left", validate="many_to_one")
    if labels.slot_start_utc.isna().any():
        raise ValueError("A slot annotation lies outside the timeline")
    dry = labels.loc[labels.target.eq(0).fillna(False)]
    if not (pd.to_datetime(dry.observed_start_local, utc=True).le(dry.slot_start_utc)
            & pd.to_datetime(dry.observed_end_local, utc=True).ge(dry.slot_end_utc)).all():
        raise ValueError("A dry observation does not cover the entire labeled slot")
    reviews = reviews.merge(labels[CELL_DAY_KEY].drop_duplicates(), on=CELL_DAY_KEY, how="left",
                            validate="one_to_one", indicator=True)
    return labels.sort_values(["local_date", "slot_id", "cell_id"]), reviews
