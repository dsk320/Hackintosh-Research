"""Compare a local UTBMap Info.plist to one P360 example, without editing it."""
import argparse
import plistlib
import re
from pathlib import Path

EXPECTED = set("HS08 SS02 HS05 SS01 HS10 SS04 HS04 SS03 HS02 SS09 HS07 HS06 HS01 HS03 HS09".split())


def inspect(root):
    for entry in root.get("IOKitPersonalities", {}).values():
        entries = entry.get("IOProviderMergeProperties", {}).get("ports", {})
        if entries:
            known = {k for k in entries if re.fullmatch(r"(HS|SS)[0-9]{2}", k)}
            yield len(entries), sorted(EXPECTED - known), sorted(known - EXPECTED), len(entries) - len(known)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("info_plist", type=Path)
    args = parser.parse_args()
    with args.info_plist.open("rb") as stream:
        rows = list(inspect(plistlib.load(stream)))
    if not rows:
        parser.error("no IOKitPersonalities / IOProviderMergeProperties / ports dictionary found")
    for idx, (count, missing, extra, other) in enumerate(rows, 1):
        print(f"#{idx} total={count}, missing={missing}, extra={extra}, other names={other}")
