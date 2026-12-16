"""V3 walk-forward selection, sealed refit and 2–12 Dec 2026 replay."""
import argparse
import re
import subprocess

import numpy as np

from tide_clean import ROOT
from v3_holdout import evaluate, fetch
from v3_models import CONFIGS, benchmark, refit
from v3_prepare import prepare


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    stages = parser.add_subparsers(dest="stage", required=True)
    for name in ("prepare", "fit", "benchmark", "refit", "fetch", "evaluate"):
        cmd = stages.add_parser(name)
        cmd.add_argument("--run-id", required=True)
        if name == "fit":
            cmd.add_argument("--fold", type=int, required=True, choices=range(1, 7))
            cmd.add_argument("--config", choices=CONFIGS, required=True)
    args = parser.parse_args()
    if not re.fullmatch(r"[A-Za-z0-9_-]+", args.run_id):
        parser.error("Invalid run ID")
    run = ROOT / "reports/tide_regression_v3" / args.run_id
    if args.stage == "fit":
        benchmark(run, (args.fold, args.config))
    else:
        actions = dict(prepare=prepare, benchmark=benchmark, refit=refit, fetch=fetch, evaluate=evaluate)
        actions[args.stage](run)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, subprocess.CalledProcessError, np.linalg.LinAlgError) as error:
        raise SystemExit(f"Không hoàn tất: {error}") from error
