"""Điền tham chiếu IRD còn trống trong label_reviews.csv theo ô và ngày TP.HCM."""

from csv import QUOTE_ALL
from pathlib import Path
from tempfile import TemporaryDirectory

import pandas as pd

INTERIM = Path(__file__).resolve().parents[1] / "data" / "interim"
KEY = ["cell_id", "local_date"]


def main():
    path = INTERIM / "label_reviews.csv"
    reviews = pd.read_csv(path, dtype=str, keep_default_na=False)
    if reviews.duplicated(KEY).any() or reviews[KEY].eq("").any().any():
        raise ValueError("CSV chứa khóa ô × ngày trùng hoặc thiếu.")
    days = pd.to_datetime(reviews["local_date"], format="%Y-%m-%d", errors="raise")
    if not days.dt.strftime("%Y-%m-%d").eq(reviews["local_date"]).all():
        raise ValueError("local_date trong CSV phải có dạng YYYY-MM-DD.")

    observations = pd.read_parquet(
        INTERIM / "ird_observations.parquet",
        columns=[*KEY, "in_pilot", "source_ref_candidates"],
    )
    candidates = observations.loc[observations["in_pilot"]].dropna(subset=KEY).copy()
    candidates["local_date"] = candidates["local_date"].dt.strftime("%Y-%m-%d")

    # Một ô × ngày có thể có nhiều báo cáo hoặc nhiều nguồn. Giữ từng tham chiếu.
    references = {}
    for key, group in candidates.groupby(KEY):
        unique = dict.fromkeys(
            ref.strip() for value in group["source_ref_candidates"].dropna()
            for ref in value.splitlines() if ref.strip()
        )
        if unique:
            references[key] = " | ".join(unique)

    matches = pd.Series(
        [references.get(key, "") for key in reviews[KEY].itertuples(index=False, name=None)],
        index=reviews.index,
    )
    fill = matches.ne("") & reviews["source_ref"].str.strip().eq("")
    if fill.any():
        reviews.loc[fill, "source_ref"] = matches[fill]
        with TemporaryDirectory(dir=INTERIM) as tmp:
            staged = Path(tmp) / path.name
            # Giúp trình đọc nhận ra dấu nháy ngay cả khi mẫu đầu chỉ có ô trống.
            reviews.to_csv(staged, index=False, quoting=QUOTE_ALL)
            staged.replace(path)
    print(f"Khớp nguồn IRD: {matches.ne('').sum()}/{len(reviews)} dòng. Điền mới: {fill.sum()}.")


if __name__ == "__main__":
    main()
