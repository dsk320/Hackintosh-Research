"""Recompute the six paired surface-upload cases with Python's standard library."""
import csv
import re
import sys
from collections import defaultdict
from decimal import Decimal
from pathlib import Path
from statistics import median

HERE = Path(__file__).resolve().parent
CASES = (
    (1281, 719, 4, 0),
    (4352, 2448, 4, 0),
    (4267, 2439, 4, 0),
    (4267, 2439, 4, 1),
    (3197, 1731, 8, 1),
    (4352, 2448, 4, 1),
)
UPDATES = ("full", "corner", "strip", "same")
GROUPS = (("cold", 2), ("changed", 16), ("same", 6))
FIELDS = ("width", "height", "bpp", "mixed", "class", "n_each",
          "A_median_ms", "B_median_ms", "A_max_ms", "B_max_ms")


def check(ok, message):
    if not ok:
        raise ValueError(message)


def load(path):
    samples = defaultdict(list)
    seen = set()
    checksums = {}
    with path.open(encoding="utf-8", newline="") as source:
        for line, row in enumerate(csv.DictReader(source), 2):
            where = f"{path.name} line {line}"
            run, build, frame = int(row["run"]), row["build"], int(row["frame"])
            case = tuple(int(row[key]) for key in FIELDS[:4])
            check(case in CASES and 0 <= frame < 12, where + " unexpected case or frame")
            check(1 <= run <= 4 and build == "ABBA"[run - 1], where + " bad run order")
            key = run, case, frame
            check(key not in seen, where + " duplicate frame")
            seen.add(key)

            width, height, bpp, mixed = case
            pitch = (width * bpp + 63) // 64 * 64
            check(int(row["pitch"]) == pitch and int(row["alloc"]) == pitch * height,
                  where + " surface layout differs from measured case")
            update, crc = row["update"], row["crc32"]
            check(update == UPDATES[frame % 4], where + " wrong update sequence")
            check(re.fullmatch(r"[0-9a-f]{8}", crc), where + " malformed CRC32")
            check(checksums.setdefault((case, frame), crc) == crc, where + " readback differs")

            times = [Decimal(row[name + "_ms"]) for name in ("encode", "commit", "wait", "total")]
            check(all(t.is_finite() and t >= 0 for t in times), where + " invalid duration")
            check(abs(sum(times[:3]) - times[3]) <= Decimal("0.0002"), where + " inconsistent total")
            group = "cold" if frame == 0 else "same" if update == "same" else "changed"
            samples[case, group, build].append(times[3])
    check(len(seen) == len(CASES) * 4 * 12, "incomplete set of 288 frames")
    for (case, frame), crc in checksums.items():
        if UPDATES[frame % 4] == "same":
            check(crc == checksums[case, frame - 1], "unchanged primary surface differs")
    return samples


def compute(samples):
    for case in CASES:
        for group, n in GROUPS:
            a, b = (samples[case, group, k] for k in "AB")
            check(len(a) == len(b) == n, "unbalanced groups")
            values = median(a), median(b), max(a), max(b)
            yield [*map(str, case), group, str(n), *(format(v, ".5f") for v in values)]


def main():
    result = [list(FIELDS), *compute(load(HERE / "frames.csv"))]
    if sys.argv[1:] == ["--csv"]:
        csv.writer(sys.stdout, lineterminator="\n").writerows(result)
        return
    if len(sys.argv) > 1:
        raise SystemExit("usage: python3 verify.py [--csv]")
    with (HERE / "summary.csv").open(encoding="utf-8", newline="") as f:
        check(result == list(csv.reader(f)), "summary.csv differs from the computed statistics")
    print("PASS 288 frames, 6 cases, 18 summary rows, matching primary-surface CRC32 values")
    for w, h, bpp, mixed, group, n, a, b, *_ in result[1:]:
        if group == "changed":
            print(f"{w}x{h}  {bpp} B/px  mixed={mixed}  n={n}/build  A {a} ms  B {b} ms")


if __name__ == "__main__":
    main()
