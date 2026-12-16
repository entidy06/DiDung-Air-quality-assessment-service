"""Link NASA evidence to the historic HCMC review CSV without assigning labels."""

import csv
from pathlib import Path
from shutil import copy2
from tempfile import TemporaryDirectory, mkdtemp

import pyarrow.parquet as pq

from download_data import digest
from extend_hcm_old_modis import FILL, LAYERS
from preprocess_data import DATA, REVIEWS, read_records

INTERIM = DATA / "interim"
MODIS_FIELDS = [
    "modis_evidence_status", "modis_code", "modis_layer", "modis_window_start_utc",
    "modis_window_end_utc", "modis_source_ref", "modis_valid_count_1d", "modis_water_count_1d",
]
MANUAL_FIELDS = ["flood_label", "event_id", "reason"]
EVIDENCE_COLUMNS = [
    "cell_id", "anchor_date_utc", "anchor_hdf_path", "overlapping_code", "overlapping_layer",
    "overlapping_window_start_utc", "overlapping_window_end_utc", "overlapping_hdf_path",
    "valid_count_1d", "water_count_1d",
]


def manual_review_mask(reviews):
    populated = reviews[MANUAL_FIELDS].fillna("").ne("").any(axis=1)
    references = reviews["source_ref"].fillna("")
    if "modis_source_ref" in reviews:
        references = references.where(references.ne(reviews["modis_source_ref"].fillna("")), "")
    return populated | references.ne("")


def read_manual_rows(path):
    """Retain existing edits and regenerate rows whose only source is the import."""
    retained = {}
    with path.open(encoding="utf-8", newline="") as source:
        reader = csv.DictReader(source, strict=True)
        fields = reader.fieldnames
        if not fields or not set(REVIEWS).issubset(fields) or len(set(fields)) != len(fields):
            raise ValueError("Unexpected label_reviews.csv columns")
        extra = [field for field in fields if field not in REVIEWS and field not in MODIS_FIELDS]
        seen = set()
        for row in reader:
            key = row["cell_id"], row["local_date"]
            if None in row or None in row.values() or not all(key) or key in seen:
                raise ValueError(f"Malformed or duplicate review row at line {reader.line_num}")
            seen.add(key)
            has_review = any(row[field] for field in [*MANUAL_FIELDS, *extra])
            independent_ref = row["source_ref"] and row["source_ref"] != row.get("modis_source_ref")
            if has_review or independent_ref:
                retained[key] = {field: row[field] for field in [*REVIEWS, *extra]}
    return [*REVIEWS, *extra, *MODIS_FIELDS], retained


def add_evidence(writer, manual, urls):
    parquet = pq.ParquetFile(INTERIM / "modis_extended_evidence_utc.parquet")
    matched = set()
    classes = samples = 0
    for batch in parquet.iter_batches(columns=EVIDENCE_COLUMNS):
        data = batch.to_pandas()
        has_class = data.overlapping_code.ne(FILL)
        has_samples = data.valid_count_1d.between(1, FILL - 1)
        for item in data.loc[has_class | has_samples].itertuples(index=False):
            anchor = item.anchor_date_utc
            key = item.cell_id, anchor.isoformat()
            if key in matched:
                raise ValueError(f"Duplicate MODIS evidence key: {key}")
            matched.add(key)
            if item.overlapping_code != FILL:
                start, end = item.overlapping_window_start_utc, item.overlapping_window_end_utc
                status = "class_1d" if start == end else "class_composite"
                layer = LAYERS[f"code_{item.overlapping_layer}"]
                url = urls[item.overlapping_hdf_path]
                classes += 1
            else:
                start = end = anchor
                status = "samples_only"
                layer = LAYERS["valid_count_1d"]
                url = urls[item.anchor_hdf_path]
                samples += 1
            if not start <= anchor <= end:
                raise ValueError(f"MODIS window does not contain its UTC anchor: {key}")

            row = manual.get(key, {}).copy()
            row.update({
                "cell_id": key[0], "local_date": key[1],
                "source_ref": row.get("source_ref") or url,
                "modis_evidence_status": status, "modis_code": item.overlapping_code,
                "modis_layer": layer, "modis_source_ref": url,
                "modis_window_start_utc": start, "modis_window_end_utc": end,
                "modis_valid_count_1d": "" if item.valid_count_1d == FILL else item.valid_count_1d,
                "modis_water_count_1d": "" if item.water_count_1d == FILL else item.water_count_1d,
            })
            writer.writerow(row)
    writer.writerows(row for key, row in manual.items() if key not in matched)
    return classes, samples, len(matched & manual.keys())


def main():
    path = INTERIM / "label_reviews.csv"
    original_hash = digest(path, "sha256")
    fields, manual = read_manual_rows(path)
    urls = {r["path"]: r["source"] for r in read_records("modis") if r["status"] == "downloaded"}
    with TemporaryDirectory(dir=INTERIM) as working:
        staged = Path(working) / path.name
        with staged.open("w", encoding="utf-8", newline="") as target:
            writer = csv.DictWriter(target, fields, quoting=csv.QUOTE_ALL, lineterminator="\n")
            writer.writeheader()
            classes, samples, overlap = add_evidence(writer, manual, urls)
        if original_hash != digest(path, "sha256"):
            raise RuntimeError("label_reviews.csv changed during the import; retry with the latest file")
        if original_hash != digest(staged, "sha256"):
            backups = DATA / "backups"
            backups.mkdir(exist_ok=True)
            backup = Path(mkdtemp(prefix="before-modis-reviews-", dir=backups)) / path.name
            copy2(path, backup)
            staged.chmod(path.stat().st_mode & 0o777)
            staged.replace(path)
            print(f"Previous review CSV: {backup}")
    print(f"{len(manual):,} prior review rows retained, {overlap:,} with MODIS")
    print(f"{classes:,} rows with NASA classification, {samples:,} with sample counts only")
    print(f"{classes + samples + len(manual) - overlap:,} total distinct review keys")


if __name__ == "__main__":
    main()
