#!/usr/bin/env python3
"""Make a project from a template and do what its CI would do with it.

generate.py <template> [--service] [--nix] [--target TARGET]
generate.py <template> --workflows
generate.py <template> --make | --here   (in the current folder, for CI: caches come in between)
"""

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILL = ROOT / "skills/gh-repo"
NAME = "sample-tool"


def run(*command: str, cwd: Path) -> None:
    print("$", *command, flush=True)
    # npm is a script on Windows, and `bash` there may be the one of WSL.
    program = shutil.which(command[0])
    if command[0] == "bash" and os.name == "nt":
        program = next(
            str(up / "bin/bash.exe") for up in Path(shutil.which("git")).parents if (up / "bin/bash.exe").is_file()
        )
    if not program:
        sys.exit(f"{command[0]} is not installed")
    subprocess.run([program, *command[1:]], cwd=cwd, check=True)


def libraries_once(project: Path) -> None:
    """nix/libraries.nix: a change of the program must not compile a library again."""
    run("cargo", "add", "itoa", cwd=project)
    run("nix", "build", "--no-link", cwd=project)
    source = project / "src/main.rs"
    source.write_text(source.read_text("utf-8") + f"\n// Changed: {uuid.uuid4()}\n", "utf-8")
    command = ["nix", "build", "--no-link", "--print-build-logs"]
    log = subprocess.run(command, cwd=project, check=True, capture_output=True, text=True).stderr
    compiled = re.findall(r"Compiling (\S+)", log)
    print("compiled after a change:", *compiled)
    assert NAME in compiled and "itoa" not in compiled, log


def workflows(new: list[str], details: list[str], folder: Path) -> None:
    for number, extra in enumerate(
        [
            [],
            ["--platforms", "linux-x86_64,linux-arm64", "--service"],
            ["--platforms", "linux-x86_64", "--planned", "macos-arm64,windows-x86_64"],
            ["--platforms", "macos-arm64"],
        ]
    ):
        project = folder / str(number)
        run(*new, str(project), *details, *extra, cwd=ROOT)
        run("git", "init", "--quiet", cwd=project)
        run("actionlint", cwd=project)
        run("shellcheck", *map(str, project.glob(".github/scripts/*.sh")), cwd=project)
        texts = "".join(path.read_text("utf-8") for path in project.rglob("*.yml"))
        assert ("planned" in texts) == ("--planned" in extra)
        assert ("ubuntu-24.04-arm" in texts) == (number in (0, 1))


def make(new: list[str], project: Path) -> None:
    run(*new, "--setup", cwd=project)
    for path in project.rglob("*"):
        relative = path.relative_to(project)
        if path.is_file() and not {".git", "node_modules", ".venv", "target"} & set(relative.parts):
            left = re.findall(r"@[a-z_]+@", str(relative) + path.read_text("utf-8"))
            assert not left, f"{relative}: {left}"
    # A second time it must not touch anything.
    before = (project / "README.md").stat().st_mtime_ns
    run(*new, cwd=project)
    assert (project / "README.md").stat().st_mtime_ns == before
    run("git", "add", "--all", cwd=project)


def check(project: Path, options: argparse.Namespace, kind: dict) -> None:
    if options.nix:
        run("nix", "fmt", "--", "--ci", cwd=project)
        run("nix", "flake", "check", "--print-build-logs", cwd=project)
        run("nix", "run", ".", "--", "Nix", cwd=project)
        if options.template == "rust":
            libraries_once(project)
        return
    for command in kind["checks"]:
        run(*command, cwd=project)
    for version in "1.2.3", "2.0.0-beta.1", "1.2.3":
        run("bash", ".github/scripts/set-version.sh", version, cwd=project)
        for name in kind["version_files"]:
            assert version in (project / name).read_text("utf-8"), f"{name} has another version"
    if options.target:
        run("rustup", "target", "add", options.target, cwd=project)
    run("bash", ".github/scripts/pack.sh", *([options.target] if options.target else []), cwd=project)
    sums = list((project / "out").glob("*.sha256"))
    assert sums, "nothing was packed"
    for path in sums:
        digest, name = path.read_text().split()
        packed = path.parent / name.lstrip("*")
        assert hashlib.sha256(packed.read_bytes()).hexdigest() == digest
        print("packed", packed.name, packed.stat().st_size)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("template")
    parser.add_argument("--service", action="store_true")
    parser.add_argument("--nix", action="store_true", help="only the flake")
    parser.add_argument("--target", help="for Rust")
    parser.add_argument("--workflows", action="store_true", help="only actionlint, for several sets of platforms")
    parser.add_argument("--make", action="store_true", help="only make the project, in the current folder")
    parser.add_argument("--here", action="store_true", help="only check the project in the current folder")
    options = parser.parse_args()
    kind = json.loads((SKILL / "templates" / options.template / "template.json").read_text())

    new = [sys.executable, str(SKILL / "scripts/new.py"), options.template]
    details = [
        "--name",
        NAME,
        "--description",
        "A sample that says hello",
        "--owner",
        "octocat",
        "--author",
        "Octo Cat",
    ]
    if options.make:
        make([*new, ".", *details, *(["--service"] if options.service else [])], Path.cwd())
        return
    if options.here:
        check(Path.cwd(), options, kind)
        return
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        if options.workflows:
            workflows(new, details, Path(folder))
            return
        project = Path(folder) / NAME
        project.mkdir()
        make([*new, ".", *details, *(["--service"] if options.service else [])], project)
        check(project, options, kind)


if __name__ == "__main__":
    main()
