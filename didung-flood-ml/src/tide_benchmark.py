"""Offline CLI for D+1 tide correction. Run --help for the available stages."""

import argparse
from datetime import datetime
import json
import os
from pathlib import Path
import platform
import re
import subprocess
import sys
from time import perf_counter

import matplotlib
import numpy as np
import pandas as pd
import pyarrow

from tide_clean import ICT, INPUTS, ROOT, clean, digest, write_json
from tide_eda import explore
from tide_evaluate import config_name, evaluate, fit_score, select
from tide_features import build, dataset, plan_splits
from tide_strategies import ALPHAS, REGISTRY

RUNS = ROOT / "reports/tide_regression"


def arguments():
    parser = argparse.ArgumentParser(description=__doc__)
    cmds = parser.add_subparsers(dest="command", required=True)
    for name, help_text in [
        ("prepare", "Clean, split, explore train and build X/y in a new run"),
        ("fit", "Fit a single strategy and report October metrics"),
        ("benchmark", "Compare methods and lock a full validation run"),
        ("all", "Prepare and benchmark a new run without opening November"),
        ("evaluate", "Open November once, with the locked choice"),
    ]:
        cmd = cmds.add_parser(name, help=help_text)
        cmd.add_argument("--run-id", required=True)
        if name == "fit":
            cmd.add_argument("--strategy", choices=REGISTRY, required=True)
            cmd.add_argument("--alpha", type=float)
        if name == "benchmark":
            cmd.add_argument("--strategies", default=",".join(REGISTRY))
            cmd.add_argument("--alphas", default=",".join(map(str, ALPHAS)))
        if name in ("all", "fit", "benchmark"):
            cmd.add_argument("--repeats", default=100, type=int)
    args = parser.parse_args()
    if not re.fullmatch(r"[A-Za-z0-9_-]+", args.run_id):
        parser.error("Run ID chỉ gồm chữ ASCII, số, dấu gạch ngang và gạch dưới")
    if getattr(args, "repeats", 1) < 1:
        parser.error("--repeats phải là số nguyên dương")
    return args


def configurations(args):
    if args.command == "fit":
        if args.strategy != "ridge" and args.alpha is not None:
            raise ValueError("--alpha chỉ áp dụng cho ridge")
        strategies = [args.strategy]
        alphas = [args.alpha if args.alpha is not None else 1.0]
    elif args.command == "benchmark":
        strategies = args.strategies.split(",")
        alphas = [float(a) for a in args.alphas.split(",")]
        if "ridge" not in strategies and "--alphas" in sys.argv:
            raise ValueError("--alphas chỉ áp dụng cho ridge")
    else:
        strategies, alphas = list(REGISTRY), ALPHAS
    if set(strategies) - REGISTRY.keys() or len(set(strategies)) != len(strategies):
        raise ValueError("Tên chiến lược sai hoặc trùng")
    if len(set(alphas)) != len(alphas) or not all(np.isfinite(a) and a > 0 for a in alphas):
        raise ValueError("Alpha phải dương, hữu hạn và không trùng")
    return [(s, a) for s in strategies for a in (alphas if s == "ridge" else [None])]


def now():
    return datetime.now(ICT).isoformat()


def git(*args):
    p = subprocess.run(["git", *args], cwd=ROOT, text=True, capture_output=True)
    return p.stdout.strip() if p.returncode == 0 else "unavailable"


def environment():
    cpu = platform.processor()
    if Path("/proc/cpuinfo").exists():
        cpu = next((line.split(":", 1)[1].strip() for line in Path("/proc/cpuinfo").read_text().splitlines()
                    if line.startswith("model name")), cpu)
    return {
        "cpu": cpu, "platform": platform.platform(), "logical_cpu_count": os.cpu_count(),
        "thread_env": {k: os.getenv(k) for k in ["OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"]},
        "python": platform.python_version(), "packages": {
            m.__name__: m.__version__ for m in [np, pd, pyarrow, matplotlib]},
    }


def dependencies():
    modules = Path(__file__).parent.glob("tide_*.py")
    return {"modules": {p.name: digest(p) for p in sorted(modules)},
            "inputs": {k: digest(v) for k, v in INPUTS.items()}}


def prepared_hashes(run):
    return {str(p.relative_to(run)): digest(p) for sub in ["clean", "features", "eda"]
            for p in sorted((run / sub).rglob("*")) if p.is_file()}


def start_record():
    return dict(started_at=now(), command=sys.argv, environment=environment(),
                git_sha=git("rev-parse", "HEAD"), git_status=git("status", "--short", "--", "."))


def prepare(run):
    start = perf_counter()
    record = start_record()
    deps = dependencies()
    run.mkdir(parents=True, exist_ok=False)
    pairs, log = clean(run / "clean")
    features = run / "features"
    splits = plan_splits(pairs, features)
    explore(pairs, log, splits, run / "eda")
    build(pairs, features)
    record.update(dependencies=deps, artifacts=prepared_hashes(run), completed_at=now(),
                  seconds=perf_counter() - start, splits=splits.split.value_counts().to_dict(),
                  refit_n=int(splits.refit.sum()))
    write_json(run / "manifest.json", record)
    print("Prepared", run, record["splits"], "refit", record["refit_n"])


def verify(run):
    manifest = json.loads((run / "manifest.json").read_text())
    if manifest["dependencies"] != dependencies() or manifest["artifacts"] != prepared_hashes(run):
        raise ValueError("Mã nguồn, dữ liệu hoặc file chuẩn bị đã thay đổi. Cần run ID mới.")
    if manifest["environment"]["packages"] != environment()["packages"]:
        raise ValueError("Khác phiên bản thư viện. Cần khôi phục môi trường hoặc dùng run ID mới.")
    return digest(run / "manifest.json")


def benchmark(run, configs, repeats):
    start = perf_counter()
    checksum = verify(run)
    full = set(configs) == {(s, a) for s in REGISTRY for a in (ALPHAS if s == "ridge" else [None])}
    suffix = datetime.now(ICT).strftime("%Y%m%d-%H%M%S-%f")
    dest = run / ("benchmark" if full else f"explore/{suffix}")
    if dest.exists() or (run / "holdout_opened.json").exists():
        raise ValueError("Lượt chạy đã khóa hoặc đã mở holdout. Không ghi đè.")
    record = start_record()
    train, val = [dataset(run / "features", k) for k in ["train", "validation"]]
    frames, metrics, timings, states = [], {}, [], {}
    for name, alpha in configs:
        key = config_name(name, alpha)
        model, frame, scores, timing = fit_score(train, val, name, alpha, repeats)
        metrics[key], states[key] = scores, model.export()
        frames.append(frame)
        timings.append(timing)
        print(f"{key:15} validation MAE {scores[0]['mae_cm']:.4f} cm")
    dest.mkdir(parents=True)
    pd.DataFrame([r for group in metrics.values() for r in group]).to_csv(
        dest / "validation_metrics.csv", index=False)
    pd.concat(frames, ignore_index=True).to_csv(dest / "validation_predictions.csv", index=False)
    pd.DataFrame(timings).to_csv(dest / "timing.csv", index=False)
    write_json(dest / "models.json", states)
    record.update(prepared_manifest_sha256=checksum, completed_at=now(), seconds=perf_counter() - start,
                  validation_keys=val[["station_id", "target_date"]].values.tolist())
    if full:
        record.update(select(metrics))
        write_json(dest / "selection.json", record)
        (run / "selection.sha256").write_text(digest(dest / "selection.json") + "\n")
        print("Locked:", record["selected"], "ridge alpha", record["ridge_alpha"], record["reasons"])
    else:
        write_json(dest / "run.json", record)
        print("Exploratory results:", dest)


def final(run):
    start = perf_counter()
    checksum = verify(run)
    path = run / "benchmark/selection.json"
    if not path.exists() or digest(path) != (run / "selection.sha256").read_text().strip():
        raise ValueError("Thiếu quyết định đã khóa hoặc hash không đúng")
    decision = json.loads(path.read_text())
    if decision["prepared_manifest_sha256"] != checksum:
        raise ValueError("Quyết định không thuộc bộ dữ liệu này")
    record = start_record()
    record.update(selection_sha256=digest(path), prepared_manifest_sha256=checksum)
    out = run / "final"
    if out.exists():
        raise ValueError("Đã có kết quả holdout. Không ghi đè.")
    # The receipt survives a failed evaluation so a second look cannot pass unnoticed.
    with (run / "holdout_opened.json").open("x", encoding="utf-8") as fp:
        json.dump(record, fp, ensure_ascii=False, indent=2)
    pending = run / ".evaluating"
    pending.mkdir()
    evaluate(run, pending, decision)
    record.update(completed_at=now(), seconds=perf_counter() - start)
    write_json(pending / "run.json", record)
    pending.rename(out)
    print("Final report:", out / "report.md")


def main():
    args = arguments()
    run = RUNS / args.run_id
    if args.command in ("all", "prepare"):
        prepare(run)
    if args.command in ("all", "fit", "benchmark"):
        benchmark(run, configurations(args), args.repeats)
    if args.command == "evaluate":
        final(run)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, KeyError, OSError, np.linalg.LinAlgError, pyarrow.ArrowException) as exc:
        sys.exit(f"Không hoàn tất lượt chạy: {exc}")
