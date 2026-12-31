#!/usr/bin/env python3
"""Start a GitHub project, or give an existing one checks, releases and a flake.

Files that exist already are never changed: they are listed, to be merged by hand.
"""

import argparse
import datetime
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

TEMPLATES = Path(__file__).resolve().parent.parent / "templates"

# Name: machine of GitHub, target of Rust, system of Nix. All of them are native.
PLATFORMS = {
    "linux-x86_64": ("ubuntu-latest", "x86_64-unknown-linux-musl", "x86_64-linux"),
    "linux-arm64": ("ubuntu-24.04-arm", "aarch64-unknown-linux-musl", "aarch64-linux"),
    "macos-arm64": ("macos-latest", "aarch64-apple-darwin", "aarch64-darwin"),
    # nixpkgs no longer supports it.
    "macos-x86_64": ("macos-15-intel", "x86_64-apple-darwin", None),
    "windows-x86_64": ("windows-latest", "x86_64-pc-windows-msvc", None),
}


def output(*command: str) -> str:
    try:
        return subprocess.run(command, capture_output=True, text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return ""


def names(text: str) -> list[str]:
    found = [name.strip() for name in text.split(",") if name.strip()]
    if unknown := set(found) - set(PLATFORMS):
        raise argparse.ArgumentTypeError(f"{', '.join(sorted(unknown))}: choose from {', '.join(PLATFORMS)}")
    return found


def arguments() -> argparse.Namespace:
    kinds = {path.parent.name: json.loads(path.read_text()) for path in TEMPLATES.glob("*/template.json")}
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="templates:\n" + "\n".join(f"  {name:12}{kind['summary']}" for name, kind in sorted(kinds.items())),
    )
    parser.add_argument("template", choices=sorted(kinds))
    parser.add_argument("folder", type=Path)
    parser.add_argument("--description", required=True, help="one sentence, without a full stop")
    parser.add_argument("--name", help="of the repository (default: of the folder)")
    parser.add_argument("--owner", help="on GitHub (default: who is signed in to gh)")
    parser.add_argument("--author", help="for the license (default: user.name of Git)")
    parser.add_argument("--platforms", type=names, default=list(PLATFORMS), help="supported ones, with commas")
    parser.add_argument("--planned", type=names, default=[], help="tried in CI, but may fail")
    parser.add_argument("--service", action="store_true", help="add a NixOS module and its test")
    parser.add_argument("--setup", action="store_true", help="also make the lock files, with the newest versions")
    options = parser.parse_args()

    options.name = options.name or options.folder.resolve().name
    options.owner = options.owner or output("gh", "api", "user", "--jq", ".login")
    options.author = options.author or output("git", "config", "user.name") or options.owner
    options.kind = kinds[options.template]
    options.platforms = [name for name in PLATFORMS if name in options.platforms and name not in options.planned]
    if not re.fullmatch(r"[a-z][a-z0-9]*(-[a-z0-9]+)*", options.name):
        parser.error(f"--name {options.name}: use small letters, digits and single hyphens")
    if not options.owner:
        parser.error("--owner is needed: gh is not signed in")
    if re.search(r'["\\\n]|\$\{|@\w+@', options.description):
        parser.error("--description may not contain quotes, backslashes, line breaks or ${")
    if not options.platforms:
        parser.error("--platforms needs at least one that is supported now")
    if options.service and "linux-x86_64" not in options.platforms:
        parser.error("--service is for NixOS, so it needs linux-x86_64")
    return options


def values(options: argparse.Namespace) -> dict[str, str]:
    chosen = [name for name in PLATFORMS if name in options.platforms + options.planned]

    def matrix(only_nix: bool) -> str:
        lines = []
        for name in chosen:
            runner, target, system = PLATFORMS[name]
            if only_nix and not system:
                continue
            fields = [f"platform: {name}", f"runner: {runner}"]
            if not only_nix:
                if options.template == "rust":
                    fields.append(f"target: {target}")
                fields += [f"{key}: {json.dumps(value)}" for key, value in options.kind.get("matrix", {}).items()]
            if name in options.planned:
                fields.append("planned: true")
            lines.append(f"          - {{ {', '.join(fields)} }}")
        return "\n".join(lines)

    systems = [PLATFORMS[name][2] for name in chosen if PLATFORMS[name][2]]
    labels = {"arm64": "ARM", "x86_64": "x86"}
    rows = ["| Platform | |", "| --- | --- |"]
    for name in chosen:
        system, machine = name.split("-", 1)
        label = {"linux": "Linux", "macos": "macOS", "windows": "Windows"}[system]
        state = "Planned: tried in CI, but may not work yet" if name in options.planned else "Tested in CI"
        rows.append(f"| {label}, {labels[machine]} | {state} |")
    if options.service:
        rows += ["", "The NixOS module is tested on x86 only, as it needs a virtual machine."]
    commands = [" ".join(command) for command in options.kind["checks"]]
    tools = sorted([*options.kind["nix_tools"], "actionlint", "nixfmt-tree"])
    module = "      nixosModules.default = import ./nix/module.nix { inherit self; };\n"
    # The machines of GitHub for ARM and macOS cannot run virtual ones.
    checks = """      checks = eachSystem (pkgs: {
        package = self.packages.${pkgs.stdenv.hostPlatform.system}.default;
      });"""
    if options.service:
        checks = """      checks = eachSystem (
        pkgs:
        {
          package = self.packages.${pkgs.stdenv.hostPlatform.system}.default;
        }
        // lib.optionalAttrs (pkgs.stdenv.hostPlatform.system == "x86_64-linux") {
          module = import ./nix/test.nix {
            inherit pkgs;
            module = self.nixosModules.default;
          };
        }
      );"""
    return {
        "name": options.name,
        "module": options.name.replace("-", "_"),
        "owner": options.owner,
        "author": options.author,
        "description": options.description,
        "year": str(datetime.date.today().year),
        "version_files": " ".join(options.kind["version_files"]),
        "version_files_yaml": ", ".join(["CHANGELOG.md", *options.kind["version_files"]]),
        "platforms": matrix(only_nix=False),
        "nix_platforms": matrix(only_nix=True),
        "platform_table": "\n".join(rows),
        "nix_systems": "\n".join(f'          "{system}"' for system in systems),
        "nix_tools": "\n".join(f"            {tool}" for tool in tools),
        "service_module": module if options.service else "",
        "checks": checks,
        "development": "\n".join(
            ["```console", "$ nix develop   # all tools, or install them yourself"]
            + [f"$ {command}" for command in commands]
            + ["$ nix flake check", "```"]
        ),
    }


def fill(text: str, options: argparse.Namespace, replacements: dict[str, str]) -> str:
    chosen = options.platforms + options.planned
    lines = []
    for line in text.splitlines(keepends=True):
        # `# if linux-x86_64` at the end: only with that platform.
        if match := re.search(r" +# if ([\w-]+)$", line.rstrip()):
            if match[1] not in chosen:
                continue
            line = line[: match.start()] + "\n"
        if "matrix.planned" in line and not options.planned:
            continue
        if re.fullmatch(r"@(\w+)@\n", line) and not replacements.get(line[1:-2], "-"):
            continue
        lines.append(line)
    return re.sub(r"@(\w+)@", lambda match: replacements.get(match[1], match[0]), "".join(lines))


def write(options: argparse.Namespace) -> tuple[list[str], list[str]]:
    replacements = values(options)
    folders = [TEMPLATES / "common", TEMPLATES / options.template]
    if options.service:
        folders.append(TEMPLATES / "service")
    files = {}  # a template replaces files of `common`
    for folder in folders:
        for path in sorted(folder.rglob("*")):
            if path.is_file() and path.name != "template.json":
                files[path.relative_to(folder)] = path
    written, kept = [], []
    for relative, source in files.items():
        target = options.folder / fill(str(relative), options, replacements)
        name = target.relative_to(options.folder).as_posix()
        if target.exists():
            kept.append(name)
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(fill(source.read_text("utf-8"), options, replacements), "utf-8", newline="\n")
        shutil.copymode(source, target)
        written.append(name)
    return written, kept


def setup(options: argparse.Namespace, written: list[str]) -> None:
    if not output("git", "-C", str(options.folder), "rev-parse", "--git-dir"):
        subprocess.run(["git", "init", "--quiet", "--initial-branch=main"], cwd=options.folder, check=True)
    commands = [*options.kind["setup"], ["nix", "flake", "lock"]]
    for command in commands:
        program = shutil.which(command[0])
        if not program:
            print(f"Not installed, so run it elsewhere before the first push: {' '.join(command)}", file=sys.stderr)
            continue
        if command[0] == "nix":
            # A flake sees only files that Git knows.
            subprocess.run(["git", "add", "--intent-to-add", "--", *written], cwd=options.folder, check=True)
            command = [*command[:1], "--extra-experimental-features", "nix-command flakes", *command[1:]]
        subprocess.run([program, *command[1:]], cwd=options.folder, check=True)


def main() -> None:
    options = arguments()
    written, kept = write(options)
    if options.setup:
        setup(options, written)
    print("\n".join(f"new   {name}" for name in written))
    print("\n".join(f"KEPT  {name}: exists, merge it by hand" for name in kept))


if __name__ == "__main__":
    os.umask(0o022)
    main()
