#!/usr/bin/env python3
"""Look for private information in a Git repository, before others can see it.

check-private.py [folder]

It reads every file that Git has or would add, and the messages, names and addresses of
all commits. It fails if it finds something. That is a help and no proof: look at the
pictures yourself, and search for names of customers, projects or people that you know of.
A line with `check-private: ignore` is left out.
"""

import getpass
import re
import socket
import subprocess
import sys
from pathlib import Path

SECRETS = {
    "private key": r"-----BEGIN [A-Z ]*PRIVATE KEY|AGE-SECRET-KEY-1\w+",
    "token": r"\b(?:gh[pousr]_\w{30,}|github_pat_\w{30,}|glpat-[\w-]{20,}|npm_\w{30,}|pypi-[\w-]{50,}|xox[abprs]-[\w-]{10,}"
    r"|sk-[\w-]{20,}|AKIA[0-9A-Z]{16}|AIza[\w-]{35}|eyJ[\w-]{10,}\.eyJ[\w-]{10,}\.[\w-]+)",
    "password in an address": r"\b[a-z][a-z0-9+.-]*://[^\s/:@$<{]+:[^\s/@$<{]+@",
}
PRIVATE = {
    "home folder": r"(?:/home/|/Users/|\b[A-Z]:\\+Users\\+)(?!runner\b|user\b|you\b|me\b|name\b|username\b|linuxbrew\b)[A-Za-z0-9][\w.-]*",
    "mail address": r"\b[\w.+-]+@(?!example\.)[\w-]+(?:\.[\w-]+)*\.[a-z]{2,}\b(?!:)",
    "local network": r"(?<![\d.])(?:10\.\d{1,3}|192\.168|172\.(?:1[6-9]|2\d|3[01]))\.\d{1,3}\.\d{1,3}(?![\d.])",
    "hardware address": r"\b(?:[0-9A-Fa-f]{2}:){5}[0-9A-Fa-f]{2}\b",
}
FILES = r"(^|/)(\.env(\.(?!example|sample|template)[^/]*)?|id_(rsa|ed25519|ecdsa)[^/]*|[^/]*\.(pem|key|p12|pfx|kdbx)|\.netrc|\.npmrc|\.pypirc)$"
# Public ones: noreply addresses, and names that look like an address in code.
HARMLESS = r"noreply|@(?:users\.noreply\.)?github\.com|@[\w.-]+\.(?:service|socket|target|png|svg|js|ts)$|^git@"
# They have addresses of the authors of libraries.
LOCKS = r"(^|/)([\w.-]+\.lock|package-lock\.json|pnpm-lock\.yaml|go\.sum)$"


def git(folder: Path, *arguments: str) -> str:
    done = subprocess.run(
        ["git", "-C", str(folder), *arguments],
        check=False,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    return done.stdout


def main() -> None:
    if len(sys.argv) > 2 or sys.argv[1:] in (["-h"], ["--help"]):
        print(__doc__)
        return
    folder = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
    names = git(folder, "ls-files", "-z", "--cached", "--others", "--exclude-standard").split("\0")
    if not git(folder, "rev-parse", "--git-dir"):
        sys.exit(f"{folder} is not a Git repository")

    patterns = dict(PRIVATE)
    for what, value in ("name of this computer", socket.gethostname()), ("user of this computer", getpass.getuser()):
        if len(value) > 3 and value.lower() not in ("runner", "root", "user", "nixos", "localhost", "ubuntu"):
            patterns[what] = rf"(?<![\w-]){re.escape(value)}(?![\w-])"
    found, pictures = [], []

    def look(place: str, text: str, kinds: dict[str, str], hide: bool) -> None:
        for number, line in enumerate(text.splitlines(), 1):
            if "check-private: ignore" in line:
                continue
            for what, pattern in kinds.items():
                for match in re.finditer(pattern, line):
                    if not re.search(HARMLESS, match[0]) or hide:
                        found.append(f"{place}:{number}: {what}: {match[0][:6] + '…' if hide else match[0]}")

    for name in filter(None, names):
        path = folder / name
        if re.search(FILES, name):
            found.append(f"{name}: a file of this kind often holds secrets")
        if not path.is_file():
            continue
        data = path.read_bytes()
        if b"\0" in data[:8000]:
            pictures.append(name)
            continue
        text = data.decode("utf-8", "replace")
        look(name, text, SECRETS, hide=True)
        if not re.search(LOCKS, name):
            look(name, text, patterns, hide=False)
    messages = git(folder, "log", "--all", "--format=%B")
    look("commit messages", messages, SECRETS, hide=True)
    look("commit messages", messages, patterns, hide=False)

    if pictures:
        print("Look at these yourself:", *pictures, sep="\n  ")
    people = sorted(set(git(folder, "log", "--all", "--format=%an <%ae>%n%cn <%ce>").splitlines()))
    if people:
        print("Commits show these names and addresses:", *people, sep="\n  ")
    if found:
        print("Found:", *sorted(set(found)), sep="\n  ")
        sys.exit(1)
    print("Nothing private found")


if __name__ == "__main__":
    main()
