#!/usr/bin/env python3
"""Assemble one P360 EFI in a new, private directory. No mount, firmware or NVRAM access."""
import argparse
import base64
import hashlib
import io
import json
import os
from pathlib import Path
import plistlib
import re
import secrets
import subprocess
import sys
import tempfile
from urllib.request import Request, urlopen
import uuid
import zipfile

ROOT = Path(__file__).resolve().parent
CFG = "OC/config.plist"
BLANK = dict(SystemSerialNumber="", MLB="", SystemUUID="", ROM=bytes(6))
LIMIT = 32 * 1024 * 1024
OUTPUT = ROOT / "Local-P360"
TEMPLATE = ROOT / "Template"


class Problem(Exception):
    pass


def check(ok, text):
    if not ok:
        raise Problem(text)


def sha(b):
    return hashlib.sha256(b).hexdigest()


def relative(name):
    check(isinstance(name, str) and not any(c in name for c in "\\:\0")
          and all(p not in ("", ".", "..") for p in name.split("/")), "Invalid manifest path")
    return name


def read_local(root, name):
    path = root
    for part in relative(name).split("/"):
        path = path / part
        check(not path.is_symlink(), "Unexpected symbolic link")
    check(path.is_file() and path.stat().st_size <= LIMIT, "Missing or oversized file " + name)
    return path.read_bytes()


def run_binary(plan, base, *args):
    suffix = {"darwin": "", "win32": ".exe", "linux": ".linux"}.get(sys.platform)
    check(suffix is not None, "Use macOS, x64 Windows or x86-64 Linux")
    name = "Tools/" + base + suffix
    check(sha(read_local(ROOT, name)) == plan["tools"][name], "Tool checksum mismatch " + name)
    result = subprocess.run([str(ROOT / name), *args], cwd=str(ROOT), stdin=subprocess.DEVNULL,
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=30)
    check(result.returncode == 0, base + " failed. No private values were logged.")
    return result.stdout


def gen(plan):
    output = run_binary(plan, "macserial", "--model", "MacPro7,1", "--num", "1")
    match = re.fullmatch(rb"([A-Z0-9]{12})\s*\|\s*([A-Z0-9]{17})", output.strip())
    check(match, "Unexpected macserial output")
    return dict(SystemSerialNumber=match[1].decode("ascii"), MLB=match[2].decode("ascii"),
                SystemUUID=str(uuid.uuid4()).upper(), ROM=b"\x02" + secrets.token_bytes(5))


def validate_id(g):
    check(isinstance(g["ROM"], bytes) and len(g["ROM"]) == 6 and g["ROM"][0] == 2
          and re.fullmatch("[A-Z0-9]{12}", g["SystemSerialNumber"])
          and re.fullmatch("[A-Z0-9]{17}", g["MLB"])
          and uuid.UUID(g["SystemUUID"]).version == 4, "Invalid generated identity")


def replace_ids(data, old, new):
    # Change only the four XML payloads. Preserve ordering, bytes and OC data types.
    p = plistlib.loads(data)
    g = p["PlatformInfo"]["Generic"]
    check(g["SystemProductName"] == "MacPro7,1" and all(g[k] == old[k] for k in BLANK),
          "Wrong model or non-empty identity template")
    for key in BLANK:
        pattern = rb"(<key>" + key.encode() + rb"</key>\s*<(string|data)>)[^<]*(</\2>)"
        payload = base64.b64encode(new[key]) if key == "ROM" else new[key].encode("ascii")
        data, count = re.subn(pattern, lambda m: m[1] + payload + m[3], data)
        check(count == 1, "Unexpected plist structure")
        g[key] = new[key]
    check(plistlib.loads(data) == p, "Unexpected config change")
    return data


def sources(plan, offline, cache):
    for name, desc in plan["sources"].items():
        name = relative(name)
        paths = desc["members"]
        if cache is None and all((TEMPLATE / relative(k)).is_file() for k in paths):
            continue
        cached = ROOT / "Cache" / name
        if cache is None and cached.exists():
            data = read_local(ROOT, "Cache/" + name)
        else:
            check(not offline, "Offline source required in Cache/" + name)
            url = desc["url"]
            check(url.startswith(("https://github.com/", "https://codeload.github.com/",
                                  "https://raw.githubusercontent.com/")), "Unexpected source host")
            print("Fetching", name, flush=True)
            with urlopen(Request(url, headers={"User-Agent": "P360-EFI-Builder/1"}), timeout=45) as response:
                check(response.geturl().startswith("https://"), "Non-HTTPS download")
                data = response.read(LIMIT + 1)
        check(len(data) <= LIMIT, "Archive too large")
        if desc.get("sha256"):
            check(sha(data) == desc["sha256"], name + " archive checksum mismatch")
        # GitHub can repackage source ZIPs. Never unpack arbitrary paths, pin every selected byte.
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            for dest, member in paths.items():
                check(relative(dest) in plan["files"], "Unexpected source member")
                info = z.getinfo(member)
                check(info.file_size <= LIMIT, "Source member too large")
                content = z.read(info)
                check(sha(content) == plan["files"][dest], "Upstream file mismatch " + dest)
                yield dest, content
        if cache is not None:
            (cache / name).write_bytes(data)


def assemble(plan, dest, offline, cache):
    assets = dict(sources(plan, offline, cache))
    for name, digest in plan["files"].items():
        relative(name)
        data = assets.get(name)
        if data is None:
            data = read_local(ROOT, "Template/" + name)
        check(sha(data) == digest, "Template checksum mismatch " + name)
        target = dest / name
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("xb") as out:
            out.write(data)


def inspect(plan, root, personalized):
    check(not root.is_symlink() and root.is_dir(), "EFI folder missing or symlink")
    paths = set()
    for f in root.rglob("*"):
        check(not f.is_symlink(), "Unexpected symlink in EFI")
        if f.is_file():
            paths.add(f.relative_to(root).as_posix())
    check(paths == set(plan["files"]) and len(paths) == 128, "EFI file inventory mismatch")
    for name, expected in plan["files"].items():
        data = read_local(root, name)
        if name == CFG:
            config = plistlib.loads(data)
            g = config["PlatformInfo"]["Generic"]
            if personalized:
                validate_id(g)
                data = replace_ids(data, g.copy(), BLANK)
            else:
                check(all(g[k] == v for k, v in BLANK.items()), "Template identity not empty")
        check(sha(data) == expected, "Unexpected data in " + name)
    for group, sub in [(config["ACPI"]["Add"], "ACPI"), (config["UEFI"]["Drivers"], "Drivers"),
                       (config["Misc"]["Tools"], "Tools")]:
        for item in group:
            check("OC/" + sub + "/" + item["Path"] in paths, "Missing " + sub + " dependency")
    for item in config["Kernel"]["Add"]:
        prefix = "OC/Kexts/" + item["BundlePath"] + "/"
        info = plistlib.loads(read_local(root, prefix + item["PlistPath"]))
        exe = item["ExecutablePath"]
        check((not exe and not info.get("CFBundleExecutable")) or
              (prefix + exe in paths and Path(exe).name == info.get("CFBundleExecutable")),
              "Kext executable mismatch " + item["BundlePath"])
    report = run_binary(plan, "ocvalidate", str(root / CFG))
    check(b"1.0.9" in report and b"No issues found" in report, "ocvalidate did not confirm 1.0.9")
    print("PASS  128 files, 23 kexts, config and references, ocvalidate 1.0.9")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    group = ap.add_mutually_exclusive_group()
    group.add_argument("--check", action="store_true", help="Check template without generating an identity")
    group.add_argument("--verify", type=Path, metavar="EFI", help="Verify generated EFI offline, without changes")
    ap.add_argument("--offline", action="store_true", help="Use only bundled files or Cache/ ZIPs")
    group.add_argument("--cache", action="store_true", help="Save verified upstream ZIPs for local offline use")
    args = ap.parse_args()
    if args.cache and args.offline:
        ap.error("--cache requires a connection")
    os.umask(0o077)
    if hasattr(os, "geteuid"):
        check(os.geteuid() != 0, "Use a regular account. Administrator privileges are not required.")
    plan = json.loads(read_local(ROOT, "manifest.json"))
    if args.verify:
        inspect(plan, args.verify.absolute(), True)
        return
    check(not any(p.lower() in ("efi", "ocstart") for p in ROOT.parts), "Extract to a working folder first")
    if args.cache:
        check(not os.path.lexists(ROOT / "Cache"), "Cache already exists. Nothing was overwritten.")
    elif not args.check:
        check(not os.path.lexists(OUTPUT), "Local-P360 already exists. Nothing was overwritten.")
    with tempfile.TemporaryDirectory(prefix=".p360-", dir=str(ROOT)) as work:
        stage = Path(work) / "EFI"
        cache = Path(work) / "Cache" if args.cache else None
        if cache is not None:
            cache.mkdir()
        assemble(plan, stage, args.offline, cache)
        inspect(plan, stage, False)
        if cache is not None:
            check(not os.path.lexists(ROOT / "Cache"), "Cache already exists")
            cache.rename(ROOT / "Cache")
            print("Ready  Cache/  -  No identity was generated.")
            return
        if args.check:
            return
        fresh = gen(plan)
        validate_id(fresh)
        cfg = stage / CFG
        cfg.write_bytes(replace_ids(cfg.read_bytes(), BLANK, fresh))
        inspect(plan, stage, True)
        OUTPUT.mkdir(mode=0o700, exist_ok=False)
        try:
            stage.rename(OUTPUT / "EFI")
        except OSError:
            OUTPUT.rmdir()
            raise
    print("Ready  Local-P360/EFI  -  Keep this folder private. No installation was performed.")


if __name__ == "__main__":
    try:
        main()
    except (Problem, OSError, ValueError, KeyError, TypeError, zipfile.BadZipFile,
            subprocess.SubprocessError, plistlib.InvalidFileException) as err:
        message = str(err) if isinstance(err, Problem) else type(err).__name__ + " (see README.md)"
        sys.exit("STOP  " + message)
