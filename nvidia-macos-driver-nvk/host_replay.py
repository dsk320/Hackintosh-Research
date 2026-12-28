"""Check a trusted, local HighDelay merge checkout. Running its tests requires --run."""
import argparse
import os
from pathlib import Path
import platform
import re
import subprocess
import sys
import tempfile

BASE = "1dbd9aabf4a3f08a1ffc90e933be6bad471ecfdf"
VULKAN = "c46850864f4661461b0f6cb9922c058ffea4915e"
COMBINED = "c389b6846280c4a698c18628f4845d8fa38c71a1"
HEADS = {
    "90": ("666e22304b5c1536cf19c5116219c68dafbd1495", "05ea766dfea8953ae5c249112d7a91b0724e6ea6"),
    "92": ("3e665f629714d59b2933a8ce83daf80aa9fd00a5", "250c685aad02e807ea5a0c50e70a49a4e16ef0b3"),
}


def git(repo, *args):
    return subprocess.check_output(["git", "-C", str(repo), *args], text=True).strip()


def require(value, reason):
    if not value:
        raise ValueError(reason)


def check_checkout(repo):
    require(Path(git(repo, "rev-parse", "--show-toplevel")).resolve() == repo, "expected checkout root")
    require(not git(repo, "status", "--porcelain", "--ignored", "--untracked-files=all"),
            "use a clean, disposable checkout with no build outputs")


def inspect(number, driver, headers):
    check_checkout(driver)
    check_checkout(headers)
    require(git(driver, "rev-parse", "--is-shallow-repository") == "false", "full driver history required")
    if number == "combined":
        # The local merge commits are disposable. Verify the full pinned source tree.
        tree = COMBINED
    else:
        head, tree = HEADS[number]
        require(git(driver, "show", "-s", "--format=%P", "HEAD").split() == [BASE, head], "wrong merge parents")
    require(git(driver, "rev-parse", "HEAD^{tree}") == tree, "wrong merge tree")
    require(git(headers, "rev-parse", "HEAD") == VULKAN, "wrong Vulkan headers")
    workflow = (driver / ".github/workflows/tests.yml").read_text(encoding="utf-8")
    files = re.findall(r"\btest_\w+\.(?:py|c)\b", workflow.split("Native rotation")[0])
    require(len(set(files)) == len(files) == 76, "unexpected suite size")
    require(all((driver / "tools" / f).is_file() for f in files), "missing test")
    return [
        ["tools/run_all_tests.py", "-j", "3", *files],
        ["tools/rotation/native_modes_test.py"],
        ["tools/rotation/native_attributes_test.py"],
        ["tools/wine-nvk/test_provider_packages.py"],
    ]


def run(driver, headers, suite):
    require(platform.system() == "Darwin" and platform.machine() == "x86_64", "requires Intel macOS")
    require(os.geteuid() != 0, "use a regular account")
    require(sys.version_info >= (3, 11), "provider checks require Python 3.11 or newer")
    temp = Path(subprocess.check_output(["/usr/bin/getconf", "DARWIN_USER_TEMP_DIR"], text=True).strip())
    require(temp.is_absolute() and temp.is_dir(), "missing macOS user temporary directory")
    with tempfile.TemporaryDirectory(prefix="host-replay-", dir=temp) as work:
        root = Path(work).resolve()
        for name in ("tmp", "home", "cache"):
            (root / name).mkdir()
        (root / "home/Vulkan-Headers").symlink_to(headers, target_is_directory=True)
        env = dict(PATH=str(Path(sys.executable).parent) + ":/usr/bin:/bin:/usr/sbin:/sbin:/usr/local/bin", LANG="en_US.UTF-8",
                   HOME=str(root / "home"), TMPDIR=str(root / "tmp") + "/",
                   CLANG_MODULE_CACHE_PATH=str(root / "cache"),
                   PYTHONDONTWRITEBYTECODE="1", GIT_TERMINAL_PROMPT="0")
        for index, args in enumerate(suite):
            print("Running", args[0], flush=True)
            result = subprocess.run([sys.executable, *args], cwd=driver, env=env,
                                    stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                                    errors="replace", timeout=1800)
            print(result.stdout, flush=True)
            result.check_returncode()
            if index == 0:
                require("76 passed, 0 failed, 0 skipped, 0 not run, 0 not taken, of 76" in result.stdout,
                        "some host tests did not run")
    check_checkout(driver)
    check_checkout(headers)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pr", choices=(*HEADS, "combined"))
    parser.add_argument("driver", type=Path)
    parser.add_argument("headers", type=Path)
    parser.add_argument("--run", action="store_true", help="execute trusted checkout's host tests")
    args = parser.parse_args()
    driver, headers = args.driver.resolve(), args.headers.resolve()
    suite = inspect(args.pr, driver, headers)
    label = "Combined tree" if args.pr == "combined" else f"PR {args.pr}"
    print(f"{label} matches. 76 host tests, two rotation scripts and one provider suite.", flush=True)
    if args.run:
        run(driver, headers, suite)
        print("Local host tests passed.")
    else:
        print("Inspection only. No tests run.")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        sys.exit(str(exc))
