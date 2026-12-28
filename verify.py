"""Offline smoke tests for the experiment archive. Uses only Python 3.9+."""
import csv
import re
import runpy
import subprocess
import sys
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parent
GPU = ROOT / "macOS-NVIDIA-GPU-Lab"
P360 = ROOT / "ThinkStation-P360-Hackintosh"
ENGINE = ROOT / "UnrealEngine-NVIDIA-macOS"
DRIVER = ROOT / "nvidia-macos-driver-nvk"


def check(condition, label):
    if not condition:
        raise ValueError(label)


def check_links():
    docs = [ROOT / "README.md", *sorted(DRIVER.glob("*.md"))]
    for folder in (P360, ENGINE, GPU):
        docs.extend(sorted(folder.rglob("*.md")))
    local = 0
    for doc in docs:
        text = doc.read_text(encoding="utf-8")
        for url in re.findall(r"\]\(([^)\n]+)\)", text):
            parts = urlsplit(url)
            if parts.scheme == "https" and parts.netloc:
                continue
            target = (doc.parent / unquote(parts.path)).resolve() if parts.path else doc
            check(target.is_relative_to(ROOT) and target.exists(), f"{doc.name} broken link {url}")
            if parts.fragment:
                body = target.read_text(encoding="utf-8")
                headings = re.findall(r"^#+\s+(.+)$", body, flags=re.MULTILINE)
                check(unquote(parts.fragment) in headings, f"missing heading {url}")
            local += 1
    print(f"Checked {len(docs)} documents and {local} local links", flush=True)


def check_hardware_examples():
    example = runpy.run_path(str(P360 / "check_map.py"))
    ports = re.findall(r"\b(?:HS|SS)[0-9]{2}\b",
                       "\n".join(line for line in (P360 / "usb.md").read_text(encoding="utf-8").splitlines()
                                 if line.startswith("| ")))
    check(len(ports) == len(set(ports)) == 15, "USB port count")
    fixture_ports = dict.fromkeys(ports, {})
    fixture = {"IOKitPersonalities": {"test": {"IOProviderMergeProperties": {"ports": fixture_ports}}}}
    check(list(example["inspect"](fixture)) == [(15, [], [], 0)], "USB map")
    fixture_ports.pop("HS08")
    fixture_ports["SS99"] = {}
    check(list(example["inspect"](fixture)) == [(15, ["HS08"], ["SS99"], 0)], "USB mismatch")
    text = (P360 / "display.md").read_text(encoding="utf-8")
    modes = re.findall(r"\| (\d+) × (\d+) (普通|HiDPI) \| (\d+) × (\d+) \| ([\d.]+)× \| ([\d.]+)%", text)
    check(len(modes) == 4, "display mode count")
    for w, h, mode, px, py, ratio, scale in modes:
        factor = 2 if mode == "HiDPI" else 1
        check((int(w)*factor, int(h)*factor) == (int(px), int(py)), "display scale")
        check(abs(int(px)*int(py)/(2560*1440) - float(ratio)) < 0.005, "pixel ratio")
        check(abs(256000/int(w) - float(scale)) < 0.05, "linear UI ratio")


def check_reviews():
    with (DRIVER / "reviews.csv").open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    check(len(rows) == len({r["pull_request"] for r in rows}) == 11, "review count")
    text = (DRIVER / "README.md").read_text(encoding="utf-8")
    for row in rows:
        check("(" + row["pull_request"] + ")" in text, row["pull_request"])
        for key in ("source_commit", "upstream_at_check"):
            check(re.fullmatch("[0-9a-f]{40}", row[key]), key)


def check_rust_cases():
    with (DRIVER / "rust-90.csv").open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    check(len(rows) == len({(r["target"], r["case"]) for r in rows}) == 56, "Rust cases")
    check(len({r["target"] for r in rows}) == 12, "Rust targets")
    states = [(r["upstream"], r["pr90"]) for r in rows]
    check(states.count(("ok", "ok")) == 52 and states.count(("FAILED", "FAILED")) == 2,
          "unchanged Rust results")
    improved = {r["case"] for r in rows if r["upstream"] == "FAILED" and r["pr90"] == "ok"}
    check(improved == {"a_store_without_any_forwarded_load_can_be_dead",
                       "forward_nested_handles_without_materializing_a_buffer_address"}, "Rust improvements")
    target = [r for r in rows if r["target"] == "opaque_dead_stores"]
    check(len(target) == 5 and all(r["pr90"] == "ok" for r in target), "targeted regressions")


def check_combined_uploads():
    def load(name):
        with (GPU / "upload" / name).open(encoding="utf-8", newline="") as stream:
            return list(csv.DictReader(stream))

    def signatures(records):
        fields = "width height bpp mixed pitch alloc frame update crc32".split()
        return {tuple(row[key] for key in fields) for row in records}

    combo = load("combo-20261228.csv")
    archive = load("frames.csv")
    check(len(combo) == len(signatures(combo)) == 72, "unique upload records")
    for run_id in ("1", "2", "3", "4"):
        reference = [row for row in archive if row["run"] == run_id]
        check(len(reference) == 72 and signatures(combo) == signatures(reference),
              f"upload results vs run {run_id}")
    for row in combo:
        pending = int(row["mixed"]) + (int(row["frame"]) % 4 != 3)
        check(row["vram"] == "0" and int(row["pending"]) == pending, "host upload queue")
    print("Matched 72 upload signatures against each of four archived runs")


def check_video_pair():
    with (GPU / "video" / "pair-20261228.csv").open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    check(sorted(int(r["case_id"]) for r in rows) == list(range(1, 22)), "video cases")
    check(all(r["result"] == "PASS" and int(r["sample_differences"]) == 0 for r in rows),
          "video comparison")
    pairs = [r for r in rows if r["mode"] == "pair"]
    recovery = [r for r in rows if r["mode"] != "pair"]
    check(sorted(int(r["depth"]) for r in pairs) == [8]*8 + [10]*8, "paired depths")
    check(all(r["codec"] == "AV1" and int(r["frames_checked"]) == 16 for r in pairs),
          "paired video frames")
    check(sum(int(r["frames_checked"]) for r in recovery) == 48, "recovery frames")
    check(sum(int(r["expected_failed_opens"]) for r in recovery) == 13, "expected failures")
    check(all(r["observed_status"] == "-12911" and
              r["fd_after_each_failure"] == r["fd_expected"] == "10" for r in recovery),
          "descriptor counts after induced failures")
    print("Verified video pair summary for 21 cases and 304 frames")


def run(directory, *argv):
    subprocess.run([sys.executable, "-B", *argv], cwd=directory, check=True)


if __name__ == "__main__":
    if not __debug__:
        sys.exit("Run without -O so that assertions remain enabled.")
    check_links()
    check_hardware_examples()
    check_reviews()
    check_rust_cases()
    check_video_pair()
    check_combined_uploads()
    run(GPU / "data", "recalculate.py")
    run(GPU / "simulator", "verify.py")
    run(GPU / "upload", "verify.py")
    run(ENGINE, "frames.py", "--summary", "measurements.csv")
    print("PASS. Offline checks only. Hardware and upstream CI are separate.")
