"""Offline regression tests. Use a fresh copy with --cache completed or a full offline template."""
from pathlib import Path
import hashlib
import os
import plistlib
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent


def need(condition, msg):
    if not condition:
        raise ValueError(msg)


def run(root, *args, ok=True):
    r = subprocess.run([sys.executable, "-I", "-B", str(root / "prepare.py"), *args],
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=120)
    need((r.returncode == 0) == ok, "Unexpected result " + str(args) + " " + r.stdout.decode(errors="replace"))
    need(not list(root.glob(".p360-*")), "Leftover staging directory")
    return r.stdout


def files(directory):
    return {p.relative_to(directory).as_posix(): hashlib.sha256(p.read_bytes()).digest()
            for p in directory.rglob("*") if p.is_file()}


def one(root):
    out = root / "Local-P360"
    f = out / "EFI/OC/config.plist"
    report = run(root, "--offline")
    run(root, "--verify", str(out / "EFI"))
    identity = plistlib.loads(f.read_bytes())["PlatformInfo"]["Generic"]
    data = {k: identity[k] for k in ("SystemSerialNumber", "MLB", "SystemUUID", "ROM")}
    for v in data.values():
        need((v.encode() if isinstance(v, str) else v.hex().encode()) not in report, "Identity printed")
    return data


def test(root):
    for name in ("Tools", "Template", "Cache"):
        if (ROOT / name).exists():
            shutil.copytree(ROOT / name, root / name)
    for name in ("manifest.json", "prepare.py"):
        shutil.copyfile(ROOT / name, root / name)
    initial = files(root)
    output = root / "Local-P360"
    dest = output / "EFI"
    cfg = dest / "OC/config.plist"
    run(root, "--offline", "--check")
    need(not output.exists(), "Check created identity")
    first = one(root)
    previous = files(output)
    run(root, "--offline", ok=False)
    need(files(output) == previous, "Changed previous output")
    original = cfg.read_bytes()
    cfg.write_bytes(original.replace(b"MacPro7,1", b"MacPro6,1"))
    run(root, "--verify", str(dest), ok=False)
    cfg.write_bytes(original)
    (dest / "OC/OpenCore.efi").unlink()
    run(root, "--verify", str(dest), ok=False)
    shutil.rmtree(output)
    second = one(root)
    need(all(v != second[k] for k, v in first.items()), "Identity repeated")
    shutil.rmtree(output)
    targets = ["Template/OC/config.plist", "Template/OC/OpenCore.efi",
               "Tools/macserial" + {"darwin": "", "win32": ".exe", "linux": ".linux"}[sys.platform]]
    if (root / "Cache").is_dir() and not (root / "Template/OC/Drivers/HfsPlus.efi").exists():
        targets += ["Cache/AMFIPass.zip", "Cache/OcBinaryData.zip"]
    for item in targets:
        p = root / item
        old = p.read_bytes()
        p.write_bytes(b"broken")
        run(root, "--offline", ok=False)
        need(not output.exists(), "Partial output after error")
        p.write_bytes(old)
    if os.name != "nt":
        output.symlink_to(root / "Template", target_is_directory=True)
        run(root, "--offline", ok=False)
        output.unlink()
    need(initial == files(root), "Input modified")
    print("PASS  Two fresh identities, private output, recheck, no overwrite, missing file and tampering")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(prefix="P360 test ") as d:
        test(Path(d))
