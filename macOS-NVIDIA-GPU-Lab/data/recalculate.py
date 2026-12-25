"""Recompute medians from published per-trial observations. No hardware needed."""
import csv
from collections import Counter
from decimal import Decimal
from pathlib import Path
from statistics import median

HERE = Path(__file__).resolve().parent


def require(condition, message):
    if not condition:
        raise ValueError(message)


def load(name, key):
    with (HERE / name).open(encoding="utf-8", newline="") as data:
        rows = list(csv.DictReader(data))
    ids = [tuple(row[k] for k in key) for row in rows]
    require(len(set(ids)) == len(ids), f"{name} duplicate trial")
    return rows


def med(rows, key):
    return median(Decimal(r[key]) for r in rows)


def windows():
    rows = load("window.csv", ["app", "trial"])
    require(len(rows) == 36, "window.csv length")
    for r in rows:
        require(0 <= Decimal(r["earliest_ms"]) <= Decimal(r["observed_ms"]), "window order")
        excluded = r["app"] == "wechat" and r["trial"] in {"10", "12"}
        require(int(r["flips_200ms"]) >= 0 and r["count_flips"] == str(int(not excluded)), "flip selection")
    print("app sample n first_observed_ms n_flips flips_200ms")
    for app, expected in [("wechat", (3, 4.5)), ("preview", (17, 18)), ("quicklook", (17.5, 20))]:
        for sample, target in zip("AB", expected):
            group = [r for r in rows if (r["app"], r["sample"]) == (app, sample)]
            valid = [r for r in group if r["count_flips"] == "1"]
            require(len(group) == 6 and med(valid, "flips_200ms") == target, "window group")
            print(app, sample, len(group), med(group, "observed_ms"), len(valid), med(valid, "flips_200ms"))


def waiting():
    rows = load("wait.csv", ["version", "batch", "trial"])
    batches = Counter((r["version"], r["batch"]) for r in rows)
    require(batches == {("RC24", "series1"): 6, ("RC24", "early"): 6,
                        ("RC25", "postboot"): 6, ("RC25", "additional"): 1}, "wait batches")
    for r in rows:
        require(r["sample"] == ("A" if int(r["trial"]) % 2 else "B"), "order")
        require(Decimal(r["enqueue_to_counter_ms"]) >= 0 and int(r["wait10"]) == 1, "wait count")
        require(all(int(r[k]) == 0 for k in ("wait50", "timeout", "drop", "fail", "allocfail")), "error count")
    print("version n wait10 enqueue_to_counter_ms all / A / B")
    for version in ("RC24", "RC25"):
        series = [r for r in rows if r["version"] == version and r["batch"] != "additional"]
        print(version, len(series), sum(int(r["wait10"]) for r in series),
              *(med([r for r in series if r["sample"] in sample], "enqueue_to_counter_ms")
                for sample in ("AB", "A", "B")))
    print("extra A event excluded from main comparison", next(
        r["enqueue_to_counter_ms"] for r in rows if r["batch"] == "additional"), "ms")


def compiler():
    rows = load("nir.csv", ["build", "stores", "trial"])
    require(len(rows) == 42, "nir.csv length")
    for row in rows:
        a, b, total = (Decimal(row[k]) for k in ("dead_write_ms", "copy_prop_ms", "combined_ms"))
        require(a > 0 and b > 0 and abs(total - a - b) <= Decimal("0.00001"), "NIR total")
    print("stores RC11_ms RC12_ms")
    for n in (128, 256, 512, 1024, 2048, 4096, 8192):
        values = []
        for build in ("RC11", "RC12"):
            group = [r for r in rows if r["build"] == build and int(r["stores"]) == n]
            require(sorted(r["trial"] for r in group) == ["1", "2", "3"], "NIR repetitions")
            values.append(med(group, "combined_ms"))
        print(n, *values)


if __name__ == "__main__":
    windows()
    waiting()
    compiler()
