# /// script
# requires-python = ">=3.12"
# dependencies = ["pyyaml"]
# ///
"""The format of the skill (https://agentskills.io/specification), its links and pins,
and that this repository releases itself with the workflow of the templates."""

import json
import re
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
SKILL = ROOT / "skills/gh-repo"
COMMON = SKILL / "templates/common"
problems = []


def expect(good: object, problem: str) -> None:
    if not good:
        problems.append(problem)


def anchors(text: str) -> set[str]:
    titles = re.findall(r"^#+ (.+)$", re.sub(r"^```.*?^```", "", text, flags=re.MULTILINE | re.DOTALL), re.MULTILINE)
    return {re.sub(r"[^\w\- ]", "", title.lower()).replace(" ", "-") for title in titles}


def frontmatter() -> None:
    text = (SKILL / "SKILL.md").read_text("utf-8")
    _, head, body = re.split(r"^---$", text, maxsplit=2, flags=re.MULTILINE)
    fields = yaml.safe_load(head)
    expect(set(fields) <= {"name", "description", "license", "compatibility", "metadata"}, "SKILL.md: unknown field")
    name = fields["name"]
    expect(re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", name) and len(name) <= 64, "SKILL.md: name")
    expect(name == SKILL.name, "SKILL.md: the name is not that of the folder")
    expect(0 < len(fields["description"]) <= 1024, "SKILL.md: length of the description")
    expect(len(fields["compatibility"]) <= 500, "SKILL.md: length of compatibility")
    expect(all(isinstance(value, str) for value in fields["metadata"].values()), "SKILL.md: metadata has to be text")
    expect(len(body.splitlines()) < 500, "SKILL.md: too long")
    for reference in (SKILL / "references").glob("*.md"):
        expect(f"references/{reference.name}" in body, f"SKILL.md does not mention {reference.name}")


def links() -> None:
    for page in [*ROOT.glob("*.md"), *SKILL.glob("*.md"), *(SKILL / "references").glob("*.md")]:
        if page.name == "CHANGELOG.md":
            continue
        text = page.read_text("utf-8")
        for link in re.findall(r"\]\(([^)\s]+)\)", text):
            if "://" in link:
                continue
            path, _, anchor = link.partition("#")
            target = (page.parent / path) if path else page
            expect(target.exists(), f"{page.relative_to(ROOT)}: {link} does not exist")
            if anchor and target.is_file():
                expect(anchor in anchors(target.read_text("utf-8")), f"{page.relative_to(ROOT)}: no heading for {link}")
            if SKILL in page.parents and path:
                expect(target.resolve().is_relative_to(SKILL), f"{page.name}: {link} is not installed with the skill")


def pins() -> None:
    versions: dict[str, set[str]] = {}
    for path in [*ROOT.glob(".github/**/*.yml"), *SKILL.glob("templates/**/.github/**/*.yml")]:
        text = path.read_text("utf-8")
        for action, version in re.findall(r"uses: *([^\s@]+/[^\s@]+)@(.*)$", text, re.MULTILINE):
            place = path.relative_to(ROOT)
            expect(re.fullmatch(r"[0-9a-f]{40} # v\d+(\.\d+)*", version), f"{place}: {action} is not pinned")
            versions.setdefault(action, set()).add(version)
        if "/workflows/" in path.as_posix():
            jobs = yaml.safe_load(
                re.sub(r"@(name|owner|version_files_yaml)@", r"\1", re.sub(r"(?m)^@\w+@\n", "", text))
            )["jobs"]
            for name, job in jobs.items():
                expect("uses" in job or "timeout-minutes" in job, f"{path.relative_to(ROOT)}: {name} has no time limit")
    for action, found in versions.items():
        expect(len(found) == 1, f"{action} is used in several versions")


def own_release() -> None:
    same = [
        "workflows/release.yml",
        "scripts/summarize-release.py",
        "release/package.json",
        "release/package-lock.json",
    ]
    for name in same:
        text = (COMMON / ".github" / name).read_text("utf-8")
        text = text.replace("@owner@", "abdulrahman1s").replace("@name@", "gh-repo-skill")
        expect((ROOT / ".github" / name).read_text("utf-8") == text, f".github/{name} differs from the template")


def templates() -> None:
    for path in SKILL.glob("templates/*/template.json"):
        fields = set(json.loads(path.read_text("utf-8")))
        expect({"summary", "version_files", "setup", "checks", "nix_tools"} <= fields, f"{path}: missing fields")


for check in frontmatter, links, pins, own_release, templates:
    check()
if problems:
    sys.exit("\n".join(problems))
print("Valid")
