"""Offline smoke tests for the experiment archive. Uses only Python 3.9+."""
import csv
import re
import runpy
import subprocess
import sys
import xml.etree.ElementTree as ET
from html.parser import HTMLParser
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


def prose(doc):
    text = doc.read_text(encoding="utf-8")
    return re.sub(r"^ {0,3}(`{3,}|~{3,})[^\n]*\n.*?^ {0,3}\1[ \t]*$", "", text,
                  flags=re.MULTILINE | re.DOTALL)


class PageLinks(HTMLParser):
    def __init__(self, text):
        super().__init__()
        self.urls = re.findall(r"\]\(([^)\n]+)\)", text)
        self.images = set(re.findall(r"!\[[^\]]*\]\(([^)\n]+)\)", text))
        self.feed(text)
        self.close()

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        if tag == "a" and "href" in values:
            self.urls.append(values["href"])
        if tag == "img":
            check(values.get("alt"), "missing image description")
            self.urls.append(values["src"])
            self.images.add(values["src"])
        if tag == "source":
            for candidate in values["srcset"].split(","):
                url = candidate.split()[0]
                self.urls.append(url)
                self.images.add(url)


def check_figures(used):
    figures = set((GPU / "figures").glob("*.svg"))
    translations = {p: p.with_name(p.name.replace("-en", "")) for p in figures if "-en" in p.stem}
    check(translations and set(translations.values()) <= figures, "missing chart translations")
    for page, excluded in (("README.md", translations.keys()), ("README.en.md", translations.values())):
        expected = figures - set(excluded)
        check(used.get(page) == expected, f"{page} missing or incorrect images")
    for path in figures:
        root = ET.parse(path).getroot()
        check(root.tag == "{http://www.w3.org/2000/svg}svg", path.name)
        ids, refs = set(), set()
        for element in root.iter():
            if "id" in element.attrib:
                key = element.get("id")
                check(key not in ids, f"{path.name} duplicate id {key}")
                ids.add(key)
            for name, value in element.attrib.items():
                if name.endswith("href"):
                    check(value.startswith("#"), f"{path.name} external reference")
                    refs.add(value[1:])
                refs.update(re.findall(r"url\(#([^)]+)\)", value))
        check(refs <= ids and {"title", "desc"} <= ids, f"{path.name} SVG references")
    print(f"Verified {len(figures)} homepage illustrations and badges")


def check_links():
    docs = [*sorted(ROOT.glob("*.md")), *sorted(DRIVER.glob("*.md"))]
    for folder in (P360, ENGINE, GPU):
        docs.extend(sorted(folder.rglob("*.md")))
    local, used = 0, {}
    for doc in docs:
        links = PageLinks(prose(doc))
        if doc in (ROOT / "README.md", ROOT / "README.en.md"):
            used[doc.name] = {(ROOT / unquote(url)).resolve() for url in links.images}
        for url in links.urls:
            parts = urlsplit(url)
            if parts.scheme == "https" and parts.netloc:
                continue
            check(url and not parts.scheme and not parts.netloc, f"{doc.name} invalid URL {url}")
            target = (doc.parent / unquote(parts.path)).resolve() if parts.path else doc
            check(target.is_relative_to(ROOT) and target.exists(), f"{doc.name} broken link {url}")
            if parts.fragment:
                body = prose(target / "README.md" if target.is_dir() else target)
                headings = re.findall(r"^#+[ \t]+(.+)$", body, flags=re.MULTILINE)
                slugs = {re.sub(r"[^\w -]", "", h.lower().strip()).replace(" ", "-") for h in headings}
                check(unquote(parts.fragment) in slugs, f"{doc.name} missing heading {url}")
            local += 1
    print(f"Checked {len(docs)} documents and {local} local links", flush=True)
    check_figures(used)


def check_compatibility():
    states = {"实机正常": "Working", "有条件": "Conditional",
              "存在问题": "Known issue", "未验证": "Unverified"}

    def rows(filename):
        results = []
        for line in prose(ROOT / filename).splitlines():
            if line.startswith("| ["):
                cells = [cell.strip() for cell in line.strip("|").split("|")]
                links = re.findall(r"\]\(([^)\n]+)\)", line)
                check(len(cells) == 3 and links, f"{filename} malformed row {line}")
                status = states.get(cells[1]) if filename == "COMPATIBILITY.md" else cells[1]
                check(status in states.values(), f"{filename} unknown status {cells[1]}")
                results.append((status, links))
        return results

    zh, en = rows("COMPATIBILITY.md"), rows("COMPATIBILITY.en.md")
    check(zh and len(zh) == len(en), "compatibility row count")
    for i, (left, right) in enumerate(zip(zh, en), 1):
        check(left == right, f"compatibility row {i} status or evidence mismatch")
    print(f"Matched {len(zh)} compatibility rows in both languages")


def check_reproduction():
    # Different prose is expected. Commands and machine output should match.
    def blocks(path):
        body = path.read_text(encoding="utf-8")
        code = re.findall(r"^```(sh|text)\n(.*?)^```$", body, re.MULTILINE | re.DOTALL)
        return [(lang, block) for lang, block in code
                if lang == "sh" or block.startswith(("driver:", "direct pending="))]

    zh = blocks(DRIVER / "REPRODUCE.md")
    en = blocks(DRIVER / "REPRODUCE.en.md")
    check(zh and zh == en, "reproduction commands or expected output differ")
    steps = [block for lang, block in zh if lang == "sh"]
    pins = runpy.run_path(str(DRIVER / "host_replay.py"))
    merge = runpy.run_path(str(DRIVER / "merge_orders.py"))
    _, _, tree = merge["snapshots"]("driver")
    check(tree == pins["COMBINED"] and any(tree in block for _, block in zh), "driver source tree")
    check(any(pins["VULKAN"] in step for step in steps), "Vulkan headers in guide")
    print(f"Matched {len(steps)} shell blocks and pinned inputs in both reproduction guides")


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
    check_compatibility()
    check_reproduction()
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
