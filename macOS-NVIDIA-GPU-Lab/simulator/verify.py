"""Recompute the Simulator tables from the numeric CSVs. Python 3.9+, standard library only."""
import csv
import statistics
from pathlib import Path

HERE = Path(__file__).resolve().parent


def rows(name):
    with (HERE / (name + ".csv")).open(encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


def total(data, field):
    return sum(int(row[field]) for row in data)


def check(condition, message):
    if not condition:
        raise ValueError(message)


def check_frames():
    runs = rows("runs")
    tail = rows("tail")
    gaps = rows("long-gaps")
    print("group,frames,fps,p99_ms,max_ms,over25,over50,max_drawable_ms")
    groups = ("hidpi-12", "hidpi-13", "hidpi-13-extra", "native-13", "native-13-detail")
    for group in groups:
        trials = [r for r in runs if r["group"] == group]
        late = [r for r in gaps if r["group"] == group]
        ranks = [r for r in tail if r["group"] == group]
        frames = total(trials, "frames")
        intervals = frames - len(trials)
        fps = intervals * 1000 / sum(float(r["elapsed_ms"]) for r in trials)
        upper = [float(r["gap_ms"]) for r in ranks]
        count = intervals // 100 + 1
        check(len(trials) == (5 if group == "hidpi-13-extra" else 3), group)
        check(upper == sorted(upper, reverse=True) and len(upper) == count, group)
        check([int(r["descending_rank"]) for r in ranks] == list(range(1, count + 1)), group)
        high = sorted([float(r["gap_ms"]) for r in late], reverse=True)
        check(len(high) == total(trials, "gaps_gt25") == sum(x > 25 for x in upper), group)
        check(all(abs(a-b) < 0.0001 for a,b in zip(high, upper)), group)
        check(sum(x > 50 for x in upper) == total(trials, "gaps_gt50"), group)
        worst = max(float(r["max_drawable_ms"]) for r in trials)
        print(f"{group},{frames},{fps:.2f},{upper[-1]:.2f},{upper[0]:.2f},"
              f"{len(high)},{total(trials,'gaps_gt50')},{worst:.2f}")
    subset = [r for r in gaps if r["group"].startswith("hidpi-13")]
    slow = [r for r in subset if float(r["next_drawable_ms"]) > 1000/60]
    prior_done = [r for r in slow if r["prior_completion_relative_ms"]
                  and float(r["prior_completion_relative_ms"]) <= 0]
    check((len(subset),len(slow),len(prior_done)) == (13,10,6), "drawable waits")
    print("HiDPI RC13 long gaps / slow drawable / prior work completed",len(subset),len(slow),len(prior_done))


def check_surface():
    data = rows("surface")
    for action in ("discard", "load", "clear"):
        medians = []
        for version in ("13", "14"):
            times = [float(r["completed_us"]) for r in data
                     if r["version"] == version and r["action"] == action]
            check(len(times) == 48, action)
            medians.append(statistics.median(times) / 1000)
        a, b = medians
        print(f"{action} median ms {a:.5f} -> {b:.5f}, {(1-b/a)*100:.1f}% reduction")


def check_pixels():
    data = rows("astc")
    values = [total(data, f) for f in ("channels", "mismatch_arm", "mismatch_nearest_vs_arm",
                                       "mismatch_gpu_vs_nearest", "disagreements_among_five")]
    check(values == [768,57,52,15,0] and max(int(r["max_abs_arm"]) for r in data) == 1, "ASTC")
    print("ASTC channels / differing from Arm U8 / nearest vs Arm / GPU vs nearest / five-way differences", *values)
    data = rows("srgb")
    delta = max(int(r["max_byte_delta"]) for r in data if r["max_byte_delta"])
    values = (len(data), total(data,"pixels"), delta, total(data,"errors"))
    check(values == (46,52224,1,0), "sRGB")
    print("sRGB cases / pixels / max byte delta / mismatches outside tolerance", *values)


if __name__ == "__main__":
    check_frames()
    check_surface()
    check_pixels()
