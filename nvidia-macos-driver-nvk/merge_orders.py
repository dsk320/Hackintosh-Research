"""Check the Dec 25 snapshots in a disposable bare repo. Optional export, no fetch."""
import argparse
import csv
import itertools
import os
from pathlib import Path
import re
import subprocess
import tempfile

SETS = {
    "driver": ("HighDelay/nvidia-macos-driver-nvk", (90, 91, 92, 93),
               "c389b6846280c4a698c18628f4845d8fa38c71a1"),
    "video": ("mickys/nvenc", (5, 6),
              "abdf276303dfc1eddced53cd35c3fa3acd19eb04"),
}


def run(repo, *args):
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull,
               GIT_NO_LAZY_FETCH="1", GIT_NO_REPLACE_OBJECTS="1")
    for who in ("AUTHOR", "COMMITTER"):
        env[f"GIT_{who}_NAME"] = "Local merge test"
        env[f"GIT_{who}_EMAIL"] = "test@localhost"
        env[f"GIT_{who}_DATE"] = "2026-12-25T12:00:00Z"
    result = subprocess.run(["git", "-C", str(repo), *args], text=True,
                            env=env, capture_output=True)
    if result.returncode:
        raise SystemExit(f"git {args[0]} failed\n{result.stderr}{result.stdout}")
    return result.stdout.strip()


def snapshots(group):
    project, numbers, expected = SETS[group]
    with Path(__file__).with_name("reviews.csv").open(encoding="utf-8", newline="") as f:
        records = {r["pull_request"]: r for r in csv.DictReader(f)}
    selected = [records[f"https://github.com/{project}/pull/{n}"] for n in numbers]
    base, = {r["upstream_at_check"] for r in selected}
    tips = [r["source_commit"] for r in selected]
    if len(set(tips)) != len(numbers) or not all(
            re.fullmatch("[0-9a-f]{40}", sha) for sha in [base] + tips):
        raise SystemExit("Expected distinct, pinned commits")
    return base, tips, expected


def check(group, source, repo, export=None):
    base, tips, expected = snapshots(group)
    run(repo, "init", "--quiet", "--bare", "--template=")
    # Share committed objects read-only. Keep generated trees and commits temporary.
    def path(key):
        return Path(run(source, "rev-parse", "--path-format=absolute", "--git-path", key))

    objects = str(path("objects"))
    if "\n" in objects or "\r" in objects:
        raise SystemExit("Unsupported object directory")
    (repo / "objects/info/alternates").write_text(objects + "\n", encoding="utf-8")
    shallow = path("shallow")
    if shallow.is_file():
        (repo / "shallow").write_bytes(shallow.read_bytes())
    for sha in [base] + tips:
        if run(repo, "cat-file", "-t", sha) != "commit":
            raise SystemExit(f"Expected commit {sha}")
    commits = {(): base}
    trees = {}
    total = 0
    for order in itertools.permutations(tips):
        for size in range(1, len(order) + 1):
            prefix = order[:size]
            if prefix in commits:
                continue
            prev, tip = commits[prefix[:-1]], prefix[-1]
            tree = run(repo, "merge-tree", "--write-tree", prev, tip)
            if not re.fullmatch("[a-f0-9]{40}", tree):
                raise SystemExit(f"Unexpected merge output: {tree}")
            if trees.setdefault(frozenset(prefix), tree) != tree:
                raise SystemExit(f"Order changed the tree for {prefix}")
            commits[prefix] = run(repo, "commit-tree", tree, "-p", prev,
                                  "-p", tip, "-m", "Temporary order check")
        total += 1
    actual = trees[frozenset(tips)]
    if actual != expected:
        raise SystemExit(f"Tree mismatch: {actual} vs {expected}")
    if export is not None:
        # Export an independent checkout. No remote, shared object store or input changes.
        if export == source or source in export.parents:
            raise SystemExit("Choose an output outside the source repository")
        if export.is_symlink() or export.exists():
            raise SystemExit("Export requires a new directory")
        export.mkdir(mode=0o700)
        run(repo, "update-ref", "refs/heads/lab", commits[tuple(tips)])
        run(export, "init", "--quiet", "--template=")
        run(export, "fetch", "--quiet", "--no-tags", str(repo), "refs/heads/lab")
        run(export, "checkout", "--quiet", "--detach", "FETCH_HEAD")
        if run(export, "rev-parse", "HEAD^{tree}") != expected:
            raise SystemExit("Unexpected tree in exported checkout")
        print(f"Exported verified tree to {export}")
    paths = run(repo, "diff", "--name-only", base, actual).splitlines()
    print(f"{group}: {total} orders, {len(commits)-1} prefixes, "
          f"{len(trees)} subsets, {len(paths)} changed paths, tree {actual}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("group", choices=SETS)
    parser.add_argument("source", type=Path, help="local Git repository with pinned commits")
    parser.add_argument("--export", type=Path, metavar="NEW_DIRECTORY",
                        help="create a separate detached checkout in a new directory")
    args = parser.parse_args()
    if args.export is not None:
        if args.export.is_symlink():
            parser.error("Export requires a new directory")
        args.export = args.export.resolve()
    with tempfile.TemporaryDirectory() as d:
        check(args.group, args.source.resolve(), Path(d), args.export)
