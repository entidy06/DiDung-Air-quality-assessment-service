"""Offline three-season D+1 experiment. Only evaluate can read test labels."""
import argparse
import json
from pathlib import Path
import re
import subprocess

import numpy as np
import pandas as pd

from tide_benchmark import environment, now
from tide_clean import KEY, ROOT, STATIONS, digest, write_json
from tide_features import FEATURES
from tide_strategies import arrays
from v2_tide_archive import CACHE, YEARS, download, inventory
from v2_tide_data import extract, prepare
from v2_tide_models import GRID, METHODS, load_model, rejection, run_grid, select

RUNS = ROOT / "reports/tide_regression_v2"
SOURCE = Path(__file__).resolve().parent
SCHEMA = dict(version=2, features=FEATURES, station_codes=STATIONS, height_unit="m",
              decision="D-1 12:00 Asia/Ho_Chi_Minh", target="observed_peak_m - forecast_peak_m",
              season="09-01 to 11-30 inclusive", splits=YEARS, grade_thresholds_m=[1.4, 1.5, 1.6])
RULE = ("Lower pooled MAE and balanced MAE, no increase in station MAE or missed III. "
        "Order by balanced MAE, MAE, RMSE, method order, descending alpha.")


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def fingerprint():
    files = [*SOURCE.glob("tide_*.py"), *SOURCE.glob("v2_tide_*.py"),
             SOURCE / "hcm_old_tide.py", SOURCE / "download_data.py"]
    for year in YEARS:
        inventory(year)
    return dict(code={p.name: digest(p) for p in sorted(files)},
                inventory={str(y): digest(CACHE / f"{y}.csv") for y in YEARS},
                packages=environment()["packages"],
                parser=subprocess.run(["pdftotext", "-v"], capture_output=True,
                                      text=True, check=True).stderr.splitlines()[0])


def checksums(run, folders):
    return {str(p.relative_to(run)): digest(p) for folder in folders
            for p in sorted((run / folder).rglob("*")) if p.is_file()}


def prepare_run(run):
    dependencies = fingerprint()
    run.mkdir(parents=True, exist_ok=False)
    for year in (2024, 2025):
        prepare(year, run / YEARS[year])
    (run / "layout").mkdir()
    extract(2026, run / "layout", layout_only=True)
    for folder in ("train", "validation", "layout"):
        sources = pd.read_csv(run / folder / "sources.csv")
        print(folder, "source warnings:", int(sources.error.notna().sum()))
    write_json(run / "manifest.json", dict(created=now(), environment=environment(),
               schema=SCHEMA, dependencies=dependencies,
               prepared=checksums(run, ["train", "validation", "layout"])))


def history(run):
    manifest = read(run / "manifest.json")
    if (manifest["dependencies"] != fingerprint() or
            manifest["prepared"] != checksums(run, ["train", "validation", "layout"])):
        raise ValueError("Nguồn, thư viện hoặc dữ liệu đã đổi. Hãy tạo lượt mới.")
    frames = []
    for name in ("train", "validation"):
        folder = run / name
        keys = pd.read_csv(folder / "splits.csv")
        keys = keys.merge(pd.read_parquet(folder / "daily_pairs.parquet")[
            KEY + ["forecast_issued_at"]], on=KEY, validate="one_to_one")
        for stem in ("X", "targets"):
            keys = keys.merge(pd.read_parquet(folder / f"{stem}.parquet"),
                              on=KEY, validate="one_to_one")
        if len(keys) != read(folder / "quality.json")["kept"] or set(keys.split) != {name}:
            raise ValueError(f"Sai tập {name}")
        frames.append(keys)
    return frames


def benchmark(run, single=None):
    if (run / "selection.json").exists() or (run / "holdout_opened.json").exists():
        raise ValueError("Lượt đã khóa")
    train, val = history(run)
    dest = run / ("explore-" + now().replace(":", "-") if single else "benchmark")
    configs = [single] if single else GRID
    results, models = run_grid(train, val, configs, dest, repeats=100)
    write_json(dest / "models.json", [m.export() for m in models.values()])
    for k, rows in results.items():
        print(k, rows[0]["mae_cm"], rows[0]["balanced_mae_cm"], rows[0]["missed_III"])
    if not single:
        choice, finalists = select(results)
        lock = dict(timestamp=now(), rule=RULE, grid=GRID, choice=choice, finalists=finalists,
                    manifest_sha256=digest(run / "manifest.json"),
                    validation=checksums(run, ["benchmark"]))
        path = run / "selection.json"
        write_json(path, lock)
        (run / "selection.sha256").write_text(digest(path) + "\n")
        print("Locked", choice, finalists)


def evaluate(run):
    path = run / "selection.json"
    checksum = digest(path)
    lock = read(path)
    if (checksum != (run / "selection.sha256").read_text().strip()
            or lock["manifest_sha256"] != digest(run / "manifest.json")
            or lock["validation"] != checksums(run, ["benchmark"])):
        raise ValueError("Sai hash quyết định hoặc kết quả validation")
    train, val = history(run)
    fit = pd.concat([train, val], ignore_index=True)
    if fit.duplicated(KEY).any():
        raise ValueError("Trùng khóa khi refit")
    configs = list(map(tuple, lock["finalists"]))
    choice = tuple(lock["choice"])
    if (run / "final").exists() or (run / "test").exists():
        raise ValueError("Không ghi đè test")
    with (run / "holdout_opened.json").open("x", encoding="utf-8") as fp:
        json.dump(dict(timestamp=now(), selection_sha256=checksum), fp, indent=2)
    test = prepare(2026, run / "test")
    dest = run / "final"
    results, models = run_grid(fit, test, configs, dest)
    raw = ("raw", None)
    reasons = (["no_eligible_validation_model"] if choice == raw
               else rejection(results[choice], results[raw]))
    effective = raw if reasons else choice
    payload = dict(SCHEMA, validation_choice=choice, selection_sha256=checksum, refit_n=len(fit),
                   refit_cutoff="2026-08-31T12:00:00+07:00", effective=effective[0], reasons=reasons,
                   model=models[effective].export(),
                   research_models={k[0]: m.export() for k, m in models.items() if k != effective})
    write_json(dest / "model.json", payload)
    loaded = read(dest / "model.json")
    x, _ = arrays(fit)
    errors = {}
    for key, model in models.items():
        state = loaded["model"] if key == effective else loaded["research_models"][key[0]]
        restored = load_model(dict(loaded, model=state))
        diff = restored.predict_residual(x) - model.predict_residual(x)
        errors[key[0]] = float(np.max(np.abs(diff)))
    write_json(dest / "roundtrip.json", errors)
    if not all(v <= 1e-8 for v in errors.values()):
        raise ValueError("Xuất JSON sai dự đoán")
    write_json(run / "completed.json", dict(timestamp=now(), files=checksums(run, ["test", "final"])))
    print("Effective", effective, reasons)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(required=True, dest="command")
    commands.add_parser("download")
    for name in ("prepare", "fit", "benchmark", "all", "evaluate"):
        child = commands.add_parser(name)
        child.add_argument("--run-id", required=True)
        if name == "fit":
            child.add_argument("--strategy", choices=METHODS, required=True)
            child.add_argument("--alpha", type=float)
    args = parser.parse_args()
    if args.command == "download":
        download()
        return
    if not re.fullmatch(r"[A-Za-z0-9_-]+", args.run_id):
        parser.error("Tên lượt chạy phải gồm chữ ASCII, số, gạch dưới hoặc gạch ngang")
    run = RUNS / args.run_id
    if args.command in ("prepare", "all"):
        prepare_run(run)
    if args.command == "fit":
        if args.strategy.endswith("ridge"):
            if args.alpha is None:
                args.alpha = 1.0
        elif args.alpha is not None:
            parser.error("Chỉ Ridge nhận alpha")
        benchmark(run, (args.strategy, args.alpha))
    if args.command in ("benchmark", "all"):
        benchmark(run)
    if args.command == "evaluate":
        evaluate(run)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, subprocess.CalledProcessError, np.linalg.LinAlgError) as error:
        raise SystemExit(f"Không hoàn tất: {error}") from error
