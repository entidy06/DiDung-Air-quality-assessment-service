"""Time-ordered replay for exactly 2–12 December. No training in this module."""
from datetime import datetime
import json
import subprocess
from urllib.parse import quote

import pandas as pd
import requests

from hcm_old_tide import ARCHIVE, read_bulletin
from tide_benchmark import now
from tide_clean import ICT, KEY, ROOT, STATIONS, digest, write_json
from tide_eda import grades
from v2_tide_archive import filenames, inventory
from v2_tide_benchmark import checksums, read
from v2_tide_data import layout, measured, peaks
from v2_tide_models import rejection
from v3_features import Calendar, DAY
from v3_models import END, START, WINDOW, code_hashes, infer, reasons, score
from v3_prepare import load

CACHE = ROOT / "data/raw/tide/v3/2026-12"


def verify_lock(run):
    lock = read(run / "lock.json")
    if (digest(run / "lock.json") != (run / "lock.sha256").read_text().strip()
            or lock["window"] != WINDOW or lock["code"] != code_hashes()
            or lock["selection"] != digest(run / "selection.json")
            or lock["prepared"] != digest(run / "prepared.json")
            or lock["models"] != checksums(run, ["refit"])):
        raise ValueError("Sai mã băm hoặc phạm vi đã khóa")
    if (run / "opened.json").exists():
        raise ValueError("Đã mở kỳ 02–12/12, không chấm lại")
    return lock


def retrieve(day):
    if not START <= day <= END + DAY:
        raise ValueError("Ngày phát ngoài phạm vi")
    errors = []
    for host in dict.fromkeys([ARCHIVE, ARCHIVE.replace("www.", "")]):
        for name in filenames(day):
            url = f"{host}/{day:%Y/%m-%Y}/" + quote(name)
            try:
                response = requests.get(url, timeout=(8, 25))
                response.raise_for_status()
                if not response.content.startswith(b"%PDF-"):
                    raise ValueError("not PDF")
                path = CACHE / name
                path.write_bytes(response.content)
                return dict(url=url, file=str(path.relative_to(ROOT)), sha256=digest(path),
                            attempts=" | ".join(errors))
            except (requests.RequestException, ValueError) as exc:
                errors.append(f"{name}: {exc}")
    return dict(url="", file="", sha256="", attempts=" | ".join(errors))


def fetch(run):
    verify_lock(run)
    load(run)
    if datetime.now(ICT).date() < END + DAY:
        raise ValueError("Chưa tới ngày phát bản tin cuối")
    CACHE.mkdir(parents=True, exist_ok=True)
    rows = []
    for day in pd.date_range(START, END + DAY).date:
        receipt = CACHE / f"{day}.json"
        if receipt.exists():
            entry = read(receipt)
        else:
            entry = retrieve(day)
            if entry["file"]:
                write_json(receipt, entry)
        entry.update(day=str(day), layout="", issued="", issue="")
        if entry["file"]:
            path = ROOT / entry["file"]
            if digest(path) != entry["sha256"]:
                raise ValueError("Cache thay đổi")
            try:
                entry["layout"] = layout(path, day)[0]
                entry["issued"] = read_bulletin(path, str(day))[0].isoformat()
            except (ValueError, subprocess.CalledProcessError) as exc:
                entry["issue"] = str(exc)
        else:
            entry["issue"] = "missing_pdf"
        rows.append(entry)
        print(day, entry["layout"], entry["issue"], flush=True)
    write_json(run / "december_inventory.json", rows)


def label(record, day):
    path = ROOT / record["file"]
    _, centers, lines = layout(path, day)
    issued = pd.Timestamp(record["issued"])
    for s in STATIONS:
        tokens = measured(centers, lines[s])
        items = list(peaks(tokens, day - DAY, issued, record["url"]))
        values = {(p["at"], p["level"]) for p in items if p["at"].date() == day - DAY}
        if len(values) == 2 and len({t for t, h in values}) == 2:
            yield s, max(h for t, h in values), issued


def summary(p, dest, audit, chosen):
    results, table = {}, []
    for name, data in p.groupby("strategy", sort=False):
        results[name] = score(data, name)
        table.extend(results[name])
    failures = ["insufficient_coverage"]
    if chosen in results and set(p.station_id) == set(STATIONS):
        if chosen == "V2":
            failures = rejection(results[chosen], results["raw"])
        else:
            failures = reasons(results, chosen)
    pd.DataFrame(table).to_csv(dest / "metrics.csv", index=False)
    write_json(dest / "summary.json", dict(window=WINDOW, mode="retrospective",
               keys=len(audit), forecast=int(audit.forecast.sum()), observed=int(audit.observed.sum()),
               scored=int(audit.scored.sum()), selected=chosen, failed_conditions=failures))


def evaluate(run):
    lock = verify_lock(run)
    data = load(run)
    entries = read(run / "december_inventory.json")
    if [r["day"] for r in entries] != list(map(str, pd.date_range(START, END + DAY).date)):
        raise ValueError("Sai lịch bản tin")
    for rec in entries:
        if rec["file"] and digest(ROOT / rec["file"]) != rec["sha256"]:
            raise ValueError("PDF sau kiểm kê đã thay đổi")
    selected = lock["chosen"]
    models = {selected: read(run / "refit/model.json")}
    if selected != "V2":
        models["V2"] = read(run / "refit/baseline.json")
    with (run / "opened.json").open("x", encoding="utf-8") as fp:
        json.dump(dict(timestamp=now(), window=WINDOW, lock=digest(run / "lock.json"),
                       inventory=digest(run / "december_inventory.json")), fp, indent=2)
    dest = run / "test"
    dest.mkdir()
    calendar = Calendar()
    sources, forecasts, observed, editions = [], [], {}, []
    for r in inventory(2026).itertuples():
        if r.day >= "2026-11-27":
            day = pd.Timestamp(r.day).date()
            editions.append(calendar.add(day, ROOT / r.file, r.url))
            sources.append(dict(day=r.day, file=r.file, url=r.url, sha256=r.sha256))
    for r in data.loc[data.target_date >= "2026-11-28"].itertuples():
        calendar.observe(r.station_id, pd.Timestamp(r.target_date).date(),
                         r.observed_peak_m, r.label_available_at, r.observed_source)
    sources.extend(entries)
    pd.DataFrame(sources).to_csv(dest / "sources.csv", index=False)
    for day in pd.date_range(START - DAY, END + DAY).date:
        if day >= START:
            rec = entries[(day-START).days]
            if not rec["issue"]:
                # Only decode observations for day-1 after saving that day's predictions.
                for station, value, published in label(rec, day):
                    observed[station, day-DAY] = (value, published, rec["url"])
                    calendar.observe(station, day-DAY, value, published, rec["url"])
                if day < END:
                    editions.append(calendar.add(day, ROOT / rec["file"], rec["url"]))
        if day >= END:
            continue
        day_rows = []
        for station in STATIONS:
            row = calendar.row(station, day+DAY)
            if row is None:
                continue
            frame = pd.DataFrame([row])
            row["raw"] = row["forecast_peak_m"]
            for name, payload in models.items():
                row[name] = row["raw"] + float(infer(payload, frame)[0])
            day_rows.append(row)
        with (dest / "forecast_log.jsonl").open("a", encoding="utf-8") as fp:
            fp.write(json.dumps(dict(target=str(day+DAY), mode="retrospective",
                                     forecasts=json.loads(pd.DataFrame(day_rows).to_json(
                                         orient="records", date_format="iso", double_precision=15)))) + "\n")
        forecasts.extend(day_rows)
    pd.DataFrame(calendar.audit).to_csv(dest / "lineage.csv", index=False)
    pd.DataFrame(editions).to_csv(dest / "editions.csv", index=False)
    by_key = {(r["station_id"], r["target_date"]): r for r in forecasts}
    audit, scored = [], []
    for d in pd.date_range(START, END).date:
        for s in STATIONS:
            row = by_key.get((s, str(d)))
            obs = observed.get((s, d))
            audit.append(dict(station_id=s, target_date=str(d), forecast=row is not None,
                              observed=obs is not None, scored=bool(row and obs),
                              observed_peak_m=obs[0] if obs else None,
                              observed_source=obs[2] if obs else None))
            if not (row and obs):
                continue
            for name in ["raw", *models]:
                pred = row[name]
                scored.append(dict(station_id=s, target_date=str(d), strategy=name,
                                   decision_at=row["decision_at"], forecast_issued_at=row["forecast_issued_at"],
                                   label_available_at=obs[1], forecast_peak_m=row["raw"], observed_peak_m=obs[0],
                                   correction_m=pred-row["raw"], predicted_m=pred,
                                   error_cm=100*(obs[0]-pred), actual_grade=int(grades(obs[0])),
                                   predicted_grade=int(grades(pred))))
    audit = pd.DataFrame(audit)
    audit.to_csv(dest / "key_audit.csv", index=False)
    pred = pd.DataFrame(scored, columns=None if scored else [*KEY, "strategy"])
    pred.to_csv(dest / "predictions.csv", index=False)
    summary(pred, dest, audit, selected)
    write_json(run / "completed.json", dict(timestamp=now(), results=checksums(run, ["test"])))
    print(read(dest / "summary.json"))
