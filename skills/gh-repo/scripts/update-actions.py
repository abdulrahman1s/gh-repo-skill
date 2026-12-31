#!/usr/bin/env python3
"""Move the pinned GitHub actions of a project to their newest releases.

update-actions.py [--check] [folder]

It changes lines like `uses: owner/name@<commit> # v1.2.3` below the folder, and asks
GitHub through `gh`. With --check it only says what is old, and fails if anything is.
"""

import argparse
import json
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

USES = re.compile(r"(uses: *)([\w.-]+/[\w.-]+)((?:/[\w./-]+)?)@([\w./-]+)( *#.*)?$", re.MULTILINE)


def gh(path: str) -> dict:
    done = subprocess.run(["gh", "api", path], check=False, capture_output=True, text=True, encoding="utf-8")
    if done.returncode:
        sys.exit(f"{path}: {done.stderr.strip()}")
    return json.loads(done.stdout)


def newest(action: str) -> tuple[str, str]:
    tag = gh(f"repos/{action}/releases/latest")["tag_name"]
    return tag, gh(f"repos/{action}/commits/{tag}")["sha"]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("folder", type=Path, nargs="?", default=Path())
    parser.add_argument("--check", action="store_true")
    options = parser.parse_args()

    files = {
        path: path.read_text("utf-8")
        for path in sorted(options.folder.rglob("*.yml")) + sorted(options.folder.rglob("*.yaml"))
        if ".github" in path.parts and "node_modules" not in path.parts
    }
    actions = sorted({match[2] for text in files.values() for match in USES.finditer(text)})
    if not actions:
        sys.exit(f"No actions below {options.folder.resolve()}/.github")
    with ThreadPoolExecutor(8) as pool:
        releases = dict(zip(actions, pool.map(newest, actions), strict=True))

    old = set()

    def pin(match: re.Match) -> str:
        tag, commit = releases[match[2]]
        line = f"{match[1]}{match[2]}{match[3]}@{commit} # {tag}"
        if line != match[0]:
            old.add(f"{match[2]}: {(match[5] or match[4]).strip(' #')} -> {tag}")
        return line

    for path, text in files.items():
        new = USES.sub(pin, text)
        if new != text and not options.check:
            path.write_text(new, "utf-8", newline="\n")
    print("\n".join(sorted(old)) or f"All {len(actions)} actions are the newest")
    if old and options.check:
        sys.exit(1)


if __name__ == "__main__":
    main()
