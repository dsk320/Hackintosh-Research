"""Read one-column interval_ms samples or check a historical summary."""
import argparse
import csv
import math
from pathlib import Path


def analyze(intervals):
    values = sorted(intervals)
    if not values or not all(math.isfinite(x) and x > 0 for x in values):
        raise ValueError("provide finite, positive intervals in ms")
    count = len(values)
    total = math.fsum(values)
    result = {"n": count, "seconds": total / 1000, "fps": count * 1000 / total}
    for pct in (50, 95, 99, 100):
        result[f"p{pct}_ms"] = values[math.ceil(pct * count / 100) - 1]
    result["over_100_ms"] = sum(x > 100 for x in values)
    return result


def check(row):
    n, t, fps = int(row["intervals"]), float(row["seconds"]), float(row["reported_fps"])
    # Historical short runs were recorded with second-level rounding to 0.001 s.
    if n < 1 or not (t > 0 and fps > 0 and abs(n / t - fps) <= 0.02):
        raise ValueError("inconsistent timing for " + row["run"])
    quantiles = [float(row[k]) for k in ("p50_ms", "p95_ms", "p99_ms", "max_ms") if row[k]]
    if not all(0 < x < math.inf for x in quantiles) or quantiles != sorted(quantiles):
        raise ValueError("invalid percentiles")
    if row["over100_ms"]:
        over = int(row["over100_ms"])
        if not 0 <= over <= n or (over > 0) != (float(row["max_ms"]) > 100):
            raise ValueError("inconsistent spike count")
    return n / t


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--samples", type=Path)
    mode.add_argument("--summary", type=Path)
    args = parser.parse_args()
    with (args.samples or args.summary).open(encoding="utf-8-sig", newline="") as file:
        rows = list(csv.DictReader(file))
    if not rows:
        parser.error("empty CSV")
    if args.samples:
        print(analyze(float(row["interval_ms"]) for row in rows))
    else:
        for row in rows:
            print(f"{row['run']} {check(row):.3f} FPS")
